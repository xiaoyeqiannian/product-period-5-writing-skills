# Output contract checklist

Use the actual case contract as the authority. This reference is a minimum checklist, not a replacement schema.

## `result.json`

The authorative structure is the run output contract v0.6:
`case_id` / `result.text` / `evidence[{material_id,supports}]` / top-level `changes` / `status{code,reason}` / `uncertainties`.

- `case_id`: exact original identifier, verbatim.
- `result.text`: the full discussion body, identical to `discussion.md`. `result` must always carry `text`; task-specific keys may sit alongside it.
- `evidence`: a top-level array; each entry is `{ "material_id": <which record>, "supports": <which claim> }`. Use the record's own id or filename as `material_id`; do not use `source`/`quote`/`claim` field names in its place.
- `changes`: a top-level array. For this drafting task it is `[]`; only a revision task records edits, and a change list must never replace the full body.
- `status`: an object `{ "code": "...", "reason": "..." }`, NOT a string. `code` is one of `success`, `partial`, `unable_to_determine`, `refused`, `failed`; non-`success` sets `reason` to the actual cause.
- `uncertainties`: unresolved or conflicting evidence, missing materials, and verification limits. Empty when nothing is unresolved.
- `word_count`: optional informational extra — the final body word count when the case specifies a range.

## Independent review

1. Open `discussion.md` and confirm it is complete, editable prose in the requested genre, within the requested word range.
2. Compare every load-bearing number, unit, condition, and strong claim with an `evidence` entry (a `material_id` whose record actually supports it).
3. Confirm requested sections and the original contract fields are present.
4. Confirm the three-way classification held: every sentence is evidence-backed, a preserved reported limitation/negative result, or explicitly framed as an open question/future recommendation.
5. Run `scripts/audit_delivery.py`; fix structural errors and review all warnings with evidence-based dispositions in `audit_warning_reviews`.
6. A successful process exit is not content acceptance; read the discussion body once end-to-end.