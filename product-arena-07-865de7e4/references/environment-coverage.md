# Match the build environment to the actual manuscript

Keep engine selection, package availability, and successful project compilation as separate facts. Follow a required engine/template first. fontspec needs XeLaTeX or LuaLaTeX; verify the actual named font, including CJK glyph coverage, rather than changing it silently. If a required tool is absent, report its name and blocked checks. An available alternative is a suggestion requiring compatibility review, not evidence that the original works.

A missing bold or italic face can stop a document at the first use of that face even when regular text compiles. Distinguish the font-loading root cause from the first source line that triggers it. If substitution is explicitly permitted, probe a complete family with `scripts/family.py` and verify `pdffonts` plus the rendered pages (see [font-substitution.md](font-substitution.md)); otherwise report the missing face and required remedy.

For a Chinese manuscript, build actual Chinese text with its specified CJK package/font; inspect rendered characters and missing-glyph diagnostics. A Latin smoke cannot establish Chinese support.

For a long table, preserve data/units and check all page transitions, repeated header, and final row. A longtable spanning two pages is distinct from a wide table: inspect left/right boundaries, column headings and readable text size separately. Do not squeeze scientific tables into unreadability to remove overflow.

For bibliography, retain the declared backend. Record the actual BibTeX or biber invocation, then subsequent engine passes and final resolved citation/reference diagnostics. Merely locating biber, a successful first engine pass, or a pre-existing .bbl does not verify the backend. Build from clean outputs, preserve supplied authoritative bibliography entries, and compare scientific values against the input.

Render pages with the available renderer; inspect Chinese text, table boundaries/page breaks and bibliography. Save which pages were actually seen and any remaining problems. No renderer or no visual review means unverified layout, even when compilation succeeds.

Coverage evidence should distinguish unavailable, not tested, unsuccessful real build, successful minimal smoke, and successful feature/project build. Mock unit tests verify control flow only and must be listed separately from real engine coverage.

For delivery reproducibility, distinguish files found by a literal source scan from inputs the compiler actually recorded. When Tectonic `--makefile-rules deps.mk` is available, inspect and deliver that recorded input set (see [dependency-delivery.md](dependency-delivery.md)), then rebuild from the delivered copy. A successful build in the original directory does not prove that every required input was delivered.
