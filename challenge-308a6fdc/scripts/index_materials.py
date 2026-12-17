#!/usr/bin/env python3
"""Build a deterministic inventory of supplied research materials.

Standard library only. The index lists each file with its path, size, SHA-256,
detected kind, and available locator hints (line counts, headings, CSV header
and row count, JSON keys, DOCX/XLSX text statistics). It is a working aid for
the manuscript fact ledger; it does not modify the source materials.
"""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

TEXT_SUFFIXES = {".txt", ".md", ".json", ".csv", ".tsv", ".yaml", ".yml", ".tex",
                 ".xml", ".py", ".log", ".html", ".htm", ".rst"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".svg"}
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$", re.M)


def sha256_file(path, limit=20 * 1024 * 1024):
    digest = hashlib.sha256()
    read = 0
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            read += len(chunk)
            if read > limit:
                # For very large files hash the first block and record the truncation.
                return digest.hexdigest() + "+truncated"
    return digest.hexdigest()


def read_docx_stats(path):
    try:
        with zipfile.ZipFile(path) as archive:
            root = ElementTree.fromstring(archive.read("word/document.xml"))
        paragraphs = []
        current = []
        for node in root.iter():
            tag = node.tag.rsplit("}", 1)[-1]
            if tag == "p":
                if current:
                    paragraphs.append("".join(current))
                    current = []
            elif tag == "t" and node.text:
                current.append(node.text)
        if current:
            paragraphs.append("".join(current))
        paragraphs = [text for text in paragraphs if text.strip()]
        return {"paragraphs": len(paragraphs), "words": sum(len(text.split()) for text in paragraphs)}
    except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        return {"error": "unreadable docx"}


def read_xlsx_stats(path):
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            sheets = [name for name in names if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")]
            strings = 0
            if "xl/sharedStrings.xml" in names:
                root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
                strings = sum(1 for node in root.iter() if node.tag.endswith("}si"))
            return {"sheets": len(sheets), "shared_strings": strings}
    except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        return {"error": "unreadable xlsx"}


def read_json_stats(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(value, dict):
            return {"json_type": "object", "top_level_keys": list(value)[:40]}
        if isinstance(value, list):
            return {"json_type": "array", "items": len(value)}
        return {"json_type": type(value).__name__}
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"error": "unreadable json"}


def inspect_file(root, path):
    suffix = path.suffix.lower()
    entry = {
        "path": str(path.relative_to(root)) if path.is_relative_to(root) else str(path),
        "size_bytes": path.stat().st_size,
        "suffix": suffix,
        "sha256": None,
        "kind": "other",
        "readable": False,
    }
    try:
        entry["sha256"] = sha256_file(path)
    except OSError:
        entry["error"] = "unreadable file"
        return entry
    if suffix in TEXT_SUFFIXES:
        entry["kind"] = "text"
        try:
            text = path.read_text(encoding="utf-8")
            entry["readable"] = True
            entry["lines"] = len(text.splitlines())
            entry["characters"] = len(text)
            headings = [match.group(2).strip() for match in HEADING.finditer(text)]
            if headings:
                entry["headings"] = headings[:60]
            if suffix in {".csv", ".tsv"}:
                lines = [line for line in text.splitlines() if line.strip()]
                entry["rows"] = max(0, len(lines) - 1)
                if lines:
                    entry["header"] = lines[0][:500]
            elif suffix == ".json":
                entry.update(read_json_stats(path))
            else:
                entry["first_line"] = next((line.strip()[:300] for line in text.splitlines() if line.strip()), "")
        except (OSError, UnicodeError):
            entry["error"] = "not utf-8 text"
    elif suffix == ".docx":
        entry["kind"] = "docx"
        stats = read_docx_stats(path)
        entry.update(stats)
        entry["readable"] = "error" not in stats
    elif suffix == ".xlsx":
        entry["kind"] = "xlsx"
        stats = read_xlsx_stats(path)
        entry.update(stats)
        entry["readable"] = "error" not in stats
    elif suffix == ".pdf":
        entry["kind"] = "pdf"
        entry["locator_hint"] = "Use the provided PDF text/render/OCR tools; record page numbers in the fact ledger."
    elif suffix in IMAGE_SUFFIXES:
        entry["kind"] = "image"
        entry["locator_hint"] = "Inspect with the provided rendering/OCR tools; record figure/panel labels."
    else:
        entry["kind"] = "binary-or-unknown"
        entry["locator_hint"] = "Inspect with an appropriate supplied tool; do not guess its contents."
    return entry


def main():
    parser = argparse.ArgumentParser(description="Inventory supplied research materials")
    parser.add_argument("--materials", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, default=Path("/app/work/materials-index.json"))
    args = parser.parse_args()

    files = []
    missing = []
    for root in args.materials:
        if not root.exists():
            missing.append(str(root))
            continue
        paths = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
        for path in paths:
            try:
                files.append(inspect_file(root, path))
            except OSError as exc:
                files.append({"path": str(path), "error": str(exc), "readable": False, "kind": "other"})

    summary = {
        "roots": [str(root) for root in args.materials],
        "missing_roots": missing,
        "file_count": len(files),
        "readable_text_files": sum(1 for item in files if item.get("kind") == "text" and item.get("readable")),
        "by_kind": {},
    }
    for item in files:
        kind = item.get("kind", "other")
        summary["by_kind"][kind] = summary["by_kind"].get(kind, 0) + 1

    index = {"summary": summary, "materials": files}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Inventory written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
