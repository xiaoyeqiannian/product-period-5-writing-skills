#!/usr/bin/env python3
"""Extract yellow-highlighted candidate anchors and full text from a .docx (stdlib-only).

Uses ElementTree and zipfile. Reads input.json for candidate_groups (fold rules) and emits
the resolved candidate list applied to the docx, plus the flat full text.

Conventions enforced here (match the frozen anchor contract):
- Only **yellow** highlights are candidate anchors; other highlight colors are counted but
  ignored (reported in notes).
- A candidate_group corresponds to ONE candidate id; by default only the first member is
  highlighted (label_on:first_member). If extra members also appear highlighted, they are
  reported in notes, NOT silently renumbered into separate candidates.
- The group's numeric suffix is cross-checked against its document sequence position; a
  mismatch is reported in notes (the script does NOT silently renumber).

Usage:
  python3 extract_candidates.py <input.json> <docx_path> [--dump-json OUT.json]
"""
import json
import re
import sys
import zipfile

from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def extract(path):
    paragraphs, highlights, positions, supplements = [], [], [], {}
    others = 0
    def content(node):
        return "".join(t.text or "" for t in node.iter(W+"t"))
    with zipfile.ZipFile(path) as src:
        root = ET.fromstring(src.read("word/document.xml"))
        for i, para in enumerate(root.iter(W+"p")):
            text = content(para)
            paragraphs.append(text)
            for run in para.iter(W+"r"):
                color = run.find(W+"rPr/"+W+"highlight")
                if color is None or not content(run).strip():
                    continue
                if color.get(W+"val") == "yellow":
                    highlights.append((content(run), text))
                    positions.append(i)
                else:
                    others += 1
        for name in src.namelist():
            if re.fullmatch(r"word/(comments|footnotes|endnotes|header[0-9]+|footer[0-9]+)\.xml", name):
                supplements[name] = [content(p) for p in ET.fromstring(src.read(name)).iter(W+"p")]
    return highlights, others, positions, paragraphs, supplements


def _member_hit(text, member):
    m = (member or "").strip()
    if not m:
        return False
    return m in text or text.strip().startswith(m)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    inp = json.load(open(sys.argv[1], encoding="utf-8"))
    docx_path = sys.argv[2]
    case_id = inp.get("case_id", "C0X")
    groups = inp.get("candidate_groups", []) or []

    highlights, non_yellow, positions, paragraphs, supplements = extract(docx_path)  # list[(text, paragraph)]
    notes = []
    if non_yellow:
        notes.append("ignored non-yellow highlights: %d" % non_yellow)

    dump = None
    if "--dump-json" in sys.argv:
        dump = sys.argv[sys.argv.index("--dump-json") + 1]

    # Resolve each group to (anchor_index, group). Primary match = first-member text whose
    # paragraph also contains paragraph_anchor (anchor prefers, not just fallback).
    group_anchor = {}  # highlight_index -> group dict
    for g in groups:
        gid = g.get("id")
        members = g.get("members", []) or []
        anchor = (g.get("paragraph_anchor") or "").strip()
        first = (members[0] or "").strip() if members else ""
        hit = None
        if first:
            for i, (t, p) in enumerate(highlights):
                if i in group_anchor:
                    continue
                if _member_hit(t, first) and anchor and anchor in p:
                    hit = i
                    break
            if hit is None and not anchor:
                matches = [i for i,(t,_) in enumerate(highlights)
                           if i not in group_anchor and _member_hit(t, first)]
                if len(matches) == 1:
                    hit = matches[0]
        if hit is not None:
            group_anchor[hit] = g
        else:
            notes.append("group %s anchor not located" % gid)

    # Detect extra member highlights (label_on deviation): any OTHER yellow run that matches a
    # non-first member of a group. Do not renumber them; just surface for the agent to review.
    extra_member = {}
    for owner, g in group_anchor.items():
        members = g.get("members", []) or []
        tail = [m.strip() for m in members[1:] if m and m.strip()]
        if not tail:
            continue
        for i, (t, p) in enumerate(highlights):
            if i in group_anchor:
                continue
            if i > owner and positions[i] == positions[owner] and any(_member_hit(t, m) for m in tail):
                extra_member[i] = owner
    for i in sorted(extra_member):
        notes.append("extra member highlight folded (idx %d, text=%r)" %
                     (i, highlights[i][0][:20]))

    counter = 1
    candidates = []
    for i, (t, p) in enumerate(highlights):
        if i in group_anchor:
            g = group_anchor[i]
            gid = g.get("id")
            m = re.search(r"-(\d+)$", gid or "")
            if m:
                expected = int(m.group(1))
                if expected != counter:
                    notes.append("group %s numeric suffix %d != sequence position %d" %
                                 (gid, expected, counter))
                counter = expected + 1
            candidates.append({
                "candidate_id": gid,
                "kind": "group",
                "anchor_text": t,
                "members": g.get("members"),
                "paragraph": p,
                "reference_boundary": g.get("reference_boundary"),
            })
            continue
        if i in extra_member:
            # keep it visible but do not give it a fresh candidate id
            continue
        candidates.append({
            "candidate_id": "%s-%d" % (case_id, counter),
            "kind": "single",
            "anchor_text": t,
            "paragraph": p,
        })
        counter += 1

    for c, i in zip(candidates, (j for j in range(len(highlights)) if j not in extra_member)):
        c["paragraph_index"] = positions[i]
        c["yellow_indices"] = [i] + [j for j,k in extra_member.items() if k == i]
    result = {
        "paragraphs": paragraphs,
        "supplements": supplements,
        "yellow": [{"paragraph_index": i, "text": t} for i,(t,_) in zip(positions,highlights)],
        "case_id": case_id,
        "highlight_count": len(highlights),
        "candidate_groups": [g.get("id") for g in groups],
        "candidates": candidates,
        "total_candidates": len(candidates),
        "notes": notes,
    }

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print(payload)
    if dump:
        open(dump, "w", encoding="utf-8").write(payload)


if __name__ == "__main__":
    main()