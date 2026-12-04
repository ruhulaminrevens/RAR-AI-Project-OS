# ADR 0001 — Contract-first safety boundary

Status: accepted for T300 design, runtime enforcement deferred.
Context: v2.4.0 has working local governance and trusted check execution; expanding execution requires explicit identity, scope and evidence before adding new actions.

Decision: strict versioned JSON shapes, stdlib-only validation, canonical plan digest and exact repository/head/environment/action/scope/grant binding. Caller supplies observed identity and clock; contract data cannot attest its own authenticity. Approval matching is NOT authorization. No new CLI command or production runner in T300. Keep rar.py, existing manifests, template sync, 20 domains and 13 roles untouched. Future runner must resolve real paths, authenticate approvals and isolate untrusted code; local JSON cannot be a distributed lock or signed proof. Existing validation stays as documented, not retroactively governed by these helpers.

Alternatives: generic shell executor rejected; full schema dependency rejected for current dependency-free core; full refactor deferred to T301. JSON Schema plus small strict subset checker is sufficient for these shapes; reject unknown schema keywords. This is not general JSON Schema compliance. Changes to contract rules require tests and explicit compatibility review.
