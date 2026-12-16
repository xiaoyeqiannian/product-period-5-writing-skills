# public-task 输出要求（output-requirements）

每个案例（C01 / C02 / C03）的 Skill 运行都必须在其输出目录下产出完整输出契约的**八件套**，
使评审可把每一条目回溯到其来源、并比对修改前后状态：

| 文件 | 最低内容 |
|---|---|
| `terms.json` | 稳定 ID、中文、英文、子方向、简要定义、使用边界、别名、证据 ID、收录状态（`collected`；评审状态单独记录） |
| `pending.json` | 无法确认/证据不足/访问受限的条目，附原因（`missing` / `unread` / `access_failed` / `concept_mismatch` 或自定义原因） |
| `sources.json` | 本案例实际使用到的来源（文献标识 + 来源卡关联） |
| `evidence.json` | 文献标识、真实原文短摘录、具体位置、实际阅读范围、条目关联（`excerpt_kind` 必须区分 `verbatim_standard_definition` / `equation` / `context_summary`） |
| `changes.json` | 修改记录：修改前后值、合并去向、来源去重迁移；不得静默删除 |
| `run-log.json` | 执行条件、入口 input.json、实际工具、步骤、耗时、未完成部分 |
| `summary.md` | 每个案例的可读小结：做了什么、发现什么问题、如何修订、剩余缺口 |
| `raw/output.json` | 脚本原始输出（保留人工修订前的原始态，供复核） |

## 硬约束
- 只使用随包分发的离线材料，不联网。
- 不得为凑数量编造术语；关键词出现不等于确立定义。
- 重复词形仅在给出理由时合并。
- 无法确认时进待补证表并说明原因；访问受限不得编造引文或静默删条目。