#!/usr/bin/env python3
"""Audit an evidence-grounded manuscript delivery.

Standard library only. Checks the machine-readable delivery against the case
contract and reports review prompts for factual, citation, section, and format
issues that a structural check alone cannot see. Version 2.1.0.
"""
import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

# ASCII-only boundaries so numbers directly adjacent to CJK text are still found.
NUMBER = re.compile(r"(?<![A-Za-z0-9_.])[-+]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?%?")
DOI = re.compile(r"10\.\d{4,9}/[^\s\"'<>\]\[()]+")
CITATION_GROUP = re.compile(r"\[(\d+(?:\s*[-,，]\s*\d+)*)\]")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
TEXT_SUFFIXES = {".txt", ".md", ".json", ".csv", ".tsv", ".yaml", ".yml", ".tex", ".xml",
                 ".py", ".log", ".html", ".htm", ".rst"}
OFFICE_SUFFIXES = {".docx", ".pptx", ".xlsx"}
EVIDENCE_FIELDS = {"evidence_id", "manuscript_locator", "claim", "source_file",
                   "source_locator", "support_type", "verification"}
PLACEHOLDER_EN = re.compile(r"\b(?:TODO|FIXME|TBD|PLACEHOLDER|LOREM IPSUM)\b", re.I)
PLACEHOLDER_MARKERS = ["待补", "待完善", "此处略", "[citation needed]", "citation needed",
                       "插入引用", "待核实"]

SECTION_KEYWORDS = [
    ("摘要", ["abstract", "摘要", "summary"]),
    ("引言", ["introduction", "引言", "背景"]),
    ("方法", ["method", "methods", "methodology", "材料与方法", "方法"]),
    ("结果", ["result", "results", "结果"]),
    ("讨论", ["discussion", "讨论"]),
    ("结论", ["conclusion", "conclusions", "结论"]),
    ("参考文献", ["reference", "references", "bibliography", "参考文献", "文献"]),
    ("数据可得性", ["data availability", "数据可得性", "数据可用性"]),
    ("利益冲突", ["conflict of interest", "competing interest", "利益冲突"]),
    ("资助", ["funding", "资助", "基金"]),
    ("作者贡献", ["author contribution", "作者贡献"]),
    ("伦理", ["ethic", "irb", "伦理"]),
    ("致谢", ["acknowledg", "致谢"]),
]


def norm_text(value):
    text = str(value or "").replace("\u00a0", " ")
    text = text.translate(str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'",
                                         "–": "-", "—": "-", "−": "-"}))
    text = re.sub(r"[*_`]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def norm_compact(value):
    return re.sub(r"\s+", "", norm_text(value))


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, (dict, list)):
        raise ValueError(f"{path} must contain a JSON object or array")
    return value


def read_docx_text(path):
    try:
        with zipfile.ZipFile(path) as archive:
            root = ElementTree.fromstring(archive.read("word/document.xml"))
        return " ".join(node.text or "" for node in root.iter() if node.tag.endswith("}t"))
    except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        return ""


def read_docx_metadata(path):
    found = []
    try:
        with zipfile.ZipFile(path) as archive:
            for name in ("docProps/core.xml", "docProps/app.xml"):
                try:
                    root = ElementTree.fromstring(archive.read(name))
                except (KeyError, ElementTree.ParseError):
                    continue
                for node in root.iter():
                    tag = node.tag.rsplit("}", 1)[-1]
                    if tag in {"creator", "lastModifiedBy", "company", "manager"} and (node.text or "").strip():
                        found.append(f"{tag}={node.text.strip()}")
    except (OSError, KeyError, zipfile.BadZipFile):
        return []
    return found


def read_xlsx_text(path):
    try:
        with zipfile.ZipFile(path) as archive:
            chunks = []
            if "xl/sharedStrings.xml" in archive.namelist():
                root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
                for item in root.iter():
                    if item.tag.endswith("}t") and item.text:
                        chunks.append(item.text)
            return " ".join(chunks)
    except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        return ""


