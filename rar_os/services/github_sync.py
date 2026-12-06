"""Optional read-only GitHub evidence adapter with explicit allowlist and offline fallback."""
from datetime import datetime, timezone
import json
import re
import shutil
import subprocess

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]{1,80}$")
SENSITIVE_RE = re.compile(r"(?:gh[pousr]_[A-Za-z0-9_]{10,}|Bearer\s+\S+|token=[A-Za-z0-9._-]+)", re.IGNORECASE)


def _now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sanitize_error(message):
    text = str(message or "Unknown error").strip()
    text = SENSITIVE_RE.sub("[REDACTED]", text)
    return text[:240]


def validate_repo_allowlist(repo, allowed_repos):
    if not isinstance(repo, str) or not REPO_RE.fullmatch(repo):
        raise ValueError("Repository must match owner/repo")
    allowed = {r.strip() for r in (allowed_repos or []) if isinstance(r, str) and REPO_RE.fullmatch(r.strip())}
    if repo not in allowed:
        raise ValueError("Repository is not in explicit read-only allowlist")
    return repo


def gh_cli_transport(endpoint, *, timeout=15):
    """Read-only GET transport using installed gh CLI; never mutates GitHub or stores tokens."""
    if not isinstance(endpoint, str) or not endpoint.startswith("repos/") or ".." in endpoint or any(c in endpoint for c in ("\n", "\r", "\x00")):
        raise ValueError("Invalid read-only GitHub API endpoint")
    gh_bin = shutil.which("gh")
    if not gh_bin:
        return {"ok": False, "status": "UNAVAILABLE", "error": "gh CLI not installed"}
    try:
        proc = subprocess.run(
            [gh_bin, "api", "-X", "GET", endpoint],
            capture_output=True,
            text=True,
            timeout=max(1, min(int(timeout), 60)),
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "status": "UNAVAILABLE", "error": sanitize_error(exc)}
    if proc.returncode != 0:
        err = sanitize_error(proc.stderr or proc.stdout or f"exit {proc.returncode}")
        status = "RESTRICTED" if ("403" in err or "not accessible by integration" in err.lower()) else "UNAVAILABLE"
        return {"ok": False, "status": status, "error": err}
    if len(proc.stdout) > 2 * 1024 * 1024:
        return {"ok": False, "status": "UNAVAILABLE", "error": "Response exceeds 2 MB bound"}
    try:
        return {"ok": True, "status": "OK", "data": json.loads(proc.stdout)}
    except json.JSONDecodeError:
        return {"ok": False, "status": "UNAVAILABLE", "error": "Invalid JSON from GitHub API"}


