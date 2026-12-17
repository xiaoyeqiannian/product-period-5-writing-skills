# SUBMISSION：LaTeX 写作与编译（Writing 13）

- 题号：`product-arena-07-865de7e4`（玻尔 AI 产品挑战赛 2026-12 第 5 期）
- 作品：**LaTeX Evidence Build v3.0.0**（可移植 Skill，纯文本、标准库、无第三方 Python 依赖）
- 入口：`SKILL.md`；运行资源：`references/`、`scripts/`、`tests/`、`examples/`
- 公开仓库：<https://github.com/xiaoyeqiannian/product-period-5-writing-skills/tree/main/product-arena-07-865de7e4>
- 说明：本包是参赛 Skill 本身。下面引用的运行结果是**本地合成验证**，不是平台固定案例成绩，也不是官方得分；正式评分由平台独立评审完成。

## 好任务

这道题要求的不是“把 LaTeX 跑通一次”，而是让作者拿到**可编辑、可复核、可继续维护**的稿件，并能在真实模板和缺包/缺字体的离线环境里说清楚：哪里坏了、为什么改、改完怎么验证、哪些问题还没解决。

因此好任务应满足三个条件：

1. **面向真实写作流程**：覆盖检查、修复、编译、参考文献收敛、源文对照、交付核验；不能只给一段“报错就重装”的空泛建议。
2. **科学含义优先**：表格里的数值、正负号、单位、指数和交叉引用不能因为排版而静默改变；缺字体、缺宏包或模板冲突必须如实记录，不能靠编造、删内容或偷偷换模板过关。
3. **机器可判定的步骤自动化，需要判断的步骤交还作者**：诊断、编译、依赖记录、摘要核验和差异定位交给脚本；模板取舍、科学结论、视觉版面和是否允许替换字体由使用者决定，并留下证据。

本作品的边界也来自这个任务定义：不自动重写科学内容，不伪造参考文献，不把本地合成测试包装成平台成绩；如果环境缺的是类文件、字体或后端且任务不允许替换，就明确报告阻塞和补救办法。

## 好作品

**版本 3.0.0** 在原有 bounded LaTeX 构建流程上，补齐了三条经过真实编译/回放验证的证据能力，并保持失败关闭：

- **核心流程**（`SKILL.md` + `scripts/latex_audit.py`）：项目检查、引擎选择、限定轮次的编译、日志诊断、参考文献收敛、结构分析、前后差异清单与证据报告。编译通过只表示语法/引用检查通过，**不等于**科学或版面验收通过。
- **数值核稿**（`scripts/quantities.py` + `references/numeric-fidelity.md`）：把原文与草稿各自独立转写为“唯一标签 + 一条数值”，按标签比较符号、数值、指数和单位。它能抓住“数字集合没变但两行互换”的错误；重复标签、不支持的写法和不配对的 `$` 直接报错（退出码 0/1/2），并显式说明只比较转写文本、不替代 PDF 抽取与人工核对。
- **真实输入交付**（`scripts/inputs.py` + `references/dependency-delivery.md`）：以 Tectonic `--makefile-rules` 记录的依赖为准，把实际读取的输入复制到**新交付目录**并在那里生成 `delivery-manifest.json`，不再把清单写回源目录。自身路径规范化到项目相对路径；越界路径、非空目标、缺失输入、不支持的多规则语法都失败关闭；外部系统字体只能通过显式 `--omit-prefix` 省略并写入 `omitted_inputs`。本地还实测发现 Tectonic 0.17.0 在 `--outdir` 下会把相对 `\input` 误记成 `OUTDIR/...`，因此文档明确要求用不带 `--outdir` 的一次性副本记录依赖，工具拒绝把不存在的记录路径当成输入。
- **可选字体探针**（`scripts/family.py` + `references/font-substitution.md`）：仅在任务明确允许替换字体时，用最小四字面样张实际编译并通过 `pdffonts` 核验嵌入，才返回 TU 声明；只在工作副本插入，不自动修改原稿，不分发系统字体，并明确说明样张通过不等于全稿字形覆盖。
- **可运行示例与测试**：`examples/minimal-example.md` 给出至少一组输入、调用方式和示意输出；`tests/test_helpers.py` 共 11 个标准库测试，覆盖交付清单、越界/缺失拒绝、带空格路径、外部字体显式省略、数值互换、单位/符号/指数、重复标签和不配对数学定界符等。`references/usage.md` 给出完整命令、限制和运行测试的方法。
- **交付物**：`SKILL.md`、`SUBMISSION.md`、`GITHUB_URL.txt`、`LICENSE.txt`、4 个参考文档、5 个脚本、1 个测试文件、1 个示例文件。全部为 UTF-8 文本，不使用符号链接，不包含二进制或缓存文件。

本地端到端合成运行（不是平台案例）使用真实 Tectonic 0.17.0 和 Poppler 工具完成：原稿因默认粗体字面缺失失败 → 探针选出四个实际嵌入的 Times New Roman 字面 → 100 行 `longtable` 3 页、粗体表头与续页表头均存在 → 交付只含 `main.tex` 与 `part.tex`（系统字体列入 `omitted_inputs`）→ 从交付副本重新编译，页码与 `pdftotext` 输出一致（哈希不同，因此不宣称字节一致）→ 数值互换探针准确报出 `S041`/`S042` 两个锚点，行重排不误报 → `delivery_check.py` 返回 `checked`（语义与视觉审查明确为 `not_performed`）。详细证据在 Work 的 `attempts/att-323fee7d17/run/synthetic-20261217T143126Z/` 下。

## 好效果

**可核对的结果，而不是口头承诺：**

| 项目 | 本地实测结果 | 证据/限制 |
| --- | --- | --- |
| 辅助模块测试 | 11 个测试全部通过 | `python3 -B -m unittest discover -s tests -p 'test_*.py'`；无 TeX 依赖 |
| 真实缺字面诊断 | 原稿报告 `TU/lmr/bx/n/10` 不可加载并定位到日志/行 | 合成项目 `work/build-original.json` |
| 字体替换实际效果 | 四字面样张嵌入检查通过；最终 PDF 嵌入 Times New Roman 常规与粗体；XML 映射显示表头粗体使用粗体字面 | `work/probes/probe0/fonts.txt`、`output/font-map.xml`；未做模型视觉审查 |
| 跨页长表 | 100 行表格 3 页，粗体主表头与续页表头均保留 | `output/main.pdf`、`output/pdf-text.txt` |
| 记录输入交付 | `delivery-manifest.json` 在交付目录内；源目录未被写入清单；越界/缺失/非空目标失败关闭 | 11 个单元测试与 `work/inputs.*`；Tectonic `--outdir` 误记问题已复现并规避 |
| 从交付副本重编 | 3 页、提取文本一致；PDF 哈希不同（60 字节差异） | `output/BUILD.md`；**不宣称字节级可复现** |
| 数值核稿 | 互换 `S041`/`S042` 退出 1 并逐字段报告；行重排退出 0；交付数值与原文一致 | `output/numeric-review.json`；只验证转写文本，不替代人工视觉/语义检查 |
| 交付闸门自检 | `delivery_check.py` 返回 `checked`，语义/视觉审查明确 `not_performed` | `work/delivery-check.json` |

**诚实边界**：上述结果来自本地合成演示与真实 Tectonic 编译，不能证明平台固定案例已经通过，也不构成官方分数；平台 `human_review_only` 的正式结果需由平台评审给出。本作品在证据不足时会保留 `blocked`/`not_run` 状态，不把计划或本地闸门通过写成成功。
