# Review evidence: security triage and owner review

Two optional, committed records let a person record a reviewed decision that the
engine reads as evidence (Issue #36, W1 and W2). Both are read only from the
committed `HEAD` tree; an uncommitted edit changes nothing. Commit them through a
normal reviewed pull request.

Neither record is an independent review, and neither authorizes a release. A roadmap
gate named `independent_review` can never be satisfied by them.

## Security triage (`.rar-ai/security-triage.json`)

`python rar.py --root PROJECT security` still reports the raw heuristic scan in
`status`. A separate `triage` block reports what the committed triage says:

| `triage.state` | Meaning | `triage.effective_status` |
|---|---|---|
| `UNTRIAGED` | No record, or no finding is dispositioned | raw status |
| `PARTIAL` | Some findings still have no disposition | raw status |
| `TRIAGED_PENDING_SIGNOFF` | Every finding is dispositioned, no matching owner sign-off | raw status |
| `TRIAGED_SIGNED_OFF` | Every finding is dispositioned and the owner signed off on the current findings digest | `PASS`, or `REVIEW` while scan limits remain (skipped or truncated files, dirty tree) |
| `INVALID` | The record does not match the schema or holds credential-like or personal text | raw status |

Steps:

1. `python rar.py --root PROJECT security --triage-template` prints a skeleton with
   every open finding's `path_id`, `line` and `kind`, and the current
   `findings_sha256`. It writes nothing.
2. For each finding set `disposition` to `false_positive` or `accepted_risk`, a
   `reason`, a `reviewer` and a `reviewed_date`. Remove the `severity` hint and `note`.
3. Add `owner_signoff` (`by`, `date`, `findings_sha256`) only after every finding is
   dispositioned. Any new, moved or removed finding changes the digest, and the old
   sign-off stops counting.
4. Commit the file as `.rar-ai/security-triage.json` through a reviewed pull request.

```json
{
  "schema": 1,
  "dispositions": [
    {"path_id": "0123456789abcdef", "line": 12, "kind": "potential-credential",
     "disposition": "false_positive", "reason": "Synthetic test fixture, not a live key",
     "reviewer": "Repository owner", "reviewed_date": "2026-12-20"}
  ],
  "owner_signoff": {"by": "Repository owner", "date": "2026-12-20",
                    "findings_sha256": "<digest printed by the scan>"}
}
```

The `security` exit code follows the effective status (0 PASS, 2 REVIEW, 1 FAIL).
The Command Center shows the raw and effective status, the triage state, each
finding's disposition and who signed off. Release governance reports the effective
status with the raw status in its detail.

## Security and owner review as roadmap gates

`progress`, `roadmap views`, `lifecycle` and the Command Center now feed two more
gate checks into the roadmap projection when no explicit evidence list is given:

* `security`: the scoped scan's effective status on the current `HEAD`.
* `owner_review`: decisions from `.rar-ai/owner-review.json`.

```json
{
  "schema": 1,
  "reviews": [
    {"node_id": "P0-ACCEPT", "decision": "APPROVED",
     "reviewed_head": "<full commit SHA that was reviewed>",
     "reviewer": "Repository owner", "reviewed_date": "2026-12-20",
     "note": "Pilot acceptance reviewed"}
  ]
}
```

* `decision`: `APPROVED` (PASS), `CHANGES_REQUESTED` (REVIEW) or `REJECTED` (FAIL).
* `node_id`: the roadmap node the review covers, or `null` for a project-wide review.
  A node review satisfies only that node's `owner_review` gate, never another node's
  or the project gate.
* `reviewed_head`: the review counts for the current `HEAD` only when it is that
  commit, or an ancestor of it where nothing but `.rar-ai/owner-review.json` changed
  since. Any other change makes the gate `STALE`.

Evidence bound to one node no longer satisfies a gate of a different node, and
project gates read only project-wide evidence.

## Command Center output (C2)

`command-center --out` needs a new `.html` path outside the project and outside the
framework kit. `--github-repo owner/repo` also needs `--github-allow-repo owner/repo`;
add `--github-live` for an explicit read-only refresh.
