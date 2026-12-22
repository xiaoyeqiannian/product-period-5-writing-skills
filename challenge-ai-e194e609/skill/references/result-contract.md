# 输出契约（/app/output/result.json）

本文件定义本 Skill 的输出格式。评测器（Harbor / DeepSeek Harness）对 `/app/output/result.json` 做机器可读校验，并对逐段替换稿与保真核对表做程序检查 + AI 评审。

## 外层统一字段（必填）

```json
{
  "case_id": "C01",
  "result": { "...": "见下" },
  "evidence": { "...": "见下" },
  "status": "成功",
  "uncertainties": ["..."]
}
```

- `case_id`：固定案例编号，**必须与输入 case 的 `case_id` 逐字一致**（复制原样）；若输入未提供，用真实案例号（`C01` / `C02` / `C03`）。**禁止** `runtime-assigned`、`TODO`、空串等占位符。
- `status`：`成功` | `部分完成` | `无法判断` | `失败（+原因）`。
- `uncertainties`：字符串数组，记录未报告项、冲突、权限与适用边界。无问题可为空数组 `[]`。
- 若输入 case 含 `output_contract` 对象：`result.json` 必须**逐键覆盖**其声明的每个字段（外层或 result 内均算覆盖），不漏任何一键。

## result 结构（必填）

```json
"result": {
  "task_summary": "一句话说明本案例做了什么",
  "passages": [
    {
      "target_id": "E01",
      "locator": "材料中的段落号/行号/JSON 路径",
      "original": "原文逐字摘录",
      "replacement": "可直接替换的成稿",
      "unchanged": false,
      "unchanged_reason": null,
      "diagnosis": ["套话/空表态", "拔高"],
      "fidelity_checks": [
        {"dimension": "R1/研究状态与对象", "status": "ok", "note": "……"},
        {"dimension": "R1/数据及比较基准", "status": "ok", "note": "……"},
        {"dimension": "R1/术语与定义", "status": "ok", "note": "……"},
        {"dimension": "R1/方法步骤与方向", "status": "ok", "note": "……"},
        {"dimension": "R2/引文落点与归属", "status": "ok", "note": "……"},
        {"dimension": "R2/共同前提与否定范围", "status": "ok", "note": "……"},
        {"dimension": "R2/观测-解释-方案-示例区分", "status": "ok", "note": "……"},
        {"dimension": "R2/结论强度与适用边界", "status": "需复核", "note": "……"},
        {"dimension": "重大错误红线", "status": "ok", "note": "无新增数据/无方向反转/无因果改写/未移引文/未放大结论"}
      ]
    }
  ],
  "revised_manuscript": "可选但推荐：替换后全文（可直接核对衔接）"
}
```

- `passages` 必须覆盖输入中标定的**全部编号段落**（固定案例应为 E01–E08 共 8 条）。
- `fidelity_checks[].status`：`ok` | `需复核` | `受限`。
- `replacement` 必须是**可直接粘贴替换**的完整成稿（句子完整、非片段、非占位符）。
- **编辑目标 vs 锁定文本**：编号 + 黄色高亮定位的**是要改的表达**（AI 味所在，可整句重写）；**锁定项**只有数字/数值/单位、引文与参考文献条目、专有名词、物种名/术语/缩写、公式——它们在 `replacement` 中必须与 `original` 逐字符一致。若输入里声明了额外的"锁定文本 / 保护点 / 冻结详情"，以输入为准、逐字符保留。评测器的确定性程序会对"可精确比对的数字与引文"与"锁定段逐字符要求"做 0/1 核对，一处不匹配即该项记 0。

## evidence 结构（必填）

```json
"evidence": {
  "source_file": "读取的输入文件名（如 /input/case.json）",
  "method": "定位编号段落的方法（编号标记 / 高亮 / 路径）",
  "per_passage_locators": {"E01": "……", "E02": "……"}
}
```

## 自检范围

外层五字段必须独立存在。脚本从 JSON 内的 targets、edit_targets 或 passages 列表读取 target_id，以 original 或 text 逐字核对原文。若同条记录的 locked、protected、lock_spans、保护点或冻结给出原文中的字面片段，检查片段是否还在成稿中。脚本不读取 Word 样式，不能核验片段的归属、出现次数或含义。遇到其他结构须按任务要求逐项复核。只在完全交付且无未决项时标成功；局部缺证据标部分完成，无法定位材料标无法判断，执行中断标失败并注明原因。

## 硬性自检要点

1. `result.json` 可解析为 JSON。
2. 外层字段 `case_id/result/evidence/status/uncertainties` 齐全，`case_id` 非占位符。
3. `result.passages` 覆盖全部目标编号（E01–E08）。
4. 每条 passage 含 `original`（非空）与 `replacement`（非空、无占位符）。
5. `replacement` 中不得出现 `TODO`、`FIXME`、`{{...}}`、`[待补]`、`lorem` 等占位词。
6. 所有内容为 UTF-8 文本；不产出二进制。
7. 人工或模型逐段自查：`replacement` 中的数字、引文、专名、术语、公式与 `original` 逐字符比对一致；不一致即回改写（锁定文本 0/1 硬核对）。

## 缺失与异常规则（来自题面）
- 必需项目缺失 → 该缺失项目按 0 分；整份案例输出缺失 → 该案例 R 按 0 分。
- 组织方材料缺失、平台故障、评审无法判断 → 记录并复核，不视为选手缺失。