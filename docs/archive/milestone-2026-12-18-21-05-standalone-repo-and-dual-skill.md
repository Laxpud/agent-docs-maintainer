# 独立建仓、四端适配与双技能收敛

> 归档自原 `MIGRATION.md` 已完成工作记录；当前活动任务见 [TODO](../../TODO.md)，后续安排见[路线图](../roadmap.md)。

关联材料：[技能审查与分阶段改进规划](plan-2026-12-08-17-19.md) · [ADR 0002](../adr/0002-consolidate-explicit-doc-skills.md)

- [x] 从 Vibekits 迁入使用说明、改造设计、ADR 与历史审查，入口见 [docs/index.md](../index.md)。
- [x] 已增加 DSH bundle、保留调用策略的按需技能 provider、中英文展示资源及自包含分发入口；安装入口见 [README](../../README.md)。
- [x] 本轮通过元数据同步、原有安装文件检查、Markdown 链接、JavaScript 语法与模块导入、SVG XML、npm 打包清单和 diff 空白检查；这些检查不证明 DSH 实际挂载。
- [x] 已将六个显式专项技能收敛为单一 `project-docs` 入口（保留隐式 `project-docs-progress`），同步精修共享规范、更新文档并新增 [ADR 0002](../adr/0002-consolidate-explicit-doc-skills.md)，版本号调整为 `0.1.0`。
- [x] 已新增 Antigravity 原生插件 manifest（`.antigravity-plugin/plugin.json`，由 `plugin-catalog.json` 统一生成，已通过 `agy plugin validate .` 校验；根目录仓库维护用 `AGENTS.md` 触发一条预期 warning），并建立[更新与发版流程](../releasing.md)与 [CHANGELOG](../../CHANGELOG.md)。
- [x] 已建立可跨独立插件仓复用的[本地开发与隔离测试规则](../local-testing.md)与一键辅助脚本 [scripts/local_test.py](../../scripts/local_test.py)（含 `--dev-label`、DSH `dev-web` 与自助 `dev-install`/`dev-remove`），并在 [AGENTS.md](../../AGENTS.md) 固化 `main` 分支修改拦截与 L1/L2 授权边界。
- [x] 已完成四端隔离 L2 安装/卸载、Codex 与 Claude Code 隔离只读 L3 冒烟，以及 Antigravity 与 DSH Web（`dev-web`）图标和展示文案目视确认。