def material_text(root):
    paths = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    chunks = []
    skipped = []
    for path in paths:
        suffix = path.suffix.lower()
        if suffix in TEXT_SUFFIXES:
            try:
                chunks.append(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                skipped.append(str(path))
        elif suffix == ".docx":
            text = read_docx_text(path)
            if text:
                chunks.append(text)
            else:
                skipped.append(str(path))
        elif suffix == ".xlsx":
            text = read_xlsx_text(path)
            if text:
                chunks.append(text)
            else:
                skipped.append(str(path))
        else:
            skipped.append(str(path))
    return "\n".join(chunks), skipped


def normalized_numbers(text):
    return {match.group(0).replace(",", "").lstrip("+") for match in NUMBER.finditer(text)}


def output_path(output, value):
    if isinstance(value, dict):
        for key in ("path", "file", "manuscript"):
            if key in value:
                return output_path(output, value[key])
        return None
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = output / candidate
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(output.resolve())
    except (OSError, ValueError):
        return None
    return resolved if resolved.is_file() else None


def resolve_source(value, case, output):
    if not isinstance(value, str) or not value.strip():
        return None
    path = Path(value)
    candidates = [path] if path.is_absolute() else [case.parent / path, case.parent.parent / path, output / path]
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def source_exists(value, case, output):
    return resolve_source(value, case, output) is not None


def source_file_text(path):
    suffix = path.suffix.lower()
    try:
        if suffix in TEXT_SUFFIXES:
            return path.read_text(encoding="utf-8")
        if suffix == ".docx":
            return read_docx_text(path)
        if suffix == ".xlsx":
            return read_xlsx_text(path)
    except (OSError, UnicodeError):
        return ""
    return ""


def records(value, key):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        if isinstance(value.get(key), list):
            return value[key]
        for alt in ("items", "records", "entries", "claims", "changes"):
            if isinstance(value.get(alt), list) and value.get(alt):
                return value[alt]
    return []


def contract_field_names(contract):
    names = []
    if isinstance(contract, dict):
        names.extend(str(key) for key in contract)
    elif isinstance(contract, list):
        for item in contract:
            if isinstance(item, str):
                names.append(item)
            elif isinstance(item, dict):
                for key in ("name", "field", "key", "id"):
                    if isinstance(item.get(key), str):
                        names.append(item[key])
                        break
    return names


def required_sections(case):
    names = []
    sources = [case, case.get("output_contract"), case.get("task"), case.get("requirements")]
    for source in sources:
        if not isinstance(source, dict):
            continue
        for key in ("required_sections", "sections", "template_sections", "required_headings", "structure"):
            value = source.get(key)
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, str):
                        names.append(item)
                    elif isinstance(item, dict):
                        for field in ("title", "name", "heading", "section", "id"):
                            if isinstance(item.get(field), str):
                                names.append(item[field])
                                break
            elif isinstance(value, str) and key in {"required_sections", "required_headings"}:
                names.extend(part.strip() for part in re.split(r"[,，;；\n、]", value) if part.strip())
    seen = set()
    unique = []
    for name in names:
        key = name.strip().lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(name.strip())
    return unique


def split_headings(text):
    headings = []
    lines = text.splitlines()
    for line in lines:
        match = HEADING.match(line)
        if match:
            headings.append((len(match.group(1)), match.group(2).strip(), line.strip()))
    return headings


def section_text(text, keyword_list):
    lines = text.splitlines()
    start = None
    level = None
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if not match:
            continue
        title = match.group(2).lower()
        if any(keyword in title for keyword in keyword_list):
            start = index + 1
            level = len(match.group(1))
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        match = HEADING.match(line)
        if match and len(match.group(1)) <= level:
            break
        body.append(line)
    return "\n".join(body)


