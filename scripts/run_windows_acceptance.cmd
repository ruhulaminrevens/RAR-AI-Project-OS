@echo off
setlocal
REM Consolidated one-click Windows acceptance launcher for RAR AI Project OS.
REM Read-only against the repository; exports all logs and candidate artifacts outside the repo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows_acceptance.ps1" %*
exit /b %ERRORLEVEL%
