# Row-anchored numeric fidelity review

Use this check when a task changes numbers, units, signs, exponents or table rows. It is a small, transparent companion to the build loop; it does not claim to extract numbers from an arbitrary PDF or TeX file.

## Method

1. From the **original** source (TeX, table, PDF text page or supplied data), transcribe the quantities to `original.txt`; from the **draft** or delivered source, independently transcribe them to `draft.txt`. Do not copy one transcription into the other; independent transcription is what makes the comparison meaningful.
2. Use one unique anchor per line. The anchor is a stable row/column identity or sentence label, not a value: for example `S041 & 1681`, `Control mass = 1.20 mg`, `Dose = -2.5e-3 mL`. A label may not contain `&` or `=` because those separate label and quantity.
3. Run from the skill directory:

   ```sh
   python3 scripts/quantities.py original.txt draft.txt
   ```

   Exit status is 0 when all anchors and fields match, 1 when differences are reported, and 2 when a file is missing or an input cannot be compared. The JSON list on stdout names each differing anchor, both line numbers, the original and draft field values, and the differing field names (`sign`, `value`, `exponent`, `unit`).

## What is actually compared

Each line must contain a label followed by `&` or `=`, then one optional sign, decimal value, optional `e`/`E` exponent and optional unit made of letters/`%`/micro symbols. A trailing TeX row separator `\\` is accepted. The parser is intentionally narrow: one quantity per line, no ranges, fractions, uncertainties, comma-separated values or macro expressions. Unsupported lines stop with exit 2 so a human can handle them rather than being silently skipped.

Comparison is by anchor, so two values exchanged between two rows are reported even though the multiset of numbers is unchanged. Duplicate anchors and an empty transcription are errors. A line with an odd number of unescaped `$` is rejected rather than compared as if its math delimiters were balanced; this checks the transcription only, not whether the TeX source wraps the quantity in the intended math mode.

Typographic equivalents are folded for comparison only: U+2212 minus becomes `-`, and value/exponent/unit fields are NFKC-normalised (so micro sign and Greek mu compare equal). Case is preserved, so `mg` and `Mg` differ. The printed original/draft fields are the normalised compared values, not raw file text; inspect the source lines when a difference is reported.

## Required manual checks after the comparator

- Confirm that every changed quantity was transcribed and that no row, footnote, caption or inline sentence was missed.
- Check uncertainty, precision, units with superscripts or non-letters, ranges, derived expressions and equation syntax against the actual source, log and rendered PDF.
- In the PDF, verify the surrounding sentence/row position, page, table continuation and symbol rendering. Text extraction can miss glyphs or layout; an image check is still required.
- A field difference is a prompt for review, not automatically a scientific error: typography, case conventions and transcription choices still need judgement.

The archived synthetic evidence for this helper covered same/reordered rows (no differences), swapped values, a unit change, a sign change, an exponent change, duplicate labels and a real PDF swap across a page boundary. Those checks do not prove coverage of arbitrary manuscripts or the platform's fixed cases.
