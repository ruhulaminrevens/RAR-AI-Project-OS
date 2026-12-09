# T360-R1 closure — stacked candidate, release held

PR #17 head 8cfaec2bd85cb57bd734a0094e9dc2f43059ad55. Original CI 47331095853: 10/13 passed; all three Windows lanes failed exact archive comparison. Canonical committed-byte ZIP fix pushed. CI 47335179358 (initial and rerun) reported all 13 jobs failed; job logs unavailable with GitHub BlobNotFound 404. Do not infer a cause or merge. R1 branch is stacked on unmerged PR #17; rebase/review after parent passes. No version change or release. 

## Native staging

`native-stage --profile python|node` previews exact committed trusted starter content, tool path, clean task branch and archive digest; repeat with `--run --digest PREVIEW_DIGEST`. Disposable ZIP extraction, native nonzero test suite, native entrypoint smoke, byte verification, no dependency installation or real service. Reject altered starter files, stale head, wrong digest and dirty source. No arbitrary native code, persistent runtime or OS sandbox. Source tree unchanged. Dedicated tests include scratch scaffolding and actual native tests on a temporary Git project with autocrlf enabled. Candidate extracted-kit smoke also runs these tests. Local and CI evidence are recorded in the PR checkpoint; not automatically PASS.

## Bandit triage — 26 Low findings from PR validation checkout 30fbda70575aecaf849a315b6e017b31fe7796f9

All 26 inspected against corresponding source locations in dc41a1ac5df941246ff1feeb96d1ccf7eee52459. No suppressions or scanner rule changes. This is implementing-assistant triage, not independent approval.

| Path and lines (original scan) | Rule/count | Disposition and remaining risk |
|---|---|---|
| install.py 5; publish.py 5; rar.py 16; core/git.py 4; core/runner.py 12; services/artifacts.py 12; services/release_candidate.py 9; services/release_security_review.py 6 | B404 ×8 | subprocess import alone not vulnerability; review actual call sites |
| install.py 26; publish.py 31; core/git.py 17; services/artifacts.py 117; services/release_candidate.py 21 | B607 ×5 | PATH-resolved Git; real executable substitution risk if PATH or trusted local config compromised. Trusted environment only; independent decision required; do not certify hostile workspace |
| install.py 26; publish.py 14,31; core/git.py 17; core/runner.py 188,195; services/artifacts.py 117; services/release_candidate.py 21,110; services/release_security_review.py 11 | B603 ×10 | argv sequences, no shell=True at observed calls; approved local tools/commands, runner bounds and fixture scopes mitigate accidental misuse. Dynamic execution is still code execution; PATH, local configuration, project scripts, package integrity and subprocess environment require trust. Installer/publisher have legacy execution paths. Do not treat as universally safe |
| rar.py 420,422,428 | B105 ×3 | false positives: PASS display symbols and ANSI color code, not credentials |

Total 8+5+10+3=26. 0 high/medium findings in prior scan; not a proof of absence. Rescan exact R1 checkout because code/line numbers changed. B607/B603 residual risk remains reviewable, not silently waived. Dependency vulnerability audit and external isolation unverified. Independent reviewer must disposition findings.

## Visual/accessibility review

Actual downloaded CI artifact 15838388543; outer SHA256 3e6f4a84d62cc1ef5c2459149bb083d8edf77cb8adb499a9ad3aa60e38e23047; inner SHA256 306afa3142ce6d15a810e605b53446ccb340c12981de6ef022892d8dc2ebd776; both matched. Exact source dc41a1ac5df941246ff1feeb96d1ccf7eee52459. Rendered synthetic dashboard using local Chromium 144.0.7559.96, desktop 1280x800 and mobile 390x844, both themes, reduced motion. File navigation blocked by container browser policy; rendered actual generated HTML with set_content instead. Four viewports no overflow/page errors; desktop active parent and ScrollSpy passed; mobile drawer open/Escape/focus restoration passed. Screenshot review found readable responsive hierarchy. Manual review scope limited to screenshots and tested keyboard paths, not independent accessibility certification or assistive technology coverage. Visual baseline fixture independent approval still pending; no blanket WCAG claim.

## Remaining gates

Parent mandatory CI failure unresolved; independent reviewer not available; final exact-head native and artifact CI, actual runtime scan triage sign-off, manual baseline approval, owner release authorization and branch governance remain. Release hold on parent branch not active on main until merged. Do not publish.
