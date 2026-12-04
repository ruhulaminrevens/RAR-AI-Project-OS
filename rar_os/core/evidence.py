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
