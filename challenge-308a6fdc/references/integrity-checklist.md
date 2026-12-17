# Manuscript integrity checklist

Apply this checklist to the final deliverable before delivery. Each item names a silent-failure mode seen in academic writing from supplied materials: the prose can look fluent and still contradict the source. For every item, either the manuscript passes, the conflict is disclosed with locators, or the claim is marked `unresolved` in `evidence-map.json` and `result.json`.

## 1. Numbers, units, and derivations

- **Exact value and object.** Every number matches the material value for the same object, timepoint, and group. Swapping group labels, endpoints, or arms is an error even when the number exists somewhere in the materials.
- **Unit and magnitude.** Check unit conversions (g/mg, L/mL, M/mM, %, permille, bp/kb) and derived rates. A correct numeral with the wrong unit is a factual error.
- **Derived arithmetic.** Recompute every ratio, difference, percentage change, absolute difference, and total from the reported operands. Record operands and operation in `derivation`. Show the original denominator when reporting relative change; do not report only "X% lower" when groups have different baselines.
- **Statistic identity.** Distinguish standard deviation, standard error, confidence interval, interquartile range, and range. Do not relabel SD as SE or replace one model's CI endpoints with another's.
- **Comparison sign and bound.** Keep `p < 0.05` versus `p > 0.05`, the actual test, and the p-value as reported. Do not invert a bound or convert a non-significant result into a significant one.
- **Multiplicity.** Check whether the source prescribes a correction or a prespecified test family. Report nominal and adjusted significance accurately; never present a nominal result as corrected or vice versa.
- **Zero versus missing.** "Not reported" is not "zero events". Only state zero counts when the material reports zero.
- **Timepoint and denominator.** Keep follow-up time, enrollment, analysis population, and per-protocol/ITT denominators distinct. Do not substitute enrolled for analysed counts or measurements for independent samples.
- **Composite or net change.** Do not infer individual transitions from net group counts (e.g., positive-count decrease). Report only what the paired or longitudinal data support.

## 2. Claims, design, and scope

- **Design-to-claim strength.** Observational, cross-sectional, or non-randomized data support association, not causation. Do not write "causes", "leads to", or "improves" from an association unless the design supports it. Non-significance is not equivalence ("no difference"); equivalence needs its own design and interval.
- **Observed versus proposed.** A hypothesized mechanism, interpretation, or future recommendation is not an observed result. Label it as interpretation or open question.
- **Group error.** Statistical significance within one group does not establish a between-group difference. Bind each comparative claim to the between-group test.
- **Overall versus strata.** Check whether the overall direction matches every stratum. Report sample composition and stratum results when the source gives them; do not infer overall superiority or safety from a reversed or heterogeneous aggregate.
- **Measurement unit.** Distinguish experimental units, technical replicates, independent biological samples, and number of measurements. State what error bars and n refer to.
- **Population and scope.** Do not extrapolate from tested samples, tested objects, or a study population to a wider batch or general population. Limit conclusions to the tested conditions, doses, objects, and setting.
- **Model performance.** A discrimination metric (e.g., AUC) does not prove probability calibration or clinical utility. Report calibration and validation scope only as supported.
- **Attrition and missing follow-up.** Check whether loss to follow-up or missing data can change event-rate comparisons; state the analysed denominator and the limits of the conclusion.
- **Conflicts in evidence.** If sources conflict, report both values with locators and flag `conflicted`; do not silently choose the convenient value. If the evidence map marks a conflict, the manuscript must disclose it too.

## 3. Citations, quotations, and references

- **Claim support.** Each citation must support the specific adjacent claim, not merely the same topic. Check that the cited work's design/population matches the sentence.
- **Identity.** Verify authors, year, journal, volume/issue, pages, and DOI against the supplied reference list. Never invent or "normalize" metadata from memory. Flag unverifiable entries.
- **Identifier grounding.** Every DOI, arXiv ID, or URL in the manuscript must appear in the supplied materials. A fabricated identifier is a serious error.
- **Quote fidelity.** Direct quotations match the cited source location word for word; paraphrases do not use quotation marks and must not change the meaning.
- **Circular evidence.** Do not cite the manuscript itself, an earlier draft, or the case brief as independent external evidence.
- **Panel and figure citation.** Text references to sub-panels (e.g., Fig. 2b) must match the panel where that result actually appears.
- **Reference list consistency.** Every cited number has a list entry and every list entry is cited (within the requested style). Keep numbering stable if the manuscript is revised.

## 4. Structure, completeness, and editability

- **Required sections.** Include every section, declaration, table, figure, and appendix requested by the task and `output_contract`. Do not drop a required section because the material is thin; mark it with the missing evidence instead.
- **Abstract and results agreement.** The abstract states the same direction, comparison object, primary endpoint, and effect scale as the results. Every number in the abstract appears in the main text; no reversed or negated conclusion.
- **Primary versus secondary endpoints.** Report endpoint hierarchy as specified by the protocol/task; do not label a secondary outcome as primary.
- **Tables and figures.** Each cell's value matches its row and column headers; each caption matches the panel it describes; each in-text callout matches the figure/table number and label.
- **Terminology and abbreviations.** Define each abbreviation at first use and use it consistently; one term per concept; units and symbols consistent across text, tables, and captions.
- **No placeholders.** Remove `TODO`, `TBD`, `[citation needed]`, "待补", "此处略", and template residue. Mark genuine gaps in `result.json` instead.
- **Editable format.** Markdown or the requested editable format keeps heading levels, figure/table labels, and citation style. For DOCX, deliver a real DOCX plus a rendered PDF/PNG preview; verify the preview opens. Never rename another format to `.docx`.
- **Declarations.** Data availability, funding, conflict-of-interest, ethics, and author-contribution statements must come from the case or be explicitly marked as requiring author confirmation. Never invent grant numbers or approvals.

## 5. Version authority and revisions

- **Current effective version.** Use the latest version, erratum, or correction supplied. Do not rely on a superseded value when an erratum replaces it, and state the version boundary in `sources`.
- **Authorized scope.** In a revision task modify only the requested scope. Preserve unrequested text, order, and meaning; a clean rewrite that drops authorized content is a failure.
- **Tracked changes versus clean copy.** If a clean copy is requested, leave no tracked changes or comments; if tracked changes are requested, leave them visible. Verify the delivered file, not only the editing operations.
- **Diff-based change log.** Each change entry corresponds to an actual difference between the original and final document, with its location and evidence IDs. Do not claim edits that are not in the file.
- **Anonymity.** When double-blind review is requested, remove author names and identifying metadata from document properties and file names, not only from the body text.

## 6. Final self-check

1. Open the deliverable and read it as the target audience; confirm it is complete prose or the requested structured artifact.
2. Spot-check every numeric claim, table cell, figure citation, quotation, and DOI against its evidence-map locator.
3. Confirm all required sections/declarations exist and the abstract matches the results.
4. Run `scripts/audit_delivery.py`; fix every structural error and disposition every warning by its exact string.
5. State residual uncertainty honestly in `result.json` and the change log.
