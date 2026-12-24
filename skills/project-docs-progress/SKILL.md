---
name: project-docs-progress
description: Check next steps or continue existing TODO tasks with minimal progress updates, or save and link requested project plan, spec, or discussion/design files using project storage conventions.
disable-model-invocation: false
---

# 维护最小进度

- **入口与按需加载**：先读活动入口（通常为 TODO）及当前任务所需材料；没有入口也可直接处理任务，不自动建文档体系。只有写/改已定需求（spec）或需查通用边界时，再读[共同约定](references/shared/common.md)。
- **推进顺序**：用户指定任务优先；否则沿当前焦点或任务顺序推进，跳过阻塞项。既有方案仍适用就照推，前提实质变化先说明差异。
- **最小更新**：状态有变才改原位置。完成默认只打勾（确有后续价值的验证最多附一条短句和链接）；未完成不打勾，不写过程日志。
- **保存规划与讨论文档**：用户要求新建、保存或链接项目 plan、spec 或需求/设计讨论文档（包括“编写一个 `plan.md`”“把刚才讨论的设计记下来”）时，先读[保存规则](references/shared/planning-lifecycle.md#保存规划与讨论文档)。仅聊天讨论不落盘，没有 TODO 也可保存；plan 与 spec 按需单写，不默认成对创建。
- **切换与归档**：切里程碑或归档时读[生命周期](references/shared/planning-lifecycle.md)对应章节。保存方案或结束当前里程碑 ≠ 获准实施下一阶段；只同步计划内文档任务和直接受影响的事实。