def expand_citation_group(group):
    numbers = set()
    for part in re.split(r"[,，]", group):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            bounds = [piece.strip() for piece in part.split("-", 1)]
            try:
                low, high = int(bounds[0]), int(bounds[1])
            except (ValueError, IndexError):
                continue
            if 0 <= high - low <= 200:
                numbers.update(range(low, high + 1))
        else:
            try:
                numbers.add(int(part))
            except ValueError:
                continue
    return numbers


def main():
    parser = argparse.ArgumentParser(description="Audit an evidence-grounded manuscript delivery")
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--task", type=Path)
    parser.add_argument("--materials", type=Path, action="append", default=[])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    destination = args.report or args.output / "delivery-audit.json"
    errors = []
    warnings = []
    case = {}
    result = {}

    for label, path, target in (("case", args.case, "case"),
                                ("result.json", args.output / "result.json", "result")):
        try:
            value = read_json(path)
            if not isinstance(value, dict):
                raise ValueError("top level must be an object")
            if target == "case":
                case = value
            else:
                result = value
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"Cannot read {label}: {exc}")

    if errors:
        report = {"ok": False, "errors": errors, "warnings": warnings}
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2

    task_text = ""
    task_candidates = []
    if args.task:
        task_candidates.append(args.task)
    task_candidates.extend([args.case.parent / "task.md", args.case.parent / "task_instruction.md"])
    for candidate in task_candidates:
        try:
            if candidate.is_file():
                task_text = candidate.read_text(encoding="utf-8")
                break
        except (OSError, UnicodeError):
            continue
    for key in ("task_instruction", "instruction", "task", "prompt"):
        if isinstance(case.get(key), str):
            task_text += "\n" + case[key]

    if result.get("case_id") != case.get("case_id"):
        errors.append("case_id does not match the original case")
    contract = case.get("output_contract", {})
    for key in contract_field_names(contract):
        if key not in result:
            errors.append(f"result.json missing output_contract field: {key}")
    for key in ("status", "sources", "uncertainty"):
        if key not in result:
            errors.append(f"result.json missing required field: {key}")
    if result.get("status") not in {"complete", "partial", "failed"}:
        errors.append("status must be complete, partial, or failed")

    evidence = []
    changes = []
    for key, default, collection in (("evidence_map", "evidence-map.json", "claims"),
                                     ("change_log", "change-log.json", "changes")):
        path = output_path(args.output, result.get(key, default))
        if not path:
            errors.append(f"{key} does not identify a real file inside the output directory")
            continue
        try:
            value = read_json(path)
            if key == "evidence_map":
                evidence = records(value, collection)
                if not evidence:
                    errors.append("evidence map has no claim records")
            else:
                changes = records(value, collection)
                if not changes:
                    errors.append("change log has no change records")
                if isinstance(value, dict):
                    for list_key in ("human_confirmation", "unresolved_issues"):
                        if not isinstance(value.get(list_key), list):
                            errors.append(f"change log missing array: {list_key}")
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"Cannot read {key}: {exc}")

    deliverable = output_path(args.output, result.get("deliverable", "manuscript.md"))
    manuscript = ""
    if not deliverable:
        errors.append("editable deliverable is absent or outside the output directory")
    else:
        try:
            manuscript = (read_docx_text(deliverable) if deliverable.suffix.lower() == ".docx"
                          else deliverable.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            errors.append(f"Cannot read editable deliverable: {exc}")
            manuscript = ""
        if not manuscript.strip():
            errors.append("editable deliverable is empty or unreadable")
        if deliverable.suffix.lower() in OFFICE_SUFFIXES:
            preview = output_path(args.output, result.get("preview", deliverable.with_suffix(".pdf")))
            if not preview or preview.suffix.lower() not in {".pdf", ".png"}:
                errors.append("Office deliverable requires a real PDF or PNG preview inside the output directory")
            else:
                try:
                    preview_size = preview.stat().st_size
                except OSError:
                    preview_size = 0
                minimum = 1024 if preview.suffix.lower() == ".pdf" else 256
                if preview_size < minimum:
                    errors.append(f"Office preview is too small to be a real render: {preview.name} ({preview_size} B)")

    evidence_ids = set()
    missing_claims = []
    unsupported_numbers = []
    for index, record in enumerate(evidence):
        if not isinstance(record, dict) or not EVIDENCE_FIELDS.issubset(record):
            errors.append(f"evidence record {index} is missing required fields")
            continue
        evidence_id = record["evidence_id"]
        if not isinstance(evidence_id, str) or not evidence_id or evidence_id in evidence_ids:
            errors.append(f"evidence record {index} has an empty or duplicate evidence_id")
        evidence_ids.add(evidence_id)
        for field in ("manuscript_locator", "claim", "source_file", "source_locator"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"evidence record {index} has an empty {field}")
        if record.get("support_type") not in {"direct", "derived", "background"}:
            errors.append(f"evidence record {index} has invalid support_type")
        if record.get("verification") not in {"confirmed", "conflicted", "unresolved"}:
            errors.append(f"evidence record {index} has invalid verification")
        if not source_exists(record.get("source_file"), args.case, args.output):
            errors.append(f"evidence record {index} source_file does not exist")
        if record.get("support_type") == "derived" and not str(record.get("derivation", "")).strip():
            errors.append(f"derived evidence record {index} has no reproducible derivation")
        claim = record.get("claim")
        if isinstance(claim, str) and claim.strip() and manuscript.strip():
            if norm_text(claim) not in norm_text(manuscript) and norm_compact(claim) not in norm_compact(manuscript):
                missing_claims.append(str(evidence_id))
        if record.get("support_type") == "direct" and isinstance(claim, str):
            source_path = resolve_source(record.get("source_file"), args.case, args.output)
            if source_path is not None:
                source_body = source_file_text(source_path)
                if source_body:
                    absent = sorted(normalized_numbers(claim) - normalized_numbers(source_body))
                    if absent:
                        unsupported_numbers.append(f"{evidence_id}[{', '.join(absent)}]")

    for index, record in enumerate(changes):
        if not isinstance(record, dict) or not {"action", "reason", "location", "evidence_ids"}.issubset(record):
            errors.append(f"change record {index} is missing required fields")
            continue
        if not isinstance(record["evidence_ids"], list) or not set(record["evidence_ids"]).issubset(evidence_ids):
            errors.append(f"change record {index} has unknown evidence_ids")

    if missing_claims:
        warnings.append("Evidence claims not found verbatim in deliverable (copy exact claim text): " + ", ".join(missing_claims))
    if unsupported_numbers:
        warnings.append("Evidence claim numbers not found in cited source text (review object, unit, and derivation): " + "; ".join(unsupported_numbers))

    materials = args.materials or [args.case.parent]
    skipped = []
    source_text = json.dumps(case, ensure_ascii=False) + "\n" + task_text
    for material in materials:
        if material.exists():
            text, material_skipped = material_text(material)
            source_text += "\n" + text
            skipped.extend(material_skipped)
        else:
            warnings.append(f"Material path does not exist: {material}")

    if manuscript.strip():
        unmatched = sorted(normalized_numbers(manuscript) - normalized_numbers(source_text))
        if unmatched:
            warnings.append("Numbers requiring contextual source, unit, and derivation review: " + ", ".join(unmatched))
        if skipped:
            warnings.append("Files not text-audited by this standard-library checker: " + ", ".join(sorted(set(skipped))))

        placeholders = sorted(set(match.group(0).upper() for match in PLACEHOLDER_EN.finditer(manuscript)))
        for marker in PLACEHOLDER_MARKERS:
            if marker.lower() in manuscript.lower():
                placeholders.append(marker)
        if placeholders:
            warnings.append("Deliverable contains placeholder markers: " + ", ".join(sorted(set(placeholders))))

        doilist = []
        for match in DOI.finditer(manuscript):
            doi = match.group(0).rstrip(".,;:)]}").lower()
            if doi and doi not in doilist:
                doilist.append(doi)
        source_lower = source_text.lower()
        missing_dois = [doi for doi in doilist if doi not in source_lower]
        if missing_dois:
            warnings.append("DOIs in deliverable not found in supplied materials: " + ", ".join(missing_dois))

        headings = split_headings(manuscript)
        heading_titles = [title.lower() for _, title, _ in headings]
        if headings:
            asked = []
            for label, aliases in SECTION_KEYWORDS:
                if not any(alias in task_text.lower() for alias in aliases):
                    continue
                found = any(any(alias in title for alias in aliases) for title in heading_titles)
                if not found:
                    asked.append(label)
            if asked:
                warnings.append("Sections mentioned in task but no matching heading found: " + ", ".join(asked))
        explicit_sections = required_sections(case)
        if explicit_sections:
            haystack = "\n".join(heading_titles) + "\n" + manuscript.lower()
            missing_sections = [name for name in explicit_sections if name.lower() not in haystack]
            if missing_sections:
                warnings.append("Required sections from case are not present: " + ", ".join(missing_sections))

        ref_text = section_text(manuscript, ["reference", "参考文献", "bibliography"])
        cited = set()
        body_for_citations = manuscript
        if ref_text:
            body_for_citations = manuscript.replace(ref_text, " ", 1)
        for match in CITATION_GROUP.finditer(body_for_citations):
            cited.update(expand_citation_group(match.group(1)))
        cited = {value for value in cited if 0 < value <= 500}
        if ref_text:
            entries = set()
            for line in ref_text.splitlines():
                match = re.match(r"^\s*(?:\[(\d+)\]|(\d+)[.)])\s+", line)
                if match:
                    entries.add(int(match.group(1) or match.group(2)))
            if not entries:
                for match in CITATION_GROUP.finditer(ref_text):
                    entries.update(expand_citation_group(match.group(1)))
            if cited and entries:
                missing_entries = sorted(cited - entries)
                uncited = sorted(entries - cited)
                if missing_entries:
                    warnings.append("Citations without a reference-list entry: " + ", ".join(str(n) for n in missing_entries))
                if uncited:
                    warnings.append("Reference-list entries never cited in text: " + ", ".join(str(n) for n in uncited))
        elif cited:
            warnings.append("Numbered citations present but no References section heading was found")

        abstract_body = section_text(manuscript, ["abstract", "摘要"])
        results_body = section_text(manuscript, ["result", "结果"])
        if abstract_body and results_body:
            abstract_numbers = normalized_numbers(abstract_body)
            rest_text = manuscript.replace(abstract_body, " ", 1)
            missing_abstract = sorted(abstract_numbers - normalized_numbers(rest_text))
            if missing_abstract:
                warnings.append("Numbers in abstract not found in main text: " + ", ".join(missing_abstract))

        if len(manuscript.strip()) < 120:
            warnings.append(f"Deliverable is very short ({len(manuscript.strip())} characters); confirm it meets the requested length")

    if deliverable and deliverable.suffix.lower() == ".docx":
        anonymized_task = any(word in task_text.lower() for word in ("匿名", "盲审", "double-blind", "anonym", "blind review"))
        metadata = read_docx_metadata(deliverable)
        if anonymized_task and metadata:
            warnings.append("Anonymous-review task but DOCX metadata carries identifying properties: " + ", ".join(metadata))

    reviews = result.get("audit_warning_reviews", {})
    if result.get("status") == "complete":
        for warning in warnings:
            if not isinstance(reviews, dict) or not str(reviews.get(warning, "")).strip():
                errors.append(f"complete status has an undispositioned warning: {warning}")

    report = {
        "ok": not errors,
        "case_id": result.get("case_id"),
        "status": result.get("status"),
        "deliverable": str(deliverable) if deliverable else None,
        "errors": errors,
        "warnings": warnings,
        "note": "Numeric and citation matching are review prompts, not factual validation. Verify object, unit, claim, citation, and source context independently.",
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
