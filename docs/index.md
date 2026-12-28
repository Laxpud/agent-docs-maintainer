# 文档入口

## 活动文档

| 材料 | 用途 |
| --- | --- |
| [README](../README.md) / [中文 README](../README.zh-CN.md) | 插件定位、技能清单与四端安装入口。 |
| [使用说明](usage.md) | 两项文档技能的调用方式、最小进度与 plan/spec/讨论文档保存约定。 |
| [当前工作](../TODO.md) | 当前里程碑的目标、完成条件与待办任务。 |
| [路线图](roadmap.md) | 已完成里程碑链接、后续里程碑与 Backlog。 |
| [架构与维护说明](tech/architecture.md) | 维护源到四端产物的构建链路、源码映射与静态检查命令。 |
| [本地开发与测试规则](local-testing.md) | 分支开发纪律、L1/L2/L3 门禁与四端隔离试装方法。 |
| [更新与发版流程](releasing.md) | Skill 版本号口径、重新起号说明与发版 checklist。 |
| [变更记录](../CHANGELOG.md) / [中文变更记录](../CHANGELOG.zh-CN.md) | 面向用户的中英双语公开版本变更记录。 |

## 决策与历史归档

| 材料 | 说明 |
| --- | --- |
| [ADR 0002](adr/0002-consolidate-explicit-doc-skills.md) | 将六个显式专项技能收敛为单一 `project-docs` 入口（当前生效）。 |
| [ADR 0001](adr/0001-split-project-docs-by-user-intent.md) | 按用户意图拆分技能的历史决定（已被 ADR 0002 替代）。 |
| [已完成里程碑：外部市场发布与分发验证](archive/milestone-2026-12-18-21-40-external-marketplace-and-distribution.md) | Vibekits `v0.1.0` 快照回填、隔离安装更新与 `npx skills` 验证记录。 |
| [已完成里程碑：v0.1.0 基线发布](archive/milestone-2026-12-18-21-15-v0.1.0-release.md) | 首个双技能基线版本发版与文档整理记录。 |
| [已完成里程碑：独立建仓与双技能收敛](archive/milestone-2026-12-18-21-05-standalone-repo-and-dual-skill.md) | 归档自原 `MIGRATION.md` 的已完成记录。 |
| [2026-12-08 改进规划](archive/plan-2026-12-08-17-19.md) | 阶段 1–4 技能精简与工程化改造规划归档（原 P4-3 已转入路线图 Backlog）。 |
| [历史七技能改造设计](archive/spec-2026-09-26-00-00-project-docs-multi-skill.md) | 从 Vibekits 迁入的历史设计原文（已被 ADR 0002 替代）。 |
| [2026-09-24 审查记录](archive/review-2026-09-24-00-00-project-docs.md) | 历史指令审查问题与建议原文；不作为当前执行规则。 |

技能维护源位于 `sources/project-docs/`，构建、同步与静态检查命令见[架构与维护说明](tech/architecture.md)。
