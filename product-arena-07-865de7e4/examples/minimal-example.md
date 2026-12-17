# Minimal synthetic example (illustrative, not a formal case)

This example shows the whole interface on invented material. It is not a platform case, a benchmark answer or evidence that a particular environment has TeX installed. Replace paths with the actual `/input` and `/app` locations and follow the real `output_contract`.

## Invented input

`/input/case.json` contains an invented contract such as:

```json
{
  "case_id": "synthetic-demo-001",
  "output_contract": {
    "required": ["case_id", "status", "artifacts"],
    "properties": {
      "case_id": {"type": "string"},
      "status": {"type": "string"},
      "artifacts": {"type": "array"}
    }
  }
}
```

`/app/work/demo/main.tex` contains a synthetic two-row table and one label:

```tex
\documentclass{article}
\usepackage{booktabs}
\begin{document}
\begin{table}[ht]\centering
\begin{tabular}{lr}\toprule
Sample & Value\\\midrule
S01 & 2\\
S02 & 3\\\bottomrule
\end{tabular}
\caption{Invented values for interface demonstration.}\label{tab:demo}
\end{table}
The sum is 5; see Table~\ref{tab:demo}.
\end{document}
```

`/app/work/demo/deps.mk` (produced by `tectonic --makefile-rules deps.mk main.tex`) records `sample.log sample.pdf : main.tex`.

## Commands

```sh
python3 /skills/weekly-skill/scripts/latex_audit.py inspect \
  --project /app/work/demo --main main.tex --out /app/work/demo-inspection.json
python3 /skills/weekly-skill/scripts/latex_audit.py build \
  --project /app/work/demo --main main.tex --engine tectonic \
  --build /app/work/demo-build --report /app/output/build-report.json
printf 'S01 = 2\nS02 = 3\n'  > /app/work/original.txt
printf 'S01 = 2\nS02 = 4\n'  > /app/work/draft.txt
python3 /skills/weekly-skill/scripts/quantities.py /app/work/original.txt /app/work/draft.txt
python3 /skills/weekly-skill/scripts/inputs.py /app/work/demo /app/output/source
```

Illustrative output for the quantity command (exit 1; `value` differs only at `S02`):

```json
[
  {
    "anchor": "S02",
    "source_line": 2,
    "draft_line": 2,
    "original": {"sign": "", "value": "3", "exponent": null, "unit": null},
    "draft": {"sign": "", "value": "4", "exponent": null, "unit": null},
    "fields": ["value"]
  }
]
```

Illustrative `inputs.py` output/`delivery-manifest.json`:

```json
{
  "main.tex": "<sha256 of the invented main.tex>"
}
```

The manifest file also records `schema`, `generated_by`, `recorded_in` and a `files` object. After the human fixes `S02`, rebuild from `/app/output/source` in a fresh directory and compare the PDF page count and extracted text. Fill `/app/output/result.json` with the real case contract, artifact paths, build evidence and limitations, then run `delivery_check.py` as shown in `references/usage.md`.

If the TeX engine is absent, the real build status is `blocked`; do not copy an illustrative `compiled` status. If the invented contract is missing fields, report that condition rather than guessing a schema. This example deliberately omits a rendered page: inspect the real output before claiming visual verification.
