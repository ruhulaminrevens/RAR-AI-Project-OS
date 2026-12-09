# Security Policy

## Supported Versions

| Version / Channel | Security Updates |
|---|---|
| `main` (`v2.4.x` stable) | Supported |
| Candidate `v3.0` stack (`PR #17`–`#32`) | Actively hardened; release hold active until all T360 gates close |
| `< 2.4.0` | Unsupported |

## Trust Boundary & Security Guarantees

RAR AI Project OS is a local, zero-dependency Python CLI and workflow framework designed for **trusted developer workspaces**:

- **Preview before write:** Mutating commands default to read-only previews and require explicit `--apply` / `--run` confirmation and a clean named task branch (never `main`/`master`).
- **Offline by default:** Core commands and the generated Engineering Command Center HTML (`Content-Security-Policy: default-src 'none'`) make zero external network requests. GitHub sync is strictly opt-in and read-only (`-X GET` against allowlisted repos).
- **No secret disclosure:** Secret scanning, context packets, and evidence exports report paths/rule IDs only and never emit raw credential values.
- **No arbitrary shell execution:** Subprocess invocations use explicit argument lists (`shell=False`), bounded timeouts, and stripped environments. Optional third-party tools (e.g., `template/.rar-ai/impeccable_qa.py`) require explicit `--run` opt-in and verify pinned SHA-256 checksums before execution.
- **Not a hostile-code OS sandbox:** Running project test suites or optional local binaries executes trusted local code on the developer's host. Do not run RAR against untrusted repositories or expose production credentials.

## Static Analysis Triage

Runtime SAST findings from Bandit `1.9.4` (`--ignore-nosec`) are tracked individually in [`docs/v3/T360_SAST_TRIAGE.md`](docs/v3/T360_SAST_TRIAGE.md).

## Reporting a Vulnerability

Please do **not** open public GitHub issues for undisclosed security vulnerabilities or secret leaks.

1. Use **GitHub Private Vulnerability Reporting** (Security → Advisories → Report a vulnerability) on `ruhulaminrevens/RAR-AI-Project-OS` if enabled, or contact the repository owner directly via GitHub.
2. Include the affected commit SHA, reproduction steps with synthetic data only, and expected vs. observed behavior.
3. Do not include live tokens, customer data, or production credentials in reports.
