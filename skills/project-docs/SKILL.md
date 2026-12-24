---
name: project-docs
description: Use only when explicitly invoked to initialize, reorganize, review, or maintain project documentation, README, usage/reference guides, changelogs, planning/discussion docs, architecture/ADRs, or AGENTS/CLAUDE guidance.
disable-model-invocation: true
---

# 项目文档维护

先读[共同约定](references/shared/common.md)。按本次任务只读下表命中的规范；新建或实质重写时再读模板，未涉及类型不读。

| 任务或文档类型 | 先读规范 | 独立模板 |
| --- | --- | --- |
| 文档整理、去重或迁移 | [整理与迁移](references/refactor.md) | — |
| README / 正式翻译 / 目录与多包布局 | [README 约定](references/readme.md)；建或改徽章时加读[徽章规范](references/readme-badges.md) | [README 模板](references/templates/readme.md) |
| 日常使用说明 | [使用说明](references/usage.md)（内含示例） | — |
| CLI / 配置 / API 精确契约 | [契约参考](references/reference.md)（内含示例） | — |
| 发布变更与升级迁移（CHANGELOG） | [发布与迁移](references/release-notes.md)（内含示例） | — |
| TODO / roadmap / milestone / backlog | [规划职责](references/planning.md) | [规划模板](references/templates/planning.md) |
| plan / spec / 讨论文档保存、阶段切换或归档 | [生命周期](references/shared/planning-lifecycle.md)对应章节 | — |
| 架构、组件、流程、源码映射、本地开发或 ADR | [技术文档](references/architecture.md)（仅写 ADR 时读[ADR 章节](references/architecture.md#架构决策记录adr)） | [技术页模板](references/templates/architecture.md) |
| AGENTS.md / CLAUDE.md / 局部规则 | [项目指导](references/guidance.md)（内含示例） | — |
| 写/改/审解释性段落（非纯状态或链接改动） | [解释型文案](references/writing-pitfalls.md) | — |

## 核心边界

- **按需建立**：不造空白文档套件，不为命名偏好搬走清晰布局；`plan` / `spec` 按需单写，不默认成对创建。
- **据实编写**：以代码和配置为准，目标架构与讨论草案明确标注；文档任务不改源码、不擅改既有 plan/spec、不改用户全局配置。
- **单点维护**：默认只维护活动内容与未来安排，保留旧历史原文；每类事实只维护一处。
- **自动审计**：做整理、架构或指导文件核对且环境有 Python 时，优先跑[文档审计脚本](scripts/audit_docs.py)（可用 `--scope <路径>` 缩范围）查断链、锚点、源码路径、孤儿文档与 `CLAUDE.md` 引用；无 Python 时人工按范围核对。