def fetch_evidence(
    repo,
    *,
    allowed_repos,
    branch=None,
    expected_head=None,
    live=False,
    limit=10,
    timeout=15,
    transport=None,
):
    """Collect bounded, sanitized, read-only GitHub evidence with offline fallback."""
    validate_repo_allowlist(repo, allowed_repos)
    if branch is not None and (not isinstance(branch, str) or not BRANCH_RE.fullmatch(branch)):
        raise ValueError("Invalid branch name")
    bound = max(1, min(int(limit), 30))
    observed_utc = _now_utc()

    if not live and transport is None:
        return {
            "schema": 1,
            "status": "OFFLINE_FALLBACK",
            "mode": "read_only_offline",
            "observed_utc": observed_utc,
            "repository": repo,
            "expected_head": expected_head,
            "remote_head": None,
            "head_matches": False,
            "default_branch": branch,
            "issues": [],
            "pull_requests": [],
            "workflow_runs": [],
            "checks_status": "NOT_RUN",
            "limitations": [
                "Offline default: pass --live to perform read-only GitHub evidence refresh.",
                "Never persists tokens, expands permissions, or mutates remote GitHub state.",
            ],
        }

    caller = transport or (lambda ep: gh_cli_transport(ep, timeout=timeout))
    limitations = []
    partial_errors = []

    repo_res = caller(f"repos/{repo}")
    if not repo_res.get("ok"):
        return {
            "schema": 1,
            "status": "UNAVAILABLE",
            "mode": "read_only_live",
            "observed_utc": observed_utc,
            "repository": repo,
            "expected_head": expected_head,
            "remote_head": None,
            "head_matches": False,
            "default_branch": branch,
            "issues": [],
            "pull_requests": [],
            "workflow_runs": [],
            "checks_status": "UNAVAILABLE",
            "limitations": [sanitize_error(repo_res.get("error", "Repository metadata unavailable"))],
        }

    repo_meta = repo_res.get("data") or {}
    target_branch = branch or repo_meta.get("default_branch") or "main"

    # Branch HEAD lookup
    remote_head = None
    branch_res = caller(f"repos/{repo}/branches/{target_branch}")
    if branch_res.get("ok"):
        commit_obj = (branch_res.get("data") or {}).get("commit") or {}
        sha = commit_obj.get("sha")
        if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha):
            remote_head = sha
    else:
        partial_errors.append(f"branch:{sanitize_error(branch_res.get('error'))}")

    # Open issues (excluding PRs)
    issues = []
    issues_res = caller(f"repos/{repo}/issues?state=open&per_page={bound}")
    if issues_res.get("ok") and isinstance(issues_res.get("data"), list):
        for item in issues_res["data"][:bound]:
            if not isinstance(item, dict) or "pull_request" in item:
                continue
            issues.append({
                "number": item.get("number"),
                "title": str(item.get("title", ""))[:160],
                "state": item.get("state"),
                "updated_at": item.get("updated_at"),
                "labels": [lb.get("name") for lb in item.get("labels", []) if isinstance(lb, dict) and lb.get("name")][:10],
            })
    else:
        partial_errors.append(f"issues:{sanitize_error(issues_res.get('error'))}")

    # Open pull requests
    pulls = []
    pulls_res = caller(f"repos/{repo}/pulls?state=open&per_page={bound}")
    if pulls_res.get("ok") and isinstance(pulls_res.get("data"), list):
        for pr in pulls_res["data"][:bound]:
            if not isinstance(pr, dict):
                continue
            head_obj = pr.get("head") or {}
            base_obj = pr.get("base") or {}
            pulls.append({
                "number": pr.get("number"),
                "title": str(pr.get("title", ""))[:160],
                "state": pr.get("state"),
                "draft": bool(pr.get("draft")),
                "head_ref": head_obj.get("ref"),
                "head_sha": head_obj.get("sha"),
                "base_ref": base_obj.get("ref"),
                "updated_at": pr.get("updated_at"),
            })
    else:
        partial_errors.append(f"pulls:{sanitize_error(pulls_res.get('error'))}")

    # Workflow runs (read-only alternative where statusCheckRollup may be restricted)
    runs = []
    checks_status = "UNAVAILABLE"
    runs_res = caller(f"repos/{repo}/actions/runs?per_page={bound}")
    if runs_res.get("ok") and isinstance(runs_res.get("data"), dict):
        raw_runs = runs_res["data"].get("workflow_runs") or []
        for run in raw_runs[:bound]:
            if not isinstance(run, dict):
                continue
            runs.append({
                "id": run.get("id"),
                "name": str(run.get("name", ""))[:120],
                "head_branch": run.get("head_branch"),
                "head_sha": run.get("head_sha"),
                "status": run.get("status"),
                "conclusion": run.get("conclusion"),
                "updated_at": run.get("updated_at"),
            })
        if runs:
            matching_runs = [r for r in runs if expected_head and r.get("head_sha") == expected_head]
            if matching_runs:
                if all(r.get("conclusion") == "success" for r in matching_runs):
                    checks_status = "PASS"
                elif any(r.get("conclusion") in ("failure", "timed_out", "cancelled") for r in matching_runs):
                    checks_status = "FAIL"
                else:
                    checks_status = "REVIEW"
            else:
                checks_status = "STALE" if expected_head else "OBSERVED"
        else:
            checks_status = "NOT_CONFIGURED"
    else:
        status_label = runs_res.get("status", "UNAVAILABLE")
        checks_status = status_label
        partial_errors.append(f"actions_runs:{sanitize_error(runs_res.get('error'))}")
        limitations.append("Workflow runs/check status unavailable under current integration scope; permissions not expanded.")

    head_matches = bool(expected_head and remote_head and expected_head == remote_head)
    if expected_head and remote_head and not head_matches:
        limitations.append(f"Remote branch '{target_branch}' HEAD differs from expected HEAD.")
    limitations.extend(partial_errors)

    overall = "PARTIAL" if partial_errors else "OK"
    return {
        "schema": 1,
        "status": overall,
        "mode": "read_only_live",
        "observed_utc": observed_utc,
        "repository": repo,
        "private": bool(repo_meta.get("private")),
        "default_branch": repo_meta.get("default_branch"),
        "inspected_branch": target_branch,
        "expected_head": expected_head,
        "remote_head": remote_head,
        "head_matches": head_matches,
        "issues": issues,
        "pull_requests": pulls,
        "workflow_runs": runs,
        "checks_status": checks_status,
        "limitations": limitations,
    }
