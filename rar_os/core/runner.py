"""Bounded trusted subprocess runner, not a sandbox.

No raw subprocess output leaves the returned private result object unless a
caller explicitly uses it. Windows child is gated until assigned to a job;
POSIX children share a new process group. Escaping a process group is possible
for hostile code: do not use this as untrusted-code isolation.
"""
import ctypes
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field


def minimal_env():
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
               "LANG", "LC_ALL", "PATHEXT"}
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    env["PYTHONIOENCODING"] = "utf-8"
    return env


@dataclass(frozen=True)
class Outcome:
    status: str
    exit_code: int | None
    reason: str
    output: bytes = field(repr=False)
    captured_bytes: int


class WindowsJob:
    def __init__(self):
        from ctypes import wintypes as w

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                        ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", w.DWORD),
                        ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t),
                        ("ActiveProcessLimit", w.DWORD),
                        ("Affinity", ctypes.c_size_t),
                        ("PriorityClass", w.DWORD),
                        ("SchedulingClass", w.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in
                        ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                         "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
        self.k.CreateJobObjectW.restype = w.HANDLE
        self.k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        self.k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        self.k.CloseHandle.argtypes = [w.HANDLE]
        self.k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
        self.k.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
        self.k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        self.k.OpenProcess.restype = w.HANDLE
        self.k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        self.k.WaitForSingleObject.restype = w.DWORD
        self.handle = self.k.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError("Cannot create Windows job")
        info = Extended()
        info.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
        if not self.k.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            self.close()
            raise OSError("Cannot configure Windows job")

    def assign(self, proc):
        if not self.k.AssignProcessToJobObject(self.handle, int(proc._handle)):
            raise OSError("Cannot assign process to Windows job")

    def terminate_and_wait(self):
        from ctypes import wintypes as w

        class Accounting(ctypes.Structure):
            _fields_ = [("TotalUserTime", ctypes.c_longlong),
                        ("TotalKernelTime", ctypes.c_longlong),
                        ("ThisPeriodTotalUserTime", ctypes.c_longlong),
                        ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
                        ("TotalPageFaultCount", w.DWORD),
                        ("TotalProcesses", w.DWORD),
                        ("ActiveProcesses", w.DWORD),
                        ("TotalTerminatedProcesses", w.DWORD)]

        class ProcessList(ctypes.Structure):
            _fields_ = [("NumberOfAssignedProcesses", w.DWORD),
                        ("NumberOfProcessIdsInList", w.DWORD),
                        ("ProcessIdList", ctypes.c_size_t * 1024)]

        # Keep synchronization handles for ordinary active descendants. Merely
        # observing ActiveProcesses == 0 can precede full Windows teardown.
        handles = []
        deadline = time.monotonic() + 5
        try:
            ids = ProcessList()
            if not self.k.QueryInformationJobObject(self.handle, 3, ctypes.byref(ids), ctypes.sizeof(ids), None):
                raise OSError("Windows job process list unavailable")
            if ids.NumberOfAssignedProcesses > ids.NumberOfProcessIdsInList:
                raise OSError("Windows job process list exceeds bound")
            for pid in ids.ProcessIdList[:ids.NumberOfProcessIdsInList]:
                h = self.k.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
                if h:
                    handles.append(h)
                elif ctypes.get_last_error() != 87:  # already exited / invalid PID
                    raise OSError("Windows process synchronization unavailable")
            if not self.k.TerminateJobObject(self.handle, 1):
                raise OSError("Windows job termination failed")
            for h in handles:
                remaining = max(0, int((deadline - time.monotonic()) * 1000))
                if self.k.WaitForSingleObject(h, remaining) != 0:
                    raise OSError("Windows process cleanup timed out")
            while True:
                info = Accounting()
                if not self.k.QueryInformationJobObject(self.handle, 1, ctypes.byref(info), ctypes.sizeof(info), None):
                    raise OSError("Windows job query failed")
                if info.ActiveProcesses == 0:
                    return
                if time.monotonic() >= deadline:
                    raise OSError("Windows job cleanup timed out")
                time.sleep(0.02)
        finally:
            for h in handles:
                self.k.CloseHandle(h)

    def close(self):
        if self.handle:
            self.k.CloseHandle(self.handle)
            self.handle = None


# Wrapper does not start reviewed command until parent has installed job limits.
_GATE = ("import sys,subprocess; "
         "sys.exit(subprocess.call(sys.argv[1:],stdin=subprocess.DEVNULL) "
         "if sys.stdin.buffer.read(1)==b'G' else 125)")


def run_trusted(argv, cwd, timeout=120, output_bytes=65536):
    if (not argv or not Path(argv[0]).is_absolute() or
            not 1 <= timeout <= 900 or not 1024 <= output_bytes <= 1048576):
        return Outcome("BLOCKED", None, "invalid bounded runner request", b"", 0)
    if os.name == "nt" and Path(argv[0]).suffix.lower() in {".bat", ".cmd"}:
        # Existing Flutter SDK on Windows uses flutter.bat. Only the two fixed
        # legacy checks with a conservative path are allowed; no arbitrary
        # batch command/arguments or shell expansion are introduced.
        if (Path(argv[0]).name.casefold() != "flutter.bat"
                or argv[1:] not in (["analyze"], ["test"])
                or any(c in argv[0] for c in '&|<>^%!\r\n"')):
            return Outcome("BLOCKED", None, "batch entry point requires reviewed native adapter", b"", 0)
    proc = job = reader = None
    data = bytearray()
    exceeded = threading.Event()
    read_failed = threading.Event()
    reason = ""
    code = None

    def consume():
        try:
            while True:
                chunk = proc.stdout.read(4096)
                if not chunk:
                    break
                remaining = output_bytes - len(data)
                data.extend(chunk[:remaining])
                if len(chunk) > remaining:
                    exceeded.set()
                    break
        except (OSError, ValueError):
            read_failed.set()

    try:
        env = minimal_env()
        if os.name == "nt":
            job = WindowsJob()
            proc = subprocess.Popen([sys.executable, "-I", "-S", "-c", _GATE, *argv],
                                    cwd=cwd, env=env, stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
            job.assign(proc)
            proc.stdin.write(b"G")
            proc.stdin.close()
        else:
            proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    start_new_session=True, bufsize=0)
        reader = threading.Thread(target=consume, daemon=True)
        reader.start()
        deadline = time.monotonic() + timeout
        while proc.poll() is None:
            if exceeded.is_set():
                reason = "output budget exceeded"
                break
            if time.monotonic() >= deadline:
                reason = "execution timed out"
                break
            time.sleep(0.02)
        if not reason:
            code = proc.poll()
    except (OSError, ValueError):
        reason = "process setup or execution failed"
    finally:
        if job is not None:
            try:
                job.terminate_and_wait()
            except OSError:
                reason = reason or "Windows job cleanup failed"
            finally:
                job.close()
        if proc is not None:
            if os.name != "nt":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                except OSError:
                    reason = reason or "process group cleanup failed"
            elif proc.poll() is None:
                try:
                    proc.kill()
                except OSError:
                    if proc.poll() is None:
                        reason = reason or "process cleanup failed"
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                reason = reason or "process cleanup timed out"
            if reader is not None:
                reader.join(timeout=2)
                if reader.is_alive():
                    reason = reason or "output pipe did not close"
            if reader is None or not reader.is_alive():
                proc.stdout.close()
            if proc.stdin is not None and not proc.stdin.closed:
                proc.stdin.close()
            if os.name == "nt" and proc.returncode is not None:
                # Release the parent process object after the wait; no caller
                # uses this Popen instance again.
                proc._handle.Close()
    if exceeded.is_set():
        reason = reason or "output budget exceeded"
    if read_failed.is_set():
        reason = reason or "output read failed"
    captured = bytes(data)
    return Outcome("FAIL" if reason or code != 0 else "PASS", code,
                   reason or ("nonzero exit" if code else ""), captured, len(captured))
