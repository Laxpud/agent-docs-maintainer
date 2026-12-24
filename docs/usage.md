# 文档技能使用说明

适用范围：`agent-docs-maintainer` `0.1.0` 的两项技能（`project-docs` 与 `project-docs-progress`），适用于 Codex、Claude Code、Antigravity 与 DSH。开始前请先完成[安装说明][install-zh]（英文见 [README][install-en]）。

下文示例采用 Codex 的 `$agent-docs-maintainer:<skill>` 显式调用写法；在 Claude Code、Antigravity 或 DSH 中使用各自客户端对应的技能调用方式或直接点名技能名即可。

## 继续已有任务与更新进度

准备：目标仓库已有 `TODO.md` 或明确的活动任务入口。

操作：直接要求 agent 继续当前已授权任务。轻量技能 `project-docs-progress` 允许自动参与，也可显式指定：

```text
使用 $agent-docs-maintainer:project-docs-progress 继续 TODO 中当前任务。完成后只勾选；必要验证最多保留一句结论，不写工作日志。
```

结果：仅更新原有条目中的完成勾选、必要阻塞或下一步，不另建进度报告；项目没有 `TODO.md` 时不会顺手创建文档体系，当前里程碑结束也不会自动启动下一个里程碑。

## 执行专项文档维护

`project-docs` 仅显式调用，适合初始化、整理迁移或专项文档维护，执行时按本次任务类型按需读取对应规范。下表提示词授权直接编辑；若只想看建议，改为“只审查，不修改”。

| 使用场景 | 可直接使用的提示词 |
| --- | --- |
| 缺少基本文档 | 使用 $agent-docs-maintainer:project-docs 建立这个项目当前真正需要的最小文档入口。 |
| 文档重复、过期或难找 | 使用 $agent-docs-maintainer:project-docs 整理活动文档与导航，保留旧历史原文。 |
| 新用户不知道怎么用 | 使用 $agent-docs-maintainer:project-docs 改进 README 和正式翻译；常用操作需要展开时补使用说明。 |
| 建立任务与未来方向 | 使用 $agent-docs-maintainer:project-docs 组织 TODO 和 roadmap，保留讨论过的初步方案与链接。 |
| 理解系统和源码关系 | 使用 $agent-docs-maintainer:project-docs 更新本里程碑影响的技术说明，用 C4 和源码映射展示关系。 |
| AI 规则太长或重复 | 使用 $agent-docs-maintainer:project-docs 精简 AGENTS 的阅读路由，保留真实约束，把 CLAUDE 改为 `@AGENTS.md` 引入。 |

结果：只修改本次任务范围内的文档；做整理、架构或指导文件核对且环境有 Python 时，会优先运行内置 [`audit_docs.py`][audit-script] 排查断链、锚点、源码路径与孤儿文档。

## 保存与归档 plan / spec / 讨论文档

准备：已讨论出需要长期引用的方案、规格，或希望落盘保存的结构化需求/设计讨论结论（普通聊天讨论不会自动落盘，保存计划或讨论也不代表授权开始实施）。

操作：要求保存或链接 plan / spec / 讨论文档时，`project-docs-progress` 可自动参与，也可显式调用：

```text
使用 $agent-docs-maintainer:project-docs-progress 编写一个 plan.md，记录刚才讨论的方案，本次不开始实施。
```

| 你的指令 | 默认保存方式 |
| --- | --- |
| “编写一个 plan.md”（未指定路径与固定名） | `docs/plans/plan-YYYY-MM-DD-<topic>.md`（无明确主题时省略 `-<topic>`） |
| 生成 spec 文件（未指定路径与固定名） | `docs/specs/spec-YYYY-MM-DD-<topic>.md`（无明确主题时省略 `-<topic>`） |
| 保存需求探讨、设计构想或讨论结论 | `docs/discussions/<type>-YYYY-MM-DD-<topic>.md`（常用前缀 `requirement`、`design`、`discussion`，偏综合讨论默认用 `discussion`） |
| 项目已有明确的路径与命名约定 | 沿用项目约定 |
| “文件就叫 `plan.md`” | 保留文件名；未指定目录时放项目约定或默认目录 |
| 指定路径或修改已有文件 | 直接使用指定位置，已有文件不自动改名或搬迁 |

结果：plan 与 spec 按需单写，不默认成对创建；自动命名撞名时追加 `-2`、`-3` 后缀，已有指定路径先确认不覆盖；存在相关 `TODO.md` / `docs/roadmap.md` 时补链接，没有则不顺手建管理文档。`docs/discussions/` 仅存结构化结论与待决项（顶部标状态，不存聊天流水账），不随里程碑强制归档，搁置或被吸收后可按需移入 `docs/archive/`；关联工作全部结束的 plan/spec 移入 `docs/archive/` 冻结并机械修链接。完整细则见[规划与讨论生命周期规范][lifecycle-rules]。

## 控制记录量与更新时机

| 内容 | 默认做法 |
| --- | --- |
| 已完成任务 | 打勾；确有后续价值才附一句短验证结论。 |
| 未来方向 | 放 `docs/roadmap.md` 后续里程碑；未承诺候选放 Backlog。 |
| 技术文档与使用说明 | 在里程碑、发布节点或用户显式要求时核对受影响内容（不自动重刷全文）；发现阻碍使用的错误及时修。 |
| 已完成里程碑 | 将 `TODO.md` 原区块剪切至 `docs/archive/`；roadmap 只留名称与链接。 |
| 原始证据 | 有复现或判断需要才存 `docs/evidence/`；已有持久来源直接链接。 |
| 旧历史 | 默认保留原文，仅修受影响链接；明确要求时才统一格式。 |

## 技能未出现或行为不符

- **找不到技能**：先确认对应客户端已安装并启用 `agent-docs-maintainer`，再新开会话（旧插件名 `project-docs` 不会自动迁移）。
- **没有自动触发**：`project-docs` 刻意配置为仅显式调用，需在提示词中点名调用；日常进度更新由 `project-docs-progress` 承接。
- **仍出现冗长日志或越界修改**：技能规则用于约束预期行为，无法保证所有模型每次完全遵守；保留触发提示词与对应条目作为反馈即可，不必另写完整验证报告。

## 进一步阅读

[README][readme-en] · [中文 README][readme-zh] · [架构与维护说明][arch] · [文档入口][doc-index]

[install-en]: ../README.md#installation
[install-zh]: ../README.zh-CN.md#安装
[readme-en]: ../README.md
[readme-zh]: ../README.zh-CN.md
[audit-script]: ../skills/project-docs/scripts/audit_docs.py
[lifecycle-rules]: ../skills/project-docs/references/shared/planning-lifecycle.md
[arch]: tech/architecture.md
[doc-index]: index.md
