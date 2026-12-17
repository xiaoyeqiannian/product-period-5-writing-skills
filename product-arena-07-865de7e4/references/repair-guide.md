# Targeted LaTeX repair guide

Use only the applicable rows. Read the actual command definition, template and log before editing.

| Symptom | Inspect first | Smallest justified response | Verification |
|---|---|---|---|
| Missing `.cls`/`.sty`/image | Literal path, case, `graphicspath`, included directory, `kpsewhich` | Restore supplied asset or correct documented path; record absent dependency | New clean build and asset hash |
| Undefined control sequence | File/line plus preceding command, typo, package or template definition | Correct typo or load the required compatible package; do not define a dummy macro | Inspect mathematical/text meaning and PDF |
| Option clash | Class options and earlier package load, `.log` file list | Consolidate options before first load or use documented class interface | Verify all dependent features |
| Missing `$`, runaway argument, extra `}` | Preceding lines, unmatched delimiters, percent comments | Repair structure, preserve subscripts and scientific expressions | Compile, compare complete expression |
| Extra alignment tab | Actual tabular column specification and `multicolumn` span, literal ampersands | Escape prose `&` or restore intended cells; never discard a data column | Check row/cell matrix against source |
| Unicode/font failure | Required engine, font availability via `fc-match`, actual font metadata, first failed face in log | Use specified compatible engine/font; when substitution is explicitly permitted, probe a complete family (`scripts/family.py`) and insert only into the working copy; unsupported substitutions need disclosure | Missing-character log + `pdffonts` + rendered glyph check |
| Undefined citation | Key spelling/case, `.bib` presence, BibTeX vs biblatex backend | Correct known key; run required backend; missing entries remain unresolved | Final log and bibliography content |
| Undefined/duplicate reference | `label` positions, included files, repeated IDs | Place figure/table label after caption, disambiguate intentional distinct objects and update uses | Clean build through convergence, inspect resolved numbers |
| Overfull box | Exact line/page/float, column widths and longest unbreakable segment | Reflow text, wrap text columns, use justified line breaks, split table when allowed | Render the page and inspect neighboring floats |
| No pages / empty PDF | `end{document}`, conditionals, empty content, fatal output-driver error | Restore actual requested content; never accept only return code 0 | Nonempty PDF and readable pages |

## Scientific invariants

For equations preserve operator, sign, domain, indices, tensor/vector convention, units and boundary conditions. Use `align` for related equations, `aligned` inside one numbered equation for a single multi-line result, and `split` only where appropriate. Avoid `$$`, manual numbering or `eqnarray` changes without checking references. `\text{}` handles words in math; operators such as `\log` and units should be upright according to the supplied convention. Do not change `v` to Greek nu, `l` to one, or a minus to a dash based only on OCR. Theorem/proof environments must agree with the template and numbering scheme.

For tables, first recover the full data matrix, units and footnotes. `tabularx` suits text wrapping to a fixed width; `longtable` supports multi-page tables in compatible one-column layouts and is not placed inside a floating `table`. It is not a universal two-column solution. Preserve decimal precision and significant figures. Package versions matter (`siunitx` option syntax can change). Do not rely on `resizebox` or tiny fonts to hide unreadable overflow. Only rotate, split or span columns if the target template allows it. Check repeating headers and last-page footnotes.

For figures, keep supplied image data. Check aspect ratio, vector quality, image bounding box, legends, axis units and caption. Every figure must be referenced and numbered as required. A new figure needs actual source data and documented transformation; no synthetic scientific substitute.

For bibliography, do not mix natbib and biblatex without documented template support. Follow the original `.bst` or biblatex style, sorting and backend. BibTeX sequence is engine → bibtex → engine → engine (more if auxiliary state changes); biblatex commonly uses biber. A `.bbl` can be intentional when the original `.bib` is unavailable; preserve it and disclose limits. Citation key existence is not evidence that a claim is supported. Missing metadata remains missing.

For changed numbers, couple source location, row/column identity, value, sign, precision, exponent and unit; compare independent transcriptions with `scripts/quantities.py`, then confirm the rendered PDF (see [numeric-fidelity.md](numeric-fidelity.md)). For Tectonic projects, deliver the compiler-recorded inputs (`scripts/inputs.py`) and rebuild from the delivered copy (see [dependency-delivery.md](dependency-delivery.md)).

## Evidence and scope

Record one repair as `{file, line_before, line_after, before, after, reason, source_locator, verification}`; group linked reference renames. Preserve the original source hash and final hash. A successfully compiled placeholder is still incomplete. A PDF that looks right may still have missing citations, scientific changes or incompatible template metadata.

Prefer installed documentation matching the environment (`texdoc`, package headers, class comments) before looking up a different release. Authoritative reference entrypoints:

- LaTeX project documentation: https://www.latex-project.org/help/documentation/
- latexmk and manual: https://ctan.org/pkg/latexmk
- amsmath: https://ctan.org/pkg/amsmath
- biblatex / biber: https://ctan.org/pkg/biblatex and https://ctan.org/pkg/biber
- longtable / tabularx: https://ctan.org/pkg/longtable and https://ctan.org/pkg/tabularx

These are tool documentation, not scientific sources for the manuscript.
