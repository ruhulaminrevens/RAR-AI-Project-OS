# T360 + RME Runtime SAST Triage — All 27 Active Low Findings (1 Retired)

- **Stacked candidate scope:** PRs #17–#32 (`47 / 47` runtime Python files: `rar.py`, `install.py`, `publish.py`, `rar_os/**/*.py`)
- **Scanner:** Bandit `1.9.4` via `python -m rar_os.services.release_security_review` (`--ignore-nosec`, isolated `-I`, exact committed snapshot in disposable temp directory)
- **Environment:** Ubuntu 24.04 Linux, Python `3.12.16`
- **Severity summary:** `LOW: 27`, `MEDIUM: 0`, `HIGH: 0`, `UNDEFINED: 0` · `status: REVIEW` · `release_authorized: false` (reduced from 28 after removing unused `import subprocess` in `rar.py`)
- **No suppressions:** Zero `# nosec` directives added; scanner executes with `--ignore-nosec`.
- **Authority notice:** This is implementing-agent technical triage, **not** independent human/security reviewer approval. All `B603`/`B607` residual risks remain open for independent disposition before any merge or release authorization.

## Individual Triage of All 27 Active Findings (+1 Retired)

| # | Path | Line | Rule | Severity | Observed Code | Disposition | Residual Risk & Control |
|---:|---|---:|---|---|---|---|---|
| 1 | `install.py` | 5 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call site (#2–#3). |
| 2 | `install.py` | 26 | `B607` | LOW | `subprocess.run(['git', '-C', str(root), *args], ...)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; untrusted `PATH` or malicious `.git/config` can substitute binary. Trusted local host only. |
| 3 | `install.py` | 26 | `B603` | LOW | `subprocess.run(['git', '-C', str(root), *args], ...)` | Mitigated argv list (`shell=False`) | Fixed internal Git subcommands; legacy installer path requires trusted Git binary and repo config. |
| 4 | `publish.py` | 5 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call sites (#5–#7). |
| 5 | `publish.py` | 14 | `B603` | LOW | `subprocess.run(args, cwd=ROOT, check=True, text=True, capture_output=capture)` | Legacy helper; explicit `--apply` required | Internal `argv` list (`shell=False`); legacy new-repo publisher must not be run on untrusted input. |
| 6 | `publish.py` | 31 | `B607` | LOW | `subprocess.run(['git','rev-parse','--is-inside-work-tree'], ...)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; trusted host `PATH` required. |
| 7 | `publish.py` | 31 | `B603` | LOW | `subprocess.run(['git','rev-parse','--is-inside-work-tree'], ...)` | Mitigated fixed argv (`shell=False`) | Constant read-only Git probe. |
| 8 | `rar.py` | 16 | `B404` | LOW | *(Retired in PR #32)* `import subprocess` | **Removed** | Unused import eliminated; no longer reported by Bandit. |
| 9 | `rar.py` | 486 | `B105` | LOW | `self.sym = ({"PASS": "✔", "WARN": "▲", ...}` | **False positive** | Dictionary key `"PASS"` maps to Unicode terminal status glyph (`✔`), not a credential. |
| 10 | `rar.py` | 488 | `B105` | LOW | `{"PASS": "+", "WARN": "!", ...})` | **False positive** | ASCII fallback status symbol (`+`) for `"PASS"`, not a credential. |
| 11 | `rar.py` | 494 | `B105` | LOW | `code = {"PASS": "32", "WARN": "33", ...}.get(value, "37")` | **False positive** | ANSI green foreground color code (`"32"`) for `"PASS"`, not a credential. |
| 12 | `rar_os/core/git.py` | 4 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call site (#13–#14). |
| 13 | `rar_os/core/git.py` | 17 | `B607` | LOW | `subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args], ...)` | Accepted under trusted-host boundary | `core.fsmonitor=false` mitigates fsmonitor hook execution, but `git` resolves via `PATH`; trusted local host required. |
| 14 | `rar_os/core/git.py` | 17 | `B603` | LOW | `subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args], ...)` | Mitigated argv list (`shell=False`) | Bounded 30s timeout, allowlisted env, ambient `GIT_*` stripped; malicious local `.git/config` remains out of scope. |
| 15 | `rar_os/core/runner.py` | 12 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call sites (#16–#17). |
| 16 | `rar_os/core/runner.py` | 188 | `B603` | LOW | `subprocess.Popen([sys.executable, "-I", "-S", "-c", _GATE, *argv], ...)` | Mitigated controlled runner (`shell=False`) | Explicit `sys.executable -I -S`, env allowlist, timeout, output byte cap, process-group cleanup. Executes trusted project checks — not a hostile-code OS sandbox. |
| 17 | `rar_os/core/runner.py` | 195 | `B603` | LOW | `subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, ...)` | Mitigated controlled runner (`shell=False`) | Same bounded runner controls; executes trusted local tools only. |
| 18 | `rar_os/services/artifacts.py` | 12 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call site (#19–#20). |
| 19 | `rar_os/services/artifacts.py` | 117 | `B607` | LOW | `subprocess.run(["git","-C",str(root),"cat-file","blob",oid], ...)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; trusted local host required. |
| 20 | `rar_os/services/artifacts.py` | 117 | `B603` | LOW | `subprocess.run(["git","-C",str(root),"cat-file","blob",oid], ...)` | Mitigated fixed argv (`shell=False`) | Reads validated hex `oid` directly from Git object store. |
| 21 | `rar_os/services/github_sync.py` | 6 | `B404` | LOW | `import subprocess` | Expected stdlib import (new in PR #23) | None alone; governed by call site (#22). |
| 22 | `rar_os/services/github_sync.py` | 41 | `B603` | LOW | `subprocess.run([gh_bin, "api", "-X", "GET", endpoint], ...)` | Mitigated read-only CLI call (`shell=False`, no `B607`) | Resolves absolute binary via `shutil.which("gh")` (avoiding `B607`); strictly read-only `-X GET`; endpoint validated to start with `repos/` without `..`/control chars; repo checked against explicit `allowed_repos`; bounded timeout (1–60s) and 2 MB output cap; offline by default unless `--live` is passed; errors redacted via `sanitize_error`. Residual risk: relies on trusted local `gh` binary and its authenticated session. |
| 23 | `rar_os/services/release_candidate.py` | 9 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call sites (#24–#26). |
| 24 | `rar_os/services/release_candidate.py` | 21 | `B607` | LOW | `subprocess.run(["git","-C",str(root),*args], check=True, capture_output=True, timeout=60)` | Accepted under trusted-host boundary | `PATH`-resolved `git`; trusted host required. |
| 25 | `rar_os/services/release_candidate.py` | 21 | `B603` | LOW | `subprocess.run(["git","-C",str(root),*args], check=True, capture_output=True, timeout=60)` | Mitigated argv list (`shell=False`) | Fixed read-only Git queries with 60s timeout. |
| 26 | `rar_os/services/release_candidate.py` | 122 | `B603` | LOW | `subprocess.run([sys.executable,*args], cwd=kit, capture_output=True, timeout=180)` | Mitigated fixed smoke suite (`shell=False`) | Explicit `sys.executable` with hardcoded smoke/unittest args against freshly extracted verified candidate bytes, 180s timeout. |
| 27 | `rar_os/services/release_security_review.py` | 6 | `B404` | LOW | `import subprocess` | Expected stdlib import | None alone; governed by call site (#28). |
| 28 | `rar_os/services/release_security_review.py` | 48 | `B603` | LOW | `subprocess.run([sys.executable,"-I","-m","bandit","-q","--ignore-nosec","-f","json", ...], ...)` | Mitigated scanner invocation (`shell=False`) | Explicit `sys.executable -I -m bandit`, fixed flags, regex-validated relative file list inside disposable temp dir, 120s timeout, strict path/metric/HEAD verification. |

## Addendum — managed template scripts (`template/.rar-ai/`, PR #30)

These files ship to adopting projects as managed templates and are outside the 27-finding runtime scope above. Scan: Bandit `1.9.4`, `--ignore-nosec`, 3 LOW findings. Implementing-agent triage only; independent disposition is still required.

| # | Path | Line | Rule | Observed Code | Disposition | Residual Risk & Control |
|---:|---|---:|---|---|---|---|
| A1 | `template/.rar-ai/impeccable_qa.py` | 9 | `B404` | `import subprocess` | Expected stdlib import | Governed by call site A2. |
| A2 | `template/.rar-ai/impeccable_qa.py` | 100 | `B603` | `subprocess.run([str(exe), "detect", "--json", "--no-config", str(fixture)], ...)` | Mitigated (`shell=False`, fixed argv) | Executes only a binary whose SHA-256 matches the in-file pin, copied to a private temp directory; scrubbed environment, `stdin=DEVNULL`, bounded timeout (1–120s), fixed synthetic fixture, no PATH lookup, runs only with explicit `--run`. Residual risk: trusts the pinned upstream binary; executable review before first use is required. |
| A3 | `template/.rar-ai/visual_qa.py` | 134 | `B105` | `{"PASS": 0, "FAIL": 1, "NOT RUN": 2}[result["status"]]` | **False positive** | Exit-code map keyed by the status string `"PASS"`, not a credential. |

## Summary by Rule (27 Active Total)

- `B105` (3): All 3 false positives (`rar.py` status glyphs/ANSI code keyed by `"PASS"`).
- `B404` (8): Standard library `import subprocess` statements (reduced from 9 after removing unused import in `rar.py`).
- `B607` (5): `PATH`-resolved `git` invocations (0 new `B607` introduced in PRs #22–#32).
- `B603` (11): `subprocess.run`/`Popen` with explicit argv sequences (`shell=False`), timeouts, and allowlists (+1 in `github_sync.py` read-only `gh api -X GET`).

## Zero-Finding New Modules

The following new runtime modules introduced in PRs #22–#25 produced **0 Bandit findings**:
- `rar_os/services/dependencies.py`
- `rar_os/services/roadmap.py`
- `rar_os/services/progress.py`
- `rar_os/services/lifecycle.py`
- `rar_os/services/icons.py`
- Updated `rar_os/services/command_center.py`

## Remaining Security Gates

1. Independent human/security reviewer disposition of all 28 findings on the exact final commit.
2. Third-party dependency audit / SBOM and hostile-code OS sandbox boundaries remain deferred per `T360_FINAL_ACCEPTANCE.md`.

## v3.1.0 addendum (2026-12-14)

- **Scanner:** Bandit `1.9.4` via `python -m rar_os.services.release_security_review` on the exact committed v3.1.0 candidate snapshot (50 runtime files), Linux Python 3.13.
- **Severity summary:** `LOW: 28`, `MEDIUM: 0`, `HIGH: 0`. Zero `# nosec` directives.
- **Line moves only:** the three `rar.py` `B105` false positives (#9–#11) moved from lines 486/488/494 to 584/586/592; code unchanged.
- **New finding #29:** `rar_os/services/ai_intelligence.py:143` `B105` LOW — `"token_savings": None` in the synthetic benchmark result. **False positive**: the key names a metric that is deliberately reported as unknown; no credential.
- **Zero-finding new modules:** `rar_os/services/performance.py`, `rar_os/services/skill_discovery.py`; updated `command_center.py` and `ai_resource_ui.py`. The performance benchmark runner reuses `core/runner.run_trusted` (finding #16–#17 controls); no new subprocess call site.
- **Authority notice:** implementing-agent triage, not independent reviewer approval. Disposition by the owner or an independent reviewer is recorded in `RELEASE_GATE.json`.
