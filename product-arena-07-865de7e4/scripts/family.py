"""Probe four real font faces in a clean Tectonic build.

Only use this when the task explicitly permits font substitution and the
required font family is unavailable. The helper never edits the manuscript;
it returns declarations that the caller must insert into a working copy and
then verify with pdffonts and rendered pages.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def declarations(names):
    """Return TU-family declarations for regular, italic, bold, bold-italic."""
    if len(names) != 4:
        raise ValueError("Expected four PostScript names")
    code = (
        r"\DeclareFontFamily{TU}{proofroman}{}"
        r"\renewcommand{\rmdefault}{proofroman}" + "\n"
    )
    code += "\n".join(
        r'\DeclareFontShape{TU}{proofroman}{%s}{%s}{<->"%s"}{}' % (shape, series, name)
        for shape, series, name in (
            ("m", "n", names[0]),
            ("m", "it", names[1]),
            ("b", "n", names[2]),
            ("bx", "n", names[2]),
            ("b", "it", names[3]),
            ("bx", "it", names[3]),
        )
    )
    return code + r"\normalfont"


def build(engine, folder, source):
    folder = Path(folder)
    if folder.exists():
        raise ValueError("Probe directory must be new: " + str(folder))
    if shutil.which(engine) is None and not Path(engine).is_file():
        raise FileNotFoundError("TeX engine not found: " + str(engine))
    folder.mkdir(parents=True)
    (folder / "sample.tex").write_text(source, encoding="utf-8")
    try:
        process = subprocess.run(
            [engine, "-C", "--untrusted", "--keep-logs", "sample.tex"],
            cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=25, check=False,
        )
    except subprocess.TimeoutExpired:
        (folder / "console.txt").write_text("timeout after 25 s\n", encoding="utf-8")
        return False
    (folder / "console.txt").write_bytes(process.stdout)
    if process.returncode:
        return False
    fonts = subprocess.check_output(["pdffonts", "sample.pdf"], cwd=folder, text=True)
    (folder / "fonts.txt").write_text(fonts, encoding="utf-8")
    log = (folder / "sample.log").read_text(encoding="utf-8", errors="replace")
    return not re.search(r"warning|missing character|overfull|rerun to get", log, re.I)


def select(engine, root, allowed, families):
    """Return verified declarations for the first complete family, else raise."""
    if not allowed:
        return ""
    root = Path(root)
    if not root.exists():
        root.mkdir(parents=True)
    for index, names in enumerate(families):
        if len(names) != 4 or len(set(names)) != 4:
            raise ValueError("Need four distinct faces: %r" % (names,))
        if any(not re.fullmatch(r"[A-Za-z0-9 -]+", name) for name in names):
            raise ValueError("Unsupported PostScript name: %r" % (names,))
        folder = root / ("probe%d" % index)
        code = declarations(names)
        sample = (
            r"\documentclass{article}" + "\n" + code + "\n"
            r"\begin{document}Normal \textit{Italic} \textbf{Bold \textit{Both}}\end{document}"
        )
        if not build(engine, folder, sample):
            continue
        lines = (folder / "fonts.txt").read_text(encoding="utf-8").splitlines()[2:]
        rows = [row.split() for row in lines if row.split()]
        verified = all(
            any(len(row) >= 6 and row[0].split("+")[-1] == name and row[-5] == "yes" for row in rows)
            for name in names
        )
        if verified:
            return code
    raise RuntimeError("No verified complete font family among the supplied candidates")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", help="Path or name of the Tectonic executable")
    parser.add_argument("probe_root", help="New or empty directory for probe builds")
    parser.add_argument("--families-json", required=True,
                        help="JSON list of candidate families, each four PostScript names")
    parser.add_argument("--allow-substitution", action="store_true",
                        help="Confirm the task explicitly allows font substitution")
    args = parser.parse_args(argv)
    try:
        families = json.loads(args.families_json)
        if not isinstance(families, list) or not families:
            raise ValueError("families-json must be a non-empty list")
        print(select(args.engine, args.probe_root, args.allow_substitution, families))
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print("family.py: " + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
