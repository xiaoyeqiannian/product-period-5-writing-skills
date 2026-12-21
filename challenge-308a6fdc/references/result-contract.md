# Result contract checklist

Use the actual case contract as the authority. This reference is a minimum checklist, not a replacement schema.

## `result.json`

- `case_id`: exact original identifier.
- Every key from the original `output_contract`, including `deliverable`, `preserved_facts`, `evidence_map`, and `change_log` when requested.
- `status`: `complete`, `partial`, or `failed`.
- `sources`: actual supplied and externally verified sources with locators.
- `uncertainty`: unresolved or conflicting evidence, missing materials, and verification limits.
- Paths must identify real delivered files; do not claim a preview or editable format that was not created.

## Independent review

1. Open the editable deliverable and confirm that it is complete prose or the specifically requested structured artifact.
2. Compare every number, unit, condition, citation, and strong claim with its evidence-map entry.
3. Confirm requested sections and original contract fields are present.
4. Distinguish source absence, conflicting sources, and tool failures in the change log.
5. Run `scripts/audit_delivery.py`; correct structural errors and review all warnings.
6. Inspect Office or visual previews when those formats are requested. A successful process exit alone is not content acceptance.
