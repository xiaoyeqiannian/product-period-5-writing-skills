---
name: latex-evidence-build
description: Write, repair, and compile editable LaTeX projects against supplied scientific sources and templates, with file-and-line diagnostics, reference convergence, source mapping, numeric-fidelity review, recorded-input delivery, optional verified font substitution, and reproducible build evidence. Use for LaTeX manuscripts, equations, tables, citations, template migration, or compilation failures.
---

# LaTeX evidence build

Version 3.0.0. Deliver the requested editable manuscript plus a verified PDF, preserving scientific meaning and the provided template. A compiler exit code alone does not prove correctness. This skill combines targeted editing with a bounded build and an evidence ledger; it does not automatically rewrite scientific content.

## Start with the actual case

1. Read `/input/case.json`, the actual `task.md`, and `environment/resources.yaml` wherever supplied. Resolve bundled paths relative to that YAML. Inspect the real materials, not their filenames or domain labels. Preserve the original `case_id` and every field/type required by `output_contract`; it takes precedence over examples here.
2. Inventory the main file, included files, template `.cls/.sty`, `.bib/.bst`, figures, required engine/distribution, language, audience, author metadata and requested changes. If several main files are plausible, use the task and `% !TeX root` declarations to resolve them. Do not combine independent manuscripts.
3. Copy the complete relevant input project, preserving relative paths, into `/app/output/source/`; use `/app/work/` for scratch/builds. Keep original materials unchanged. Read originals and establish a source map before editing. If only PDF is provided, use actual extraction and page rendering; transcribe uncertain equations against the image. Do not invent missing data, authors, DOI, bibliography entries or template files.
4. Save a partial `/app/output/result.json` early with the exact case contract and explicit pending checks. Missing material, unavailable tooling, conflicting information and actual execution failure are different conditions; identify which occurred.

The installed skill root is `/skills/weekly-skill`; outside Harbor use this SKILL.md's parent directory. Scripts use Python 3.9+ standard library only. They never install packages or modify manuscript text. See [references/usage.md](references/usage.md) for commands, dependencies and an explicitly synthetic minimal example.

## Inspect, edit, and verify

Run the project inspector, choosing the actual main file:

```sh
python3 /skills/weekly-skill/scripts/latex_audit.py inspect \
  --project /app/output/source --main main.tex --out /app/output/inspection.json
```

The scanner is a literal-command heuristic, not a TeX interpreter. Confirm its suspected missing files, citations and labels in real source/logs; macro-generated paths, conditional code, `subfiles`, import packages and custom citation commands require manual inspection. Do not remove legitimate content to silence a diagnostic.

Create `/app/output/source-map.json`: one entry per changed scientific claim, parameter, equation, table or figure and citation, with output location, original path and line/page/table/cell, exact source value/text, transformation and verification status. Capture numeric value, sign, precision, unit, uncertainty and row/column identity together. Classify each change as formatting, syntax, factual correction supported by source, or unresolved conflict. For unchanged scientific content, record the retained source sections and review changed surrounding context.

For changed quantities, transcribe the original and draft independently to two UTF-8 files with one unique label per line and one quantity per line, for example `S041 & 1681` or `Control mass = 1.20 mg`. Run `python3 scripts/quantities.py original.txt draft.txt` from the skill directory and inspect every reported field against the source. The comparator checks sign, value, exponent and unit by label, so two values exchanged between rows are still reported; it rejects duplicate labels, unsupported lines and unbalanced `$`, normalises typographic variants such as minus signs and micro symbols, and exits 0 (same), 1 (differences) or 2 (cannot compare). It never extracts text automatically from a PDF: verify transcription completeness, complex units, uncertainty and equation syntax in the source, log and rendered PDF. See [references/numeric-fidelity.md](references/numeric-fidelity.md).

Apply the smallest justified repair. Read [references/repair-guide.md](references/repair-guide.md) for relevant error families, mathematics, table and bibliography checks. Keep the supplied template and bibliography backend. Never change the document class, scientific value or equation meaning just to compile. Mark missing facts visibly as unresolved when a partial manuscript is useful, and enumerate them in the JSON. Avoid silent placeholders or fabricated references.

