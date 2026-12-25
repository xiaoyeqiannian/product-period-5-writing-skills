#!/usr/bin/env python3
"""Verify /app/output/result.json against the extracted candidate list (stdlib-only).

A deterministic final gate that runs AFTER the agent has written result.json and BEFORE
the run is declared complete. It turns the SKILL's "写盘前自查" into a machine check so
that a missing / extra / duplicated candidate id (which the grader treats as
"ID 不符/重复/缺项 = 评审失败") cannot slip through silently.

Usage:
  python3 verify_result.py <candidates_dump.json> <result.json>

  <candidates_dump.json> is the --dump-json output of extract_candidates.py (it carries
  case_id and the resolved, in-document-order candidate list). <result.json> is the file
  the agent wrote to /app/output/result.json.

Exit code: 0 iff every check passes. Any failure is a HARD gate and prints a line starting
with "FAIL"; the agent must fix the result.json and re-run until exit 0. The script never
rewrites result.json itself (reproducibility: same input -> same judgement; the verifier
only observes).

Checks:
  1. result.json parses as UTF-8 JSON.
  2. outer case_id matches the extracted case_id.
  3. outer status is one of 成功 / 部分完成 / 无法判断 / 失败.
  4. result.candidates exists (a list) and its candidate_id set is EXACTLY the extracted
     set in document order: no missing, no extra, no duplicate.
  5. every verdict is exactly one of 应修改 / 应保留 (strict binary).
  6. every candidate carries the six required fields, all non-empty.
  7. evidence must be a real traceable quote/reference, not a bare "不确定"/"无" placeholder
     (a keep verdict is still a judgement and must cite reviewed context).
  8. grouped ids are folded (appear exactly once) -- implied by the exact-set check in 4,
     reported explicitly for visibility.
"""
import json
import sys

KEEP = "应保留"
REVISE = "应修改"
STATUS_OK = {"成功", "部分完成", "无法判断", "失败"}
REQUIRED_FIELDS = ["candidate_id", "observed_feature", "verdict",
                   "contextual_function", "evidence", "handling_direction"]
EVIDENCE_PLACEHOLDER = {"", "不确定", "无", "待定", "略", "同上"}


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)

    dump_path, result_path = sys.argv[1], sys.argv[2]
    problems = []

    # ---- extract input ----
    try:
        dump = json.load(open(dump_path, encoding="utf-8"))
    except Exception as e:
        print("FATAL | cannot read candidates dump: %s" % e)
        sys.exit(1)
    expected_case = dump.get("case_id")
    expected_ids = [c.get("candidate_id") for c in dump.get("candidates", []) if c.get("candidate_id")]
    if not expected_ids:
        print("FATAL | candidates dump has no candidate_id entries")
        sys.exit(1)

    rows = dump["candidates"]
    yellow = dump.get("yellow", [])
    covered = []
    for n, row in enumerate(rows, 1):
        indices = row.get("yellow_indices", [])
        covered.extend(indices)
        if row.get("candidate_id") != "%s-%d" % (expected_case, n):
            problems.append("candidate sequence gap at %d" % n)
        if not indices or any(j < 0 or j >= len(yellow) or
                              yellow[j]["paragraph_index"] != row.get("paragraph_index")
                              for j in indices):
            problems.append("invalid yellow mapping at %d" % n)
        elif yellow[indices[0]]["text"] != row.get("anchor_text"):
            problems.append("anchor mismatch at %d" % n)
    if sorted(covered) != list(range(len(yellow))) or len(yellow) != dump.get("highlight_count"):
        problems.append("yellow coverage mismatch")

    # ---- 1. parse ----
    try:
        result = json.load(open(result_path, encoding="utf-8"))
    except Exception as e:
        print("FAIL | result.json is not parseable UTF-8 JSON: %s" % e)
        sys.exit(1)

    # ---- 2. case_id ----
    if result.get("case_id") != expected_case:
        problems.append("outer case_id %r != extracted %r" % (result.get("case_id"), expected_case))

    # ---- 3. status ----
    if result.get("status") not in STATUS_OK:
        problems.append("status %r not in %s" % (result.get("status"), sorted(STATUS_OK)))

    # ---- 4. candidates present ----
    cands = (result.get("result") or {}).get("candidates")
    if not isinstance(cands, list):
        print("FAIL | result.candidates missing or not a list")
        sys.exit(1)
    for i,c in enumerate(cands):
        if not isinstance(c, dict):
            sys.exit("FAIL | candidate %d must be object" % i)
        for k in REQUIRED_FIELDS:
            if not isinstance(c.get(k), str) or not c[k].strip():
                problems.append("candidate %d: %s must be nonempty string" % (i,k))
    got_ids = [c.get("candidate_id") if isinstance(c.get("candidate_id"), str) else "" for c in cands]

    # exact set + no dup + order
    dupes = sorted({i for i in got_ids if got_ids.count(i) > 1})
    missing = sorted(set(expected_ids) - set(got_ids))
    extra = sorted(set(got_ids) - set(expected_ids))
    if dupes:
        problems.append("duplicate candidate_id: %s" % dupes)
    if missing:
        problems.append("missing candidate_id: %s" % missing)
    if extra:
        problems.append("extra (out-of-contract) candidate_id: %s" % extra)
    if got_ids != expected_ids:
        problems.append("order mismatch: got %s != expected %s" % (got_ids, expected_ids))

    # group fold visibility (declared group ids must each appear exactly once, never split)
    declared_groups = dump.get("candidate_groups", []) or []
    for gid in declared_groups:
        if got_ids.count(gid) != 1:
            problems.append("group %r must appear exactly once, found %d times" % (gid, got_ids.count(gid)))

    # ---- 5/6. per-candidate binary + six fields ----
    for i, c in enumerate(cands):
        cid = c.get("candidate_id", "<index %d>" % i)
        if c.get("verdict") not in (KEEP, REVISE):
            problems.append("%s: verdict %r not strictly binary" % (cid, c.get("verdict")))
        if not isinstance(c.get("evidence"), str):
            continue
        ev = c["evidence"].strip()
        if i < len(rows):
            row = rows[i]
            para = row.get("paragraph")
            if not para:
                problems.append("%s: missing source paragraph" % cid)
            else:
                sources = dump.get("paragraphs") or [para]
                if para not in sources or para.strip() not in ev.splitlines():
                    problems.append("%s: include full anchor paragraph verbatim" % cid)
                if any(line not in {p.strip() for p in sources} for line in ev.splitlines()):
                    problems.append("%s: evidence differs from source paragraphs" % cid)
        if ev in EVIDENCE_PLACEHOLDER:
            problems.append("%s: evidence is a bare placeholder (%r); must cite reviewed context" % (cid, ev))

    # ---- 7. outer evidence present ----
    if not str(result.get("evidence", "")).strip():
        problems.append("outer evidence empty")

    if problems:
        for p in problems:
            print("FAIL | " + p)
        print("verify_result: %d problem(s), NOT clean" % len(problems))
        sys.exit(1)

    print("PASS | case=%s candidates=%d ids_exact dup=0 missing=0 extra=0 binary=ok fields=ok" %
          (expected_case, len(cands)))
    sys.exit(0)


if __name__ == "__main__":
    main()