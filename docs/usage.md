# 文档技能使用说明

适用范围：[Agent Docs Maintainer](https://github.com/Laxpud/agent-docs-maintainer) 的两个文档技能（`project-docs` 与 `project-docs-progress`），安装名为 `agent-docs-maintainer`。下文说明预期使用方式，两端客户端的安装与执行验证状态见[迁移后待办](../MIGRATION.md)。安装入口见 [README](../README.md#installation)，中文说明见[中文 README](README.cn.md#安装)。

## 继续已有任务

项目已有 TODO 时，可以直接要求 Codex 继续当前已授权任务。轻量技能 `project-docs-progress` 可自动参与，也可以显式指定：

```text
使用 $agent-docs-maintainer:project-docs-progress 继续 TODO 中当前任务。完成后只勾选；必要验证最多保留一句结论，不写工作日志。
```

预期结果：更新原有条目中的完成情况、必要阻塞或下一步。不另建报告；没有 TODO 时不自动创建文档体系。结束当前里程碑也不代表自动开始下一个。

## 选择专项文档工作

`project-docs` 仅显式调用，负责初始化、整理迁移及各类专项文档维护，执行时按本次任务涉及的文档类型按需读取对应规范。下面的提示词授权编辑；若只想看建议，将要求改为“只审查，不修改”。

| 需要做什么 | 可直接使用的提示词 |
| --- | --- |
| 缺少基本文档 | 使用 $agent-docs-maintainer:project-docs 建立这个项目当前真正需要的最小文档入口。 |
| 文档太多、重复或难找 | 使用 $agent-docs-maintainer:project-docs 整理活动文档与导航，保留旧历史原文。 |
| 新用户不知道怎么用 | 使用 $agent-docs-maintainer:project-docs 改进 README 和正式翻译；常用操作需要展开时补使用说明。 |
| 建立任务与未来方向 | 使用 $agent-docs-maintainer:project-docs 组织 TODO 和 roadmap，保留讨论过的初步方案与链接。 |
| 理解系统和源码关系 | 使用 $agent-docs-maintainer:project-docs 更新本里程碑影响的技术说明，用 C4 和源码映射展示关系。 |
| AI 规则太长或重复 | 使用 $agent-docs-maintainer:project-docs 精简 AGENTS 的阅读路由，保留真实约束，把 CLAUDE 改为 `@AGENTS.md` 引入。 |

预期结果是所选范围的文档修改。处理 README、使用说明、契约参考、CHANGELOG、guidance、规划、技术说明、目录/Monorepo 布局或 ADR 前会读取对应规范；创建或实质重写时读取相关模板。局部修订只处理受影响内容，修链接不触发全文改版；全库整理保留历史原文和有效独有信息。

读取规范不要求加载全部规范或重复读取未变化的资料。项目缺少必要文档时，编辑任务只按默认规范补最小内容；只审查时给建议。插件配套规范缺失时会说明受影响部分，继续不依赖它的工作，不声称已经完整遵循规范。交付时核对本次产物，不要求独立审计报告或再次批准已经授权的编辑。

## 保存未来会用到的方案

Agent 按用户需求生成 plan/spec 正文，插件只管理保存、链接和归档，不强制正文模板。用户要求新建、保存或链接项目 plan/spec 文件时，progress 可自动参与；也可以显式要求：

```text
使用 $agent-docs-maintainer:project-docs-progress 编写一个 plan.md，记录刚才讨论的方案，本次不开始实施。
```

| 用户要求 | 保存方式 |
| --- | --- |
| “编写一个 plan.md”，没有进一步限定 | `docs/plans/plan-YYYY-MM-DD-HH-mm-<topic>.md`（无明确主题时省略 `-<topic>`） |
| 生成 spec 文件，没有进一步限定 | `docs/specs/spec-YYYY-MM-DD-HH-mm-<topic>.md`（无明确主题时省略 `-<topic>`） |
| 项目已有明确的路径与命名约定 | 沿用项目约定 |
| “文件就叫 plan.md” | 保留文件名；未指定目录时使用项目约定或默认目录 |
| 明确路径，或修改已有文件 | 使用指定位置；已有文件不自动改名或搬迁 |

明确的用户指令优先于项目约定，项目约定优先于插件默认值。日期取创建时的用户配置时区，未配置时取环境本地时间；自动命名在同一分钟冲突时追加 `-2`、`-3` 等后缀，不覆盖已有文件。明确指定的新文件路径已存在且未授权修改时，先确认冲突，不自动更名或覆盖。

存在相关 TODO/roadmap 条目时补链接；没有时仍可保存文件，不为此新建管理文档。普通讨论或只要求在聊天中给出计划，不自动写入文件；保存计划不授权开始实施。临时材料可以留在原生位置，需要长期引用时保留可持续访问的项目副本，保护仍在使用的原文件和必要附件。

若要调整规划结构或把候选方案纳入 Backlog，显式使用 `project-docs`：

```text
使用 $agent-docs-maintainer:project-docs 把刚才讨论的候选方案关联到 roadmap 的 Backlog。需要长期引用的 plan/spec 保存到项目中，不改写正文；本次不开始实施。
```

实施中途若前提实质变化且获确认，可原地更新活跃 plan 受影响部分；相关实施工作结束后，plan/spec 原文移入统一 `docs/archive/` 冻结保留并修正链接；共享材料等全部相关工作结束再归档。不是每个任务都需要 plan/spec。

## 控制记录量和更新时机

| 内容 | 默认做法 |
| --- | --- |
| 已完成任务 | 勾选；有必要才附一条短验证结论。 |
| 未来方向 | Roadmap 后续里程碑，尚未承诺的候选放 Backlog。 |
| 技术文档与用户说明 | 里程碑或发布节点核对受影响内容；直接阻碍使用的错误及时改。 |
| 已完成里程碑 | 原 TODO 区块移到 archive；roadmap 只留名称与链接。 |
| 原始证据 | 有复现或判断需要才保留；已有持久来源直接链接。 |
| 旧历史 | 默认不加工；明确要求时才统一格式。 |

## 技能没有出现或行为不符

先检查插件已安装并启用，再新建 Codex 任务。确认安装的是 `agent-docs-maintainer`；仍使用旧 `project-docs` 的安装不会自动迁移到新插件名。技能可见后，专项文档工作显式使用 `$agent-docs-maintainer:project-docs`，日常任务进度可由 `project-docs-progress` 自动参与或显式指定。

这些规则限制预期行为，不能保证模型每次都遵守。若实际仍产生冗长日志，保留触发提示词与对应条目作为反馈即可，不必为此生成一份完整验证报告。

## 进一步阅读

[迁移后待办](../MIGRATION.md) · [改造设计](design/project-docs-multi-skill.md) · [维护文档入口](index.md)
