"""Contract-bound local execution API. No public CLI dispatch in Phase 0."""
from datetime import datetime, timezone
from pathlib import Path
from .contracts import check_approval_binding, canonical_plan_digest
from .git import require_branch, repository
from .paths import Stop, safe_path
from .runner import run_trusted
from .evidence import build_result


def execute_reviewed(root, plan, approval, *, authorize, environment_id,
                     executable, isolation_verified):
    """Trusted host integration boundary, not an authority source.

    The host MUST authenticate the approval, consume/reject replay, attest the
    actual fixture and network/filesystem isolation, and resolve the reviewed
    executable. JSON booleans or caller-supplied approval records are not proof.
    authorize(digest, approval, absolute_executable) must authenticate and
    bind the actual reviewed tool; isolation_verified(digest) must attest
    a real external boundary. Only local fixture actions are accepted.
    """
    root = Path(root).resolve()
    observed = require_branch(root, clean=True)
    if plan.get("action") not in {"test", "inspect", "benchmark"}:
        raise Stop("Action not supported by local runner")
    check_approval_binding(plan, approval, repository=repository(root),
                           head=observed["head"], environment_id=environment_id,
                           environment_kind="local-fixture", now=datetime.now(timezone.utc))
    fingerprint = canonical_plan_digest(plan)
    exe = Path(executable)
    name = plan["argv"][0]
    if ("/" in name or "\\" in name or ":" in name or not exe.is_absolute()
            or not exe.is_file() or exe.stem.casefold() != Path(name).stem.casefold()):
        raise Stop("Reviewed executable mismatch")
    if not callable(authorize) or authorize(fingerprint, approval, str(exe)) is not True:
        raise Stop("Host approval unavailable")
    if not callable(isolation_verified) or isolation_verified(fingerprint) is not True:
        raise Stop("Host isolation unavailable")
    cwd = safe_path(root, plan["cwd"], directory=True)
    if not cwd.is_dir():
        raise Stop("Working directory missing")
    for rel in plan["scope"]:
        p = root / rel
        safe_path(root, rel, directory=p.is_dir())
    if require_branch(root, clean=True) != observed or canonical_plan_digest(plan) != fingerprint:
        raise Stop("Stale plan")
    started = datetime.now(timezone.utc)
    result = run_trusted([str(exe), *plan["argv"][1:]], cwd,
                         plan["timeout_seconds"], plan["output_bytes"])
    ended = datetime.now(timezone.utc)
    after = require_branch(root, clean=True)
    if after != observed:
        raise Stop("Worktree changed during execution; evidence invalid")
    return build_result(plan, result, after, started, ended)
