#!/usr/bin/env python3
import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

NUMBER = re.compile(r"(?<![\w.])[-+]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?%?")
TEXT_SUFFIXES = {".txt", ".md", ".json", ".csv", ".tsv", ".yaml", ".yml", ".tex", ".xml"}
OFFICE_SUFFIXES = {".docx", ".pptx", ".xlsx"}
EVIDENCE_FIELDS = {"evidence_id", "manuscript_locator", "claim", "source_file", "source_locator", "support_type", "verification"}


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, (dict, list)):
        raise ValueError(f"{path} must contain a JSON object or array")
    return value


def read_docx(path):
    try:
        with zipfile.ZipFile(path) as archive:
            root = ElementTree.fromstring(archive.read("word/document.xml"))
        return " ".join(node.text or "" for node in root.iter() if node.tag.endswith("}t"))
    except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        return ""


def material_text(root):
    paths = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    chunks = []
    skipped = []
    for path in paths:
        if path.suffix.lower() in TEXT_SUFFIXES:
            try:
                chunks.append(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                skipped.append(str(path))
        elif path.suffix.lower() == ".docx":
            text = read_docx(path)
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


def source_exists(value, case, output):
    if not isinstance(value, str) or not value.strip():
        return False
    path = Path(value)
    candidates = [path] if path.is_absolute() else [case.parent / path, case.parent.parent / path, output / path]
    return any(candidate.is_file() for candidate in candidates)


def records(value, key):
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and isinstance(value.get(key), list):
        return value[key]
    return []


def main():
    parser = argparse.ArgumentParser(description="Audit an evidence-grounded manuscript delivery")
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--materials", type=Path, action="append", default=[])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    destination = args.report or args.output / "delivery-audit.json"
    errors = []
    warnings = []
    case = {}
    result = {}

    for label, path, target in (("case", args.case, "case"), ("result.json", args.output / "result.json", "result")):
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

    if result.get("case_id") != case.get("case_id"):
        errors.append("case_id does not match the original case")
    contract = case.get("output_contract", {})
    if isinstance(contract, dict):
        for key in contract:
            if key not in result:
                errors.append(f"result.json missing output_contract field: {key}")
    for key in ("status", "sources", "uncertainty"):
        if key not in result:
            errors.append(f"result.json missing required field: {key}")
    if result.get("status") not in {"complete", "partial", "failed"}:
        errors.append("status must be complete, partial, or failed")

    evidence = []
    changes = []
    for key, default, collection in (("evidence_map", "evidence-map.json", "claims"), ("change_log", "change-log.json", "changes")):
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

    evidence_ids = set()
    for index, record in enumerate(evidence):
        if not isinstance(record, dict) or not EVIDENCE_FIELDS.issubset(record):
            errors.append(f"evidence record {index} is missing required fields")
            continue
        evidence_id = record["evidence_id"]
        if not isinstance(evidence_id, str) or not evidence_id or evidence_id in evidence_ids:
            errors.append(f"evidence record {index} has an empty or duplicate evidence_id")
        evidence_ids.add(evidence_id)
        if record.get("support_type") not in {"direct", "derived", "background"}:
            errors.append(f"evidence record {index} has invalid support_type")
        if record.get("verification") not in {"confirmed", "conflicted", "unresolved"}:
            errors.append(f"evidence record {index} has invalid verification")
        if not source_exists(record.get("source_file"), args.case, args.output):
            errors.append(f"evidence record {index} source_file does not exist")
        if record.get("support_type") == "derived" and not str(record.get("derivation", "")).strip():
            errors.append(f"derived evidence record {index} has no reproducible derivation")
    for index, record in enumerate(changes):
        if not isinstance(record, dict) or not {"action", "reason", "location", "evidence_ids"}.issubset(record):
            errors.append(f"change record {index} is missing required fields")
            continue
        if not isinstance(record["evidence_ids"], list) or not set(record["evidence_ids"]).issubset(evidence_ids):
            errors.append(f"change record {index} has unknown evidence_ids")

    deliverable = output_path(args.output, result.get("deliverable", "manuscript.md"))
    if not deliverable:
        errors.append("editable deliverable is absent or outside the output directory")
        manuscript = ""
    else:
        try:
            manuscript = read_docx(deliverable) if deliverable.suffix.lower() == ".docx" else deliverable.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"Cannot read editable deliverable: {exc}")
            manuscript = ""
        if not manuscript.strip():
            errors.append("editable deliverable is empty or unreadable")
        if deliverable.suffix.lower() in OFFICE_SUFFIXES:
            preview = output_path(args.output, result.get("preview", deliverable.with_suffix(".pdf")))
            if not preview or preview.suffix.lower() not in {".pdf", ".png"}:
                errors.append("Office deliverable requires a real PDF or PNG preview inside the output directory")

    skipped = []
    source_text = json.dumps(case, ensure_ascii=False)
    for material in args.materials:
        if material.exists():
            text, material_skipped = material_text(material)
            source_text += "\n" + text
            skipped.extend(material_skipped)
        else:
            warnings.append(f"Material path does not exist: {material}")
    unmatched = sorted(normalized_numbers(manuscript) - normalized_numbers(source_text))
    if unmatched:
        warnings.append("Numbers requiring contextual source, unit, and derivation review: " + ", ".join(unmatched))
    if skipped:
        warnings.append("Files not text-audited by this standard-library checker: " + ", ".join(sorted(set(skipped))))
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
        "note": "Numeric matching is only a review prompt, not factual validation. Verify object, unit, claim, and source context independently.",
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
