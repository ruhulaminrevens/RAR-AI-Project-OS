"""Optional read-only GitHub evidence adapter with bounded pagination, truncation detection, and anti-false-PASS gates."""
from datetime import datetime, timezone
import json
import re
import shutil
import subprocess

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]{1,80}$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SENSITIVE_RE = re.compile(r"(?:gh[pousr]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{10,}|Bearer\s+\S+|token=[A-Za-z0-9._-]+)", re.IGNORECASE)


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


def _paginate_list(caller, base_endpoint, *, per_page, max_pages):
    """Fetch up to max_pages pages from a list endpoint; report truncation honestly."""
    items = []
    truncated = False
    error = None
    for page in range(1, max_pages + 1):
        sep = "&" if "?" in base_endpoint else "?"
        ep = f"{base_endpoint}{sep}per_page={per_page}&page={page}"
        res = caller(ep)
        if not res.get("ok"):
            # Backward-compatible fallback for single-page mock transports that omit &page=1
            if page == 1:
                fallback = caller(f"{base_endpoint}{sep}per_page={per_page}")
                if fallback.get("ok") and isinstance(fallback.get("data"), list):
                    raw = fallback["data"]
                    items.extend(raw)
                    truncated = len(raw) >= per_page
                    return items, truncated, None
            error = res.get("error", "Request failed")
            truncated = True
            break
        data = res.get("data")
        if not isinstance(data, list):
            error = "Unexpected non-list response"
            truncated = True
            break
        items.extend(data)
        if len(data) < per_page:
            break
        if page == max_pages:
            truncated = True
    return items, truncated, error


def _paginate_runs(caller, base_endpoint, *, per_page, max_pages):
    """Fetch up to max_pages pages from /actions/runs; detect truncation via total_count and page bounds."""
    runs = []
    total_count = None
    truncated = False
    error = None
    status_label = "OK"
    for page in range(1, max_pages + 1):
        sep = "&" if "?" in base_endpoint else "?"
        ep = f"{base_endpoint}{sep}per_page={per_page}&page={page}"
        res = caller(ep)
        if not res.get("ok"):
            if page == 1:
                fallback = caller(f"{base_endpoint}{sep}per_page={per_page}")
                if fallback.get("ok") and isinstance(fallback.get("data"), dict):
                    raw = fallback["data"].get("workflow_runs") or []
                    total_count = fallback["data"].get("total_count")
                    runs.extend(raw)
                    if isinstance(total_count, int):
                        truncated = len(runs) < total_count
                    else:
                        truncated = len(raw) >= per_page
                    return runs, total_count, truncated, None, "OK"
            error = res.get("error", "Request failed")
            status_label = res.get("status", "UNAVAILABLE")
            truncated = True
            break
        data = res.get("data")
        if not isinstance(data, dict):
            error = "Unexpected workflow runs payload"
            status_label = "UNAVAILABLE"
            truncated = True
            break
        if total_count is None and isinstance(data.get("total_count"), int):
            total_count = data["total_count"]
        raw = data.get("workflow_runs") or []
        runs.extend(raw)
        if len(raw) < per_page or (isinstance(total_count, int) and len(runs) >= total_count):
            break
        if page == max_pages:
            truncated = True
    if isinstance(total_count, int) and len(runs) < total_count:
        truncated = True
    return runs, total_count, truncated, error, status_label


