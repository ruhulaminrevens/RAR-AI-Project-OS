<#
.SYNOPSIS
    Consolidated one-click offline Windows acceptance runner for RAR AI Project OS.
.DESCRIPTION
    Verifies exact Git HEAD and clean worktree (read-only against the repository),
    runs core Python tests, Windows batch compatibility tests, optional Node.js,
    PHP, Bandit SAST (fixture + runtime review), Chromium/Playwright browser lane,
    and reproducible candidate archive verification. Exports a single sanitized
    evidence bundle outside the repository. Never modifies repo files, never
    installs paid services, never triggers remote CI or releases.
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$ExpectedHead = "",
    [string]$ToolsDir = "",
    [string]$OutputDir = "",
    [string]$BanditPython = "",
    [switch]$SkipBrowser,
    [switch]$NoPause
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Resolve-RepoRoot {
    param([string]$Candidate)
    if ($Candidate -and (Test-Path -LiteralPath $Candidate)) {
        return (Resolve-Path -LiteralPath $Candidate).Path
    }
    $scriptParent = Split-Path -Parent $PSScriptRoot
    if (Test-Path -LiteralPath (Join-Path $scriptParent "rar.py")) {
        return (Resolve-Path -LiteralPath $scriptParent).Path
    }
    throw "Could not locate RAR-AI-Project-OS repository root containing rar.py."
}

function Add-OfflineToolPaths {
    param([string]$BaseDir)
    if (-not $BaseDir -or -not (Test-Path -LiteralPath $BaseDir)) {
        return
    }
    $candidates = @(
        $BaseDir,
        (Join-Path $BaseDir "git\cmd"),
        (Join-Path $BaseDir "python"),
        (Join-Path $BaseDir "python\Scripts"),
        (Join-Path $BaseDir "node"),
        (Join-Path $BaseDir "php"),
        (Join-Path $BaseDir "bandit-venv\Scripts")
    )
    $existing = $env:PATH -split ";"
    $toPrepend = @()
    foreach ($dir in $candidates) {
        if ((Test-Path -LiteralPath $dir) -and ($existing -notcontains $dir)) {
            $toPrepend += $dir
        }
    }
    if ($toPrepend.Count -gt 0) {
        $env:PATH = ($toPrepend -join ";") + ";" + $env:PATH
    }
}

function Find-Tool {
    param([string[]]$Names)
    foreach ($name in $Names) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) {
            return $cmd.Source
        }
    }
    return $null
}

function Invoke-Lane {
    param(
        [string]$Name,
        [string]$Executable,
        [string[]]$Arguments,
        [string]$WorkingDirectory,
        [string]$LogFile,
        [hashtable]$ExtraEnv = @{},
        [int[]]$PassExitCodes = @(0)
    )
    $started = (Get-Date).ToUniversalTime().ToString("o")
    $savedEnv = @{}
    foreach ($k in $ExtraEnv.Keys) {
        $savedEnv[$k] = [Environment]::GetEnvironmentVariable($k, "Process")
        [Environment]::SetEnvironmentVariable($k, [string]$ExtraEnv[$k], "Process")
    }
    $exitCode = -1
    try {
        Push-Location -LiteralPath $WorkingDirectory
        try {
            $output = & $Executable @Arguments 2>&1
            $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
            $output | Out-File -LiteralPath $LogFile -Encoding utf8
        } finally {
            Pop-Location
        }
    } catch {
        $_ | Out-String | Out-File -LiteralPath $LogFile -Encoding utf8
        $exitCode = if ($null -ne $LASTEXITCODE -and $LASTEXITCODE -ne 0) { [int]$LASTEXITCODE } else { 1 }
    } finally {
        foreach ($k in $ExtraEnv.Keys) {
            [Environment]::SetEnvironmentVariable($k, $savedEnv[$k], "Process")
        }
    }
    $ended = (Get-Date).ToUniversalTime().ToString("o")
    $status = if ($PassExitCodes -contains $exitCode) { "PASS" } else { "FAIL" }
    return [ordered]@{
        lane        = $Name
        status      = $status
        exit_code   = $exitCode
        executable  = $Executable
        started_utc = $started
        ended_utc   = $ended
        log_file    = [System.IO.Path]::GetFileName($LogFile)
    }
}

$overallExit = 0
$bundleDir = ""

