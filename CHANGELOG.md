# Changelog

面向用户的公开变更记录，按版本倒序排列。迭代与发版流程见[更新与发版流程](docs/releasing.md)。

## [Unreleased]

当前准备首个基线版本 `0.1.0`（尚未打 tag）。

### 新增

- 新增 Antigravity 原生插件 manifest（`.antigravity-plugin/plugin.json`），由 `plugin-catalog.json` 与 `scripts/sync_plugin_metadata.py` 统一生成。
- 新增 DSH 插件包入口（`package.json`、`cordis.patch.yml`、`dsh/`）与零依赖文档审计脚本 `audit_docs.py`。
- 新增精确契约参考（`reference-rules.md`）、发布变更与迁移（`release-notes-rules.md`）、Monorepo 多包布局规范与双语 README 约定。
- 建立分支开发、`main` 即稳定发布态与语义化版本 tag 的更新迭代流程（[docs/releasing.md](docs/releasing.md)）。

### 调整

- 将原有六个显式专项技能收敛为单一显式入口 `project-docs`（保留隐式 `project-docs-progress`），详见 [ADR 0002](docs/adr/0002-consolidate-explicit-doc-skills.md)。
- 精简并重写全部 19 份技能入口与参考规范，去重并改为易扫读的清单与表格结构。
