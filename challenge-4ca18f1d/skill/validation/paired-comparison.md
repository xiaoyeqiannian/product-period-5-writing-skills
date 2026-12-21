# 增益对照（paired-comparison）

## 1. 对照协议（同输入 / 同模型 / 同工具预算，唯一变量 = Skill）
- 两臂读取同一份公开任务副本 `public-task/`（C01/C02/C03 input.json + materials/ + source-cards/，20 文件），
  输入摘要 sha256 `ed68d712cb377c15b81ba64f6df06e919da155746c0f8005a17c09d5876fa36f`；不提供任何内部参考输出。
- 模型与环境：两臂均由同一默认模型 `deepseek-v4.1-flash-1214` 的独立空上下文子代理在 DSH 中执行，
  离线、仅标准库、不联网；每臂工具调用预算上限 15 次。
- 唯一变量：基础臂不加载 Skill；Skill 臂加载 `SKILL.md` 并调用 `scripts/terminology_audit.py`
  与 `resources/term-base.json`，由 `src/reproduce.py` 驱动落盘八件套。
- 实测时间（同一目录写出八件套的墙钟时刻）：基础臂 138s，Skill 臂 29s（约 4.8×）。
  自报工具调用：基础臂 6 次、Skill 臂 9 次（含读 SKILL.md 与 3 次脚本调用；口径不等量，
  效率结论以实测产物墙钟时间为准）。

## 2. 实测结果（两臂各 1 次独立运行，原始基础臂产物内嵌于 paired-data.json）
| 案例 | 基础臂质量检查 | Skill 臂质量检查 | 差值 | 关键观察 |
|---|---:|---:|---:|---|
| C01 | 0.8000 | 0.9000 | +0.1000 | 基础臂保留 T3 合并记录（7 行含 merged）且补证补齐；Skill 臂删去 T3 行但归并记录在 changes |
| C02 | 0.8889 | 0.8889 | +0.0000 | 两臂均覆盖 6 主题；基础臂把 T2 总孔体积证据缺口显式进 pending，并标注 `missing` |
| C03 | 0.7692 | 0.9231 | +0.1539 | 两臂均完成 R1–R6、T3→T2、s09→s04；基础臂另增 T8/T9 并修正 T7 |
| 均值 | 0.8194 | 0.9040 | +0.0846 | 13–19 项确定性检查通过率均值 |

- 基础臂实测产出（terms/pending/sources/evidence/changes/run-log/summary）已完整内嵌在
  `paired-data.json → base_side.outputs`，可就地核对，不依赖包外文件。
- Skill 臂产物即 `run-outputs/C0X/` 八件套（可逐文件核对）；其 checks 同列于 `paired-data.json → checks`。

## 3. 诚实限制
- 每臂每案例只有 1 次独立运行；检查为确定性结构与关联检查，未做语义盲审；本地质量差
  +0.0846 不应外推为官方评分差。
- 两臂共享同一限制：来源全文未随包分发，逐字引文/标准条款号/页次缺口均如实进入 pending。
- 基础臂输出使用顶层包装对象（`{"case_id":..., "terms":[...]}`），Skill 臂使用裸数组；
  比较前两臂均按同一解析规则归一化，不因格式偏好扣分。
- 以上是自冻结 3 案例上的离线实测，不是官方榜单分数，也未声称联网检索。
