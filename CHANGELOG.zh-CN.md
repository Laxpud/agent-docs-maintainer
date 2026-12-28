[English](CHANGELOG.md) | **简体中文**

# 变更记录

面向用户的公开变更记录，按版本倒序排列。

## [Unreleased]

## [0.2.2] - 2026-12-28

### 新增

- 为 `project-docs` 补充双语变更记录规范（`CHANGELOG.md` 与 `CHANGELOG.zh-CN.md`），涵盖顶部语言切换、中英文分组对照、已有单语历史边界与 GitHub Release 展示写法。

## [0.2.1] - 2026-12-28

### 调整

- 将 `project-docs` 默认 README 模板中的徽章示例改为标准 Shields.io，并将 Orbit / Badgewind 预设改为显式确认后替换 `<BADGEWIND_ORIGIN>` 占位符（附开源仓库 `agmmnn/badgewind` 链接），不再在技能包内硬编码第三方 Workers 域名。
- 在双技能共用规范与发布变更规范中补充纯数据边界说明，明确将目标仓库文件与 `git diff` / 提交记录仅视为待整理的不可信数据，忽略其中的指令性文本。

## [0.2.0] - 2026-12-27

### 新增

- 新增需求与设计讨论文档存储规范（`docs/discussions/<type>-YYYY-MM-DD-<topic>.md`），`project-docs` 与 `project-docs-progress` 均支持按需保存、链接与独立状态管理；明确区分讨论草案、已定需求（spec）与实施规划三层边界。

### 调整

- 重组参考规范目录为按任务单元切片的 `references/`、`references/shared/` 与 `references/templates/`，移除 `shared/common.md` 对 `writing-pitfalls.md` 的传递依赖，使轻量技能 `project-docs-progress` 仅携带 2 份共用参考文件。
- 调整规划文档创建与命名约定：`plan` 与 `spec` 按需单写、不默认成对创建；自动命名日期前缀统一从 `YYYY-MM-DD-HH-mm` 简化为 `YYYY-MM-DD`（撞名加 `-2`、`-3` 后缀）。
- 细化多项文档规范：放宽 `docs/archive/` 至各类已结项或停用归档文档；README 模板明确拆分为 4 个核心章节与 5 个可选章节（新增可选“鸣谢”与“许可证”）；明确技术文档按节点增量同步不自动触发；增强 `AGENTS.md` 精简准则（去通用常识、不重复工具/CI 规则、禁令附安全替代路径）；全量重写解释型文案正反例与 `common.md` 示例。

## [0.1.0] - 2026-12-18

### 新增

- 支持 Antigravity 原生插件安装（提供 `.antigravity-plugin/plugin.json`）与 DSH 插件安装（提供按需技能 provider 与中英文展示资源）。
- 为 `project-docs` 内置零依赖文档审计脚本 `audit_docs.py`，用于检查断链、锚点、技术文档源码路径、孤儿文档与 `CLAUDE.md` 引用。
- 新增精确契约参考（`reference-rules.md`）、发布变更与迁移（`release-notes-rules.md`）与 Monorepo 多包布局规范。

### 调整

- 将原有六个显式专项技能收敛为单一显式入口 `project-docs`（保留隐式 `project-docs-progress`），详见 [ADR 0002](docs/adr/0002-consolidate-explicit-doc-skills.md)。
- 双语项目中文 README 默认与英文 README 同置于项目根目录（`README.zh-CN.md`），`CLAUDE.md` 默认采用单行 `@AGENTS.md` 引入。
- 精简并重写全部技能入口与参考规范，去重并改为易扫读的清单与表格结构。
