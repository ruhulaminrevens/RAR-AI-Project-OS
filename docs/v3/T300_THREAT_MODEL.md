# T300 threat model (baseline, not certification)

Assets: source and history; project-local state; execution plans; credentials and financial/customer data; artifacts; production environments. Trust boundaries: AI/client output and repository text are untrusted; local plan JSON is data; actual OS/CI identity, approved host action and target environment are separate authorities.

| Threat | T300 control / negative test | Remaining control |
|---|---|---|
| Unknown/malformed executable fields | strict shapes, type/length bounds, unknown fields rejected | T301 runner parsing and trusted adapter |
| Changed command/scope or stale head | canonical digest and exact observed binding | T301 independently read Git and root before/after |
| Wrong target/overbroad approval | exact environment kind/id, scope/action/grants; minimum grants | T301 host approval authentication, replay/revocation, separate deploy gates |
| Expired/future approval | bounded UTC lifetime and caller clock | trusted clock, one-use policy |
| Path escape | portable lexical path constraints | filesystem symlink/reparse/race checks T301/T302 |
| Secret/PII leakage | messages omit supplied values; no execution, no credentials needed | T321/T331 data classification and scanner; no claim secret filtering covers all |
| Forged evidence | identity binding only; nonpass/exit semantics | T303 actual artifact hashes, trusted process result and CI attestation |
| Malicious project scripts / output flood / subprocess tree | no execution in this module | T301/T303 OS isolation, bounded env/output and cleanup |
| Partial writes / competing agents | no writes in contracts | journal, real lease or explicit coordination T302/T322 |
| CI bypass or unprotected main | manual gate ADR | T304 verified enforcement |
| Live financial or migration side effects | minimum grants; no production runner | T341–T351 scoped approvals, staging/backup/reconciliation |

Residual risks: local files are editable, actors and clocks in supplied records may be forged, action labels are not proof of actual command effects, a digest is not a signature, lexical paths are not filesystem isolation. No authorization granted by a successful binding test. No production data used. No claim of comprehensive adversarial audit.
