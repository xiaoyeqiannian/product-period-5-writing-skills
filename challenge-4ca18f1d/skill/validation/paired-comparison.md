# 增益对照（paired-comparison）

## 对照协议（唯一变量 = Skill 及其资源）
- 两组读取**相同的公开题面与材料**：`public-task/` 的 C01/C02/C03 input.json 与
  `materials/`（sources.json + source-cards/ 等），无任何内部参考输出。
- 基础组（baseline）：无 Skill 资源的 Agent 一次性直接回答「整理术语表 / 建表 /
  维护旧表」，不落盘结构化八件套、不强制去重、不强制逐条证据关联。
- Skill 组（treatment）：本 Skill（`resources/term-base.json` + `terminology_audit.py`）
  落盘八件套，`src/reproduce.py` 真实跑满三案例。
- 预算/模型/工具：离线、纯标准库脚本；同一输入多次运行逐字节一致。

## 本目录事实范围（诚实声明）
`paired-data.json` 的 `skill_side` 是本 Work **实际运行**产出的可核实事实（可直接在
`run-outputs/C0X/` 逐文件核对）；`base_side` 列的是「原始材料本身不含、需专门实现」
的确定性机械保证（去重、证据关联、改动记录、幂等复跑），以结构差异表述，
**不是数值基准分数**。基础组的逐字直接回答尚未作为独立运行采集，属待补实测，
下一轮以「同一输入跑一次无 Skill 的基座 Agent 并落盘原始回答」补齐，不据此编造增益数值。

## 观察到的确定性差异（可核实）
| 维度 | 基础组（无 Skill） | Skill 组（实测） |
|---|---|---|
| 落盘契约 | 一次性回答，无固定八件套 | 每案例八件套（terms/pending/sources/evidence/changes/run-log/summary + raw） |
| 重复词形 | 依赖 Agent 自行判断，无强制记录 | 「孔容/孔体积」合并并记 `merged_into=T2`，保留稳定 ID |
| 逐条证据 | 依赖 Agent 记忆，易丢失出处 | 每条术语 `evidence_ids` → source-cards 的 excerpt/locator/reading_scope |
| 修改可回溯 | 无前后值对照 | `changes.json` 记 before/after/reason，来源去重迁移动线清晰 |
| 复跑一致性 | 每次回答可能不同 | 确定性脚本，同一输入逐字节一致（时间戳除外） |
| 越界诚实 | 可能顺势编造 | 无法确认/访问受限进 `pending.json`，`context_summary` 明确标注非逐字 |