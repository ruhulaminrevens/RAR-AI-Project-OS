"""Local promotion preview and revalidation (static or reviewed starter). Not release authorization."""
from ..core.git import require_branch, state
from ..core.paths import Stop
from . import artifacts, security


def plan(root, raw, expected, kit=None):
    baseline=require_branch(root,clean=True)
    m,files=artifacts.inspect(raw,expected)
    profile=m["profile"]
    if m["head"]!=baseline["head"]:
        raise Stop("Artifact is stale for current source")
    committed=artifacts.source(root,list(files),baseline["head"],profile)
    if committed!=files:
        raise Stop("Artifact content differs from committed source")
    if profile!="static-web" and (kit is None or not artifacts.matches_starter(files,kit,profile)):
        raise Stop("Starter differs from trusted fixture; general staging not supported")
    # Re-run actual scoped validation, do not trust supplied PASS JSON.
    sec=security.scan(root)
    if state(root)!=baseline:
        raise Stop("Source changed during release review")
    checks={"artifact_integrity":"PASS","committed_source":"PASS",
            "tracked_security_heuristic":sec["status"]}
    if profile=="static-web":
        checks["static_smoke"]="PASS" if artifacts.static_smoke(files) else "FAIL"
    else:
        checks["trusted_starter"]="PASS"
    status="READY_FOR_LOCAL_REVIEW" if all(x=="PASS" for x in checks.values()) else "BLOCKED"
    body={"schema":1,"status":status,"head":baseline["head"],"branch":baseline["branch"],
          "artifact_sha256":expected,"version":m["version"],"profile":profile,
          "environment":"local-static-fixture" if profile=="static-web" else "local-native-starter",
          "checks":checks,"security_coverage":sec["coverage"],"release_authorized":False,
          "production_ready":False,"remote_ci":"NOT_RUN","dependency_sbom":"NOT_RUN",
          "approval":"Explicit target-bound apply required; not authenticated remote authorization"}
    body["plan_digest"]=artifacts.fingerprint(body)
    return body
