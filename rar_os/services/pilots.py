"""Synthetic finance/MIS reconciliation only, no Tally/Excel connections."""
from ..core.paths import Stop


def reconcile(value):
    # integer minor units, no floating arithmetic or actual financial records
    if not isinstance(value, dict) or set(value) != {"synthetic", "entries"} or value["synthetic"] is not True:
        raise Stop("Explicit synthetic fixture required")
    rows = value["entries"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise Stop("Invalid fixture entries")
    ids = set()
    debit = credit = duplicates = 0
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "debit_minor", "credit_minor"}:
            raise Stop("Invalid entry shape")
        key = row["id"]
        d, c = row["debit_minor"], row["credit_minor"]
        if not isinstance(key, str) or not 1 <= len(key) <= 64 or any(type(x) is not int or not 0 <= x <= 10**12 for x in (d,c)) or (d == 0) == (c == 0):
            raise Stop("Invalid synthetic entry")
        if key in ids:
            duplicates += 1
            continue
        ids.add(key)
        debit += d
        credit += c
    return {"status": "PASS" if debit == credit and not duplicates else "FAIL",
            "unique_entries": len(ids), "duplicates": duplicates, "debit_minor": debit,
            "credit_minor": credit, "difference_minor": debit-credit,
            "scope": "synthetic ledger reconciliation only; no posting or workbook calculation"}
