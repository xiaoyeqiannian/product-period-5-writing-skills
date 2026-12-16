---
name: 专业领域中英术语库建设（多孔材料气体吸附与孔结构表征）
description: >-
  面向「科研写作｜专业领域中英术语库建设」的离线确定性术语库建表 Skill。
  适用领域：多孔材料的气体吸附与孔结构表征（氮气物理吸附法测定比表面积与孔径分布）。
  从既有词库/来源卡/变更请求中核对、建表与维护中英术语，逐条给出含义、使用边界、
  别名、证据 ID 与收录状态，产出可回查的 eight-piece 输出契约
  （terms/pending/sources/evidence/changes/run-log/summary + raw/output.json）。
  明确不处理：本领域之外的问题；不作联网检索主张；不编造引文或术语。
---

# 专业领域中英术语库建设 Skill

## 何时使用
- 需要核对一份已有多孔材料吸附/孔结构术语表（C01 型：术语积累成果评审）。
- 需要从随包离线来源卡新建可维护的中英术语表（C02 型：公开任务复跑建表）。
- 需要按变更请求维护旧表、去重来源、记录修改前后值（C03 型：证据与维护）。

## 入口与产物
- 运行入口：`src/reproduce.py`（驱动脚本，跑满 C01/C02/C03）。
- 可执行核心：`scripts/terminology_audit.py <case_input.json> <output_dir>`。
- 既有词库资源：`resources/term-base.json`（版本化、逐条证据指向来源卡）。
- 公开建表任务：`public-task/`（C01/C02/C03 input.json + materials + source-cards）。

每个案例输出目录产出八件套：`terms.json` `pending.json` `sources.json`
`evidence.json` `changes.json` `run-log.json` `summary.md` + `raw/output.json`。

## 判断规则（离线、确定性）
1. 读取任务与材料 → 整理候选 → 读来源卡 → 核对中英概念对应 → 归并重复表达 →
   输出正式表 + 待补证表 → 检查证据关联 → 保存运行与版本变化。
2. 重复词形只在给出理由时合并，保留稳定 ID 并记录 `merged_into`。
3. 证据短摘录区分 `verbatim_standard_definition`（规范名）/ `equation`（公式）/
   `context_summary`（情境摘要，非逐字）；全文未取得时标注 `not_obtained`，
   无法确认的逐字条款进待补证表，绝不编造。
4. 只使用随包离线材料，无网络、无随机数；同一输入多次运行逐字节一致（时间戳除外）。

## 调用示例
```bash
python3 scripts/terminology_audit.py public-task/cases/C01/input.json run-outputs/C01
python3 scripts/terminology_audit.py public-task/cases/C02/input.json run-outputs/C02
python3 scripts/terminology_audit.py public-task/cases/C03/input.json run-outputs/C03
```