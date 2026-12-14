# RAR AI Intelligence — offline review adapters

Status: local governance candidate; upstream runtime NOT_RUN. RAR core remains standard-library only. Existing AI Resource Engine recommendations, context collection, Git checkpoints and manual usage receipts stay authoritative. This feature does not proxy or dispatch requests, capture memory, compress live prompts or apply skill patches.

## CLI and configuration

Run `python rar.py ai-intelligence status` for the four pinned sources. Run `python rar.py ai-intelligence benchmark` for a deterministic synthetic repeated-record demo: original versus dictionary/index JSON bytes, exact reconstruction and critical marker preservation. No provider tokenizer, real workload or Headroom execution; do not report these bytes as token savings.

For preflight, prepare a metadata-only JSON file in a git-excluded local path in a separate application checkout. The file must contain schema 1, tool (omniroute, claude-mem, headroom, task-observer), classification (public, synthetic, private, office, client, financial, customer, credential, unknown), reference revision (from status), current Git head and a controls object. OmniRoute also requires provider and allowlist (lowercase local aliases, not endpoints, keys or URLs). All flags default to unconfirmed if absent. No free-text fields, source, prompts, raw observations or secrets. Do not commit metadata; review exclusion locally.

Example deliberately unapproved synthetic review (replace head with current git HEAD; never set a flag true until its actual control is verified):

```json
{
  "schema": 1,
  "tool": "omniroute",
  "classification": "synthetic",
  "revision": "07c070231e2c6dd7229b9a2a55bbb17ee395755e",
  "head": "0000000000000000000000000000000000000000",
  "provider": "demo-provider",
  "allowlist": [],
  "controls": {
    "source_reviewed": false
  }
}
```

`python rar.py --root <project> ai-intelligence preflight --input <local-relative-path>`

HOLD exits 2; MANUAL_REVIEW_ONLY exits 0 (not a permission or a runtime pass). Invalid inputs stop without echoing submitted content. The CLI compares current clean Git HEAD, reference pin, allowed classifications and explicit booleans; it cannot verify truth of self-reported controls or enforce third-party process behavior. No request or write occurs. A new revision requires separate reviewed change to the catalog. All four tools are disabled by default.

## Required control fields

Every tool requires `source_reviewed`, `license_reviewed`, `owner_authorized`, `zero_extra_cost`, `synthetic_pilot_reviewed`, `no_sensitive_data`, `retention_reviewed`. Extra controls:

- OmniRoute: provider_terms_reviewed, provider_retention_reviewed, paid_routes_disabled, fallback_disabled, logging_disabled, telemetry_disabled, provider_allowlist_verified. A real provider must be approved independently for the exact endpoint and terms. Local gateway still sends data externally; never use free-tier counts as availability proof.
- Claude-Mem: network_disabled, cloud_sync_disabled, telemetry_disabled, screenshots_disabled, automatic_capture_disabled, local_observer_verified, project_isolated, checkpoint_verified, trial_disabled, deletion_tested. Do not initiate trial/payment or fallback to a hosted model. Use separate local storage; verify no auto hooks, real session collection or cross-project leakage.
- Headroom: network_disabled, cache_isolated, retrieval_tested, critical_context_preserved, learning_disabled, telemetry_disabled, deletion_tested. No proxy configuration or learning command. Test exact recovery of essential facts and actual task correctness before comparing same-model token usage.
- Task Observer: network_disabled, project_isolated, proposal_only, human_review_required, protected_rules_unchanged, auto_apply_disabled, hooks_disabled, checkpoint_verified. Manually review sanitized proposals in a task branch; never permit skill edits to weaken security or release controls.

## Runtime adoption plan (not implemented)

1. Review exact stable package, transitive dependencies, source/license, local OS prerequisites, all network and filesystem access, provider terms and actual cost; obtain separate activation approval. Reference HEAD is not a verified installer.
2. Isolated synthetic pilot, network deny-by-default for local tools; inspect actual calls/storage and delete cached data. For gateway only explicitly approved public/synthetic requests and allowlisted provider; no automatic fallback. Do not grant access to office/client code or data.
3. Compare Headroom with uncompressed baseline on identical synthetic workload/model; preserve critical errors, instructions and exact references. Record actual input/output token observations and correctness; use existing ai-usage workflow for actual observed counts. No numerical saving promised.
4. Compare Claude-Mem retrieval against verified project HEAD and project identity; check retention, deletion and isolation. Never let memory override current source. Review Task Observer proposals against protected files and test on a separate branch; no self-modification.
5. Record decisions, costs, exact revisions, actual results and removal procedure. Rollback by disabling external tool and restoring prior configuration; existing RAR commands remain available. Do not release or authorize production based on local review results.

No external adapter execution is implemented in this candidate. It supplies local metadata review interfaces and synthetic benchmark; independently audited runtime connectors and provider-specific setup remain future gated work.
