<#
.SYNOPSIS
    Hardened consolidated one-click offline Windows acceptance runner for RAR AI Project OS.
.DESCRIPTION
    Verifies exact Git HEAD and clean worktree (read-only against the repository),
    runs all 8 mandatory local acceptance lanes (compileall, core unittest, Windows batch
    fixture, Node.js, PHP, Bandit fixtures + runtime SAST, Chromium Playwright browser,
    and reproducible candidate archive + independent SHA-256 verification), and exports a
    single sanitized evidence bundle outside the repository.
    Fails closed: missing dependencies, skipped tests, or incomplete evidence NEVER produce
    a PASS verdict (exits 3 with INCOMPLETE_EVIDENCE; FAIL exits 1; preflight error exits 2).
    Never modifies repo files, installs paid services, triggers remote CI, or authorizes releases.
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

function Sanitize-Text {
    param([string]$Text)
    if ([string]::IsNullOrEmpty($Text)) { return "" }
    $clean = [regex]::Replace($Text, "(?i)(?:gh[pousr]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{10,}|sk-[A-Za-z0-9_-]{12,}|Bearer\s+\S+)", "[REDACTED]")
    return $clean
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

function Parse-UnittestLog {
    param([string]$LogFile)
    $lines = @(Get-Content -LiteralPath $LogFile -ErrorAction SilentlyContinue)
    $text = $lines -join "`n"
    $ran = 0
    if ($text -match "Ran\s+(\d+)\s+tests?\s+in") {
        $ran = [int]$Matches[1]
    }
    $skippedReported = 0
    if ($text -match "skipped=(\d+)") {
        $skippedReported = [int]$Matches[1]
    }
    $skippedLines = @($lines | Where-Object { $_ -match "\.\.\.\s+skipped\s+" })
    $skippedCount = [Math]::Max($skippedReported, $skippedLines.Count)
    $hasOk = [bool]($text -match "(?m)^OK(\s+\(.*\))?\s*$")
    $hasFailed = [bool]($text -match "(?m)^FAILED\s+\(")
    return [ordered]@{
        tests_ran     = $ran
        skipped_count = $skippedCount
        skipped_items = @($skippedLines | ForEach-Object { Sanitize-Text $_ })
        ok_marker     = $hasOk
        failed_marker = $hasFailed
    }
}

function Invoke-Lane {
    param(
        [string]$Name,
        [string]$Executable,
        [string[]]$Arguments,
        [string]$WorkingDirectory,
        [string]$LogFile,
        [hashtable]$ExtraEnv = @{},
        [int[]]$PassExitCodes = @(0),
        [switch]$ParseUnittest,
        [switch]$ForbidSkips
    )
    $started = (Get-Date).ToUniversalTime().ToString("o")
    $savedEnv = @{}
    foreach ($k in $ExtraEnv.Keys) {
        $savedEnv[$k] = [Environment]::GetEnvironmentVariable($k, "Process")
        [Environment]::SetEnvironmentVariable($k, [string]$ExtraEnv[$k], "Process")
    }
    $exitCode = -1
    $prevEap = $ErrorActionPreference
    try {
        Push-Location -LiteralPath $WorkingDirectory
        try {
            # Temporarily use Continue so native stderr (e.g., Python unittest -v) does not
            # raise a terminating NativeCommandError in Windows PowerShell 5.1.
            $ErrorActionPreference = "Continue"
            $rawOutput = & $Executable @Arguments 2>&1
            $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
            $sanitized = @($rawOutput | ForEach-Object { Sanitize-Text ($_.ToString()) })
            $sanitized | Out-File -LiteralPath $LogFile -Encoding utf8
        } finally {
            $ErrorActionPreference = $prevEap
            Pop-Location
        }
    } catch {
        $ErrorActionPreference = $prevEap
        (Sanitize-Text ($_ | Out-String)) | Out-File -LiteralPath $LogFile -Encoding utf8
        $exitCode = if ($null -ne $LASTEXITCODE -and $LASTEXITCODE -ne 0) { [int]$LASTEXITCODE } else { 1 }
    } finally {
        $ErrorActionPreference = $prevEap
        foreach ($k in $ExtraEnv.Keys) {
            [Environment]::SetEnvironmentVariable($k, $savedEnv[$k], "Process")
        }
    }
    $ended = (Get-Date).ToUniversalTime().ToString("o")
    $status = if ($PassExitCodes -contains $exitCode) { "PASS" } else { "FAIL" }
    $record = [ordered]@{
        lane        = $Name
        status      = $status
        exit_code   = $exitCode
        executable  = $Executable
        started_utc = $started
        ended_utc   = $ended
        log_file    = [System.IO.Path]::GetFileName($LogFile)
    }
    if ($ParseUnittest) {
        $parsed = Parse-UnittestLog -LogFile $LogFile
        $record["tests_ran"] = $parsed["tests_ran"]
        $record["skipped_count"] = $parsed["skipped_count"]
        $record["skipped_items"] = $parsed["skipped_items"]
        if ($parsed["tests_ran"] -le 0 -or $parsed["failed_marker"] -or -not $parsed["ok_marker"]) {
            $record["status"] = "FAIL"
            $record["reason"] = "Unittest did not emit valid Ran > 0 + OK summary"
        } elseif ($ForbidSkips -and $parsed["skipped_count"] -gt 0) {
            $record["status"] = "INCOMPLETE"
            $record["reason"] = "Mandatory lane had $($parsed['skipped_count']) skipped test(s); skips never count as PASS"
        }
    }
    return $record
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

    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $head = (& $gitExe -C $root rev-parse HEAD 2>&1 | Out-String).Trim()
    $porcelain = (& $gitExe -C $root status --porcelain --untracked-files=all 2>&1 | Out-String)
    $ErrorActionPreference = $prevEap

    if ($head -notmatch "^[0-9a-f]{40}$") {
        throw "Failed to read exact 40-char Git HEAD from $root."
    }
    if ($ExpectedHead -and ($head -ne $ExpectedHead.Trim().ToLowerInvariant())) {
        throw "HEAD mismatch: expected $ExpectedHead, observed $head."
    }

    $cleanBefore = [string]::IsNullOrWhiteSpace($porcelain)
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
        $ErrorActionPreference = "Continue"
        & $pyExe -c "import bandit" 2>$null
        $brc = $LASTEXITCODE
        $ErrorActionPreference = $prevEap
        if ($brc -eq 0) { $banditPy = $pyExe }
    }

    $hasPlaywright = $false
    if (-not $SkipBrowser) {
        $ErrorActionPreference = "Continue"
        & $pyExe -c "import playwright" 2>$null
        $prc = $LASTEXITCODE
        $ErrorActionPreference = $prevEap
        if ($prc -eq 0) { $hasPlaywright = $true }
    }

    $lanes = @()

    Write-Host "=== RAR AI Project OS — Hardened Windows Acceptance ===" -ForegroundColor Cyan
    Write-Host "Repo:   $root"
    Write-Host "HEAD:   $head"
    Write-Host "Bundle: $bundleDir"
    Write-Host ""

    # Lane 1: Python compileall
    Write-Host "[1/8] Running compileall..."
    $lanes += Invoke-Lane -Name "python_compileall" -Executable $pyExe `
        -Arguments @("-m", "compileall", "-q", "rar.py", "install.py", "publish.py", "rar_os", "tests") `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "01-compileall.log")

    # Lane 2: Core Python unittest suite (records all skips explicitly)
    Write-Host "[2/8] Running full unittest discovery..."
    $lanes += Invoke-Lane -Name "unittest_core" -Executable $pyExe `
        -Arguments @("-m", "unittest", "discover", "-s", "tests", "-v") `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "02-unittest-core.log") `
        -ParseUnittest

    # Lane 3: Mandatory Windows batch compatibility fixture (MUST NOT skip on Windows)
    Write-Host "[3/8] Running mandatory Windows batch compatibility fixture..."
    $lanes += Invoke-Lane -Name "windows_batch_fixture" -Executable $pyExe `
        -Arguments @("-m", "unittest", "tests.test_phase0_core.RunnerTests.test_fixed_flutter_batch_only", "-v") `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "03-windows-batch-fixture.log") `
        -ParseUnittest -ForbidSkips

    # Lane 4: Mandatory Node.js acceptance
    if ($nodeExe) {
        Write-Host "[4/8] Running targeted Node.js tests..."
        $lanes += Invoke-Lane -Name "node_targeted" -Executable $pyExe `
            -Arguments @("-m", "unittest",
                "tests.test_phase1.ProjectIntelligence.test_node_starter_actual_test",
                "tests.test_phase3.QualityTests.test_node_actual_test_without_package_script",
                "tests.test_phase5_pilots.ProjectPilots.test_existing_node_onboard_and_migrate",
                "tests.test_t360_r1.NativeStage.test_node_scratch_to_native_stage", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "04-node-targeted.log") `
            -ParseUnittest -ForbidSkips
    } else {
        Write-Host "[4/8] Node.js not found — marking NOT_RUN (blocks complete acceptance)." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "node_targeted"; status = "NOT_RUN"; reason = "node.exe unavailable on PATH/ToolsDir" }
    }

    # Lane 5: Mandatory PHP acceptance
    if ($phpExe) {
        Write-Host "[5/8] Running targeted PHP tests..."
        $lanes += Invoke-Lane -Name "php_targeted" -Executable $pyExe `
            -Arguments @("-m", "unittest",
                "tests.test_phase3.QualityTests.test_php_real_lint_and_smoke",
                "tests.test_phase5_pilots.ProjectPilots.test_existing_php_adoption_and_native_checks", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "05-php-targeted.log") `
            -ParseUnittest -ForbidSkips
    } else {
        Write-Host "[5/8] PHP not found — marking NOT_RUN (blocks complete acceptance)." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "php_targeted"; status = "NOT_RUN"; reason = "php.exe unavailable on PATH/ToolsDir" }
    }

    # Lane 6: Bandit fixtures + exact-snapshot runtime SAST review
    if ($banditPy) {
        Write-Host "[6/8] Running Bandit fixtures and runtime SAST review..."
        $lanes += Invoke-Lane -Name "bandit_fixtures" -Executable $banditPy `
            -Arguments @("-m", "unittest", "tests/test_phase3_audit.py", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "06a-bandit-fixtures.log") `
            -ParseUnittest -ForbidSkips
        $sastLog = Join-Path $bundleDir "06b-bandit-runtime.json"
        $sastLane = Invoke-Lane -Name "bandit_runtime_review" -Executable $banditPy `
            -Arguments @("-m", "rar_os.services.release_security_review") `
            -WorkingDirectory $root -LogFile $sastLog -PassExitCodes @(0)
        if ($sastLane["status"] -eq "PASS") {
            try {
                $parsedSast = Get-Content -LiteralPath $sastLog -Raw | ConvertFrom-Json
                if ($parsedSast.head -ne $head) {
                    $sastLane["status"] = "FAIL"
                    $sastLane["reason"] = "Bandit runtime review HEAD mismatch"
                } else {
                    $sastLane["sast_status"] = $parsedSast.status
                    $sastLane["files_scanned"] = $parsedSast.files_scanned
                    $sastLane["severity_counts"] = $parsedSast.severity_counts
                    if ($parsedSast.status -eq "REVIEW") {
                        $sastLane["status"] = "REVIEW"
                    } elseif ($parsedSast.status -ne "PASS") {
                        $sastLane["status"] = "FAIL"
                    }
                }
            } catch {
                $sastLane["status"] = "FAIL"
                $sastLane["reason"] = "Invalid JSON output from release_security_review"
            }
        }
        $lanes += $sastLane
    } else {
        Write-Host "[6/8] Bandit not installed — marking NOT_RUN (blocks complete acceptance)." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "bandit_fixtures"; status = "NOT_RUN"; reason = "Bandit Python environment unavailable" }
        $lanes += [ordered]@{ lane = "bandit_runtime_review"; status = "NOT_RUN"; reason = "Bandit Python environment unavailable" }
    }

    # Lane 7: Chromium Playwright browser acceptance
    if ($hasPlaywright) {
        Write-Host "[7/8] Running Chromium Playwright browser tests..."
        $lanes += Invoke-Lane -Name "browser_chromium" -Executable $pyExe `
            -Arguments @("-m", "unittest",
                "tests/test_phase1_browser.py",
                "tests/test_phase3_browser.py",
                "tests/test_phase5_browser.py",
                "tests/test_visual_qa.py",
                "tests/test_pulsoicon.py",
                "tests/test_command_center_unified.py", "-v") `
            -WorkingDirectory $root -LogFile (Join-Path $bundleDir "07-browser-chromium.log") `
            -ExtraEnv @{ "RAR_BROWSER_SMOKE" = "1" } `
            -ParseUnittest -ForbidSkips
    } else {
        Write-Host "[7/8] Playwright skipped/unavailable — marking NOT_RUN (blocks complete acceptance)." -ForegroundColor Yellow
        $lanes += [ordered]@{ lane = "browser_chromium"; status = "NOT_RUN"; reason = $(if ($SkipBrowser) { "Skipped by -SkipBrowser" } else { "Playwright unavailable" }) }
    }

    # Lane 8: Reproducible candidate archive build & independent SHA-256 verification
    Write-Host "[8/8] Building and verifying exact candidate archive..."
    $candidateOut = Join-Path $bundleDir "candidate"
    $candLane = Invoke-Lane -Name "release_candidate_verify" -Executable $pyExe `
        -Arguments @("-m", "rar_os.services.release_candidate", "--out", $candidateOut) `
        -WorkingDirectory $root -LogFile (Join-Path $bundleDir "08-candidate.log")
    $candJsonPath = Join-Path $candidateOut "candidate.json"
    $candZipPath = Join-Path $candidateOut "rar-ai-project-os-candidate.zip"
    if ($candLane["status"] -eq "PASS") {
        if (-not (Test-Path -LiteralPath $candJsonPath) -or -not (Test-Path -LiteralPath $candZipPath)) {
            $candLane["status"] = "FAIL"
            $candLane["reason"] = "Candidate metadata or ZIP missing"
        } else {
            $candData = Get-Content -LiteralPath $candJsonPath -Raw | ConvertFrom-Json
            $actualHash = (Get-FileHash -LiteralPath $candZipPath -Algorithm SHA256).Hash.ToLowerInvariant()
            $candLane["candidate_sha256"] = $candData.sha256
            $candLane["independent_sha256"] = $actualHash
            $candLane["candidate_files"] = $candData.files
            $candLane["release_authorized"] = $candData.release_authorized
            if ($actualHash -ne $candData.sha256 -or $candData.head -ne $head -or $candData.release_authorized -ne $false) {
                $candLane["status"] = "FAIL"
                $candLane["reason"] = "Independent SHA-256, HEAD, or release_authorized=false check failed"
            }
        }
    }
    $lanes += $candLane

    # Re-verify repository remained completely untouched
    $ErrorActionPreference = "Continue"
    $headAfter = (& $gitExe -C $root rev-parse HEAD 2>&1 | Out-String).Trim()
    $porcelainAfter = (& $gitExe -C $root status --porcelain --untracked-files=all 2>&1 | Out-String)
    $ErrorActionPreference = $prevEap
    $cleanAfter = ($headAfter -eq $head) -and [string]::IsNullOrWhiteSpace($porcelainAfter)

    # Every skipped discovery test must be observed passing in a dedicated lane.
    # Counting skips alone cannot prove complete acceptance.
    $coveragePrerequisites = @($lanes | Where-Object { $_.status -notin @("PASS", "REVIEW") })
    if ($coveragePrerequisites.Count -eq 0) {
        $coverageArgs = @("-m", "rar_os.services.acceptance_coverage", "--core", (Join-Path $bundleDir "02-unittest-core.log"))
        foreach ($log in @("03-windows-batch-fixture.log", "04-node-targeted.log",
                          "05-php-targeted.log", "06a-bandit-fixtures.log", "07-browser-chromium.log")) {
            $coverageArgs += @("--dedicated", (Join-Path $bundleDir $log))
        }
        $coverageLane = Invoke-Lane -Name "core_skip_coverage" -Executable $pyExe `
            -Arguments $coverageArgs -WorkingDirectory $root `
            -LogFile (Join-Path $bundleDir "09-core-skip-coverage.json") -PassExitCodes @(0, 3)
        if ($coverageLane["exit_code"] -eq 3) {
            $coverageLane["status"] = "INCOMPLETE"
            $coverageLane["reason"] = "Core skips not fully reconciled; see coverage log"
        }
        $lanes += $coverageLane
    } else {
        $lanes += [ordered]@{ lane = "core_skip_coverage"; status = "NOT_RUN"; reason = "Prerequisite acceptance lane not passed" }
    }

    $failedLanes = @($lanes | Where-Object { $_.status -eq "FAIL" })
    $incompleteLanes = @($lanes | Where-Object { $_.status -in @("NOT_RUN", "INCOMPLETE") })
    $reviewLanes = @($lanes | Where-Object { $_.status -eq "REVIEW" })

    # Check if unittest_core had skips that were NOT covered by passing dedicated lanes
    $coreSkipped = 0
    $coreEntry = $lanes | Where-Object { $_.lane -eq "unittest_core" } | Select-Object -First 1
    if ($coreEntry -and $coreEntry.Contains("skipped_count")) {
        $coreSkipped = [int]$coreEntry["skipped_count"]
    }

    if (-not $cleanAfter -or $failedLanes.Count -gt 0) {
        $overallStatus = "FAIL"
        $overallExit = 1
    } elseif ($incompleteLanes.Count -gt 0) {
        $overallStatus = "INCOMPLETE_EVIDENCE"
        $overallExit = 3
    } elseif ($reviewLanes.Count -gt 0) {
        $overallStatus = "COMPLETE_EVIDENCE_PENDING_HUMAN_REVIEW"
        $overallExit = 0
    } else {
        $overallStatus = "COMPLETE_EVIDENCE_PENDING_INDEPENDENT_APPROVAL"
        $overallExit = 0
    }

    $ErrorActionPreference = "Continue"
    $pyVer = (& $pyExe --version 2>&1 | Out-String).Trim()
    $gitVer = (& $gitExe --version 2>&1 | Out-String).Trim()
    $nodeVer = if ($nodeExe) { (& $nodeExe --version 2>&1 | Out-String).Trim() } else { "NOT_AVAILABLE" }
    $phpVer = if ($phpExe) { (& $phpExe --version 2>&1 | Select-Object -First 1 | Out-String).Trim() } else { "NOT_AVAILABLE" }
    $banditVer = if ($banditPy) { (& $banditPy -m bandit --version 2>&1 | Select-Object -First 1 | Out-String).Trim() } else { "NOT_AVAILABLE" }
    $ErrorActionPreference = $prevEap

    $summary = [ordered]@{
        schema               = 2
        observed_utc         = (Get-Date).ToUniversalTime().ToString("o")
        platform             = [System.Environment]::OSVersion.VersionString
        head                 = $head
        clean_before         = $cleanBefore
        clean_after          = $cleanAfter
        overall_status       = $overallStatus
        exit_code            = $overallExit
        failed_lane_count    = $failedLanes.Count
        incomplete_lane_count = $incompleteLanes.Count
        review_lane_count    = $reviewLanes.Count
        core_skipped_count   = $coreSkipped
        release_authorized   = $false
        tools                = [ordered]@{
            python = $pyVer
            git    = $gitVer
            node   = $nodeVer
            php    = $phpVer
            bandit = $banditVer
        }
        lanes                = $lanes
        note                 = "Local Windows offline acceptance evidence only. Missing dependencies or skipped mandatory tests return exit 3 (INCOMPLETE_EVIDENCE). Never replaces independent human review, macOS/Linux coverage, or owner release authorization."
    }

    $summaryJson = Join-Path $bundleDir "summary.json"
    $summary | ConvertTo-Json -Depth 8 | Out-File -LiteralPath $summaryJson -Encoding utf8

    $md = @()
    $md += "# Windows One-Click Acceptance Summary"
    $md += ""
    $md += "- **Observed UTC:** $($summary.observed_utc)"
    $md += "- **Exact HEAD:** ``$head``"
    $md += "- **Clean before / after:** ``$cleanBefore`` / ``$cleanAfter``"
    $md += "- **Overall status:** **$overallStatus** (exit ``$overallExit``)"
    $md += "- **Failed / Incomplete / Review lanes:** ``$($failedLanes.Count)`` / ``$($incompleteLanes.Count)`` / ``$($reviewLanes.Count)``"
    $md += "- **Release authorized:** ``false``"
    $md += ""
    $md += "| Lane | Status | Exit | Ran / Skipped | Log |"
    $md += "|---|---|---:|---|---|"
    foreach ($l in $lanes) {
        $ec = if ($l.Contains("exit_code")) { $l["exit_code"] } else { "-" }
        $lf = if ($l.Contains("log_file")) { $l["log_file"] } else { "-" }
        $rs = if ($l.Contains("tests_ran")) { "$($l['tests_ran']) / $($l['skipped_count'])" } else { "-" }
        $md += "| $($l.lane) | $($l.status) | $ec | $rs | $lf |"
    }
    $md += ""
    $md += "> Exit 0 indicates all 8 local Windows lanes ran without failure or missing tools (human/independent review still required). Exit 3 = INCOMPLETE_EVIDENCE. Exit 1 = FAIL."
    $md -join "`n" | Out-File -LiteralPath (Join-Path $bundleDir "summary.md") -Encoding utf8

    Write-Host ""
    Write-Host "=== Acceptance Complete: $overallStatus (exit $overallExit) ===" -ForegroundColor $(if ($overallExit -eq 0) { "Green" } elseif ($overallExit -eq 3) { "Yellow" } else { "Red" })
    Write-Host "Evidence bundle saved to: $bundleDir"
    Write-Host "Review summary.md and summary.json before sharing."
} catch {
    Write-Error $_ -ErrorAction Continue
    $overallExit = 2
} finally {
    if (-not $NoPause) {
        Write-Host ""
        Read-Host "Press Enter to close" | Out-Null
    }
}

exit $overallExit
