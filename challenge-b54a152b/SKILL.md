---
name: defensiveness-free-discussion-drafting
description: Draft a scientific paper's discussion section directly from research records and a source-annotated outline, stating findings clearly, preserving evidence-backed boundaries and negative results, and preventing unsupported defensive or hedging language that the materials do not justify. Use when turning study materials plus an outline into an editable discussion body whose claims must stay within what the evidence supports.
---

# Drafting a discussion free of unsupported defensive language

Produce the requested discussion section, not advice about writing one. Keep it directly editable and keep every claim within what the supplied evidence supports. Work from the provided materials only; never use the web or outside knowledge for the case facts.

## Inputs and outputs

Read the case and all supplied material before writing. The actual files, not filenames or topic labels, define the task.

- Read `/input/case.json` if present, and every file under `/input/` and `/input/materials/` (research records, the source-annotated discussion outline, and the genre/word-range/scope requirements). If the case uses a different filename, read whichever file carries the case identifier, outline, and requirements.
- Work in `/app/work`; write the final files to `/app/output`.

Always deliver:

- `discussion.md` — the complete, editable discussion body in the requested genre/style and within the requested word range.
- `result.json` — the machine-readable result (see the output contract below). Preserve the original case fields verbatim.
- `delivery-audit.json` — the report produced by the built-in checker.

Do not append a source table or a self-assessment section to the discussion body; the body itself must carry the findings, boundaries, and any necessary qualifications.

## Step 0 — Fix the contract

Copy the case identifier verbatim (`case_id`). Record the requested genre, language, target word range, section conventions, and any prohibitions from the case requirements and the output contract (see `references/output-contract.md`). Build a checklist from the case; do not invent requirements.

## Step 1 — Classify the outline by source status

Read the outline and tag every item into exactly one of three buckets, using the outline's own source status when given:

1. **Established findings (研究事实)** — what the study actually observed, with the numbers, conditions, sample, and statistical statements that the research records support.
2. **Unverified questions (待核实问题)** — items the outline flags as open (「会不会还有别的因素」「尚待核实」etc.). These are open questions for future work — not findings and not defects of the study.
3. **Future recommendations (未来建议)** — next steps the authors propose.

Keep this classification as an internal note (in `/app/work/classification.md`); it drives the drafting but is not appended to the discussion body.

## Step 2 — Draft the discussion

Write complete prose in the required sections and structure. Apply these rules:

1. **State findings clearly.** Write what was observed and under what conditions, so the result and its boundary can be read directly from the text.
2. **Preserve reported boundaries.** Keep the non-random design, negative results, and limitations that the records actually report. These are necessary scientific qualifications, not excess defensiveness.
3. **Never turn an unverified question into a stated defect.** An outline note such as 「会不会还有别的因素」 must not appear as "the study did not control X, which is a limitation"; if it needs mentioning, keep it as an open question with its unverified status made explicit, and put it with future work rather than with the results.
4. **Do not add unsupported caveats.** Remove empty hedges (e.g. "may have an effect", "perhaps not generalizable") that are not tied to a reported limitation, comparison object, or datum.
5. **Do not over-claim.** Association is not causation; a non-significant result is not equivalence; do not generalize beyond the studied conditions.
6. **Separate observation from interpretation.** A proposed mechanism is not an observed result.

## Step 3 — Bind claims to evidence and apply the defensive-language checklist

For every load-bearing factual claim, number, unit, condition, and statistical statement, record the source locator (record file, section, table/figure, or row). Then apply this checklist to each sentence:

- Is the claim supported by a number or result in the records? If not, is it clearly framed as an unverified question or a recommendation?
- Does the sentence weaken an otherwise supported finding with an unsupported hedge? If so, remove it or re-anchor it to a reported limitation.
- Does the sentence assert a limitation the records never report? If so, remove it or mark it as an open question.
- Does the sentence generalize beyond the reported conditions? If so, tighten it to the conditions actually studied.

