# 专业领域中英术语库建设 Skill（多孔材料气体吸附与孔结构表征）

离线、确定性的中英术语库建表/审计 Skill。领域：**多孔材料的气体吸附与孔结构表征**
（氮气物理吸附法测定比表面积与孔径分布）。

## 目录结构

```
SKILL.md                     Skill 入口
SUBMISSION.md                提交说明（好任务/好作品/好效果）
README.md                    本说明
LICENSES.md                  材料与许可说明
src/reproduce.py             复现入口（跑满 C01/C02/C03）
scripts/terminology_audit.py 可执行核心（建表/审计）
resources/term-base.json     既有词库资源（版本化）
references/output-checks.md  输出结构自检清单
public-task/                 自冻结公开建表任务（C01/C02/C03 + 材料 + 来源卡）
run-outputs/C0X/             三案例八件套运行产物
validation/                  增益对照（paired-comparison.md + paired-data.json）
```

## 最小复现

```bash
python3 src/reproduce.py
```

产物写入 `run-outputs/C01|C02|C03/`（八件套）。仅用标准库，无网络依赖。

## 来源与许可
4 篇英文文献 + 4 项中文标准/专著，外加 1 个「同一论文不同入口」的重复登记；全文
未随包分发，题录/DOI 可独立核验。详见 `LICENSES.md` 与 `public-task/freeze-manifest.json`。