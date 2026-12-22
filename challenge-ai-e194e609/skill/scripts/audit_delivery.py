#!/usr/bin/env python3
"""可交付性自检（保真改写 Skill）。

校验 /app/output/result.json 是否满足本题输出契约：
  1) 外层字段 case_id/result/evidence/status/uncertainties 齐全，case_id 非占位符；
  2) 若从 case 读到 case_id 与 output_contract，则 result.case_id 必须逐字一致、
     且 result 必须逐键覆盖 output_contract 声明的字段；
  3) result.passages 覆盖全部目标编号（缺省 E01..E08），每条含 original+replacement
     且 replacement 无占位词，fidelity_checks 存在；
  4) status 非空。全部通过退出码 0，否则退出码 1。

用法:
  python3 audit_delivery.py [--output DIR] [--case CASE_JSON] [--targets E01,...]

缺省 output=/app/output；case 缺省自动探测 /input/case.json（不存在则跳过 case 校验）。
"""
import argparse
import json
import os
import sys

OUTER_FIELDS = ("case_id", "result", "evidence", "status", "uncertainties")
PLACEHOLDER_WORDS = (
    "TODO", "FIXME", "placeholder", "runtime-assigned", "TBD", "lorem",
    "{{", "}}", "[待补]", "[占位]", "待补", "占位", "xxx", "<placeholder>",
)
CASE_ID_PLACEHOLDER = ("runtime-assigned", "todo", "tbd", "placeholder", "unknown", "none")


def expected_targets(raw):
    if raw:
        return [t.strip() for t in raw.split(",") if t.strip()]
    return ["E%02d" % i for i in range(1, 9)]


def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_placeholders(obj, path=""):
    """递归返回所有含占位词的字符串字段 (path, word)。"""
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = k if not path else "%s.%s" % (path, k)
            hits.extend(find_placeholders(v, p))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(find_placeholders(v, "%s[%d]" % (path, i)))
    elif isinstance(obj, str):
        low = obj.lower()
        for w in PLACEHOLDER_WORDS:
            if w.lower() in low:
                hits.append((path, w))
    return hits


def scan_input_cases():
    """扫 /input 下全部 json/txt/md/yaml，按优先级返回可能含 case 元数据的文件路径。"""
    root = "/input"
    if not os.path.isdir(root):
        return []
    cands = []
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            low = name.lower()
            if low.endswith((".json", ".txt", ".md", ".yaml", ".yml")):
                cands.append(os.path.join(dirpath, name))

    def priority(p):
        base = os.path.basename(p).lower()
        if "case" in base and base.endswith(".json"):
            return 0
        if base.endswith(".json"):
            return 1
        return 2

    return sorted(cands, key=priority)