## Build loop

Before selecting an engine, record an inventory with `latex_audit.py capabilities --directory /app/work/capabilities`. An installed executable is not a tested environment. If useful, add `--smoke --engines pdflatex xelatex` for bounded minimal builds with Tectonic fetching disabled in a new directory. `minimal_compile_passed` covers only the tiny Latin document; it says nothing about the actual template, CJK fonts, long tables or bibliography. Read [references/environment-coverage.md](references/environment-coverage.md) when those features occur. Never copy local development coverage into the case report as if it ran in the case environment.

Use the specified engine even if another would be easier. Otherwise select from actual magic comments/template documentation; Unicode font packages usually require XeLaTeX/LuaLaTeX. The script's `auto` makes a conservative suggestion and fails rather than silently changing an explicitly required engine.

```sh
python3 /skills/weekly-skill/scripts/latex_audit.py build \
  --project /app/output/source --main main.tex --engine auto \
  --build /app/work/build-01 --report /app/output/build-report.json
```

Use a new, empty build directory for each repair. The tool disables shell escape, uses latexmk if available, otherwise runs bounded engine and bibliography passes until auxiliary files stabilize. It saves every command, exit status, elapsed time, log, dependency hashes and tool versions. Add `\listfiles` to the working preamble when appropriate to capture package versions; record this diagnostic edit. Tectonic is supported only when explicitly selected (or the sole available engine in auto); it defaults to cached resources. Use `--allow-fetch` only when permitted. It does not replace a required TeX Live distribution or unavailable biber. Other build systems (makeindex, glossaries, custom template hooks) require declared, reviewed commands and separate evidence; do not claim support from the basic loop.

Read **all classified diagnostics and the complete relevant log context**. Fix the earliest causal error, then rebuild to expose remaining independent errors. Limit repair attempts to three targeted rounds before saving an honest partial result; do not waste the case budget on blind recompilation. Missing class/package/font is an environment or material blocker, not permission to substitute a template. Record missing filenames, tool versions, attempted commands and the required remedy.

If a required font family is unavailable and the task explicitly permits substitution, a missing bold/italic face can fail a long table even though regular text compiles. Use `scripts/family.py` to probe four actual faces in clean Tectonic directories, then insert the returned declarations into the working copy only and verify `pdffonts` plus rendered headings. A probe that embeds four faces does not prove every requested glyph is covered; disclose the installed fonts and never distribute system font files or silently replace a mandated font. See [references/font-substitution.md](references/font-substitution.md).

`compiled` means syntactic compilation and reference checks passed, **not** scientific/layout success. `needs_review` retains a PDF but includes unresolved references, duplicate labels, missing glyphs, overflow, or convergence problems. `failed` is an executed unsuccessful build; `blocked` is a missing prerequisite. Never present a stale PDF as current success.

## Final inspection and delivery

1. Copy the current PDF and build evidence to `/app/output/`. Use `pdftoppm -png -r 120` (or the declared renderer) and inspect the rendered pages, particularly changed equations, wide/long tables, captions, reference list, headings and page boundaries. Inspect every page for a short manuscript; for long manuscripts record exactly which pages were inspected and mark the rest unverified. Also run `pdftotext -layout` if available to check missing values and `??`; text extraction cannot verify visual layout.
2. Compare to supplied originals by **content and location**: equations term by term; table numbers with row/column/unit; figure image/hash, crop, label and caption; citations against supplied `.bib` and actual referenced claims. Record legitimate template reflow. Do not optimize pixel similarity or draw replacement research figures from invented data. If no original figure is supplied, report comparison as unavailable rather than generating one.
3. Check all requested changes and template-required fields individually. Missing characters, unresolved citations/refs, duplicate labels, clipped tables and unsupported scientific edits preclude full success. Underfull boxes require visual judgement, not automatic failure. Keep honest exceptions in the result.
4. Generate an exact text diff and numeric-change review against the input project:

