"""Bounded reproducible synthetic benchmark; not production load testing."""
import hashlib
import json
import math
import platform
import socket
import statistics
import time
from ..core.paths import Stop


def environment():
    return {"host_id": hashlib.sha256(socket.gethostname().encode()).hexdigest()[:16],
            "platform": platform.platform(), "machine": platform.machine(),
            "python": platform.python_version()}


def measure(size=10000, repeats=5):
    if not 1000 <= size <= 100000 or not 3 <= repeats <= 15:
        raise Stop("Benchmark bounds: size 1000..100000, repeats 3..15")
    data = [((i * 7919) % 104729) for i in range(size)]
    def work():
        return sum(sorted(data))
    expected = sum(data)
    work()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = work()
        elapsed = time.perf_counter_ns() - start
        if result != expected or elapsed <= 0:
            raise Stop("Benchmark workload invalid")
        samples.append(elapsed)
    return {"schema": 1, "workload": "sort-sum-v1", "size": size, "repeats": repeats,
            "input_digest": hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest(),
            "environment": environment(), "samples_ns": samples,
            "median_ns": statistics.median(samples), "status": "BASELINE_ONLY",
            "note": "Synthetic local workload; does not measure application performance."}


def compare(before, after, threshold):
    if not isinstance(before, dict) or not isinstance(after, dict) or not math.isfinite(threshold) or not 0 <= threshold <= 100:
        raise Stop("Invalid benchmark comparison")
    keys = ("schema", "workload", "size", "repeats", "input_digest", "environment")
    if any(before.get(k) != after.get(k) for k in keys):
        return {"status": "NOT_MEASURED", "reason": "Environment or input mismatch"}
    medians = []
    for x in (before, after):
        samples = x.get("samples_ns")
        if not isinstance(samples, list) or len(samples) != x.get("repeats") or not all(type(y) is int and 0 < y < 10**12 for y in samples):
            raise Stop("Invalid benchmark samples")
        medians.append(statistics.median(samples))
    change = (medians[1] / medians[0] - 1) * 100
    return {"status": "PASS" if change <= threshold else "FAIL",
            "change_percent": round(change, 3), "threshold_percent": threshold,
            "baseline_median_ns": medians[0], "current_median_ns": medians[1],
            "note": "Timing varies with host load; repeat before concluding an application regression."}
