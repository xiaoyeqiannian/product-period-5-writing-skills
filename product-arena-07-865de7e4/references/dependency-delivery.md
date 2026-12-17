# Deliver exactly the inputs the compiler recorded

A literal scan of `\input` and `\includegraphics` can choose the wrong file when a project has several candidate directories, `\input@path`, `\graphicspath`, symlinks or macro-generated paths. When Tectonic is used with `--makefile-rules deps.mk`, the generated Makefile records the files the compiler actually read. That recording is the authority for delivery, not a filename guess.

## Use

Inspect `deps.mk` first. It may contain backslash-newline continuations and multiple targets before the colon; the prerequisites after the colon are the recorded inputs. Then create a **new** delivery directory and run from the skill directory:

```sh
python3 scripts/inputs.py <project-with-deps.mk> <new-delivery-dir>
# If the Makefile is elsewhere, only after verifying its paths:
python3 scripts/inputs.py <project> <new-delivery-dir> --deps-file <verified/recorded.mk>
# Do not redistribute installed system fonts; omit their directory explicitly:
python3 scripts/inputs.py <project> <new-delivery-dir> \
  --omit-prefix /System/Library/Fonts --omit-prefix /Library/Fonts
```

**Record the dependency file without `--outdir`.** In local Tectonic 0.17.0 testing, `tectonic --outdir OUT --makefile-rules OUT/dependencies.d ./main.tex` recorded `OUT/part.tex` for a `\input{part}` that was actually read from the project root; with no `--outdir`, it recorded `part.tex` correctly. Because `inputs.py` checks that recorded inputs are real files under the project, the bad path fails closed. To get an authoritative file, copy the project to a disposable source directory, run Tectonic there without `--outdir` and with `--makefile-rules deps.mk`, inspect it, and deliver from the real project root. The audit build's `dependencies.d` is produced with `--outdir`, so treat it as untrusted unless every path is verified; the build log and literal inspection remain useful evidence.

The helper copies each recorded input with its project-relative path, verifies the copied SHA-256, and writes `delivery-manifest.json` **inside the new directory**. It never writes a manifest into the source project. It accepts an existing empty destination but refuses a non-empty one, refuses a project input named `delivery-manifest.json`, normalises absolute project paths to relative delivery paths, rejects paths that resolve outside the project (unless explicitly omitted by `--omit-prefix`), and fails closed on unsupported escaped/ambiguous Makefile syntax or missing inputs. Each omitted path is listed under `omitted_inputs` in the manifest. An input that the compiler read is never silently dropped: omissions require an explicit prefix and disclosure.

Tectonic writes each prerequisite on its own continuation line, so the parser splits on `\` + newline and preserves spaces inside a path (an installed font path can contain spaces). A file without `:`, a multi-rule/malformed entry, an unsupported escaped-space syntax, a directory input or an empty recorded input list is an error requiring manual review. The parser does not implement a general Make grammar: if a recorder emits several prerequisites on one physical line, verify and handle it manually rather than guessing where a filename with spaces begins or ends.

## After delivery

1. Check the manifest against your inspection/source map, including figures, bibliographies, classes, styles and any generated input the compiler actually read.
2. Rebuild from a clean directory containing only the delivered files (plus an empty build output directory). The build may regenerate its own `deps.mk`; do not require the original generated file in the delivery.
3. Compare the rebuilt PDF's page count, extracted text and — if you claim it — byte hash with the original. Page pixels or text may be identical while the PDF bytes differ due to timestamps or metadata; state only what was tested.
4. For other engines or build systems, use recorder/`-recorder`/build logs or the project's declared build system and record the exact method. The helper is not a general Makefile parser.

Local synthetic evidence showed two search-order variants (AB and BA) selecting different same-named chapter and figure files, delivering only the actually used ones, and rebuilding to byte-identical PDFs in that environment. It also showed the earlier raw-Tectonic manifest could differ in target ordering; ordering alone is not evidence of a missing input. Cross-machine and global-path cases remain unverified.
