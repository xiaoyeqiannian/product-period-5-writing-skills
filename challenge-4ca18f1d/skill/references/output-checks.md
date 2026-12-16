# 输出结构自检清单（references/output-checks）

对每个案例 `run-outputs/C0X/`，提交前逐项确认：

- [ ] `terms.json`：每条含 `id / zh / zh_aliases / en / en_aliases / subfield /
  definition / usage_boundary / evidence_ids / status / review_status / origin`。
- [ ] `pending.json`：无法确认的条目附原因（`missing / unread / access_failed /
  concept_mismatch / location_unverified` 等），不空谈。
- [ ] `sources.json`：只列本案例实际使用的来源；与 `source-cards/` 是同一材料的
  结构化版 vs 阅读版，不重复计数。
- [ ] `evidence.json`：每条含 `source_id / term_ids / excerpt / locator /
  excerpt_kind / reading_scope / full_text_status`；`excerpt_kind` 区分
  `verbatim_standard_definition` / `equation` / `context_summary`。
- [ ] `changes.json`：修订/维护记录含 `before / after / reason`；合并记 `merged_into`；
  来源去重记迁移；无静默删除。
- [ ] `run-log.json`：含入口、执行条件、实际工具、步骤与未完成部分。
- [ ] `summary.md`：可读小结（做了什么 / 发现什么 / 如何修订 / 剩余缺口）。
- [ ] `raw/output.json`：保留原始输出态（供复核「人工修订前」的原始结果）。
- [ ] 无账号/口令/令牌/API Key；无二进制文件。

## 结构检查 ≠ 学术核验
本清单只保证结构可查，不替代对术语正确性与证据真实性的学术核验。