try {
    $root = Resolve-RepoRoot -Candidate $RepoRoot
    Add-OfflineToolPaths -BaseDir $ToolsDir

    $gitExe = Find-Tool -Names @("git.exe", "git")
    $pyExe = Find-Tool -Names @("python.exe", "python", "py.exe")
    if (-not $gitExe) { throw "Git executable not found on PATH or ToolsDir." }
    if (-not $pyExe) { throw "Python 3.11+ executable not found on PATH or ToolsDir." }

    $head = (& $gitExe -C $root rev-parse HEAD 2>&1).Trim()
    if ($head -notmatch "^[0-9a-f]{40}$") {
        throw "Failed to read exact 40-char Git HEAD from $root."
    }
    if ($ExpectedHead -and ($head -ne $ExpectedHead.Trim().ToLowerInvariant())) {
        throw "HEAD mismatch: expected $ExpectedHead, observed $head."
    }

    $porcelain = (& $gitExe -C $root status --porcelain --untracked-files=all 2>&1)
    $cleanBefore = [string]::IsNullOrWhiteSpace(($porcelain | Out-String))
    if (-not $cleanBefore) {
        throw "Repository worktree is dirty. Clean exact committed source is required."
    }

    $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd-HHmmss")
    $shortHead = $head.Substring(0, 8)
    if ($OutputDir) {
        $bundleDir = $OutputDir
    } else {
        $baseOut = Join-Path ([System.IO.Path]::GetTempPath()) "RAR-Windows-Acceptance"
        if (-not (Test-Path -LiteralPath $baseOut)) {
            New-Item -ItemType Directory -Path $baseOut | Out-Null
        }
        $bundleDir = Join-Path $baseOut ("run-" + $stamp + "-" + $shortHead)
    }
    $resolvedRoot = (Resolve-Path -LiteralPath $root).Path.TrimEnd("\")
    $fullBundle = [System.IO.Path]::GetFullPath($bundleDir).TrimEnd("\")
    if ($fullBundle -eq $resolvedRoot -or $fullBundle.StartsWith($resolvedRoot + "\", [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "OutputDir must be outside the repository root to keep the worktree clean."
    }
    if (Test-Path -LiteralPath $fullBundle) {
        throw "OutputDir already exists: $fullBundle. Provide a new directory."
    }
    New-Item -ItemType Directory -Path $fullBundle -Force | Out-Null
    $bundleDir = $fullBundle

    $nodeExe = Find-Tool -Names @("node.exe", "node")
    $phpExe = Find-Tool -Names @("php.exe", "php")
    $banditPy = $null
    if ($BanditPython -and (Test-Path -LiteralPath $BanditPython)) {
        $banditPy = (Resolve-Path -LiteralPath $BanditPython).Path
    } elseif ($ToolsDir -and (Test-Path -LiteralPath (Join-Path $ToolsDir "bandit-venv\Scripts\python.exe"))) {
        $banditPy = (Resolve-Path -LiteralPath (Join-Path $ToolsDir "bandit-venv\Scripts\python.exe")).Path
    } else {
        & $pyExe -c "import bandit" 2>$null
        if ($LASTEXITCODE -eq 0) { $banditPy = $pyExe }
    }

    $hasPlaywright = $false
    if (-not $SkipBrowser) {
        & $pyExe -c "import playwright" 2>$null
        if ($LASTEXITCODE -eq 0) { $hasPlaywright = $true }
    }

    $lanes = @()

    Write-Host "=== RAR AI Project OS — Consolidated Windows Acceptance ===" -ForegroundColor Cyan
    Write-Host "Repo:   $root"
    Write-Host "HEAD:   $head"
    Write-Host "Bundle: $bundleDir"
    Write-Host ""

    # Lane 1: Python compileall + CLI smoke
    Write-Host "[1/7] Running compileall and CLI smoke..."
    $lanes += Invoke-Lane -Name "python_compileall" -Executable $pyExe `
        -Arguments @("-m", "compileall", "-q", "rar.py", "install.py", "publish.py", "rar_os", "tests") `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "01-compileall.log")

    # Lane 2: Core Python unittest suite (includes Windows batch compatibility fixture)
    Write-Host "[2/7] Running full unittest discovery..."
    $coreLane = Invoke-Lane -Name "unittest_core" -Executable $pyExe `
        -Arguments @("-m", "unittest", "discover", "-s", "tests", "-v") `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "02-unittest-core.log")
    $coreLogLines = Get-Content -LiteralPath (Join-Path $bundleDir "02-unittest-core.log") -ErrorAction SilentlyContinue
    $skippedLines = @($coreLogLines | Where-Object { $_ -match "\.\.\.\s+skipped\s+" })
    $coreLane["skipped_count"] = $skippedLines.Count
    $coreLane["skipped_items"] = $skippedLines
    $lanes += $coreLane

    # Lane 3: Targeted Node.js acceptance
    if ($nodeExe) {
        Write-Host "[3/7] Running targeted Node.js tests..."
        $lanes += Invoke-Lane -Name "node_targeted" -Executable $pyExe `
            -Arguments @("-m", "unittest",
                "tests.test_phase1.ProjectIntelligence.test_node_starter_actual_test",
                "tests.test_phase3.QualityTests.test_node_actual_test_without_package_script",
                "tests.test_phase5_pilots.ProjectPilots.test_existing_node_onboard_and_migrate",
                "tests.test_t360_r1.NativeStage.test_node_scratch_to_native_stage", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "03-node-targeted.log")
    } else {
        Write-Host "[3/7] Node.js not found — marking NOT_RUN." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "node_targeted"; status = "NOT_RUN"; reason = "node.exe unavailable on PATH/ToolsDir" }
    }

    # Lane 4: Targeted PHP acceptance
    if ($phpExe) {
        Write-Host "[4/7] Running targeted PHP tests..."
        $lanes += Invoke-Lane -Name "php_targeted" -Executable $pyExe `
            -Arguments @("-m", "unittest",
                "tests.test_phase3.QualityTests.test_php_real_lint_and_smoke",
                "tests.test_phase5_pilots.ProjectPilots.test_existing_php_adoption_and_native_checks", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "04-php-targeted.log")
    } else {
        Write-Host "[4/7] PHP not found — marking NOT_RUN." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "php_targeted"; status = "NOT_RUN"; reason = "php.exe unavailable on PATH/ToolsDir" }
    }

    # Lane 5: Bandit fixtures + exact-snapshot runtime SAST review
    if ($banditPy) {
        Write-Host "[5/7] Running Bandit fixture and runtime SAST review..."
        $lanes += Invoke-Lane -Name "bandit_fixtures" -Executable $banditPy `
            -Arguments @("-m", "unittest", "tests/test_phase3_audit.py", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "05a-bandit-fixtures.log")
        $sastLog = Join-Path $bundleDir "05b-bandit-runtime.json"
        $sastLane = Invoke-Lane -Name "bandit_runtime_review" -Executable $banditPy `
            -Arguments @("-m", "rar_os.services.release_security_review") `
            -WorkingDirectory $root -LogFile $sastLog -PassExitCodes @(0)
        if ($sastLane["status"] -eq "PASS") {
            try {
                $parsedSast = Get-Content -LiteralPath $sastLog -Raw | ConvertFrom-Json
                $sastLane["sast_status"] = $parsedSast.status
                $sastLane["files_scanned"] = $parsedSast.files_scanned
                $sastLane["severity_counts"] = $parsedSast.severity_counts
                if ($parsedSast.status -eq "REVIEW") {
                    $sastLane["status"] = "REVIEW"
                }
            } catch {
                $sastLane["status"] = "FAIL"
                $sastLane["reason"] = "Invalid JSON output from release_security_review"
            }
        }
        $lanes += $sastLane
    } else {
        Write-Host "[5/7] Bandit not installed — marking NOT_RUN." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "bandit_fixtures"; status = "NOT_RUN"; reason = "Bandit Python environment unavailable" }
        $lanes += [ordered]@{ lane = "bandit_runtime_review"; status = "NOT_RUN"; reason = "Bandit Python environment unavailable" }
    }

    # Lane 6: Chromium browser acceptance (Playwright)
    if ($hasPlaywright) {
        Write-Host "[6/7] Running Chromium Playwright browser tests..."
        $lanes += Invoke-Lane -Name "browser_chromium" -Executable $pyExe `
            -Arguments @("-m", "unittest",
                "tests/test_phase1_browser.py",
                "tests/test_phase3_browser.py",
                "tests/test_phase5_browser.py",
                "tests/test_visual_qa.py", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "06-browser-chromium.log") `
            -ExtraEnv @{ "RAR_BROWSER_SMOKE" = "1" }
    } else {
        Write-Host "[6/7] Playwright skipped/unavailable — marking NOT_RUN." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "browser_chromium"; status = "NOT_RUN"; reason = $(if ($SkipBrowser) { "Skipped by -SkipBrowser" } else { "Playwright unavailable" }) }
    }

    # Lane 7: Reproducible candidate archive build & verification
    Write-Host "[7/7] Building and verifying exact candidate archive..."
    $candidateOut = Join-Path $bundleDir "candidate"
    $candLane = Invoke-Lane -Name "release_candidate_verify" -Executable $pyExe `
        -Arguments @("-m", "rar_os.services.release_candidate", "--out", $candidateOut) `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "07-candidate.log")
    $candJsonPath = Join-Path $candidateOut "candidate.json"
    if (Test-Path -LiteralPath $candJsonPath) {
        $candData = Get-Content -LiteralPath $candJsonPath -Raw | ConvertFrom-Json
        $candLane["candidate_sha256"] = $candData.sha256
        $candLane["candidate_files"] = $candData.files
        $candLane["release_authorized"] = $candData.release_authorized
    }
    $lanes += $candLane

    # Re-verify repository remained completely untouched
    $headAfter = (& $gitExe -C $root rev-parse HEAD 2>&1).Trim()
    $porcelainAfter = (& $gitExe -C $root status --porcelain --untracked-files=all 2>&1)
    $cleanAfter = ($headAfter -eq $head) -and [string]::IsNullOrWhiteSpace(($porcelainAfter | Out-String))

    $failedLanes = @($lanes | Where-Object { $_.status -eq "FAIL" })
    $notRunLanes = @($lanes | Where-Object { $_.status -eq "NOT_RUN" })
    $overallStatus = if (-not $cleanAfter -or $failedLanes.Count -gt 0) {
        "FAIL"
    } elseif ($notRunLanes.Count -gt 0) {
        "PARTIAL_PASS"
    } else {
        "PASS_PENDING_INDEPENDENT_REVIEW"
    }
    if ($overallStatus -eq "FAIL") { $overallExit = 1 }

    $summary = [ordered]@{
        schema             = 1
        observed_utc       = (Get-Date).ToUniversalTime().ToString("o")
        platform           = [System.Environment]::OSVersion.VersionString
        head               = $head
        clean_before       = $cleanBefore
        clean_after        = $cleanAfter
        overall_status     = $overallStatus
        release_authorized = $false
        tools              = [ordered]@{
            python = (& $pyExe --version 2>&1 | Out-String).Trim()
            git    = (& $gitExe --version 2>&1 | Out-String).Trim()
            node   = $(if ($nodeExe) { (& $nodeExe --version 2>&1 | Out-String).Trim() } else { "NOT_AVAILABLE" })
            php    = $(if ($phpExe) { (& $phpExe --version 2>&1 | Select-Object -First 1 | Out-String).Trim() } else { "NOT_AVAILABLE" })
            bandit = $(if ($banditPy) { (& $banditPy -m bandit --version 2>&1 | Select-Object -First 1 | Out-String).Trim() } else { "NOT_AVAILABLE" })
        }
        lanes              = $lanes
        note               = "Local Windows offline acceptance evidence only. Does not replace independent reviewer sign-off, macOS/Linux coverage, or owner release authorization."
    }

    $summaryJson = Join-Path $bundleDir "summary.json"
    $summary | ConvertTo-Json -Depth 8 | Out-File -LiteralPath $summaryJson -Encoding utf8

    $md = @()
    $md += "# Windows One-Click Acceptance Summary"
    $md += ""
    $md += "- **Observed UTC:** $($summary.observed_utc)"
    $md += "- **Exact HEAD:** ``$head``"
    $md += "- **Clean before / after:** ``$cleanBefore`` / ``$cleanAfter``"
    $md += "- **Overall status:** **$overallStatus**"
    $md += "- **Release authorized:** ``false``"
    $md += ""
    $md += "| Lane | Status | Exit | Log |"
    $md += "|---|---|---:|---|"
    foreach ($l in $lanes) {
        $ec = if ($l.Contains("exit_code")) { $l["exit_code"] } else { "-" }
        $lf = if ($l.Contains("log_file")) { $l["log_file"] } else { "-" }
        $md += "| $($l.lane) | $($l.status) | $ec | $lf |"
    }
    $md += ""
    $md += "> Local Windows evidence only; independent review and explicit owner release authorization remain required."
    $md -join "`n" | Out-File -LiteralPath (Join-Path $bundleDir "summary.md") -Encoding utf8

    Write-Host ""
    Write-Host "=== Acceptance Complete: $overallStatus ===" -ForegroundColor $(if ($overallExit -eq 0) { "Green" } else { "Red" })
    Write-Host "Evidence bundle saved to: $bundleDir"
    Write-Host "Review summary.md and summary.json before sharing."
} catch {
    Write-Error $_
    $overallExit = 2
} finally {
    if (-not $NoPause) {
        Write-Host ""
        Read-Host "Press Enter to close" | Out-Null
    }
}

exit $overallExit
