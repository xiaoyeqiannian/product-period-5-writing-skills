# Optional font substitution probe

Use this helper only when **all** of the following hold:

- the task or template explicitly permits font substitution;
- the specified font family cannot be used in the available engine/environment;
- the failure is an actual missing face (for example a `TU/lmr/bx/n/10` load failure) confirmed in the build log, not a guessed cause; and
- the working copy can be changed without altering the required template or scientific content.

Never replace a font that the template or task mandates, never redistribute system font files, and never claim that a successful probe proves glyph coverage for every requested character.

## Probe

`scripts/family.py` builds a tiny four-face specimen (`Normal`, `Italic`, `Bold`, `Bold Italic`) in new probe directories, checks `pdffonts` for embedded PostScript names, and rejects logs with warnings, missing characters, overfull boxes or rerun requests. From the skill directory, pass a JSON list of candidate families (each four distinct PostScript names in regular, italic, bold, bold-italic order):

```sh
python3 scripts/family.py /path/to/tectonic /app/work/font-probe \
  --allow-substitution \
  --families-json '[["TimesNewRomanPSMT","TimesNewRomanPS-ItalicMT","TimesNewRomanPS-BoldMT","TimesNewRomanPS-BoldItalicMT"]]'
```

The same operation is available as `family.select(engine, probe_root, allowed, families)` in Python. The helper only probes; it does not edit the manuscript. On success it prints TU family declarations. Insert them into the **working copy** preamble only, before `\begin{document}`, and record the edit in the change/source map.

## Verify before relying on it

1. Rebuild the full document in a fresh directory with the inserted declarations.
2. Run `pdffonts` on the real PDF and confirm which faces are embedded; the specimen embedding four faces does not mean the full manuscript uses all four.
3. Render and inspect the affected pages, especially bold headings and repeated long-table headers on every page.
4. Check the log for remaining missing characters, warnings, rerun requests and overflow.
5. Disclose the installed font names, that substitution was permitted, and any characters/pages not visually verified.

The bundled helper tests cover the declaration builder and probe rejection logic without a TeX engine. Real-engine evidence from this work is limited to a synthetic long table on one machine: substitution restored a complete family and bold headers, while denying substitution reproduced the missing-face failure. That is local evidence, not a guarantee for another template, engine or font release.
