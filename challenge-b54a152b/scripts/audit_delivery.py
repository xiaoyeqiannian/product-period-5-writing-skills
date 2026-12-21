#!/usr/bin/env python3
"""Audit a discussion-drafting delivery (defensiveness-free discussion).

Standard library only. Checks the machine-readable result.json against the
case contract and the discussion body, and emits hedging-phrase warnings as
review prompts (never as silent errors).
"""
import argparse
import json
import re
from pathlib import Path

TEXT_SUFFIXES = {".txt", ".md", ".json", ".csv", ".tsv", ".yaml", ".yml", ".tex", ".xml"}

# Phrases that commonly mark unsupported defensiveness. Each is a *review
# prompt*: it is legitimate when anchored to a reported limitation or an
# explicitly marked open question, and a defect when it weakens a supported
# finding without basis.
HEDGE_PHRASES = [
    "可能", "或许", "也许", "大概", "或许会", "有待进一步", "尚不清楚",
    "尚需", "需要更多研究", "不能排除", "无法排除", "样本量较小", "存在一定局限",
    "may", "might", "perhaps", "possibly", "could be", "unclear", "cannot rule out",
    "cannot exclude", "further studies", "further research", "limited by",
    "should be interpreted with caution", "small sample size",
]

STATUS = {"success", "partial", "unable_to_determine", "refused", "failed"}

# Markers that must never remain in a finished, directly editable discussion.
PLACEHOLDER_MARKERS = ["TODO", "FIXME", "TBD", "PLACEHOLDER", "待补", "待完善", "此处略"]