def evaluate_workflow_checks(runs, *, expected_head, remote_head, runs_truncated, required_workflows=None):
    """Evaluate workflow runs strictly; prevent false PASS on stale heads, truncation, skipped/neutral runs, or missing required workflows."""
    reasons = []
    if expected_head and remote_head and expected_head != remote_head:
        return "STALE", [f"Remote branch HEAD ({remote_head[:12]}) differs from expected HEAD ({expected_head[:12]})."]

    if not runs:
        return ("INCOMPLETE" if runs_truncated else "NOT_CONFIGURED"), (
            ["Workflow run listing was truncated before matching runs were observed."] if runs_truncated else []
        )

    target_sha = expected_head or remote_head
    matching = [r for r in runs if target_sha and r.get("head_sha") == target_sha]
    if not matching:
        if runs_truncated:
            return "INCOMPLETE", ["No matching workflow runs on target HEAD within observed pages; pagination truncated."]
        return "STALE", ["No workflow runs observed for exact target HEAD."]

    # Keep latest run per workflow name (by run_attempt, then id)
    latest_by_workflow = {}
    for run in matching:
        wf = str(run.get("name") or f"workflow-{run.get('id', 'unknown')}")
        key_rank = (int(run.get("run_attempt") or 1), int(run.get("id") or 0))
        prev = latest_by_workflow.get(wf)
        if prev is None or key_rank > prev[0]:
            latest_by_workflow[wf] = (key_rank, run)

    latest_runs = [pair[1] for pair in latest_by_workflow.values()]
    failed_conclusions = {"failure", "timed_out", "cancelled", "startup_failure", "action_required"}
    if any(r.get("conclusion") in failed_conclusions for r in latest_runs):
        return "FAIL", ["One or more workflow runs failed on target HEAD."]

    if any(r.get("status") != "completed" for r in latest_runs):
        return "REVIEW", ["One or more workflow runs are still queued or in progress on target HEAD."]

    non_success = [r for r in latest_runs if r.get("conclusion") != "success"]
    if non_success:
        concs = sorted({str(r.get("conclusion") or "unknown") for r in non_success})
        return "INCOMPLETE", [f"Non-success workflow conclusion(s) observed ({', '.join(concs)}); skipped/neutral never counts as PASS."]

    if runs_truncated:
        return "INCOMPLETE", ["Observed matching runs succeeded, but workflow run pagination was truncated; unchecked failures may exist."]

    if required_workflows:
        req = {str(w).strip() for w in required_workflows if str(w).strip()}
        observed_names = set(latest_by_workflow.keys())
        missing = sorted(req - observed_names)
        if missing:
            return "INCOMPLETE", [f"Missing required workflow(s) on target HEAD: {', '.join(missing)}."]
        if not (expected_head and remote_head and expected_head == remote_head):
            return "REVIEW", ["All required workflows succeeded on target SHA, but remote branch HEAD match could not be verified."]
        return "PASS", reasons

    # Without an explicit required_workflows allowlist, workflow_runs alone cannot prove complete required check coverage
    return "REVIEW", [
        "Observed workflow runs succeeded on exact HEAD, but required_workflows coverage is unspecified; check-run rollup unavailable."
    ]


