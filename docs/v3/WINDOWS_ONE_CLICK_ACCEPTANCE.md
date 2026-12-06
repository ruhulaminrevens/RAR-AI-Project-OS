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

## What Gets Exported

All outputs go to `%TEMP%\RAR-Windows-Acceptance\run-<UTC>-<shortsha>\` (or `-OutputDir`):
- `summary.json` and `summary.md` — exact HEAD, clean-before/clean-after verification, tool versions, per-lane status, and explicit `release_authorized: false`.
- `01-compileall.log` through `07-candidate.log` — raw sanitized lane logs (including skipped test inventory).
- `candidate/` — verified canonical candidate ZIP, `.sha256` sidecar, and `candidate.json`.

## সহজ বাংলা নির্দেশিকা

1. Repository-তে কোনো unsaved change নেই তা নিশ্চিত করুন।
2. `scripts\run_windows_acceptance.cmd` double-click করুন (অথবা offline portable tools থাকলে `-ToolsDir` ও `-ExpectedHead` দিয়ে PowerShell-এ চালান)।
3. শেষে দেখানো output folder থেকে `summary.md` এবং `summary.json` review করে Issue #19-এ share করুন। কোনো paid service বা automatic push/release হয় না।
