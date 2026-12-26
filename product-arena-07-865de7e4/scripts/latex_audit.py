#!/usr/bin/env python3
"""Bounded LaTeX inspection/build evidence. Python 3.9+, standard library only."""
import argparse
import collections
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

VERSION = "2.0.0"
TEXT_SUFFIXES = {".tex", ".bib", ".cls", ".sty", ".bst", ".cfg", ".def", ".md", ".txt"}
SKIP = {".git", "__pycache__", ".venv", "node_modules"}
ENGINES = ("pdflatex", "xelatex", "lualatex", "tectonic")


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def read(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def inside(root, name):
    path = (root / name).resolve()
    if path != root and root not in path.parents:
        raise ValueError("path outside project: " + str(name))
    return path


def inventory(root):
    result = {}
    for path in sorted(root.rglob("*")):
        if any(p in SKIP for p in path.relative_to(root).parts):
            continue
        if path.is_symlink():
            raise ValueError("symlink needs explicit review: " + str(path))
        if path.is_file():
            result[path.relative_to(root).as_posix()] = {"sha256": sha(path), "bytes": path.stat().st_size}
    return result


def mask_tex(text):
    """Preserve offsets/newlines while removing comments and common literal blocks."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group())
    text = re.sub(r"\\begin\{(verbatim\*?|Verbatim|lstlisting|minted)\}.*?\\end\{\1\}", blank, text, flags=re.S)
    text = re.sub(r"\\verb\*?([^\w\s]).*?\1", blank, text)
    lines = []
    for line in text.splitlines(keepends=True):
        for pos, char in enumerate(line):
            if char == "%":
                backslashes, k = 0, pos - 1
                while k >= 0 and line[k] == "\\":
                    backslashes += 1
                    k -= 1
                if backslashes % 2 == 0:
                    line = line[:pos] + re.sub(r"[^\n]", " ", line[pos:])
                    break
        lines.append(line)
    return "".join(lines)


def occurrences(text, pattern, file):
    return [{"value": m.group(1).strip(), "file": file, "line": text.count("\n", 0, m.start()) + 1}
            for m in re.finditer(pattern, text, re.M)]


def inspect_project(root, main=None):
    root = root.resolve()
    files = inventory(root)
    tex = {f: mask_tex(read(root / f)) for f in files if Path(f).suffix == ".tex"}
    candidates = [f for f, t in tex.items() if re.search(r"\\documentclass\b", t)]
    if main is None and len(candidates) == 1:
        main = candidates[0]
    if main is not None:
        main = inside(root, main).relative_to(root).as_posix()
        if main not in tex:
            raise ValueError("main is not an existing .tex file")
    deps, visited, pending = [], set(), [main] if main else []
    while pending:
        file = pending.pop()
        if file in visited:
            continue
        visited.add(file)
        text = tex[file]
        patterns = [("tex", r"\\(?:input|include|subfile)\s*\{([^{}]+)\}"),
                    ("bib", r"\\(?:bibliography|addbibresource)(?:\[[^\]]*\])?\s*\{([^{}]+)\}"),
                    ("graphic", r"\\includegraphics\*?(?:\[[^\]]*\])?\s*\{([^{}]+)\}")]
        for kind, pattern in patterns:
            for item in occurrences(text, pattern, file):
                for name in (item["value"].split(",") if kind == "bib" else [item["value"]]):
                    name = name.strip()
                    item2 = {**item, "value": name, "kind": kind, "resolved": None}
                    extensions = [""] if Path(name).suffix else ({"tex": ["", ".tex"], "bib": ["", ".bib"], "graphic": ["", ".pdf", ".png", ".jpg", ".jpeg", ".eps"]}[kind])
                    bases = [root, (root / main).parent, (root / file).parent]
                    for base in bases:
                        for ext in extensions:
                            p = (base / (name + ext)).resolve()
                            if root not in p.parents or not p.is_file():
                                continue
                            item2["resolved"] = p.relative_to(root).as_posix()
                            break
                        if item2["resolved"]:
                            break
                    item2["status"] = "found" if item2["resolved"] else "unresolved_literal_needs_review"
                    deps.append(item2)
                    if kind == "tex" and item2["resolved"] in tex:
                        pending.append(item2["resolved"])
    active = sorted(visited)
    labels, refs, cites, packages, classes, fonts = [], [], [], [], [], []
    for file in active:
        text = tex[file]
        for dest, pattern in [
            (labels, r"\\label\s*\{([^{}]+)\}"),
            (refs, r"\\(?:ref|eqref|pageref|autoref|cref|Cref|vref)\*?\s*\{([^{}]+)\}"),
            (cites, r"\\(?:cite\w*|[pPtT]extcite|parencite|autocite|[cC]ite\w*)\*?(?:\s*\[[^\]]*\])*\s*\{([^{}]+)\}"),
            (packages, r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\s*\{([^{}]+)\}"),
            (classes, r"\\documentclass(?:\[[^\]]*\])?\s*\{([^{}]+)\}"),
            (fonts, r"\\(?:setmainfont|setsansfont|setmonofont|setCJKmainfont)(?:\[[^\]]*\])?\s*\{([^{}]+)\}")]:
            for item in occurrences(text, pattern, file):
                for value in item["value"].split(","):
                    dest.append({**item, "value": value.strip()})
    label_counts = collections.Counter(i["value"] for i in labels)
    # Only connected bibliography resources; unrelated .bib files must not hide missing keys.
    bib_files = sorted({d["resolved"] for d in deps if d["kind"] == "bib" and d["resolved"]})
    bib_keys = []
    for file in bib_files:
        bib_keys += re.findall(r"@(?!(?:comment|string|preamble)\b)\w+\s*\{\s*([^,\s]+)\s*,", read(root / file), re.I)
    for file in active:
        bib_keys += re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^{}]+)\}", tex[file])
    return {"schema_version": 1, "tool_version": VERSION, "project": str(root), "main": main,
            "main_candidates": candidates, "status": "inspected" if main else "ambiguous_or_missing_main",
            "files": files, "active_tex": active, "dependencies": deps,
            "classes": classes, "packages": packages, "fonts": fonts, "labels": labels,
            "duplicate_labels": sorted(k for k, n in label_counts.items() if n > 1),
            "unresolved_refs": [i for i in refs if i["value"] not in label_counts],
            "citation_keys": cites, "bibliography_keys": sorted(set(bib_keys)),
            "missing_citation_hints": [i for i in cites if i["value"] not in bib_keys and i["value"] != "*"],
            "limitations": ["Literal scanner; macro/conditional/import paths require manual review.",
                            "Scientific correctness and layout are not established by this report."]}


PATTERNS = [
    ("missing_file", "error", r"File .+ not found|I can't find file|could not find.*(?:file|bundle)|failed to open"),
    ("missing_font", "error", r"font.*(?:cannot be found|not found|not loadable)|Font .* not loadable"),
    ("undefined_command", "error", r"Undefined control sequence"),
    ("package_conflict", "error", r"Option clash for package"),
    ("syntax", "error", r"Missing \$ inserted|Runaway argument|Extra alignment tab|Extra \}|Missing .* inserted|ended by"),
    ("fatal", "error", r"^! |LaTeX Error:|Package .+ Error:|Emergency stop|Fatal error|^error:"),
    ("undefined_reference", "review", r"Reference .+ undefined|undefined references"),
    ("undefined_citation", "review", r"Citation .+ undefined|undefined citations|I didn't find a database entry|Warning--.*not.*database"),
    ("duplicate_label", "review", r"multiply[ -]defined|Label .+ multiply defined"),
    ("missing_glyph", "review", r"Missing character:|missing character"),
    ("overflow", "review", r"Overfull \\[hv]box"),
    ("rerun_required", "review", r"Rerun to get|Please \(re\)run|Please rerun|Label\(s\) may have changed|rerunfilecheck Warning"),
    ("underfull", "warning", r"Underfull \\[hv]box"),
    ("warning", "warning", r"Warning:|^warning:")]


def diagnose(text, log_name):
    result = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for kind, level, pattern in PATTERNS:
            if not re.search(pattern, line, re.I):
                continue
            # Package/Class Info includes optional configuration-file probes.
            # Keep the raw log, but do not turn an informational miss into a
            # missing-file error. Real LaTeX/Package Error lines still match.
            if kind == "missing_file" and re.match(r"^\s*(?:Package|Class)\s+\S+\s+Info:", line, re.I):
                continue
            location = re.match(r"^(?:error:\s*)?(.+?):(\d+):", line)
            source_line = None
            if location:
                source_line = int(location.group(2))
            else:
                for next_line in lines[i + 1:i + 7]:
                    m = re.match(r"l\.(\d+)\s", next_line)
                    if m:
                        source_line = int(m.group(1))
                        break
            result.append({"kind": kind, "severity": level, "message": line,
                           "file": location.group(1) if location else None,
                           "line": source_line, "log": log_name, "log_line": i + 1,
                           "context": lines[max(0, i - 2):i + 5]})
            break
    return result


def choose_engine(project, main, inspection, requested):
    if requested != "auto":
        return requested, "explicit request"
    magic = re.search(r"^\s*%\s*!\s*TeX\s+(?:TS-)?program\s*=\s*(\w+)", read(project / main), re.I | re.M)
    if magic:
        wanted = magic.group(1).lower()
        if wanted not in ENGINES:
            raise ValueError("unsupported declared engine: " + wanted)
        return wanted, "main-file magic comment"
    names = {i["value"] for i in inspection["packages"] + inspection["classes"]}
    if names & {"fontspec", "unicode-math", "xeCJK", "ctex", "ctexart", "ctexbook", "ctexrep"}:
        # Unicode font/class documents need a XeTeX/LuaTeX backend. Prefer the native
        # xelatex/lualatex engines, then Tectonic (the XeTeX engine) as the sole-available
        # fallback so an installed Unicode-capable engine is never skipped for a missing one.
        for engine in ("xelatex", "lualatex", "tectonic"):
            if shutil.which(engine):
                return engine, "Unicode font/class heuristic; confirm with template"
        return "xelatex", "Unicode font/class heuristic; confirm with template"
    for engine in ENGINES:
        if shutil.which(engine):
            return engine, "first available engine; confirm template requirements"
    return "pdflatex", "default; no installed engine found"


def run_command(argv, cwd, log, deadline, env=None):
    start = time.monotonic()
    record = {"argv": argv, "cwd": str(cwd), "log": str(log), "exit_code": None,
              "timed_out": False, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    left = deadline - start
    if left <= 0:
        record.update(timed_out=True, elapsed_seconds=0)
        Path(log).write_text("Overall build deadline exhausted.\n", encoding="utf-8")
        return record
    with Path(log).open("wb") as output:
        try:
            process = subprocess.Popen(argv, cwd=cwd, stdout=output, stderr=subprocess.STDOUT,
                                       stdin=subprocess.DEVNULL, env=env, start_new_session=True)
            try:
                record["exit_code"] = process.wait(timeout=left)
            except subprocess.TimeoutExpired:
                record["timed_out"] = True
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
                record["exit_code"] = process.wait()
        except OSError as error:
            record["spawn_error"] = str(error)
    record["elapsed_seconds"] = round(time.monotonic() - start, 3)
    return record


def versions(names):
    result = {}
    for name in names:
        executable = shutil.which(name)
        entry = {"path": executable, "version": None}
        if executable:
            try:
                p = subprocess.run([executable, "-v" if name in {"latexmk", "pdftoppm", "pdftotext"} else "--version"],
                                   capture_output=True, text=True, timeout=5, errors="replace")
                entry["exit_code"] = p.returncode
                entry["version"] = (p.stdout + p.stderr).splitlines()[:4]
            except (OSError, subprocess.TimeoutExpired) as error:
                entry["error"] = str(error)
        result[name] = entry
    return result



def capabilities(directory, engines, smoke=False, timeout=30):
    """Inventory is not readiness. Optional real smoke uses the normal bounded build."""
    root = Path(directory).resolve()
    if root.exists() and any(root.iterdir()):
        raise ValueError("capability directory must be empty")
    root.mkdir(parents=True, exist_ok=True)
    matrix = {"schema_version": 1, "tools": versions(list(ENGINES) +
              ["latexmk", "bibtex", "biber", "kpsewhich", "pdftoppm", "pdftotext"]),
              "engines": {}, "limitations": [
                  "Minimal smoke does not establish template, Chinese font, longtable or bibliography coverage.",
                  "Each actual project still requires a clean build and visual inspection."]}
    for engine in dict.fromkeys(engines):
        available = bool(matrix["tools"][engine]["path"])
        entry = {"status": "not_tested" if available else "unavailable",
                 "evidence_kind": "real", "project_coverage": "not_tested"}
        if smoke and available:
            source = root / engine / "source"
            source.mkdir(parents=True)
            (source / "main.tex").write_text(
                r"\documentclass{article}\begin{document}Capability smoke.\end{document}" + "\n",
                encoding="utf-8")
            report_file = root / engine / "build-report.json"
            report = build_project(argparse.Namespace(project=str(source), main="main.tex",
                engine=engine, build=str(root / engine / "build"), report=str(report_file),
                timeout=timeout, max_passes=3, no_latexmk=True, allow_fetch=False))
            entry.update(status="minimal_compile_passed" if report["status"] == "compiled"
                         else "smoke_unsuccessful", build_status=report["status"],
                         report=str(report_file))
        matrix["engines"][engine] = entry
    write_json(root / "capabilities.json", matrix)
    return {"status": "capabilities_recorded", "matrix": str(root / "capabilities.json")}


def aux_state(build):
    suffixes = {".aux", ".toc", ".out", ".lof", ".lot", ".bbl", ".bcf"}
    return {p.relative_to(build).as_posix(): sha(p) for p in sorted(build.rglob("*"))
            if p.is_file() and p.suffix in suffixes}


def collect_dependencies(build, project):
    deps = {}
    for fls in build.glob("*.fls"):
        for line in read(fls).splitlines():
            if not line.startswith("INPUT "):
                continue
            name = line[6:]
            p = Path(name) if Path(name).is_absolute() else project / name
            if p.is_file():
                resolved = p.resolve()
                deps[str(resolved)] = {"sha256": sha(resolved), "bytes": resolved.stat().st_size}
    return deps


def build_project(args):
    project, build, report_file = Path(args.project).resolve(), Path(args.build).resolve(), Path(args.report).resolve()
    report = {"tool_version": VERSION, "tool_sha256": sha(Path(__file__)), "status": "blocked", "commands": [], "diagnostics": [],
              "project": str(project), "build_dir": str(build), "semantic_review": "not_run",
              "visual_review": "not_run", "converged": False}
    try:
        if build == project or build in project.parents or project in build.parents:
            raise ValueError("build directory must be separate from source tree")
        if build.exists() and any(build.iterdir()):
            raise ValueError("build directory is not empty; use a new path to exclude stale outputs")
        inspection = inspect_project(project, args.main)
        main = inspection["main"]
        if not main:
            raise ValueError("main file is ambiguous or absent")
        engine, reason = choose_engine(project, main, inspection, args.engine)
        report.update(main=main, engine=engine, engine_reason=reason, source_manifest=inspection["files"])
        report["tools"] = versions([engine, "latexmk", "bibtex", "biber", "kpsewhich"])
        if not shutil.which(engine):
            raise ValueError("required compiler unavailable: " + engine)
        build.mkdir(parents=True, exist_ok=True)
        write_json(build / "inspection.json", inspection)
        # TeX \include writes nested .aux paths under the output directory.
        for dependency in inspection["dependencies"]:
            if dependency["kind"] == "tex" and dependency["resolved"]:
                (build / Path(dependency["resolved"]).parent).mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + args.timeout
        env = os.environ.copy()
        env.update(openout_any="p", shell_escape="f")
        def execute(argv, cwd=project):
            log = build / ("command-%02d.log" % (len(report["commands"]) + 1))
            record = run_command(argv, cwd, log, deadline, env)
            report["commands"].append(record)
            write_json(report_file, report)
            return record["exit_code"] == 0 and not record["timed_out"]
        basename = Path(main).stem
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", basename):
            raise ValueError("main basename needs a portable ASCII jobname; preserve content when renaming")
        if engine == "tectonic":
            command = [engine, "--untrusted", "--keep-logs", "--keep-intermediates", "--print",
                       "--makefile-rules", str(build / "dependencies.d"), "--outdir", str(build)]
            if not args.allow_fetch:
                command.append("--only-cached")
            ok = execute(command + ["./" + main])
            report["driver"] = "tectonic"
            # Tectonic's own convergence is checked against final warnings below.
            report["converged"] = ok
        elif shutil.which("latexmk") and not args.no_latexmk:
            mode = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}[engine]
            # -norc avoids executing arbitrary project/home Perl rc files.
            ok = execute(["latexmk", "-norc", mode, "-no-shell-escape", "-interaction=nonstopmode", "-file-line-error",
                          "-recorder", "-outdir=" + str(build), "./" + main])
            report["driver"] = "latexmk"
            report["converged"] = ok
        else:
            report["driver"] = "bounded_manual"
            previous, backend_state, ok = None, {}, False
            for round_no in range(args.max_passes):
                ok = execute([engine, "-no-shell-escape", "-interaction=nonstopmode", "-file-line-error", "-recorder",
                              "-output-directory=" + str(build), "./" + main])
                report["engine_passes"] = round_no + 1
                if not ok:
                    break
                bcf = build / (basename + ".bcf")
                auxes = list(build.rglob("*.aux"))
                aux_text = "\n".join(read(p) for p in auxes)
                backend = "biber" if bcf.exists() else "bibtex" if "\\bibdata" in aux_text else None
                ran_backend = False
                if backend:
                    signature = sha(bcf) if backend == "biber" else hashlib.sha256(aux_text.encode()).hexdigest()
                    if backend_state.get(backend) != signature:
                        if not shutil.which(backend):
                            raise ValueError("required bibliography backend unavailable: " + backend)
                        # Root and original relative paths remain available from build cwd.
                        env["BIBINPUTS"] = str(project) + os.pathsep + str(project / Path(main).parent) + os.pathsep + env.get("BIBINPUTS", "")
                        env["BSTINPUTS"] = str(project) + os.pathsep + env.get("BSTINPUTS", "")
                        if not execute([backend, basename], cwd=build):
                            ok = False
                            break
                        backend_state[backend] = signature
                        ran_backend = True
                current = aux_state(build)
                if previous == current and not ran_backend:
                    report["converged"] = True
                    break
                previous = current
        report["status"] = "compiled" if ok else "failed"
        if any(c["timed_out"] for c in report["commands"]):
            report["error"] = "overall build timeout; inspect command logs for the last completed operation"
            report["diagnostics"].append({"kind": "timeout", "severity": "error", "seconds": args.timeout})
        pdf = build / (basename + ".pdf")
        if pdf.exists() and pdf.read_bytes().startswith(b"%PDF-"):
            report["pdf"] = {"path": str(pdf), "sha256": sha(pdf), "bytes": pdf.stat().st_size}
        elif ok:
            report["status"] = "failed"
            report["error"] = "compiler returned success without a real PDF"
        log = build / (basename + ".log")
        # Successful builds use final engine log; initial-pass warnings are stale.
        texts = [(log.name, read(log))] if log.exists() else []
        if not ok or not texts:
            texts += [(Path(c["log"]).name, read(c["log"])) for c in report["commands"]]
        # Bibliography errors/warnings have an independent log.
        texts += [(p.name, read(p)) for p in build.glob("*.blg")]
        for name, text in texts:
            report["diagnostics"] += diagnose(text, name)
        for diagnostic in report["diagnostics"]:
            if diagnostic.get("file"):
                raw = diagnostic["file"]
                candidate = raw[2:] if raw.startswith("./") else raw
                if candidate not in inspection["files"] and candidate + ".tex" in inspection["files"]:
                    diagnostic["raw_file"] = raw
                    diagnostic["file"] = candidate + ".tex"
        if inspection["duplicate_labels"]:
            report["diagnostics"].append({"kind": "duplicate_label_hint", "severity": "review", "labels": inspection["duplicate_labels"]})
        if ok and not report["converged"]:
            report["diagnostics"].append({"kind": "convergence_limit", "severity": "review", "max_passes": args.max_passes})
        if any(d["severity"] == "error" for d in report["diagnostics"]):
            report["status"] = "failed"
        elif report["status"] == "compiled" and any(d["severity"] == "review" for d in report["diagnostics"]):
            report["status"] = "needs_review"
        if any(d["kind"] == "rerun_required" for d in report["diagnostics"]):
            report["converged"] = False
        report["resolved_dependencies"] = collect_dependencies(build, project)
        report["dependency_capture"] = "fls" if report["resolved_dependencies"] else "no_fls; inspect engine log and resource bundle for package/font versions"
    except (OSError, ValueError) as error:
        report["status"] = "blocked"
        report["error"] = str(error)
        report["diagnostics"].append({"kind": "missing_prerequisite_or_invalid_input", "severity": "error",
                                      "message": str(error)})
        evidence_logs = [Path(c["log"]) for c in report["commands"]]
        if report["commands"] and report.get("main"):
            evidence_logs += [build / (Path(report["main"]).stem + ".log")]
            evidence_logs += list(build.glob("*.blg"))
        for log_path in dict.fromkeys(evidence_logs):
            if log_path.is_file():
                report["diagnostics"] += diagnose(read(log_path), log_path.name)
    # Finalize evidence even after an executed pass hits a missing backend.
    # A rejected non-empty directory is never treated as this run's output.
    if report["commands"]:
        try:
            pdf = build / (Path(report["main"]).stem + ".pdf")
            if pdf.is_file() and pdf.read_bytes().startswith(b"%PDF-"):
                report["pdf"] = {"path": str(pdf), "sha256": sha(pdf), "bytes": pdf.stat().st_size,
                                 "provisional": report["status"] in {"blocked", "failed"}}
            report["build_artifacts"] = inventory(build)
            report["source_unchanged_during_build"] = inventory(project) == report["source_manifest"]
            if not report["source_unchanged_during_build"]:
                report["diagnostics"].append({"kind": "source_changed_during_build", "severity": "error",
                                              "message": "Source manifest changed during compilation; rebuild from a stable source snapshot."})
                if report["status"] != "blocked":
                    report["status"] = "failed"
                if "pdf" in report:
                    report["pdf"]["provisional"] = True
        except (OSError, ValueError) as error:
            report["evidence_collection_error"] = str(error)
            report["status"] = "blocked"
    write_json(report_file, report)
    return report


def diff_projects(before, after, out, patch):
    before, after = Path(before).resolve(), Path(after).resolve()
    old, new = inventory(before), inventory(after)
    changes, chunks = [], []
    number_re = r"(?<![\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
    for name in sorted(old.keys() | new.keys()):
        if old.get(name) == new.get(name):
            continue
        entry = {"file": name, "change": "added" if name not in old else "deleted" if name not in new else "modified",
                 "before": old.get(name), "after": new.get(name)}
        if Path(name).suffix.lower() in TEXT_SUFFIXES:
            a, b = read(before / name) if name in old else "", read(after / name) if name in new else ""
            chunks.extend(difflib.unified_diff(a.splitlines(True), b.splitlines(True), fromfile="before/" + name, tofile="after/" + name))
            ac, bc = collections.Counter(re.findall(number_re, a)), collections.Counter(re.findall(number_re, b))
            entry["numeric_tokens_removed"] = list((ac - bc).elements())
            entry["numeric_tokens_added"] = list((bc - ac).elements())
            entry["scientific_review"] = "required" if ac != bc else "not_proven_by_token_equality"
        changes.append(entry)
    Path(patch).parent.mkdir(parents=True, exist_ok=True)
    Path(patch).write_text("".join(chunks), encoding="utf-8")
    result = {"status": "diff_generated", "before": str(before), "after": str(after), "changes": changes,
              "patch": str(Path(patch).resolve()), "limitations": ["Numeric tokens are lexical hints; equal tokens can still change scientific meaning."]}
    write_json(out, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("capabilities")
    p.add_argument("--directory", required=True)
    p.add_argument("--engines", nargs="+", choices=ENGINES, default=list(ENGINES))
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--timeout", type=int, choices=range(1, 601), default=30)
    p = sub.add_parser("inspect")
    p.add_argument("--project", required=True)
    p.add_argument("--main")
    p.add_argument("--out", required=True)
    p = sub.add_parser("build")
    p.add_argument("--project", required=True)
    p.add_argument("--main", required=True)
    p.add_argument("--engine", choices=("auto",) + ENGINES, default="auto")
    p.add_argument("--build", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--max-passes", type=int, default=6)
    p.add_argument("--no-latexmk", action="store_true")
    p.add_argument("--allow-fetch", action="store_true")
    p = sub.add_parser("diff")
    for arg in ("before", "after", "out", "patch"):
        p.add_argument("--" + arg, required=True)
    args = parser.parse_args()
    try:
        if args.command == "capabilities":
            result = capabilities(args.directory, args.engines, args.smoke, args.timeout)
        elif args.command == "inspect":
            result = inspect_project(Path(args.project), args.main)
            write_json(args.out, result)
        elif args.command == "build":
            if not 1 <= args.max_passes <= 10 or not 1 <= args.timeout <= 600:
                parser.error("max-passes must be 1..10; timeout must be 1..600")
            result = build_project(args)
        else:
            result = diff_projects(args.before, args.after, args.out, args.patch)
        print(json.dumps({k: result[k] for k in ("status", "error", "engine", "pdf") if k in result}, ensure_ascii=False))
        return {"compiled": 0, "needs_review": 2, "failed": 1, "blocked": 3}.get(result["status"], 0)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "blocked", "error": str(error)}))
        return 3


if __name__ == "__main__":
    sys.exit(main())