```sh
python3 /skills/weekly-skill/scripts/latex_audit.py diff \
  --before /input/project --after /app/output/source \
  --out /app/output/change-record.json --patch /app/output/changes.diff
```

The numeric inventory flags candidates; it cannot prove semantic equivalence or distinguish a physical value from an equation number. Review each changed fact using the source map. The script reports added/deleted files and hash changes, including non-text figures; it does not compare unrelated template assets as if they were scientific facts.
5. Preserve editable `.tex`, bibliography, custom template and figures with valid relative paths. When Tectonic's `--makefile-rules deps.mk` recorded actual inputs, record it in a **disposable copy without `--outdir`** (Tectonic 0.17 can record `OUTDIR/<relative-input>` for `\input` when `--outdir` is used, even though the file was read from the project), inspect it, then run `python3 scripts/inputs.py <project> <new-delivery-dir>` to copy only those inputs and write `delivery-manifest.json` inside the new directory. `--deps-file` may point elsewhere only after verifying its paths resolve to real project inputs. External installed fonts must not be redistributed; pass `--omit-prefix` for an explicit system-font directory and disclose that environment dependency in `BUILD.md` and the manifest. The helper fails closed rather than silently dropping a dependency. Include a `BUILD.md` with actual engine/distribution and package/font versions or hashes, exact command/cwd, pass count and remaining assumptions. Rebuild from a fresh directory (ideally only the delivered files) and compare PDF text/page count; byte identity may differ due to timestamps/font metadata. Do not claim byte reproducibility without testing it. See [references/dependency-delivery.md](references/dependency-delivery.md).
6. Finish `result.json`, retaining **all original output_contract fields and case_id**, with actual artifact paths, honest status, source mapping, change records, uncertainty, unmet requirements and evidence locations. Validate JSON syntax and verify that every referenced artifact exists. If the contract does not define these fields, add `status`, `artifacts`, `sources`, `changes`, `uncertainty`, `checks`, `build`. A source cited in prose must also be locatable in the ledger.

Save useful artifacts even if compilation is blocked. Distinguish `not_run` from `failed`, and manual review from automated checks. No benchmark scores or official-case outcomes are asserted by this skill; platform evaluation supplies those independently.

## Reproducible delivery helpers

The helper scripts are optional, standard-library-only tools; the core build and audit workflow still works without them. `family.py` (font substitution), `inputs.py` (recorded-input delivery) and `quantities.py` (row-anchored numeric comparison) are documented with exact boundaries in [references/font-substitution.md](references/font-substitution.md), [references/dependency-delivery.md](references/dependency-delivery.md) and [references/numeric-fidelity.md](references/numeric-fidelity.md). Their tests and a runnable synthetic example are described in [references/usage.md](references/usage.md) and [examples/minimal-example.md](examples/minimal-example.md). A passing helper check is evidence for that specific check, not proof of template compliance, scientific correctness or overall runtime success.

## Check the delivered interface

Before returning, run the read-only delivery checker against the actual input and output:

```sh
python3 /skills/weekly-skill/scripts/delivery_check.py \
  --case /input/case.json --result /app/output/result.json \
  --output-root /app/output --artifact source/main.tex \
  --report /app/output/delivery-check.json
```

Replace the example artifact with actual paths; repeat `--artifact` for editable sources, PDF, source map and build instructions. The checker also verifies `artifacts` entries containing `path`. It checks original case identity, required fields and basic JSON Schema types when the contract uses `type`/`properties`/`required`, plus nonempty artifact files within output. It does not reinterpret a descriptive contract as a schema: follow that contract manually and record the checker's `needs_manual_review` limitations. Unsupported schema keywords are explicitly unverified. A successful structural check never proves scientific correctness, PDF validity, template compliance or visual quality.

For partial builds, retain the editable project and available diagnostic/PDF evidence, identify unfinished bibliography or rendering, and honor the task's status vocabulary. Source changes during compilation invalidate a successful build: inspect the change and rebuild cleanly before delivering success.
