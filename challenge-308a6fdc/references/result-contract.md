# Result contract checklist

Use the actual case contract as the authority. This reference is a minimum checklist, not a replacement schema.

## `result.json`

- `case_id`: exact original identifier.
- Every key from the original `output_contract`, at the top level and spelled as in the contract (`deliverable`, `preserved_facts`, `evidence_map`, `change_log`, etc.). The contract may be an object or a list of field names; include every field either way.
- `status`: `complete`, `partial`, or `failed`.
- `sources`: actual supplied and externally verified sources with locators.
- `uncertainty`: unresolved or conflicting evidence, missing materials, and verification limits.
- Paths must identify real delivered files; do not claim a preview or editable format that was not created.
- `audit_warning_reviews`: required when `status` is `complete`; keys are the exact warning strings from `delivery-audit.json`, values explain the evidence-based disposition.

## Evidence map (`evidence-map.json`)

Each claim record contains:

- `evidence_id`: stable unique ID such as `E001`.
- `manuscript_locator`: section/paragraph of the deliverable.
- `claim`: the exact claim as written in the deliverable (copy the sentence; the checker looks for it verbatim).
- `source_file`: a real supplied/relative/absolute path.
- `source_locator`: page, table, figure, row, section, paragraph, or line.
- `support_type`: `direct`, `derived`, or `background`.
- `derivation`: exact operation and operands for `derived`; empty for `direct`.
- `verification`: `confirmed`, `conflicted`, or `unresolved`.

Numbers in a direct claim should appear in the cited source. A derived claim needs reproducible operands. A background claim still needs a real source.

## Change log (`change-log.json`)

- `changes`: non-empty array of `{action, reason, location, evidence_ids}` objects.
- `human_confirmation`: array of items requiring author confirmation.
- `unresolved_issues`: array of unresolved materials, conflicts, or gaps.

## Independent review

1. Open the editable deliverable and confirm that it is complete prose or the specifically requested structured artifact.
2. Compare every number, unit, condition, citation, and strong claim with its evidence-map entry.
3. Confirm requested sections and original contract fields are present.
4. Distinguish source absence, conflicting sources, and tool failures in the change log.
5. Run `scripts/audit_delivery.py`; correct structural errors and review all warnings.
6. Inspect Office or visual previews when those formats are requested. A successful process exit alone is not content acceptance.
