---
name: project-docs
description: Use only when explicitly invoked to initialize, reorganize, review, or maintain project documentation, README, usage/reference guides, changelogs, planning docs, architecture/ADRs, or AGENTS/CLAUDE guidance.
disable-model-invocation: true
---

# 项目文档维护

读取[共同约定](references/common-writing-rules.md)。先根据用户要求确定本次任务范围（初始化缺口、局部修订、专项审查或全库整理），只读取下表命中的规范；创建或实质重写时再读模板，未涉及的类型不读。

| 任务或文档类型 | 先读规范 | 模板 |
| --- | --- | --- |
| 文档整理、去重或迁移 | [整理与迁移](references/refactor-rules.md) | 按下方文档类型选择 |
| README / 正式翻译 | [README 约定](references/readme-rules.md)；创建或调整徽章时并读[徽章规范](references/readme-badge-rules.md) | [README 模板](references/readme-template.md) |
| 日常使用说明 | [使用说明](references/usage-rules.md) | 内含示例 |
| CLI / 配置 / API 精确契约参考 | [契约参考](references/reference-rules.md) | 内含示例 |
| 发布变更记录与升级迁移（CHANGELOG） | [发布与迁移](references/release-notes-rules.md) | 内含示例 |
| TODO / roadmap / milestone / backlog | [规划职责](references/planning-rules.md) | [规划模板](references/planning-templates.md) |
| plan/spec 保存、阶段切换、归档或异常 | [生命周期](references/planning-lifecycle-rules.md)的相关章节 | 不规定 plan/spec 正文 |
| 架构、组件、流程、源码关系或本地开发入口 | [技术文档](references/architecture-rules.md) | [技术页](references/architecture-templates.md) |
| 重要架构或设计决定 | [ADR 规则与模板](references/architecture-adr-rules.md) | 内含示例 |
| 目录 README 与 Monorepo 多包布局 | [目录与多包布局](references/readme-directory-rules.md) | — |
| AGENTS.md / CLAUDE.md / 局部规则 | [项目指导](references/guidance-rules.md) | 内含示例 |
| 解释性段落撰写、修改或审阅（非纯状态/链接改动） | [解释型文案](references/explanatory-writing-pitfalls.md) | 内含正反例 |

关键边界：
- 按真实需求建立文档，不生成空白套件，不为名称偏好搬走清晰的既有布局。
- 依据相关代码和配置说明当前实现，目标架构明确标注；文档工作不包含修改源码、擅自改写既有 plan/spec 或修改用户全局配置。
- 默认维护活动内容与未来安排，保留旧历史原文；每类事实保留一个维护位置，不把全部正文集中到单个文档。
- 执行整理、架构或指导文件核对且环境支持 Python 时，可优先运行[文档审计脚本](scripts/audit_docs.py)（支持 `--scope <路径>` 缩小检查范围）核对断链、锚点、技术页源码路径、孤儿文档与 `CLAUDE.md` 引用；无法执行时回退为按范围人工核对。
