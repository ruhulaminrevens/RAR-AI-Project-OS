"""Local static promotion preview and revalidation. Not release authorization."""
from ..core.git import require_branch, state
from ..core.paths import Stop
from . import artifacts, security


def plan(root, raw, expected):
    baseline=require_branch(root,clean=True)
    m,files=artifacts.inspect(raw,expected)
    if m["head"]!=baseline["head"]:
        raise Stop("Artifact is stale for current source")
    committed=artifacts.source(root,list(files),baseline["head"])
    if committed!=files:
        raise Stop("Artifact content differs from committed source")
    # Re-run actual scoped validation, do not trust supplied PASS JSON.
    sec=security.scan(root)
    if state(root)!=baseline:
        raise Stop("Source changed during release review")
    checks={"artifact_integrity":"PASS","committed_source":"PASS",
            "static_smoke":"PASS" if artifacts.static_smoke(files) else "FAIL",
            "tracked_security_heuristic":sec["status"]}
    status="READY_FOR_LOCAL_REVIEW" if all(x=="PASS" for x in checks.values()) else "BLOCKED"
    body={"schema":1,"status":status,"head":baseline["head"],"branch":baseline["branch"],
          "artifact_sha256":expected,"version":m["version"],"environment":"local-static-fixture",
          "checks":checks,"security_coverage":sec["coverage"],"release_authorized":False,
          "production_ready":False,"remote_ci":"NOT_RUN","dependency_sbom":"NOT_RUN",
          "approval":"Explicit target-bound apply required; not authenticated remote authorization"}
    body["plan_digest"]=artifacts.fingerprint(body)
    return body
