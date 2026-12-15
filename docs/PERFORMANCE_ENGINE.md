# RAR Performance Intelligence — Performance Audit & Readiness Engine (v3.1.0)

Turns Engineering Framework domain 16 (31 optimization techniques) from guidance into an evidence-bound assessment. Standard library only; no network, installs, provider calls, production access or load tests.

## Modules

| Module | Implementation |
|---|---|
| Project detection | Bounded inventory of tracked files (≤3,000 text files, ≤256 KiB each, ≤24 MiB): traits `web`, `spa`, `react`, `api`, `db`, `ai`, `images`, `fonts`, `deps`, `mobile`. `spa` also comes from a `hashchange`/`popstate` listener in non-test, non-minified JavaScript, so framework-free single-page apps are detected. Vendor/build folders and test files are excluded from implementation signals. |
| Applicability engine | Each technique has required traits; infrastructure techniques (CDN, Redis, queues, OpenTelemetry, server location, SSR, virtualization, pooling, load balancing, RUM, optimistic UI, debouncing, third-party scripts) are conditional and only apply when a signal, a static opportunity or the owner shows a need. Owner overrides win; `not_applicable` needs a reason. |
| Performance scanner | Static implementation signals and opportunities (`SELECT *`, query inside a loop, blocking third-party scripts, images without `loading`, large images/scripts). Reports paths and line numbers only, never source text. |
| Evidence validator | VERIFIED requires an implementation (detected or owner-claimed) **and** valid evidence: a tracked test file with current passing `validate --run` evidence at the same commit, or a passing benchmark receipt that is within `max_evidence_age_days`, recorded at an ancestor of HEAD, and made with the same argv/unit/repeats. Detection alone gives NOT_MEASURED. |
| Benchmark engine | `performance benchmark --id ID` previews; `--run --digest D` on a clean `ai/` branch runs one warm-up plus 3–30 repeats via the bounded trusted runner (no shells, minimal environment, timeout, output cap). Receipts live in Git metadata (`<git-common-dir>/rar-performance/`), never committed. |
| Performance budget | `budgets` cap p50/p95/max milliseconds per benchmark; evaluated on the latest receipt. A failed latest run fails the budget (`run_failed: true`) instead of reading as NOT_MEASURED. |
| Failed runs | A failed receipt records `failure`: which run failed (`warm-up` or measured run n of N), exit code, runner reason (nonzero exit, timeout, output budget), elapsed time, completed measured runs, and the size and SHA-256 of the captured output. Raw output stays withheld. The audit lists each benchmark's latest run under `benchmarks`. |
| Regression detector | `performance compare --id ID [--baseline RECEIPT]` compares p50 of two receipts with the same command and host fingerprint; change above `regression_threshold_percent` is FAIL; different command/host is NOT_COMPARABLE. |
| Optimization planner | Pending and unmeasured applicable techniques ranked by impact, effort, risk and detected opportunities. |
| Find-skills integration | Audit output suggests `find-skills --kind performance --gap` with a generic controlled-vocabulary query; external search stays NOT_RUN. |
| Command Center | `command-center` adds a Performance Readiness section (counts, readiness, next optimizations, budgets, regressions, applicable techniques). |
| Release readiness | When `.rar-ai/performance.json` exists, `release` reports a performance summary and exits 2 on failing budgets or regressions. Projects without the file are unchanged. |

## Commands

```bash
python rar.py --root <project> performance audit        # full JSON report (read-only)
python rar.py --root <project> performance status       # readiness summary and next 5 items
python rar.py --root <project> performance benchmark --id api-list                 # preview
python rar.py --root <project> performance benchmark --id api-list --run --digest <plan_digest>
python rar.py --root <project> performance compare --id api-list [--baseline <receipt>]
python rar.py --root <project> performance report                                  # Markdown to stdout
python rar.py --root <project> performance report --out docs/PERFORMANCE.md        # preview
python rar.py --root <project> performance report --out docs/PERFORMANCE.md --apply --digest <plan_digest>
```

Exit codes: 0 PASS/REVIEW/preview, 1 FAIL (budget, regression or failed run), 2 STOP or not measured.

## Configuration (optional, committed)

`.rar-ai/performance.json`, schema [`schemas/performance.v1.json`](../schemas/performance.v1.json):

```json
{
  "schema": 1,
  "regression_threshold_percent": 10,
  "max_evidence_age_days": 30,
  "benchmarks": [{"id": "api-list", "argv": ["python", "bench/api_list.py"], "repeats": 5, "timeout": 120}],
  "budgets": [{"benchmark": "api-list", "statistic": "p95", "max_ms": 250}],
  "techniques": {
    "PERF-05": {"implementation": "implemented", "evidence": ["tests/test_pagination.py", "benchmark:api-list"]},
    "PERF-10": {"applicability": "not_applicable", "reason": "Single small instance; no shared cache needed"}
  }
}
```

Benchmarks must name an executable (`python` resolves to the running interpreter), never a shell, path or secret. They run trusted committed project code: review it like any check.

## Readiness

`readiness_percent = verified / applicable`. Overall status: FAIL on a failing budget, regression or latest benchmark run, PASS when every applicable technique is verified, otherwise REVIEW. This is an engineering readiness signal, not a production performance certification.

## Limits (NOT_RUN unless separately evidenced)

Database query plans, browser Core Web Vitals, real-user monitoring, network throttling, production metrics and load tests need separately authorized access and real evidence. Lab timings depend on host load. Receipts are local unsigned evidence, not attestations.
