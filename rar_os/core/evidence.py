"""Conservative evidence gates; no local evidence can authorize release."""


def required_pass(results, required):
    if not required or not isinstance(results, list):
        return False
    if len(required) != len(results):
        return False
    return all(isinstance(row, dict) and row.get("command") == command and
               row.get("status") == "PASS" and type(row.get("exit")) is int and row.get("exit") == 0
               for row, command in zip(results, required))


def current(evidence, observed, required):
    return bool(isinstance(evidence, dict) and evidence.get("passed") is True and
                evidence.get("clean") is True and not observed["dirty"] and
                evidence.get("head") == observed["head"] and
                evidence.get("branch") == observed["branch"] and
                required_pass(evidence.get("checks"), required))



def build_result(plan, outcome, observed, started, ended):
    """Convert actual bounded-runner output to a versioned, sanitized record.

    No raw stdout, argv, or arbitrary artifact claim is included. This record
    is local evidence, not a cryptographic attestation or release approval.
    """
    from platform import python_version
    from .contracts import canonical_plan_digest, check_result_binding

    fmt = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    status = outcome.status
    code = outcome.exit_code
    limitations = ["Local evidence only; executable version and external attestation not verified"]
    if status != "PASS":
        # Contract v1 disallows FAIL + zero exit (e.g. output-budget failure).
        # Preserve the reason without misrepresenting the program exit.
        if status == "FAIL" and code == 0:
            limitations.append("Program exited zero but runner failed; exit field omitted")
            code = None
        if code is not None and not 0 <= code <= 255:
            limitations.append("Native exit status outside portable range; exit field omitted")
            code = None
        limitations.append(outcome.reason or "Runner did not pass")
    record = {
        "schema": 1, "plan_id": plan["plan_id"],
        "plan_digest": canonical_plan_digest(plan),
        "repository": plan["repository"], "observed_head": observed["head"],
        "environment_id": plan["environment"]["id"],
        "started_utc": fmt(started), "ended_utc": fmt(ended),
        "tool_versions": [{"name": "python-host", "version": python_version()}],
        "status": status, "exit_code": code, "tree_clean": not observed["dirty"],
        "evidence": [], "limitations": limitations,
    }
    check_result_binding(plan, record)
    return record
