# Changelog

面向用户的公开变更记录，按版本倒序排列。

## [Unreleased]

当前准备首个基线版本 `0.1.0`（尚未打 tag）。

### 新增

- 支持 Antigravity 原生插件安装（提供 `.antigravity-plugin/plugin.json`）与 DSH 插件安装（提供按需技能 provider 与中英文展示资源）。
- 为 `project-docs` 内置零依赖文档审计脚本 `audit_docs.py`，用于检查断链、锚点、技术文档源码路径、孤儿文档与 `CLAUDE.md` 引用。
- 新增精确契约参考（`reference-rules.md`）、发布变更与迁移（`release-notes-rules.md`）与 Monorepo 多包布局规范。

### 调整

- 将原有六个显式专项技能收敛为单一显式入口 `project-docs`（保留隐式 `project-docs-progress`），详见 [ADR 0002](docs/adr/0002-consolidate-explicit-doc-skills.md)。
- 双语项目中文 README 默认与英文 README 同置于项目根目录（`README.zh-CN.md`），`CLAUDE.md` 默认采用单行 `@AGENTS.md` 引入。
- 精简并重写全部技能入口与参考规范，去重并改为易扫读的清单与表格结构。
