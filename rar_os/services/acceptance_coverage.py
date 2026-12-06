"""Verify that every skipped core unittest was passed in a dedicated lane.

Local log reconciliation only; not an attestation or release authorization.
"""
import argparse
import json
from pathlib import Path
import re

MAX_LOG_BYTES = 4 * 1024 * 1024
CASE = re.compile(r"^(\w+) \(([A-Za-z0-9_.]+)\) \.\.\. (ok|skipped(?: .*)?)\s*$", re.M)
SUMMARY = re.compile(r"^Ran (\d+) tests? in .+$", re.M)
OK = re.compile(r"^OK(?: \(skipped=(\d+)\))?\s*$", re.M)


def parse(text):
    """Fail closed for unknown skip formats, repeated summaries or failed runs."""
    totals = SUMMARY.findall(text)
    endings = OK.findall(text)
    if len(totals) != 1 or int(totals[0]) < 1 or len(endings) != 1:
        raise ValueError("Unrecognized or unsuccessful unittest summary")
    passed, skipped = set(), set()
    for name, identity, result in CASE.findall(text):
        if identity.rsplit(".", 1)[-1] != name:
            raise ValueError("Unrecognized unittest identity")
        identity = identity.removeprefix("tests.")
        if identity in passed or identity in skipped:
            raise ValueError("Duplicate unittest identity")
        (passed if result == "ok" else skipped).add(identity)
    if len(skipped) != int(endings[0] or 0) or len(passed) + len(skipped) != int(totals[0]):
        raise ValueError("Unidentified or incomplete unittest results")
    return passed, skipped


def reconcile(core, dedicated):
    _, skipped = parse(core)
    covered = set()
    for text in dedicated:
        passed, extra_skips = parse(text)
        if extra_skips:
            raise ValueError("Dedicated lane skipped tests")
        covered.update(passed)
    missing = sorted(skipped - covered)
    return {"status": "INCOMPLETE" if missing else "PASS", "core_skips": len(skipped),
            "covered_skips": len(skipped & covered), "uncovered": missing,
            "release_authorized": False}


def read(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_LOG_BYTES + 1)
    if len(raw) > MAX_LOG_BYTES:
        raise ValueError("Acceptance log exceeds size bound")
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", required=True)
    parser.add_argument("--dedicated", action="append", required=True)
    args = parser.parse_args(argv)
    try:
        if len(args.dedicated) > 16:
            raise ValueError("Too many dedicated logs")
        report = reconcile(read(args.core), [read(path) for path in args.dedicated])
    except (ValueError, OSError):
        report = {"status": "INCOMPLETE", "reason": "Unusable unittest coverage evidence", "release_authorized": False}
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
