# 最小调用示例（合成示例，非正式案例或基准分数）

以下输入与输出均为**示例**，用于说明接口与完整流程；不是平台固定案例，也不是官方评分结果。

## 示例输入

`/input/case.json`

```json
{
  "case_id": "demo-001",
  "output_contract": {
    "deliverable": "manuscript.md",
    "preserved_facts": []
  }
}
```

`/input/task.md`

```text
Write a short results paragraph from the supplied notes.
Deliver manuscript.md and result.json.
```

`/input/materials/notes.md`

```text
Group A: n=12, mean 5.2 MPa.
Group B: n=12, mean 6.4 MPa.
```

## 调用

```bash
python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --case /input/case.json \
  --output /app/output \
  --materials /input \
  --report /app/output/delivery-audit.json
```

## 示意输出

`/app/output/manuscript.md`

```text
Group A had n=12 and mean 5.2 MPa; Group B had n=12 and mean 6.4 MPa.
```

`/app/output/evidence-map.json`

```json
{
  "claims": [
    {
      "evidence_id": "E001",
      "manuscript_locator": "sentence 1",
      "claim": "Group A n=12 mean 5.2 MPa; Group B n=12 mean 6.4 MPa.",
      "source_file": "materials/notes.md",
      "source_locator": "lines 1-2",
      "support_type": "direct",
      "verification": "confirmed"
    }
  ]
}
```

`/app/output/change-log.json`

```json
{
  "changes": [
    {
      "action": "Wrote results paragraph",
      "reason": "Requested deliverable",
      "location": "manuscript.md",
      "evidence_ids": ["E001"]
    }
  ],
  "human_confirmation": [],
  "unresolved_issues": []
}
```

`/app/output/result.json`

```json
{
  "case_id": "demo-001",
  "deliverable": "manuscript.md",
  "preserved_facts": [],
  "evidence_map": "evidence-map.json",
  "change_log": "change-log.json",
  "status": "partial",
  "sources": ["materials/notes.md"],
  "uncertainty": ["Synthetic example; no inference beyond supplied means."]
}
```

`/app/output/delivery-audit.json`（示例运行结果）

```json
{
  "ok": true,
  "case_id": "demo-001",
  "status": "partial",
  "deliverable": "/app/output/manuscript.md",
  "errors": [],
  "warnings": [],
  "note": "Numeric matching is only a review prompt, not factual validation. Verify object, unit, claim, and source context independently."
}
```

负向示例：若把 `manuscript.md` 清空，同一命令返回 `ok: false`，`errors` 包含 `editable deliverable is empty or unreadable`。
