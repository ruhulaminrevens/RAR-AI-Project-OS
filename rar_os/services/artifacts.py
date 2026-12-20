"""Deterministic artifact from explicit committed regular Git blobs.

Profiles: ``static-web`` (explicit file list with index.html) and ``python`` /
``node`` (only the exact reviewed RAR starter files, never general application code).

Local trusted repositories only. No build scripts, network, dependency install
or arbitrary archive extraction. File inventory is not a dependency SBOM.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile
from ..core.paths import Stop, safe_path, linked
from ..core.git import git, state, require_branch
from .context import DENY_PATH, sensitive
from .security import SECRET
from .quality import StaticParser

MAX_FILE = 262144
MAX_TOTAL = 4000000
MAX_FILES = 64
MAX_ARCHIVE = 5000000
MANIFEST = "RAR-ARTIFACT.json"
SUFFIXES = {".html", ".css", ".js", ".mjs", ".svg", ".txt", ".webmanifest"}
PROFILE_SUFFIXES = {
    "static-web": SUFFIXES,
    "python": {".py", ".md", ".toml"},
    "node": {".mjs", ".md", ".json"},
}
PROFILE_REQUIRED = {"static-web": ("index.html",), "python": ("app.py", "tests/test_app.py"),
                    "node": ("app.mjs", "test/app.test.mjs", "package.json")}
ALL_SUFFIXES = set().union(*PROFILE_SUFFIXES.values())
VERSION = re.compile(r"(?:0|[1-9]\d{0,7})\.(?:0|[1-9]\d{0,7})\.(?:0|[1-9]\d{0,7})")
HEX = re.compile(r"[0-9a-f]{64}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def fingerprint(obj):
    return digest(encode(obj))


def external_path(path, root, kit):
    p = Path(path).expanduser().absolute()
    if any(linked(x) for x in (p, *p.parents)):
        raise Stop("Linked output or ancestor")
    p = p.resolve()
    if any(p == x or x in p.parents or p in x.parents for x in (root.resolve(), kit.resolve())):
        raise Stop("Use separate local output outside source and kit")
    if any((a / ".git").exists() or linked(a / ".git") for a in (p, *p.parents)):
        raise Stop("Output must be outside Git worktrees")
    if not p.parent.is_dir():
        raise Stop("Output parent must exist")
    return p


def read_archive(path):
    p = Path(path).expanduser().absolute()
    if any(linked(x) for x in (p, *p.parents)) or not p.is_file():
        raise Stop("Archive must be a regular local file")
    with p.open("rb") as s:
        raw = s.read(MAX_ARCHIVE + 1)
    if len(raw) > MAX_ARCHIVE:
        raise Stop("Archive exceeds size limit")
    return raw


def valid_name(name, profile="static-web"):
    suffixes = ALL_SUFFIXES if profile is None else PROFILE_SUFFIXES.get(profile, ())
    if (not isinstance(name, str) or len(name) > 240 or
        not re.fullmatch(r"[A-Za-z0-9_/-][A-Za-z0-9_./-]*", name) or
        any(not p or p.startswith(".") or p.endswith(".") or
            p.split(".")[0].upper() in {"CON","NUL","PRN","AUX",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}
            for p in name.split("/")) or name.startswith("/") or
        Path(name).suffix.lower() not in suffixes or DENY_PATH.search(name) or sensitive(name)):
        raise Stop("Unsupported or sensitive artifact path")


def validate_files(files, profile="static-web"):
    if profile not in PROFILE_SUFFIXES:
        raise Stop("Unsupported artifact profile")
    if not isinstance(files, dict) or not 1 <= len(files) <= MAX_FILES or any(r not in files for r in PROFILE_REQUIRED[profile]):
        raise Stop("Explicit static file list including index.html required" if profile == "static-web"
                   else "Exact reviewed starter file set required")
    names = set()
    for name, data in files.items():
        valid_name(name, profile)
        if name.casefold() in names or not isinstance(data, bytes) or len(data) > MAX_FILE:
            raise Stop("Duplicate path or oversized file")
        names.add(name.casefold())
        try:
            body = data.decode("utf-8")
        except UnicodeError:
            raise Stop("Static fixture must be UTF-8 text") from None
        if "\0" in body or SECRET.search(body) or sensitive(body):
            raise Stop("Potential sensitive content; review separately")
    if any("/".join(n.split("/")[:i]) in names for n in names for i in range(1,len(n.split("/")))):
        raise Stop("File/directory collision")
    if sum(map(len, files.values())) > MAX_TOTAL:
        raise Stop("Artifact total size exceeds limit")


def static_smoke(files):
    # Existing structural smoke, not browser execution or general site audit.
    p = StaticParser()
    try:
        p.feed(files["index.html"].decode("utf-8"))
        return p.lang and p.title and len(p.assets) <= MAX_FILES and all(x in files for x in p.assets)
    except (KeyError, ValueError, UnicodeError):
        return False


def starter_files(kit, profile):
    """Runtime files of the exact reviewed RAR starter (dotfiles such as .gitignore excluded)."""
    if profile not in ("python", "node"):
        raise Stop("Only reviewed Python and Node starters are supported")
    from . import scaffold
    return {rel: data for rel, _, data in scaffold.plan(kit, profile)
            if not any(part.startswith(".") for part in rel.split("/"))}


def matches_starter(files, kit, profile):
    """Committed bytes must equal the trusted starter; Git may have normalized CRLF."""
    trusted = starter_files(kit, profile)
    return set(files) == set(trusted) and all(
        files[rel].replace(b"\r\n", b"\n") == trusted[rel].replace(b"\r\n", b"\n") for rel in trusted)


def native_smoke(folder, profile):
    """Run the starter's own tests and entrypoint inside a verified stage slot.

    Trusted reviewed starter bytes only; no install, network or server. Not a sandbox.
    """
    from ..core.runner import run_trusted
    import shutil
    exe = sys.executable if profile == "python" else shutil.which("node")
    if not exe:
        return {"status": "NOT_RUN", "reason": "Native tool unavailable"}
    exe = str(Path(exe).absolute())
    if profile == "python":
        tests = run_trusted([exe, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], folder, 60)
        counted = bool(re.search(rb"Ran [1-9][0-9]* tests?", tests.output))
        smoke = run_trusted([exe, "-I", "-B", "app.py"], folder, 30)
    else:
        tests = run_trusted([exe, "--test"], folder, 60)
        counted = bool(re.search(rb"(?:# tests|tests) [1-9][0-9]*", tests.output))
        smoke = run_trusted([exe, "--input-type=module", "-e",
                             "import {greet} from './app.mjs'; console.log(greet())"], folder, 30)
    checks = {"native_tests": "PASS" if tests.status == "PASS" and counted else "FAIL",
              "entrypoint_smoke": "PASS" if smoke.status == "PASS" and smoke.output.strip() == b"Hello, world!" else "FAIL"}
    return {"status": "PASS" if all(v == "PASS" for v in checks.values()) else "FAIL", "checks": checks}


def committed_blob(root, oid):
    size = int(git(root, "cat-file", "-s", oid))
    if not 0 <= size <= MAX_FILE:
        raise Stop("Committed blob too large")
    env = {k:v for k,v in os.environ.items() if k.upper() in
           {"PATH","SYSTEMROOT","WINDIR","HOME","USERPROFILE","HOMEDRIVE","HOMEPATH","TEMP","TMP","TMPDIR","XDG_CONFIG_HOME","PROGRAMDATA"}}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    try:
        p = subprocess.run(["git","-C",str(root),"cat-file","blob",oid],
                           env=env,capture_output=True,timeout=15)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("Committed blob unavailable") from None
    if p.returncode or len(p.stdout)!=size:
        raise Stop("Committed blob read failed")
    return p.stdout


def source(root, paths, head, profile="static-web"):
    if not 1 <= len(paths) <= MAX_FILES or len(set(paths)) != len(paths):
        raise Stop("Explicit unique static file paths required")
    files = {}
    for name in sorted(paths):
        valid_name(name, profile)
        safe_path(root,name)
        raw = git(root,"ls-tree","-z",head,"--",":(literal)"+name)
        m = re.fullmatch(r"100(?:644|755) blob ([0-9a-f]{40})\t([^\0]+)\0",raw)
        if not m or m.group(2)!=name:
            raise Stop("Expected regular committed file")
        files[name] = committed_blob(root,m.group(1))
        if sum(map(len,files.values())) > MAX_TOTAL:
            raise Stop("Artifact total size exceeds limit")
    validate_files(files, profile)
    return files


def make(root, paths, version, profile="static-web", kit=None):
    if not isinstance(version,str) or not VERSION.fullmatch(version):
        raise Stop("Explicit stable semantic version label required")
    s = require_branch(root,clean=True)
    if profile in ("python", "node"):
        if kit is None:
            raise Stop("Starter profiles need the framework kit")
        starter = sorted(starter_files(kit, profile))
        if paths and sorted(paths) != starter:
            raise Stop("Starter profiles package exactly the reviewed starter files")
        paths = starter
    files = source(root,paths,s["head"],profile)
    if profile in ("python", "node") and not matches_starter(files, kit, profile):
        raise Stop("Starter differs from trusted fixture; general staging not supported")
    if state(root)!=s:
        raise Stop("Source changed during artifact preparation")
    inventory = [{"path":p,"size":len(d),"sha256":digest(d)} for p,d in files.items()]
    manifest = {"schema":1,"profile":profile,"version":version,"head":s["head"],
                "files":inventory,"toolchain":{"python":sys.version.split()[0],"format":"zip-stored-v1"},
                "provenance":"local committed blob inventory; unsigned",
                "dependency_sbom":"NOT_RUN"}
    raw = io.BytesIO()
    with zipfile.ZipFile(raw,"w",compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted({**files,MANIFEST:encode(manifest)}.items()):
            info = zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)
    return raw.getvalue(),manifest


def inspect(raw, expected):
    if not isinstance(expected,str) or not HEX.fullmatch(expected) or len(raw)>MAX_ARCHIVE or digest(raw)!=expected:
        raise Stop("Artifact digest mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            rows=z.infolist()
            if not 2<=len(rows)<=MAX_FILES+1 or len({x.filename.casefold() for x in rows})!=len(rows):
                raise Stop("Invalid archive inventory")
            if any(x.compress_type!=zipfile.ZIP_STORED or x.flag_bits&1 or x.is_dir() or
                   x.file_size>MAX_FILE or (x.external_attr>>16)!=0o100644 for x in rows):
                raise Stop("Unsupported ZIP entry")
            if sum(x.file_size for x in rows)>MAX_TOTAL+MAX_FILE:
                raise Stop("Archive size exceeds limit")
            for x in rows:
                if x.filename!=MANIFEST:
                    valid_name(x.filename, None)
            manifest=json.loads(z.read(MANIFEST))
            files={x.filename:z.read(x) for x in rows if x.filename!=MANIFEST}
        profile=manifest.get("profile") if isinstance(manifest,dict) else None
        if profile not in PROFILE_SUFFIXES:
            raise Stop("Invalid artifact manifest")
        validate_files(files, profile)
        required={"schema","profile","version","head","files","toolchain","provenance","dependency_sbom"}
        if (not isinstance(manifest,dict) or set(manifest)!=required or type(manifest["schema"]) is not int or
            manifest["schema"]!=1 or manifest["profile"] not in PROFILE_SUFFIXES or
            not isinstance(manifest["version"],str) or not VERSION.fullmatch(manifest["version"]) or
            not isinstance(manifest["head"],str) or not re.fullmatch(r"[0-9a-f]{40}",manifest["head"]) or
            manifest["files"]!=[{"path":p,"size":len(d),"sha256":digest(d)} for p,d in sorted(files.items())] or
            manifest["dependency_sbom"]!="NOT_RUN" or manifest["provenance"]!="local committed blob inventory; unsigned" or
            not isinstance(manifest["toolchain"],dict) or set(manifest["toolchain"])!={"python","format"} or
            manifest["toolchain"]["format"]!="zip-stored-v1" or
            not isinstance(manifest["toolchain"]["python"],str) or not VERSION.fullmatch(manifest["toolchain"]["python"])):
            raise Stop("Invalid artifact manifest")
        return manifest,files
    except (zipfile.BadZipFile,KeyError,ValueError,TypeError,RuntimeError,UnicodeError):
        raise Stop("Malformed artifact; no extraction performed") from None


def build(root, kit, paths, version, output, apply, expected_digest, writer, profile="static-web"):
    target=external_path(output,root,kit)
    if target.exists():
        raise Stop("Output already exists")
    raw,m=make(root,paths or [],version,profile,kit)
    report={"status":"PREVIEW","artifact_sha256":digest(raw),"manifest":m,"output":str(target),
            "reproducibility":"deterministic ZIP on same toolchain; unsigned local provenance"}
    report["plan_digest"]=fingerprint(report)
    if apply:
        if expected_digest!=report["plan_digest"]:
            raise Stop("Exact build preview digest required")
        writer(target,raw,create=True)
        inspect(read_archive(target),report["artifact_sha256"])
        report["status"]="BUILT"
    return report