def fetch_evidence(
    repo,
    *,
    allowed_repos,
    branch=None,
    expected_head=None,
    live=False,
    limit=10,
    max_pages=3,
    timeout=15,
    required_workflows=None,
    transport=None,
):
    """Collect bounded, paginated, sanitized, read-only GitHub evidence with offline fallback."""
    validate_repo_allowlist(repo, allowed_repos)
    if branch is not None and (not isinstance(branch, str) or not BRANCH_RE.fullmatch(branch)):
        raise ValueError("Invalid branch name")
    if expected_head is not None and (not isinstance(expected_head, str) or not SHA_RE.fullmatch(expected_head)):
        raise ValueError("expected_head must be a 40-char SHA")
    per_page = max(1, min(int(limit), 30))
    pages_bound = max(1, min(int(max_pages), 5))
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
            "pagination": {"issues_truncated": False, "pulls_truncated": False, "runs_truncated": False, "runs_total_count": None},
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
            "pagination": {"issues_truncated": False, "pulls_truncated": False, "runs_truncated": False, "runs_total_count": None},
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
        if isinstance(sha, str) and SHA_RE.fullmatch(sha):
            remote_head = sha
    else:
        partial_errors.append(f"branch:{sanitize_error(branch_res.get('error'))}")

    # Paginated open issues (excluding PRs)
    raw_issues, issues_trunc, issues_err = _paginate_list(
        caller, f"repos/{repo}/issues?state=open", per_page=per_page, max_pages=pages_bound
    )
    issues = []
    if issues_err:
        partial_errors.append(f"issues:{sanitize_error(issues_err)}")
    for item in raw_issues:
        if not isinstance(item, dict) or "pull_request" in item:
            continue
        issues.append({
            "number": item.get("number"),
            "title": str(item.get("title", ""))[:160],
            "state": item.get("state"),
            "updated_at": item.get("updated_at"),
            "labels": [lb.get("name") for lb in item.get("labels", []) if isinstance(lb, dict) and lb.get("name")][:10],
        })
    if issues_trunc:
        limitations.append(f"Open issues pagination reached bound ({pages_bound} page(s) × {per_page}); additional issues may exist.")

    # Paginated open pull requests
    raw_pulls, pulls_trunc, pulls_err = _paginate_list(
        caller, f"repos/{repo}/pulls?state=open", per_page=per_page, max_pages=pages_bound
    )
    pulls = []
    if pulls_err:
        partial_errors.append(f"pulls:{sanitize_error(pulls_err)}")
    for pr in raw_pulls:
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
    if pulls_trunc:
        limitations.append(f"Open PR pagination reached bound ({pages_bound} page(s) × {per_page}); additional PRs may exist.")

    # Paginated workflow runs (filtered by head_sha when expected_head provided to reduce truncation risk)
    runs_endpoint = f"repos/{repo}/actions/runs?head_sha={expected_head}" if expected_head else f"repos/{repo}/actions/runs"
    raw_runs, runs_total, runs_trunc, runs_err, runs_status_label = _paginate_runs(
        caller, runs_endpoint, per_page=per_page, max_pages=pages_bound
    )
    # Fallback for mock transports that only match repos/{repo}/actions/runs without head_sha query param
    if runs_err and expected_head and "not found" in str(runs_err).lower():
        raw_runs, runs_total, runs_trunc, runs_err, runs_status_label = _paginate_runs(
            caller, f"repos/{repo}/actions/runs", per_page=per_page, max_pages=pages_bound
        )

    runs = []
    if runs_err:
        checks_status = runs_status_label
        partial_errors.append(f"actions_runs:{sanitize_error(runs_err)}")
        limitations.append("Workflow runs/check status unavailable under current integration scope; permissions not expanded.")
    else:
        for run in raw_runs:
            if not isinstance(run, dict):
                continue
            runs.append({
                "id": run.get("id"),
                "name": str(run.get("name", ""))[:120],
                "head_branch": run.get("head_branch"),
                "head_sha": run.get("head_sha"),
                "run_attempt": run.get("run_attempt", 1),
                "status": run.get("status"),
                "conclusion": run.get("conclusion"),
                "updated_at": run.get("updated_at"),
            })
        checks_status, check_notes = evaluate_workflow_checks(
            runs,
            expected_head=expected_head,
            remote_head=remote_head,
            runs_truncated=runs_trunc,
            required_workflows=required_workflows,
        )
        limitations.extend(check_notes)

    head_matches = bool(expected_head and remote_head and expected_head == remote_head)
    if expected_head and remote_head and not head_matches:
        limitations.append(f"Remote branch '{target_branch}' HEAD differs from expected HEAD.")
    limitations.extend(partial_errors)

    overall = "PARTIAL" if (partial_errors or issues_trunc or pulls_trunc or runs_trunc) else "OK"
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
        "pagination": {
            "issues_truncated": issues_trunc,
            "pulls_truncated": pulls_trunc,
            "runs_truncated": runs_trunc,
            "runs_total_count": runs_total,
            "runs_observed_count": len(runs),
        },
        "limitations": limitations,
    }
