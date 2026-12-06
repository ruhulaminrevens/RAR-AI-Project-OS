# Consolidated One-Click Windows Acceptance Guide

This script consolidates all Windows platform-specific verification steps (core Python, Windows batch fixture, Node.js, PHP, Bandit SAST, Chromium Playwright, and reproducible candidate archive verification) into a **single offline-capable run** that leaves the repository untouched and writes one self-contained evidence bundle outside the repo.

## Quick Start (One-Click)

1. Ensure you have a **clean checkout** of the exact candidate commit to validate.
2. Double-click `scripts\run_windows_acceptance.cmd`, **or** run from PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows_acceptance.ps1 -ExpectedHead <40-char-sha> -ToolsDir C:\RAR-Tools
```

### Optional Parameters

| Parameter | Purpose |
|---|---|
| `-ExpectedHead <SHA>` | Fails closed if `HEAD` does not exactly match the 40-character commit SHA. |
| `-ToolsDir <Path>` | Optional offline directory containing portable `git\cmd`, `python`, `node`, `php`, and `bandit-venv\Scripts`. |
| `-BanditPython <Path>` | Explicit path to a Python executable with `bandit` installed. |
| `-OutputDir <Path>` | New directory **outside** the repository for logs, `summary.json`, `summary.md`, and `candidate/`. |
| `-SkipBrowser` | Skip Playwright Chromium lane (marks it `NOT_RUN`, never `PASS`). |
| `-NoPause` | Exit immediately without prompting (useful for automated Sandbox runs). |

## Exit Codes & Anti-False-PASS Semantics

| Exit Code | Overall Status | Meaning |
|---:|---|---|
| `0` | `COMPLETE_EVIDENCE_PENDING_HUMAN_REVIEW` / `..._INDEPENDENT_APPROVAL` | All 8 mandatory local Windows lanes ran cleanly with zero failures, zero skips in targeted lanes, and verified candidate SHA-256. Human/independent review and owner release authorization are still required (`release_authorized: false`). |
| `3` | `INCOMPLETE_EVIDENCE` | One or more tools (`node`, `php`, `bandit`, `playwright`) were unavailable (`NOT_RUN`) or a mandatory lane skipped tests (`INCOMPLETE`). Never reported as `PASS`. |
| `1` | `FAIL` | At least one test/lane failed, candidate SHA-256 mismatched, or repository cleanliness changed. |
| `2` | Preflight error | Dirty worktree, `ExpectedHead` mismatch, missing Git/Python, or `OutputDir` inside repository. |

## What Gets Exported

All outputs go to `%TEMP%\RAR-Windows-Acceptance\run-<UTC>-<shortsha>\` (or `-OutputDir`):
- `summary.json` and `summary.md` — exact HEAD, clean-before/clean-after verification, tool versions, per-lane status + `tests_ran/skipped_count`, and explicit `release_authorized: false`.
- `01-compileall.log` through `08-candidate.log` — sanitized lane logs (including explicit Windows batch fixture, Node, PHP, Bandit, Chromium Playwright, and skipped test inventory).
- `candidate/` — verified canonical candidate ZIP, `.sha256` sidecar, `candidate.json`, and independent PowerShell `Get-FileHash` SHA-256 verification.

## সহজ বাংলা নির্দেশিকা

1. Repository-তে কোনো unsaved change নেই তা নিশ্চিত করুন।
2. `scripts\run_windows_acceptance.cmd` double-click করুন (অথবা offline portable tools থাকলে `-ToolsDir` ও `-ExpectedHead` দিয়ে PowerShell-এ চালান)।
3. শেষে দেখানো output folder থেকে `summary.md` এবং `summary.json` review করে Issue #19-এ share করুন। কোনো paid service বা automatic push/release হয় না।


## T360-R3 skip coverage reconciliation

The eight acceptance lanes now include a separate final core-skip reconciliation
check (`09-core-skip-coverage.json`). Each skipped unittest from discovery must
match the exact module/class/test identity of a passing dedicated lane, including
Windows batch, Node, PHP, Bandit and browser tests. Missing identities, ambiguous
or truncated logs, or unmatched skips block completion. This is local evidence
only and never authorizes release. The strict parser has focused unit tests;
actual Windows PowerShell orchestration still needs platform acceptance.