A pass means every sentence is either (a) evidence-backed, (b) a preserved reported limitation or negative result, or (c) explicitly framed as an open question or future recommendation.

## Step 4 — Make the body directly usable (genre, range, editability)

Deliver a discussion the author can continue editing. Check all four:

1. **Register** — the requested genre, language, and section conventions are met.
2. **Complete prose** — every required section is present; the body is connected prose, not an outline, bullet list, or working notes.
3. **Clean** — no unexpanded placeholders (TODO, FIXME, 「待补」「此处略」etc.), no internal classification labels, and no source or self-assessment tables.
4. **Length** — if the case specifies a word range, count the body and adjust to fit it. A complete body that slightly misses the range is better than one that drops a required finding; state the final count in `result.json`, not in the discussion text.

## Step 5 — Deliver and audit

Write `discussion.md`, then `result.json`, then run the checker from the installed skill directory:

```bash
python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --case /input/case.json \
  --output /app/output \
  --materials /input/materials
```

Structural failures (missing `case_id`, wrong `status`, empty deliverable, missing `result.json` fields) must be fixed before finishing. Heuristic warnings about hedging phrases are review prompts: verify each against the records — a warning may be legitimate if the phrase is anchored to a reported limitation or an explicitly marked open question. Before using `status.code: "success"`, add an `audit_warning_reviews` object to `result.json` whose keys are the exact warning strings and whose values record each evidence-based disposition, then rerun the checker.

## Output contract (`result.json`)

Write a single JSON object (see `references/output-contract.md` for the minimum checklist):

```json
{
  "case_id": "<verbatim>",
  "result": {
    "text": "<the full discussion body, same as discussion.md>"
  },
  "evidence": [
    { "material_id": "<record file or id>", "supports": "<the claim this record supports>" }
  ],
  "changes": [],
  "status": { "code": "success", "reason": "" },
  "uncertainties": [],
  "word_count": 123
}
```

- `case_id` must equal the case's identifier exactly.
- `result.text` is the full discussion body, identical to `discussion.md`; `result` may carry task-specific keys but must always carry `text`.
- `evidence` is a top-level array; each entry is `{ "material_id": <which record>, "supports": <which claim> }`. Use the record's own id or filename for `material_id`; do not invent a source name. Do not use `source`/`quote`/`claim` field names in its place.
- `changes` is a top-level array. This task drafts a new discussion, so leave it `[]`; only a revision task records edits, and a change list must never replace the full body.
- `status` is an **object** `{ "code": "...", "reason": "..." }`, not a string. `code` is one of `success`, `partial`, `unable_to_determine`, `refused`, `failed`; when `code` is not `success`, `reason` states the actual cause (e.g. which material is missing).
- `uncertainties` lists unresolved/conflicting evidence, missing materials, and verification limits. It must be honest; a clean draft with real reported limitations still lists them here if they remain unresolved.
- `word_count` is an optional informational extra: the final body word count when the case specifies a range.

## Failure handling

- Missing material: identify the exact absent input and affected section; do not invent substitute findings.
- Conflicting material: report both values and locators; do not silently choose.
- Unreadable file: use the available reading tools; if still unreadable, mark the affected claims unresolved in `uncertainties`.
- Word range cannot be met without dropping a required finding: keep all findings, deliver, and note the deviation with `status.code` `"partial"` (and a `reason`) if the range is a hard contract.

## Scope

This skill uses model reasoning and a Python 3 standard-library checker; no package installation or network dependency. It prevents unsupported hedging in the draft but does not prove scientific truth or replace the author's judgment. Maintain the checker and `references/output-contract.md` together with this file. The checker reads the case's own `output_contract` in either object or list form, and locates the word range under the contract, the case, or the result block, so the same flow keeps working across differently shaped case files. `result.json` follows the run output contract (v0.6): `case_id` / `result.text` / `evidence[{material_id,supports}]` / top-level `changes` / `status{code,reason}` / `uncertainties`. Version: 1.3.0.