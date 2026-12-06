# T360 Runtime SAST Triage — Exact Committed Snapshot

- **Exact scanned commit:** `76ce61ab658960aa5f50d4026230c9b83747d0a6` (`ai/T360-closure-rme00`, stacked on PR #21 `49d8afe40e8e9f7e143d931a0e17c30a86379b32`)
- **Scanner:** Bandit `1.9.4` via `python -m rar_os.services.release_security_review` (`--ignore-nosec`, isolated `-I`, exact committed snapshot in disposable temp directory)
- **Environment:** Ubuntu 24.04 Linux, Python 3.12.16
- **Coverage:** `36 / 36` runtime Python files (`rar.py`, `install.py`, `publish.py`, `rar_os/**/*.py`)
- **Result:** `status: REVIEW`, `LOW: 26`, `MEDIUM: 0`, `HIGH: 0`, `UNDEFINED: 0`, `release_authorized: false`
- **No suppressions:** Zero `# nosec` additions; scanner runs with `--ignore-nosec`.
- **Authority notice:** This is implementing-agent technical triage, **not** independent reviewer or security sign-off. All `B603`/`B607` residual risks remain open for independent disposition before any release authorization.

## Individual Triage of All 26 Findings

| # | Path | Line | Rule | Severity | Observed Code | Disposition | Residual Risk & Control |
|---:|---|---:|---|---|---|---|---|
| 1 | `install.py` | 5 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call site (#2–#3). |
| 2 | `install.py` | 26 | `B607` | LOW | `subprocess.run(['git', '-C', str(root), *args], ...)` | Accepted under trusted-host boundary | Relies on `PATH` resolution of `git`; untrusted `PATH` or malicious local `.git/config` can substitute binary. Trusted local host only. |
| 3 | `install.py` | 26 | `B603` | LOW | `subprocess.run(['git', '-C', str(root), *args], ...)` | Mitigated argv list (`shell=False`) | Fixed `git` subcommands invoked by installer; legacy installer path requires trusted local Git binary and repo config. |
| 4 | `publish.py` | 5 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call sites (#5–#7). |
| 5 | `publish.py` | 14 | `B603` | LOW | `subprocess.run(args, cwd=ROOT, check=True, text=True, capture_output=capture)` | Legacy helper; explicit `--apply` required | `args` constructed internally by `publish.py` (never user shell strings, `shell=False`); legacy new-repo helper must not be invoked on untrusted inputs. |
| 6 | `publish.py` | 31 | `B607` | LOW | `subprocess.run(['git','rev-parse','--is-inside-work-tree'], ...)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; requires trusted local `PATH`. |
| 7 | `publish.py` | 31 | `B603` | LOW | `subprocess.run(['git','rev-parse','--is-inside-work-tree'], ...)` | Mitigated fixed argv (`shell=False`) | Constant read-only Git probe; trusted local Git required. |
| 8 | `rar.py` | 16 | `B404` | LOW | `import subprocess` | Expected stdlib import | Used via `rar_os.core.runner` and git wrappers; governed by call sites. |
| 9 | `rar.py` | 420 | `B105` | LOW | `self.sym = ({"PASS": "✔", "WARN": "▲", ...}` | **False positive** | Dictionary key `"PASS"` maps to Unicode terminal status glyph (`✔`), not a password/secret. |
| 10 | `rar.py` | 422 | `B105` | LOW | `{"PASS": "+", "WARN": "!", ...})` | **False positive** | ASCII fallback status symbol (`+`) for key `"PASS"`, not a password/secret. |
| 11 | `rar.py` | 428 | `B105` | LOW | `code = {"PASS": "32", "WARN": "33", ...}.get(value, "37")` | **False positive** | ANSI foreground color code (`"32"` = green) for `"PASS"`, not a password/secret. |
| 12 | `rar_os/core/git.py` | 4 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call site (#13–#14). |
| 13 | `rar_os/core/git.py` | 17 | `B607` | LOW | `subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args], ...)` | Accepted under trusted-host boundary | `core.fsmonitor=false` mitigates fsmonitor hook execution, but `git` is still resolved via `PATH`; trusted host/Git installation required. |
| 14 | `rar_os/core/git.py` | 17 | `B603` | LOW | `subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args], ...)` | Mitigated argv list (`shell=False`) | Internal Git wrapper with bounded timeout and argv sequence; malicious local `.git/config` remains out of scope for untrusted repos. |
| 15 | `rar_os/core/runner.py` | 12 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call sites (#16–#17). |
| 16 | `rar_os/core/runner.py` | 188 | `B603` | LOW | `subprocess.Popen([sys.executable, "-I", "-S", "-c", _GATE, *argv], ...)` | Mitigated controlled runner (`shell=False`) | Uses explicit `sys.executable`, isolated `-I -S`, env allowlist, timeout, output cap, and process-group cleanup. Still executes trusted project test/check commands — not a hostile-code OS sandbox. |
| 17 | `rar_os/core/runner.py` | 195 | `B603` | LOW | `subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, ...)` | Mitigated controlled runner (`shell=False`) | Same runner controls (allowlisted env, timeout, bounded output, no shell); executes trusted local tool commands only. |
| 18 | `rar_os/services/artifacts.py` | 12 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call site (#19–#20). |
| 19 | `rar_os/services/artifacts.py` | 117 | `B607` | LOW | `subprocess.run(["git","-C",str(root),"cat-file","blob",oid], ...)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; requires trusted host environment. |
| 20 | `rar_os/services/artifacts.py` | 117 | `B603` | LOW | `subprocess.run(["git","-C",str(root),"cat-file","blob",oid], ...)` | Mitigated fixed argv (`shell=False`) | Reads validated hex `oid` blob directly from Git object store. |
| 21 | `rar_os/services/release_candidate.py` | 9 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call sites (#22–#24). |
| 22 | `rar_os/services/release_candidate.py` | 21 | `B607` | LOW | `subprocess.run(["git","-C",str(root),*args], check=True, capture_output=True, timeout=60)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; requires trusted host environment. |
| 23 | `rar_os/services/release_candidate.py` | 21 | `B603` | LOW | `subprocess.run(["git","-C",str(root),*args], check=True, capture_output=True, timeout=60)` | Mitigated argv list (`shell=False`) | Bounded 60s timeout; fixed read-only Git queries (`rev-parse`, `status`, `ls-tree`, `cat-file`). |
| 24 | `rar_os/services/release_candidate.py` | 122 | `B603` | LOW | `subprocess.run([sys.executable,*args], cwd=kit, capture_output=True, timeout=180)` | Mitigated fixed smoke suite (`shell=False`) | Invokes explicit `sys.executable` against freshly extracted verified candidate bytes with a fixed hardcoded tuple of smoke/unittest arguments and 180s timeout. |
| 25 | `rar_os/services/release_security_review.py` | 6 | `B404` | LOW | `import subprocess` | Expected stdlib import | None by itself; governed by call site (#26). |
| 26 | `rar_os/services/release_security_review.py` | 48 | `B603` | LOW | `subprocess.run([sys.executable,"-I","-m","bandit","-q","--ignore-nosec","-f","json", ...], ...)` | Mitigated scanner invocation (`shell=False`) | Explicit `sys.executable -I -m bandit`, fixed flags, regex-validated relative file list inside disposable temp directory, 120s timeout, strict path/metric/head verification. |

## Summary by Rule

- `B105` (3): All 3 false positives (`rar.py` status display symbols/ANSI codes keyed by `"PASS"`).
- `B404` (8): Standard library `import subprocess` statements.
- `B607` (5): `PATH`-resolved `git` invocations across trusted-local-host workflows.
- `B603` (10): `subprocess.run`/`Popen` with explicit argv sequences (`shell=False`), timeouts, and allowlists; residual trusted-host and local-tool execution boundary explicitly documented.

## Remaining Security Gates

1. Independent human/security reviewer disposition of this exact triage and any subsequent code changes.
2. Re-run `python -m rar_os.services.release_security_review` on the exact final candidate commit after all stacked changes settle (including new modules added in subsequent roadmap/UI PRs).
3. Third-party dependency audit / SBOM and host sandbox boundaries remain deferred per `T360_FINAL_ACCEPTANCE.md`.
