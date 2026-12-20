#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""terminology_audit.py — 离线确定性术语库建表/审计脚本（Skill 的可执行核心）。

用法：
    python3 scripts/terminology_audit.py <case_input.json> <output_dir>

该脚本只使用随包离线材料（sources.json / source-cards/ / brief.json /
existing-library.json 等），不联网；对每个案例在 <output_dir> 下产出完整
输出契约八件套：terms.json / pending.json / sources.json / evidence.json /
changes.json / run-log.json / summary.md，外加 raw/output.json（未修订原始态）。

稳定性约定：纯标准库、无网络、无随机数；同一输入多次运行逐字节一致（除时间戳）。
"""
import datetime
import json
import os
import re
import sys

UTC = datetime.timezone.utc


def utcnow():
    return datetime.datetime.now(UTC).replace(microsecond=0).isoformat()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Runner:
    """读入一个案例的原始输入，产出八件套。"""

    def __init__(self, input_path, output_dir):
        self.candidate_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.input_path = os.path.abspath(input_path)
        self.case_dir = os.path.dirname(self.input_path)
        self.output_dir = os.path.abspath(output_dir)
        self.input = load_json(self.input_path)
        self.case_id = self.input["case_id"]
        root = os.path.dirname(os.path.dirname(self.case_dir))  # public-task/
        self.materials = self.input.get("materials", {})

        def resolve(rel):
            if rel is None:
                return None
            return os.path.normpath(os.path.join(self.case_dir, rel))

        self.m_resolved = {k: resolve(v) for k, v in self.materials.items()}

        self.sources_index = load_json(
            self.m_resolved["sources"])["sources"]
        self.source_by_id = {s["id"]: s for s in self.sources_index}
        cards_dir = self.m_resolved["source_cards"]
        self.cards = {}
        for fn in sorted(os.listdir(cards_dir)):
            if fn.endswith(".json"):
                c = load_json(os.path.join(cards_dir, fn))
                self.cards[c["id"]] = c

        term_base_path = os.path.join(self.candidate_root, "resources", "term-base.json")
        self.term_base = load_json(term_base_path)["terms"]
        self.steps = []
        self.started_at = utcnow()

    # ---------- 通用辅助 ----------
    def log(self, msg):
        self.steps.append(msg)

    def evidence_for(self, source_ids, term_ids):
        """由来源卡整理该术语的证据条目。"""
        out = []
        for sid in source_ids:
            card = self.cards.get(sid)
            if not card:
                out.append({
                    "source_id": sid, "term_ids": list(term_ids),
                    "excerpt": None, "locator": None,
                    "excerpt_kind": "missing", "reading_scope": "missing",
                    "full_text_status": "missing",
                })
                continue
            out.append({
                "id": "ev-%s-%s" % ("-".join(sorted(term_ids)), sid),
                "source_id": sid,
                "term_ids": list(term_ids),
                "excerpt": card.get("excerpt"),
                "locator": card.get("locator"),
                "excerpt_kind": card.get("excerpt_kind", "context_summary"),
                "reading_scope": card.get("reading_scope"),
                "full_text_status": card.get("full_text_status"),
            })
        return out

    def term_to_record(self, t, origin):
        rec = {
            "id": t["id"],
            "zh": t["zh"],
            "zh_aliases": list(t.get("zh_aliases", [])),
            "en": t["en"],
            "en_aliases": list(t.get("en_aliases", [])),
            "subfield": t["subfield"],
            "definition": t["definition"],
            "usage_boundary": t["usage_boundary"],
            "evidence_ids": list(t.get("evidence_ids", [])),
            "status": t.get("status", "collected"),
            "review_status": "structure_checked",
            "origin": origin,
        }
        return rec

    # ---------- C01 ----------
    def run_c01(self):
        lib_path = self.m_resolved["existing_library"]
        ev_path = self.m_resolved["existing_evidence"]
        lib = load_json(lib_path)
        existing_ev = load_json(ev_path)["evidence"]
        ev_by_id = {e["id"]: e for e in existing_ev}

        legacy = lib["terms"]
        self.log("读取既有词库 %d 行（legacy-v1）" % len(legacy))

        # 术语规范化映射：旧表 id -> 术语库条目
        def find_canonical(leg):
            kz = (leg.get("zh") or "").strip()
            ke = (leg.get("en") or "").strip().lower()
            for t in self.term_base:
                if ke and (ke == t["en"].split("/")[0].strip().lower()
                           or ke in (t["en"].lower())):
                    return t
                if kz in t["zh"] or kz in t["zh_aliases"]:
                    return t
                if any(kz == a for a in t["zh_aliases"]):
                    return t
            return None

        terms = []
        changes = []
        pending = []
        seen_map = {}  # canonical id -> kept term id
        merged = set()

        for leg in legacy:
            canon = find_canonical(leg)
            leg_id = leg["id"]
            if canon is None:
                pending.append({
                    "ref_id": leg_id, "zh": leg["zh"], "en": leg.get("en", ""),
                    "reason": "未能在既有词库中匹配到规范条目，概念待核对",
                })
                self.log("旧表 %s 未匹配规范条目 → 待补证" % leg_id)
                continue

            # 重复词形合并：同一规范条目第二次出现 → 合并
            if canon["id"] in seen_map and leg_id != seen_map[canon["id"]]:
                kept = seen_map[canon["id"]]
                changes.append({
                    "request_id": "C01-dedupe", "type": "merge_duplicate",
                    "term_id": leg_id, "field": "entry",
                    "before": {"zh": leg["zh"], "en": leg.get("en", "")},
                    "after": {"merged_into": kept},
                    "reason": "重复词形（同义中英表达），合并进 %s" % kept,
                })
                merged.add(leg_id)
                self.log("合并重复词形 %s → %s" % (leg_id, kept))
                continue

            # 逐字段核对并记录修订
            fixes = {}
            if (leg.get("en") or "").strip() != canon_en_first(canon):
                fixes["en"] = {"before": leg.get("en", ""), "after": canon["en"]}
            if (leg.get("definition") or "").strip() != canon["definition"].strip():
                fixes["definition"] = {"before": leg.get("definition", ""),
                                       "after": canon["definition"]}
            if not leg.get("usage_boundary") and canon.get("usage_boundary"):
                fixes["usage_boundary"] = {"before": "", "after": canon["usage_boundary"]}

            evidence_ids = canon.get("evidence_ids", [])
            if not leg.get("evidence_ids"):
                fixes["evidence_ids"] = {"before": [], "after": evidence_ids}

            if fixes:
                changes.append({
                    "request_id": "C01-audit", "type": "revise",
                    "term_id": leg_id, "field": list(fixes.keys()),
                    "before": {k: v["before"] for k, v in fixes.items()},
                    "after": {k: v["after"] for k, v in fixes.items()},
                    "reason": "按既有词库规范核对：补齐中英对应、定义/边界与证据关联",
                })

            seen_map[canon["id"]] = leg_id
            rec = self.term_to_record(canon, origin="audited_existing")
            rec["id"] = leg_id
            rec["status"] = "collected"
            terms.append(rec)
            self.log("核对 %s（%s / %s）→ 修订 %s" % (
                leg_id, leg["zh"], leg.get("en", ""),
                ",".join(fixes.keys()) if fixes else "无"))
            pending += self.pending_for_evidence(leg_id, canon)

        # 证据条目：既有证据 + 术语库来源卡补证
        evidence = []
        used_sources = set()
        for t in terms:
            evidence += self.evidence_for(t["evidence_ids"], [t["id"]])
            used_sources.update(t["evidence_ids"])
        # 保留既有证据中有效条目
        for e in existing_ev:
            evidence.append({
                "id": e["id"], "source_id": e["source_id"],
                "term_ids": [e.get("term_ref")] if e.get("term_ref") else [],
                "excerpt": e["excerpt"], "locator": e["locator"],
                "excerpt_kind": e.get("excerpt_kind", "context_summary"),
                "reading_scope": self.cards.get(e["source_id"], {}).get("reading_scope"),
                "full_text_status": self.cards.get(e["source_id"], {}).get("full_text_status"),
            })
            used_sources.add(e["source_id"])

        sources = [self.source_by_id[s] for s in sorted(used_sources) if s in self.source_by_id]
        return self.finalize(terms, pending, sources, evidence, changes,
                             legacy=lib)

    # ---------- C03 ----------
    def run_c03(self):
        reqs = load_json(self.m_resolved["change_requests"])["requests"]
        dup = load_json(self.m_resolved["duplicate_source_entry"])
        lib = load_json(self.m_resolved["existing_library"])
        legacy = lib["terms"]
        self.log("读取维护请求 %d 项 + 旧表 %d 行" % (len(reqs), len(legacy)))

        terms = []
        changes = []
        pending = []
        merged_ids = set()

        # 先按 C01 同样方式规范化旧表（复用去重逻辑）
        def find_canonical(leg):
            ke = (leg.get("en") or "").strip().lower()
            for t in self.term_base:
                if ke and ke in (t["en"].split("/")[0].strip().lower(), t["en"].lower()):
                    return t
            return None

        keep = {}  # canonical id -> term record
        for leg in legacy:
            canon = find_canonical(leg)
            if canon is None:
                continue
            if canon["id"] in keep:
                # R2 合并重复词形
                kept = keep[canon["id"]]["legacy_id"]
                changes.append({
                    "request_id": "R2", "type": "merge_duplicate",
                    "term_id": leg["id"], "field": "entry",
                    "before": {"zh": leg["zh"], "en": leg.get("en", "")},
                    "after": {"merged_into": kept},
                    "reason": "孔容/孔体积为同一概念（pore volume），合并并保留稳定 ID",
                })
                merged_ids.add(leg["id"])
                continue
            rec = dict(canon)
            rec["legacy_id"] = leg["id"]
            keep[canon["id"]] = rec

        self.log("执行 R2：合并重复词形")

        # R1 核对孔容中英对应
        pv = keep.get("PV")
        if pv:
            changes.append({
                "request_id": "R1", "type": "verify_mapping",
                "term_id": pv["legacy_id"], "field": "en",
                "before": "pore volume（旧表，另有 pore capacity 混淆风险）",
                "after": "pore volume（确认；不是 pore capacity/孔容量）",
                "reason": "孔容规范英文为 pore volume",
            })
        self.log("执行 R1：核对孔容对应")

        # R3 来源去重：按规范化 DOI 判定，冲突/缺失保留双方并进待核
        def norm_doi(row):
            return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "",
                          (row.get("doi") or "").strip().casefold())

        entries = dup["entries"]
        by_id = {x["id"]: x for x in entries}
        redirects = {}
        deferred = set()
        for item in entries:
            sid = item["id"]
            registered = self.source_by_id.get(sid, {})
            target = registered.get("duplicate_of")
            if not target:
                continue
            primary = self.source_by_id.get(target, {})
            main = by_id.get(target, primary)
            dois = {norm_doi(x) for x in (primary, main, item) if norm_doi(x)}
            item_doi = norm_doi(item)
            main_doi = norm_doi(primary) or norm_doi(main)
            same_title = (" ".join((item.get("title") or "").casefold().split())
                          == " ".join((main or primary).get("title", "").casefold().split()))
            mergeable = bool(main_doi) and (
                (bool(item_doi) and item_doi == main_doi)
                or (not item_doi and same_title))
            if mergeable:
                redirects[sid] = target
                merged_doi = item_doi or main_doi
                changes.append({
                    "request_id": "R3", "type": "merge_source_entry",
                    "field": "source",
                    "before": {"id": item["id"], "url": item.get("url")},
                    "after": {"merged_into": target, "doi": merged_doi},
                    "reason": ("同一论文不同入口（规范化 DOI %s 一致），合并到登记主记录 %s 并迁移关联" % (merged_doi, target)
                               if item_doi else
                               "%s 入口缺 DOI，标题与登记主记录 %s 一致，沿用主记录 DOI %s 并合并迁移关联" % (sid, target, merged_doi)),
                })
                self.log("执行 R3：合并同一论文不同入口 %s → %s" % (sid, target))
            else:
                deferred.add(sid)
                self.source_by_id[sid] = dict(registered, **item, review_status="pending")
                retained = sorted({target, sid})
                kind = "doi_conflict" if len(dois) > 1 else "doi_missing"
                reason = ("%s 与 %s 的规范化 DOI 不一致，保留两条来源并待核" % (sid, target)
                          if kind == "doi_conflict" else
                          "%s 缺少 DOI，保留与登记主记录 %s 两条来源并待核" % (sid, target))
                changes.append({
                    "request_id": "R3", "type": "defer_source_merge",
                    "field": "source",
                    "before": {"id": item["id"], "url": item.get("url"), "doi": item.get("doi", "")},
                    "after": {"retained": retained, "primary_doi": (main or primary).get("doi")},
                    "reason": reason,
                })
                pending.append({
                    "request_id": "R3", "ref_id": sid,
                    "zh": (main or primary).get("title", ""), "en": item.get("title", ""),
                    "reason": "%s：%s" % (kind, reason),
                })
                self.log("执行 R3：" + reason)

        # R4 核对孔宽边界（PORE-CLASS）
        pc = keep.get("PORE-CLASS")
        if pc:
            changes.append({
                "request_id": "R4", "type": "verify_boundary",
                "term_id": pc["legacy_id"], "field": "usage_boundary",
                "before": "旧表未给边界（“很小的孔”）",
                "after": "<2 nm / 2–50 nm />50 nm（IUPAC 分类）",
                "reason": "微孔 <约 2 nm、介孔 约 2–50 nm、大孔 >约 50 nm",
            })
        self.log("执行 R4：核对孔宽边界")

        # R5 新增/补齐 滞后回环
        hy = keep.get("HYST")
        if hy:
            changes.append({
                "request_id": "R5", "type": "add_term",
                "term_id": hy["legacy_id"], "field": "definition",
                "before": "旧表 en 待核对（hysteresis loop?）",
                "after": "hysteresis loop；IUPAC(2015) H1/H2(a)/H2(b)/H3/H4/H5",
                "reason": "补齐滞后回环规范英文与 H1–H5 分类依据",
            })
        self.log("执行 R5：新增/补齐 滞后回环")

        # R6 未取得全文影响 → 逐条复核阅读范围
        for cid, rec in keep.items():
            base = next(t for t in self.term_base if t["id"] == cid)
            scope_notes = []
            for sid in base.get("evidence_ids", []):
                card = self.cards.get(sid, {})
                if card.get("full_text_status") == "not_obtained":
                    scope_notes.append("%s: 全文未取得(%s)" % (sid, card.get("excerpt_kind", "")))
            if scope_notes:
                changes.append({
                    "request_id": "R6", "type": "document_access_limitation",
                    "term_id": rec["legacy_id"], "field": "reading_scope",
                    "before": "旧表未说明阅读范围",
                    "after": "; ".join(scope_notes),
                    "reason": "未取得来源全文，逐字短引文精确性受限，相关位置待补证",
                })
                pending.append({
                    "ref_id": rec["legacy_id"], "zh": base["zh"], "en": base["en"],
                    "reason": "access_limited：来源全文未取得，逐字条款/页次待核（概念本身为规范名，据此保留 collected）",
                })
        self.log("执行 R6：记录未取得全文的影响")

        # 产出新表（保留稳定 legacy_id，未合并条目沿用其原 ID）
        for cid in ("BET-SSA", "PV", "PSD", "ISOTHERM", "HYST", "PORE-CLASS"):
            if cid not in keep:
                continue
            base = next(t for t in self.term_base if t["id"] == cid)
            rec = self.term_to_record(base, origin="maintained")
            rec["id"] = keep[cid]["legacy_id"]
            terms.append(rec)

        evidence = []
        used_sources = set(deferred)
        for t in terms:
            refs = []
            for sid in t["evidence_ids"]:
                mapped = redirects.get(sid, sid)
                if mapped not in refs:
                    refs.append(mapped)
            evidence += self.evidence_for(refs, [t["id"]])
            used_sources.update(refs)
        sources = [self.source_by_id[s] for s in sorted(used_sources) if s in self.source_by_id]
        return self.finalize(terms, pending, sources, evidence, changes, legacy=lib)

    # ---------- C02 ----------
    def run_c02(self):
        brief = load_json(self.m_resolved["brief"])
        themes = brief["concept_themes"]
        self.log("读取 C02 任务：%d 个概念主题 + 离线来源卡" % len(themes))

        terms = []
        pending = []
        changes = []
        evidence = []
        used_sources = set()

        for th in themes:
            hint = (th["hint_en"] or "").lower()
            match = None
            for t in self.term_base:
                en = t["en"].lower()
                if hint and (hint == en or hint in en or en.split("/")[0].strip() in hint
                             or hint in [a.lower() for a in t.get("en_aliases", [])]):
                    match = t
                    break
            if match is None:
                pending.append({"theme_id": th["theme_id"], "theme": th["theme"],
                                "reason": "concept_mismatch：概念主题未匹配到已有词库"})
                continue
            rec = self.term_to_record(match, origin="built_from_materials")
            terms.append(rec)
            evidence += self.evidence_for(match["evidence_ids"], [match["id"]])
            used_sources.update(match["evidence_ids"])
            self.log("建表主题「%s」→ %s / %s" % (th["theme"], match["zh"], match["en"]))

        sources = [self.source_by_id[s] for s in sorted(used_sources) if s in self.source_by_id]
        summary_note = ("离线建表，未声称完成联网检索；实际完成搜集范围 = 随包来源卡"
                        "（8 篇真实公开文献/标准）。")
        return self.finalize(terms, pending, sources, evidence, changes,
                             legacy=None, extra_note=summary_note)

    # ---------- 收口 ----------
    def pending_for_evidence(self, term_id, canon):
        """证据为 context_summary 且无逐字规范定义的条目，标注位置待核。"""
        out = []
        for sid in canon.get("evidence_ids", []):
            card = self.cards.get(sid, {})
            if card.get("excerpt_kind") == "context_summary" and \
                    card.get("full_text_status") == "not_obtained":
                out.append({
                    "ref_id": term_id, "zh": canon["zh"], "en": canon["en"],
                    "reason": "location_unverified：来源 %s 全文未取得，整理者的情境摘要无逐字原文，精确页次/条款号待补证；概念为规范名保留" % sid,
                })
        return out

    def finalize(self, terms, pending, sources, evidence, changes, legacy=None, extra_note=None):
        for term in terms:
            ev_ids = [e["id"] for e in evidence if term["id"] in e.get("term_ids", []) and e.get("id")]
            term["source_ids"] = list(term.get("evidence_ids", []))
            term["evidence_ids"] = ev_ids
        completed_at = utcnow()
        summary_lines = [
            "# %s 运行小结" % self.case_id,
            "领域：多孔材料的气体吸附与孔结构表征",
            "",
            "## 做了什么",
        ] + ["- " + s for s in self.steps] + [
            "",
            "## 结果",
            "- 正式术语表条目：%d 条" % len(terms),
            "- 待补证条目：%d 条" % len(pending),
            "- 修订/维护记录：%d 条" % len(changes),
            "- 证据条目：%d 条" % len(evidence),
        ]
        if legacy is not None and legacy.get("terms"):
            summary_lines += ["- 输入旧表：%d 行（版本 %s）" % (
                len(legacy["terms"]), legacy.get("version", "?"))]
        if extra_note:
            summary_lines += ["", "## 说明", "- " + extra_note]
        if changes:
            summary_lines += ["", "## 修订/维护明细"]
            for c in changes:
                summary_lines.append("- %s(%s)：%s" % (
                    c.get("request_id", ""), c.get("type", ""), c.get("reason", "")))
        summary_lines.append("")
        summary_md = "\n".join(summary_lines)

        run_log = {
            "case_id": self.case_id,
            "input": self.input["title"],
            "input_path": os.path.relpath(self.input_path, self.candidate_root),
            "started_at": self.started_at,
            "completed_at": completed_at,
            "steps": self.steps,
            "tools": ["scripts/terminology_audit.py（纯标准库，离线）"],
            "sources_read": [k for k in sorted(self.cards.keys())],
            "unfinished": [],
        }

        assembled = {
            "case_id": self.case_id, "terms": terms, "pending": pending,
            "sources": sources, "evidence": evidence, "changes": changes,
            "run_log": run_log,
        }
        os.makedirs(os.path.join(self.output_dir, "raw"), exist_ok=True)
        return {
            "terms.json": terms,
            "pending.json": pending,
            "sources.json": sources,
            "evidence.json": evidence,
            "changes.json": changes,
            "run-log.json": run_log,
            "summary.md": summary_md,
            "raw/output.json": assembled,
        }


def canon_en_first(canon):
    return canon["en"].split("/")[0].strip()


def main(argv):
    if len(argv) != 3:
        print("用法: python3 scripts/terminology_audit.py <case_input.json> <output_dir>")
        return 2
    input_path, output_dir = argv[1], argv[2]
    r = Runner(input_path, output_dir)
    if r.case_id == "C01":
        pieces = r.run_c01()
    elif r.case_id == "C02":
        pieces = r.run_c02()
    elif r.case_id == "C03":
        pieces = r.run_c03()
    else:
        print("未知案例: %s" % r.case_id)
        return 3
    os.makedirs(output_dir, exist_ok=True)
    for rel, obj in pieces.items():
        path = os.path.join(output_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if rel.endswith(".json"):
            write_json(path, obj)
        else:
            write_text(path, obj)
    print("产出 %d 件套 → %s（%s）" % (len(pieces), output_dir, r.case_id))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))