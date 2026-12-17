# Interface, installation and synthetic example

Version 3.0.0. Skill resources are original text/code for this challenge, reusable under the included MIT license. No third-party template or manuscript is bundled. Copy the submission directory to the agent skill directory; Harbor installs it at `/skills/weekly-skill`. No API key, network service, personal path or Python package is required.

Python 3.9+ runs `scripts/latex_audit.py`. Builds need the actual requested TeX distribution and engine (`pdflatex`, `xelatex`, or `lualatex`), usually latexmk, and the document's bibliography backend (`bibtex` or `biber`). Poppler supplies `pdftoppm`/`pdftotext`; fontconfig can report fonts. Honor versions pinned in `environment/resources.yaml`. Discover existing tools first; do not silently install/upgrade them. On an independently managed Debian environment, a typical administrator installation is `texlive-latex-base texlive-latex-extra texlive-xetex latexmk biber poppler-utils`; this is illustrative, not a pinned environment or a command to run inside evaluation.

## Commands

- `inspect --project DIR [--main FILE] --out FILE`: JSON inventory, candidate main files, package/class/font names, literal dependencies, label/citation hints and source hashes. If multiple mains exist, it reports ambiguity; select explicitly after inspecting the task.
- `build --project DIR --main FILE --engine auto|pdflatex|xelatex|lualatex|tectonic --build EMPTY_DIR --report FILE [--timeout 180] [--max-passes 6] [--no-latexmk] [--allow-fetch]`: real bounded build with raw logs, PDF, commands, environment and status. Exit 0 only for `compiled`, 2 for `needs_review`, 1 for `failed`, 3 for `blocked`. Report and evidence remain available on nonzero exit. Timeout is the overall command budget, including bibliography passes. Builds use a fresh directory, avoiding stale-PDF false positives. `--no-latexmk` exercises the fallback. A compiler must be on PATH; PATH is not modified by the skill.
- `diff --before DIR --after DIR --out FILE --patch FILE`: exact file/hash inventory and unified diffs for editable text, plus numeric-token changes for manual review. Binary changes are listed by hash. The numeric tokens are heuristics, not scientific validation.
- `family.py ENGINE PROBE_ROOT --families-json '[[four PostScript names], ...]' [--allow-substitution]`: optional probe for a complete font family when substitution is explicitly permitted; see [font-substitution.md](font-substitution.md). It only probes and returns declarations.
- `inputs.py ROOT DEST [--deps-file FILE] [--omit-prefix DIR]`: copy the inputs recorded by Tectonic `--makefile-rules deps.mk` (record it without `--outdir` in a disposable copy when possible; default `ROOT/deps.mk`) into a new/empty destination and write `delivery-manifest.json` there; fails closed on escaped/ambiguous paths and lists explicitly omitted external paths; see [dependency-delivery.md](dependency-delivery.md).
- `quantities.py ORIGINAL.txt DRAFT.txt`: row-anchored comparison of independently transcribed quantities (sign, value, exponent, unit); exit 0 same, 1 differences, 2 cannot compare; see [numeric-fidelity.md](numeric-fidelity.md).

The build report is evidence, not the final case JSON. Populate the case's own output contract separately. PDF rendering is intentionally explicit so the agent actually inspects page images instead of claiming a script did visual review.

## Optional evidence helpers (version 3)

`family.py`, `inputs.py` and `quantities.py` are smaller, separately testable helpers. They do not replace the build loop, visual inspection or the case contract. Each has a narrow documented input grammar and fails closed instead of guessing; read its reference page before use. Standard-library tests can be run without a TeX installation:

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

A larger runnable synthetic example and illustrative outputs are in [examples/minimal-example.md](../examples/minimal-example.md). Real PDF checks still require an actual TeX engine; the synthetic fixtures do not assert platform-case performance.

## Minimal example (synthetic; not a formal case or answer)

Create `/app/work/demo/main.tex`:

```tex
\documentclass{article}
\usepackage{amsmath,booktabs}
\title{Synthetic build demonstration}
\author{Example Author}
\date{}
\begin{document}
\maketitle
For this invented illustration, let $a=2$ and $b=3$.
Equation~\eqref{eq:sum} gives their sum.
\begin{equation}\label{eq:sum}
  s = a+b = 5 .
\end{equation}
\begin{table}[ht]
\centering
\begin{tabular}{lr}\toprule
Symbol & Value\\\midrule
$a$ & 2\\ $b$ & 3\\ $s$ & 5\\\bottomrule
\end{tabular}
\caption{Invented numbers for interface demonstration.}\label{tab:demo}
\end{table}
\end{document}
```

```sh
python3 /skills/weekly-skill/scripts/latex_audit.py inspect --project /app/work/demo --main main.tex --out /app/work/demo-inspection.json
python3 /skills/weekly-skill/scripts/latex_audit.py build --project /app/work/demo --main main.tex --engine pdflatex --build /app/work/demo-build --report /app/work/demo-build.json
pdftoppm -png -r 120 /app/work/demo-build/main.pdf /app/work/demo-page
```

Illustrative output only: a successful build report has `status: compiled`, a real PDF path, command records, and no critical diagnostics. If pdflatex is absent, the actual status is `blocked`; do not copy the illustrative status as a result. Inspect the generated page and confirm the displayed sum and table values before marking the demonstration reviewed.

## Known limits and maintenance

The inspector does not expand TeX macros, execute conditionals, resolve arbitrary import/subfile rules or fully parse BibTeX. Its hints require source/log confirmation. No automatic scientific repair is performed. The manual build loop supports ordinary BibTeX/biber projects, not arbitrary external generators, minted shell execution, makeindex/glossaries, every legacy DVI toolchain or publisher scripts. Such requirements need a compatible declared environment and an explicit build record. Missing tool, network cache, font or class is reported rather than replaced.

The optional helpers have additional explicit limits: `family.py` validates four faces in a minimal Tectonic specimen and cannot prove glyph coverage of the full manuscript; `inputs.py` reads Tectonic Makefile-rule syntax and does not implement a general Make parser or non-Tectonic dependency recording; `quantities.py` parses one labelled quantity per line and checks transcribed text, not automatic PDF extraction, uncertainty notation, ranges or TeX math-mode correctness. No helper should be cited as proof that the platform's fixed cases passed.

Keep each fix tied to the source and an observed failure. Re-test new engine/backend or package behavior on a synthetic project before expanding supported claims. Platform cases and comparison scores are never embedded in the skill.


### Delivery interface check (version 2)

`delivery_check.py` is a standard-library, read-only JSON/artifact checker. Exit 0 means supported structural checks passed; exit 1 means invalid delivery; exit 2 means explicit manual checks remain. `--case`, `--result`, `--output-root` and `--report` are required; repeat `--artifact` to identify paths required by a descriptive contract. It does not create or repair result fields. It supports JSON Schema type/required/properties/items/enum/additionalProperties; other keywords are reported, not silently accepted. Artifacts use paths relative to output or absolute paths inside output. No source URLs or prose are guessed as filesystem paths. Keep schema descriptions and task instructions as the authority.