def load_case(path):
    """读取一个候选 case 文件；优先返回含 case_id/output_contract 的 dict。"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    if isinstance(data, dict):
        return data
    return {}


def objects(node):
    if isinstance(node, dict):
        yield node
        for child in node.values():
            yield from objects(child)
    elif isinstance(node, list):
        for child in node:
            yield from objects(child)


def source_targets(case):
    rows = {}
    for section in objects(case):
        for name in ("targets", "passages", "edit_targets"):
            items = section.get(name)
            if not isinstance(items, list):
                continue
            for row in items:
                if not isinstance(row, dict):
                    continue
                key = row.get("target_id")
                if isinstance(key, str) and key:
                    rows[key] = row
    return rows


def pick_case_from_input():
    """从 /input 扫到的候选里挑一个最像 case 的文件（含 case_id 优先）。"""
    for cp in scan_input_cases():
        data = load_case(cp)
        if any("case_id" in obj for obj in objects(data)):
            print("  [info] 从 /input 自动发现 case: %s" % cp)
            return data, cp
    for cp in scan_input_cases():
        data = load_case(cp)
        if data:
            print("  [info] 从 /input 读取 JSON: %s" % cp)
            return data, cp
    return {}, None


def fail(msg):
    print("  [FAIL] " + msg)


def main(argv=None):
    p = argparse.ArgumentParser(description="Audit a fidelity-rewrite delivery")
    p.add_argument("--output", default="/app/output")
    p.add_argument("--case", default=None)
    p.add_argument("--targets", default=None)
    args = p.parse_args(argv)

    out_dir = args.output
    case_path = args.case

    targets = expected_targets(args.targets)
    errors = []

    case = {}
    if case_path:
        if os.path.isfile(case_path):
            case = load_case(case_path)
            if not case:
                print("  [warn] 指定 case 无法解析，跳过 case 校验: %s" % case_path)
        else:
            print("  [warn] 指定 case 不存在，跳过 case 校验: %s" % case_path)
    else:
        case, _cp = pick_case_from_input()

    path = os.path.join(out_dir, "result.json")
    if not os.path.isfile(path):
        print("result.json 不存在: %s" % path)
        return 1

    try:
        data = read_json(path)
    except Exception as e:  # noqa: BLE001
        print("result.json 解析失败: %s" % e)
        return 1
    if not isinstance(data, dict):
        print("result.json 顶层必须是对象")
        return 1

    print("== 外层字段（统一: case_id/result/evidence/status/uncertainties） ==")
    for k in OUTER_FIELDS:
        ok = k in data
        print("  %-16s %s" % (k, "ok" if ok else "MISSING"))
        if not ok:
            errors.append("missing outer field: %s" % k)

    case_id = data.get("case_id")
    cid = str(case_id)
    if not cid.strip() or any(w in cid.lower() for w in CASE_ID_PLACEHOLDER):
        fail("case_id 缺失或为占位符: %r" % case_id)
        errors.append("case_id placeholder")

    ids = [obj["case_id"] for obj in objects(case) if obj.get("case_id")]
    if ids and case_id not in ids:
        fail("case_id 与输入 case 不一致: result=%r case=%r" % (case_id, ids))
        errors.append("case_id mismatch")

    if len(ids) > 1:
        case = next((obj for obj in objects(case) if obj.get("case_id") == case_id), {})
    sources = source_targets(case)
    if sources and not args.targets:
        targets = list(sources)
    contract = next((o["output_contract"] for o in objects(case) if isinstance(o.get("output_contract"), dict)), {})
    if isinstance(contract, dict) and contract:
        print("== output_contract 覆盖 ==")
        for k in contract:
            if k not in data and (k in OUTER_FIELDS or not isinstance(data.get("result"), dict) or k not in data["result"]):
                fail("result.json 缺 output_contract 字段: %s" % k)
                errors.append("missing output_contract field: %s" % k)
        if not any(e.startswith("missing output_contract") for e in errors):
            print("  已覆盖 %d 个 output_contract 字段" % len(contract))

    status = str(data.get("status", ""))
    if not data.get("status") or not status.strip():
        fail("status 为空")
        errors.append("empty status")

    print("== result.passages ==")
    result = data.get("result") or {}
    passages = result.get("passages") if isinstance(result, dict) else None
    if not isinstance(passages, list) or not passages:
        fail("result.passages 缺失或为空")
        errors.append("passages empty")
        passages = []

    found = []
    for passage in passages:
        if not isinstance(passage, dict):
            fail("passage 不是对象: %r" % passage)
            errors.append("passage not dict")
            continue
        tid = passage.get("target_id")
        if not isinstance(tid, str) or tid in found or tid not in targets:
            errors.append("unexpected or duplicate target %r" % tid)
            continue
        found.append(tid)
        original = passage.get("original")
        replacement = passage.get("replacement")
        if not tid:
            fail("passage 缺 target_id")
            errors.append("passage missing target_id")
            continue
        if not original or not str(original).strip():
            fail("target %s 缺 original" % tid)
            errors.append("%s missing original" % tid)
        if not replacement or not str(replacement).strip():
            fail("target %s 缺 replacement" % tid)
            errors.append("%s missing replacement" % tid)
        src = sources.get(tid, {})
        raw = src.get("original", src.get("text"))
        if isinstance(raw, str) and raw != original:
            errors.append("%s original differs from source" % tid)
        for key in ("locked", "protected", "lock_spans", "保护点", "冻结"):
            spans = src.get(key, [])
            if isinstance(spans, str):
                spans = [spans]
            if not isinstance(spans, list):
                continue
            for span in spans:
                if isinstance(span, dict):
                    span = span.get("text")
                if isinstance(span, str) and span and isinstance(raw, str) and span in raw:
                    if not isinstance(replacement, str) or span not in replacement:
                        errors.append("%s missing locked text %r" % (tid, span))
        checks = passage.get("fidelity_checks")
        if not isinstance(checks, list) or not checks:
            fail("target %s 缺 fidelity_checks" % tid)
            errors.append("%s missing fidelity_checks" % tid)

    missing = [t for t in targets if t not in found]
    if missing:
        fail("缺失目标编号: %s（已找到 %s）" % (missing, found))
        errors.append("missing targets %s" % missing)
    else:
        print("  已覆盖目标编号: %s" % found)

    print("== 占位词全量扫描（覆盖 original/replacement/note/evidence/status 等全部文本字段） ==")
    phits = find_placeholders(data)
    if phits:
        for path_, word in phits:
            fail("字段 %s 含占位词 %r" % (path_, word))
            errors.append("placeholder %s %s" % (path_, word))
    else:
        print("  无占位词")

    print("== 结论 ==")
    if errors:
        print("FAILED (%d 处问题): %s" % (len(errors), "; ".join(errors)))
        return 1
    print("PASS: result.json 通过可交付性自检（case_id=%s, %d 个目标段落）" % (case_id, len(passages)))
    return 0


if __name__ == "__main__":
    sys.exit(main())