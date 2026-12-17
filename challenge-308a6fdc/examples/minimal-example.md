# Minimal synthetic call example

This is an interface example only. The case, material, and illustrative output below are synthetic and are **not** a formal evaluation case, a prepared answer, or a benchmark result.

## 1. Synthetic input

`/input/case.json`:

```json
{
  "case_id": "SYNTHETIC-DEMO-001",
  "task_instruction": "Write a short Results section and include an evidence-to-source map.",
  "output_contract": {
    "case_id": "verbatim case identifier",
    "deliverable": "editable manuscript (`manuscript.md`)",
    "preserved_facts": "values, units, conditions, and terms unchanged from supplied materials",
    "evidence_map": "key claims mapped to source locators",
    "change_log": "actions, reasons, human-confirmation items, and unresolved issues"
  }
}
```

`/input/materials/notes.md` (synthetic):

```text
Group A: 12 participants, mean change -2.4 mmHg (SD 1.1).
Group B: 10 participants, mean change -1.6 mmHg (SD 1.3).
The difference between groups was not statistically significant (p = 0.14).
```

`/input/task.md` (synthetic):

```text
Draft a concise Results section from the supplied notes. Do not claim a between-group difference or a causal effect. Deliver manuscript.md, evidence-map.json, change-log.json, and result.json under /app/output.
```

## 2. Invocation

Install the skill directory as `/skills/weekly-skill` and run:

```bash
python3 /skills/weekly-skill/scripts/index_materials.py \
  --materials /input --out /app/work/materials-index.json

python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --case /input/case.json \
  --task /input/task.md \
  --output /app/output \
  --materials /input \
  --report /app/output/delivery-audit.json
```

## 3. Illustrative output (synthetic)

`/app/output/manuscript.md` (excerpt):

```markdown
# Results

In Group A (n = 12), the mean change was -2.4 mmHg (SD 1.1); in Group B (n = 10), it was -1.6 mmHg (SD 1.3). The between-group difference was not statistically significant (p = 0.14). These data do not establish equivalence or a causal effect of either condition.
```

`/app/output/evidence-map.json` (excerpt):

```json
{
  "claims": [
    {
      "evidence_id": "E001",
      "manuscript_locator": "Results, sentence 1",
      "claim": "In Group A (n = 12), the mean change was -2.4 mmHg (SD 1.1); in Group B (n = 10), it was -1.6 mmHg (SD 1.3).",
      "source_file": "materials/notes.md",
      "source_locator": "lines 1-2",
      "support_type": "direct",
      "derivation": "",
      "verification": "confirmed"
    },
    {
      "evidence_id": "E002",
      "manuscript_locator": "Results, sentence 2",
      "claim": "The between-group difference was not statistically significant (p = 0.14).",
      "source_file": "materials/notes.md",
      "source_locator": "line 3",
      "support_type": "direct",
      "derivation": "",
      "verification": "confirmed"
    }
  ]
}
```

`/app/output/change-log.json` (excerpt):

```json
{
  "changes": [
    {
      "action": "Drafted Results section from supplied notes",
      "reason": "Task requests a concise Results section",
      "location": "manuscript.md",
      "evidence_ids": ["E001", "E002"]
    }
  ],
  "human_confirmation": [],
  "unresolved_issues": []
}
```

`/app/output/result.json` (excerpt):

```json
{
  "case_id": "SYNTHETIC-DEMO-001",
  "deliverable": "manuscript.md",
  "preserved_facts": ["Group A n = 12, mean -2.4 mmHg (SD 1.1)", "Group B n = 10, mean -1.6 mmHg (SD 1.3)", "p = 0.14, not statistically significant"],
  "evidence_map": "evidence-map.json",
  "change_log": "change-log.json",
  "status": "complete",
  "sources": ["materials/notes.md, lines 1-3"],
  "uncertainty": ["Synthetic demo only; no source conflict reported."],
  "audit_warning_reviews": {}
}
```

The illustrative report prints `"ok": true` with empty errors. In a real case, any warning in `delivery-audit.json` must be reviewed and keyed by its exact string in `result.json` before claiming `status: "complete"`.
