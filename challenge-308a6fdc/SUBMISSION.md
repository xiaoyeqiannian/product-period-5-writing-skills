# SUBMISSION：学术论文写作（evidence-grounded-manuscript）

## 好任务

这道题解决的是「从分散的科研材料写出一份可编辑、可逐条复核的学术稿件」：材料里同时有事实底稿、实验记录、表格、图注、参考文献与任务约束，通用写作 Agent 容易在数值、单位、样本量、统计含义、比较对象、引文对应和章节完整性上出现无声漂移，作者拿到流畅稿子后仍要逐条回查。本 Skill 聚焦材料转写、事实一致、引用对应与章节完整，产出真正可进入修改环节的稿件，而不是写作建议。

明确不处理的情况：不联网检索、不补造缺失数据或文献元数据、不代替作者做伦理或投稿决定；材料缺失、冲突或无法读取时如实标注 `partial`、`unresolved` 或 `uncertainty`。

## 好作品

入口 `SKILL.md` 给出 `name`/`description` frontmatter 与完整工作流：定契约 → 写作前清点材料 → 建立事实账本 → 按请求结构起草 → 论断绑定证据 → 保守处理引文 → 尽早保存并自检 → 运行交付审计。

- **交付物**：`manuscript.md`（或任务要求的可编辑格式，如 DOCX 须同时提供真实 PDF/PNG 预览）；`evidence-map.json`（逐条论断到来源文件与定位的映射）；`change-log.json`（动作、理由、待确认项、未解决问题）；`result.json`（保留原 `case_id` 与全部原 `output_contract` 字段，含 `status`、`sources`、`uncertainty` 与修改记录）。
- **`references/result-contract.md`**：`result.json`、证据映射与修改日志的最小字段约定，兼容对象或列表形态的合同字段。
- **`scripts/audit_delivery.py`**（Python 3 标准库，无第三方依赖）：只读审计交付物，检查 `case_id`、`output_contract` 字段、`status`/`sources`/`uncertainty`、证据记录必需字段与唯一 `evidence_id`、`source_file` 是否存在、`derived` 是否有可复算说明、修改记录的 `evidence_ids` 引用、交付物存在且非空、Office 交付是否有真实预览、数字是否能在提供材料中找到上下文来源，以及 `complete` 状态下每条 warning 是否已有处置记录。数字匹配只是复核提示，不是事实正确性的证明；提示需按对象、单位与来源上下文人工核对。
- **`examples/minimal-example.md`**：一组明确标注为示例的合成输入、调用命令与示意输出，不是正式案例或基准分数。

调用方式：平台把 Skill 安装到 `/skills/weekly-skill`，运行时读取 `/input/task.md`、`/input/case.json` 与全部材料，在 `/app/work` 工作，最终交付写入 `/app/output`。不依赖第三方包或网络。

## 好效果

- **交付审计自测（合成示例，见 `examples/minimal-example.md`）**：合规交付返回 `ok: true`；清空稿件后返回 `ok: false` 并报出 `editable deliverable is empty or unreadable`。
- **本地配对评审（3 个合成案例 film / review / survey，paper-paired-editorial-v2）**：基础 Agent 效果分 40 / 39 / 40，加载本 Skill 后 40 / 40 / 40（review 案补上了撤稿来源定位）；效率增益未得到证明；该本地评审不是平台隐藏案例的官方分数。
- **平台记录**：往期正式提交 93156 的官方终分为 67.3333（scoreIsFinal=true）。本次提交保持其三个运行文件（`SKILL.md`、`references/result-contract.md`、`scripts/audit_delivery.py`）逐字节不变，仅补充公开 GitHub 链接、本说明与最小示例；隐藏案例的实际评分由平台运行后给出。
- **公开链接**：`https://github.com/xiaoyeqiannian/product-period-5-writing-skills/tree/main/challenge-308a6fdc`（公开仓库，未登录可读）。
