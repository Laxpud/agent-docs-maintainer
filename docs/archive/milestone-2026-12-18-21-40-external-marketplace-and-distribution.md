# 当前里程碑：外部市场发布与分发验证

目标：验证外部市场引用与独立分发链路在正式版本上的可用性。
完成条件：Vibekits 外部市场完成 `v0.1.0` 快照回填，日常安装更新与 `npx skills` 独立分发路径分别完成验证。

- [x] 回填 Vibekits 外部市场快照并验证正式版本安装与更新
  - 验证：`laxpud-vibekits` 已提交推送 `v0.1.0` 快照并通过 `--remote --all --check-external`；Codex（远端与 Vibekits 市场）、DSH（`dev-web` 远端 `#v0.1.0` / `main`）隔离安装更新与 Antigravity 远端校验均通过（本机未安装 Claude CLI；日常环境由维护者自行更新）。
- [x] 验证 `npx skills` 独立 Skill 分发路径
  - 验证：在临时项目目录完成 `npx skills add Laxpud/agent-docs-maintainer`（`--list`、安装、自包含 `references/` 与 `audit_docs.py` 运行、`update`、`remove`）全链路验证。
- [x] 核对并同步本里程碑影响的项目文档
  - 验证：已在 `README.md` 与 `README.zh-CN.md` 补充 `npx skills` 独立安装入口，全量 L1 与 `audit_docs.py` 通过。