def word_count(text):
    """Approximate count usable for both Chinese and Latin academic prose.

    CJK characters count one each; Latin/digit runs count one per
    whitespace-separated token. This is a review prompt, not a canonical
    word count contract.
    """
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len([t for t in text.split() if re.search(r"[A-Za-z0-9]", t)])
    return cjk + latin


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def material_text(root):
    paths = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    chunks = []
    for path in paths:
        if path.suffix.lower() in TEXT_SUFFIXES:
            try:
                chunks.append(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                pass
    return "\n".join(chunks)


def contract_fields(contract):
    """Required field names from output_contract, whether dict or list."""
    if isinstance(contract, dict):
        return list(contract)
    if isinstance(contract, list):
        return [str(name) for name in contract if isinstance(name, str)]
    return []


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def body_text(result, output):
    result_block = result.get("result", {})
    if isinstance(result_block, dict):
        for text_key in ("text", "body", "content", "discussion"):
            if isinstance(result_block.get(text_key), str):
                return result_block[text_key]
    for key in ("deliverable", "discussion"):
        val = result.get(key, "discussion.md")
        if isinstance(val, str):
            path = Path(val)
            if not path.is_absolute():
                path = output / path
            if path.is_file():
                try:
                    return path.read_text(encoding="utf-8")
                except (OSError, UnicodeError):
                    return ""
    return ""


def main():
    parser = argparse.ArgumentParser(description="Audit a defensiveness-free discussion delivery")
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--materials", type=Path, action="append", default=[])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    destination = args.report or args.output / "delivery-audit.json"
    errors, warnings = [], []
    case, result = {}, {}

    for label, path in (("case", args.case), ("result.json", args.output / "result.json")):
        try:
            value = read_json(path)
            if label == "case":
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

    case_id = case.get("case_id") or case.get("id") or case.get("case") or case.get("name")
    if case_id is not None and result.get("case_id") != case_id:
        errors.append("case_id does not match the original case")

    contract = case.get("output_contract", {})
    contract_result = result.get("result") if isinstance(result.get("result"), dict) else {}
    for key in contract_fields(contract):
        if key not in result and key not in contract_result:
            errors.append(f"result.json missing output_contract field: {key}")

    status = result.get("status")
    if not isinstance(status, dict):
        errors.append('status must be an object: {"code": <success|partial|unable_to_determine|refused|failed>, "reason": ""}')
        status_code = None
    else:
        status_code = status.get("code")
        if status_code not in STATUS:
            errors.append(f"status.code must be one of {sorted(STATUS)}")
        if status_code != "success" and not str(status.get("reason", "")).strip():
            errors.append("status.reason must explain a non-success status")

    changes = result.get("changes")
    if not isinstance(changes, list):
        errors.append("result.json changes must be a top-level list (use [] for drafting)")

    result_block = result.get("result", {})
    if not isinstance(result_block, dict) or not str(result_block.get("text", "")).strip():
        errors.append("result.json must include result.text with the full discussion body")

    text = body_text(result, args.output)
    if not text.strip():
        errors.append("discussion body is empty or missing (result.text or deliverable file)")

    evidence = result.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        errors.append("result.json evidence must be a non-empty list")
    else:
        for i, rec in enumerate(evidence):
            if not isinstance(rec, dict):
                errors.append(f"evidence record {i} must be an object")
                continue
            if not str(rec.get("material_id", "")).strip():
                errors.append(f"evidence record {i} is missing a non-empty material_id")
            if not str(rec.get("supports", "")).strip():
                errors.append(f"evidence record {i} is missing a non-empty supports")

    uncertainties = result.get("uncertainties")
    if not isinstance(uncertainties, list):
        errors.append("result.json uncertainties must be a list (may be empty when nothing is unresolved)")

    # Word range check when the case contract specifies it. The range may live
    # under the contract, under result/deliverable, or as a compact string.
    wrange = None
    if isinstance(contract, dict):
        wrange = contract.get("word_range") or contract.get("word_count") or contract.get("length")
    if wrange is None:
        wrange = case.get("word_range") or case.get("word_count") or case.get("length")
    if wrange is None:
        for block_name in ("result", "deliverable"):
            block = result.get(block_name)
            if isinstance(block, dict):
                wrange = wrange or (block.get("word_range") or block.get("word_count") or block.get("length"))
    if isinstance(wrange, dict):
        lo, hi = to_int(wrange.get("min")), to_int(wrange.get("max"))
    elif isinstance(wrange, list) and len(wrange) == 2:
        lo, hi = to_int(wrange[0]), to_int(wrange[1])
    elif isinstance(wrange, str) and "-" in wrange:
        parts = wrange.replace(" ", "").split("-", 1)
        lo, hi = to_int(parts[0]), to_int(parts[1])
    elif isinstance(wrange, (int, float)) and not isinstance(wrange, bool):
        lo = hi = int(wrange)
    else:
        lo, hi = None, None
    if lo is not None or hi is not None:
        words = word_count(text)
        if lo is not None and words < lo:
            errors.append(f"discussion is {words} words, below minimum {lo}")
        if hi is not None and words > hi:
            errors.append(f"discussion is {words} words, above maximum {hi}")

    # Editability: the delivered body must be clean prose, free of unexpanded
    # internal markers, so the author can continue editing directly.
    for marker in PLACEHOLDER_MARKERS:
        if marker.lower() in text.lower():
            errors.append(f"discussion body contains an unexpanded internal marker: {marker}")

    # result.text and discussion.md must carry the same body when both exist.
    result_block = result.get("result", {})
    result_text = result_block.get("text") if isinstance(result_block, dict) else None
    discussion_path = args.output / "discussion.md"
    if isinstance(result_text, str) and discussion_path.is_file():
        try:
            file_text = discussion_path.read_text(encoding="utf-8")
            if file_text.strip() != result_text.strip():
                errors.append("result.text does not match discussion.md (keep them identical)")
        except (OSError, UnicodeError):
            pass

    # Hedging review prompts: flag hedge phrases present in the body but absent
    # from the supplied materials (i.e., not trivially anchored).
    material = json.dumps(case, ensure_ascii=False)
    for mat in args.materials:
        if mat.exists():
            material += "\n" + material_text(mat)
    for phrase in HEDGE_PHRASES:
        if phrase in text and phrase not in material:
            warnings.append(f"Hedge phrase not found in materials, review anchoring: {phrase}")

    reviews = result.get("audit_warning_reviews", {})
    if status_code == "success":
        for warning in warnings:
            if not isinstance(reviews, dict) or not str(reviews.get(warning, "")).strip():
                errors.append(f"success status has an undispositioned warning: {warning}")

    report = {
        "ok": not errors,
        "case_id": result.get("case_id"),
        "status": result.get("status"),
        "word_count": word_count(text) if text else 0,
        "errors": errors,
        "warnings": warnings,
        "note": "Hedging warnings are review prompts, not proof of error. Verify each phrase is anchored to a reported limitation or an explicitly marked open question.",
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())