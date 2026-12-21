---
name: evidence-grounded-manuscript
description: Turn supplied scientific materials into an editable academic manuscript, revision, or structured writing deliverable while preserving facts, citations, source locations, uncertainties, and change records. Use for academic writing from papers, notes, tables, figures, datasets, reviewer comments, or mixed evidence; especially when factual fidelity and auditable provenance matter.
---

# Evidence-grounded academic manuscript

Produce the requested scholarly artifact, not advice about writing one. Keep the manuscript directly editable and make every consequential claim traceable to the supplied evidence.

## Inputs and outputs

Read `/input/task.md`, `/input/case.json`, and every supplied material or referenced artifact before writing. The actual files, not filenames or topic labels, define the task. Work in `/app/work`; write final files to `/app/output`.

Always deliver:

- `manuscript.md`, or the exact editable format requested by the task. If DOCX is requested, create a real DOCX and a rendered PDF preview; never rename Markdown to `.docx`.
- `evidence-map.json`: claim-level links to exact source files and locators.
- `change-log.json`: actions, reasons, unresolved issues, and items requiring human confirmation.
- `result.json`: the original `case_id`, every original `output_contract` field, honest `status`, `sources`, `uncertainty`, and change records. Preserve additional task-specific fields rather than forcing a fixed schema.
- Any requested tables, figure captions, references, declarations, supplements, or previews as real files.

## Workflow

1. **Fix the contract.** Copy the case identifier verbatim. Record requested audience, genre, sections, language, length, citation style, file format, and prohibitions. Build a checklist from the task and `output_contract`; do not invent requirements.
2. **Inventory before prose.** List each source with its path, type, and role. Read PDFs, tables, figures, appendices, and existing drafts with the available tools. Record page, table/figure, sheet/row, section, paragraph, or line locators. Note unreadable or missing sources instead of guessing.
3. **Establish a fact ledger.** Extract exact numerical values, units, sample sizes, conditions, statistical statements, terminology, abbreviations, figure labels, and bibliographic identifiers. Keep conflicting values separate and attach their locators. Do not silently reconcile them.
4. **Draft to the requested structure.** Write complete prose with the required sections and declarations. Separate observation from interpretation: association is not causation, non-significance is not equivalence, and a proposed mechanism is not an observed result. Preserve source uncertainty and scope.
5. **Bind claims to evidence.** Give every load-bearing factual claim, number, quotation, figure statement, and citation an evidence ID. In `evidence-map.json`, link that ID to the manuscript section or sentence and the source locator. Use stable IDs such as `E001`; do not fabricate page numbers, DOIs, references, or support.
6. **Handle citations conservatively.** Retain supplied reference metadata exactly unless a real source verifies a correction. A citation must support the specific adjacent claim. Mark unverifiable metadata and unsupported claims for review; never fill gaps from memory.
7. **Save early, then audit.** Save a complete partial deliverable before refinement. Check section coverage, internal consistency, abstract-versus-results agreement, figure/table numbering, abbreviation consistency, numeric/unit fidelity, evidence coverage, reference support, and all output fields. Resolve discrepancies or disclose them explicitly.
8. **Run the delivery check.** From the installed skill directory, run:

   ```bash
   python3 scripts/audit_delivery.py \
     --case /input/case.json \
     --output /app/output \
     --materials /input \
     --report /app/output/delivery-audit.json
   ```

   Structural failures must be fixed before completion. Numeric warnings are review prompts, not proof of error: verify each against the fact ledger, including its object, unit, and source context. Correct unsupported values and document legitimate values such as section numbers or task-specified thresholds. Before using `status: "complete"`, add an `audit_warning_reviews` object to `result.json` whose keys are the exact warning strings and whose values record each evidence-based disposition, then rerun the audit. Never edit the audit to hide a warning.

## Evidence map record

Use one JSON object per claim:

```json
{
  "evidence_id": "E001",
  "manuscript_locator": "Results, paragraph 1",
  "claim": "Exact claim as written",
  "source_file": "relative/or/absolute/supplied/path",
  "source_locator": "Table 2, row 3",
  "support_type": "direct|derived|background",
  "derivation": "Empty for direct support; otherwise exact operation and operands",
  "verification": "confirmed|conflicted|unresolved"
}
```

A derived claim must include enough information to reproduce it. A background claim still needs a real source. Use `unresolved` rather than overstating support.

## Change log and status

Each change-log entry records `action`, `reason`, `location`, and `evidence_ids`. Keep separate arrays for `human_confirmation` and `unresolved_issues`. Use `status: "complete"` only when the requested deliverable and checks are complete; use `partial` when material or tooling gaps prevent full completion; use `failed` when no usable artifact can be produced. Partial and failed results must still identify their limits and preserve usable files.

## Failure handling

- Missing material: identify the exact absent input and affected section; do not invent substitute findings.
- Conflicting material: report both versions and locators, avoid choosing silently, and request confirmation.
- Unreadable PDF/figure/table: use the provided parsing/rendering/OCR tools; if still unreadable, mark the affected claims unresolved.
- Excessive material: prioritize task-specified sections and primary evidence, but inventory all files and disclose any unexamined source.
- Unsupported citation or style: preserve the supplied form, flag uncertainty, and do not fabricate normalization.
- Tool failure: retain the best honest editable artifact and evidence records; describe the failed operation and its effect.

## Minimal synthetic call example

This is an interface example, not a benchmark result:

```bash
# Input: /input/case.json and /input/task.md plus supplied scientific materials.
# Install this directory as /skills/weekly-skill, then ask the agent:
# "Complete the manuscript task in /input and write all deliverables to /app/output."
python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --case /input/case.json --output /app/output --materials /input
```

Expected illustrative output files are `manuscript.md`, `evidence-map.json`, `change-log.json`, `result.json`, and `delivery-audit.json`. Their scientific content must come from the actual case.

## Scope and maintenance

This skill uses model reasoning plus Python 3 standard-library checks; it has no package installation or network dependency. It supports generation and revision across disciplines but does not prove scientific truth, replace external bibliographic verification, or infer missing data. Maintain the checker and this document together. Version: 1.0.0 (2026-11-11).
