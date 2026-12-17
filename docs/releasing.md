# 更新迭代与发版流程

本仓库同时面向 Codex、Claude Code、Antigravity 与 DSH（以及外部市场如 Vibekits）分发插件。为避免本地调试改动污染正在使用的某个版本下的具体 skill，采用**开发/运行隔离 + `main` 即稳定版 + 不可变 SemVer Tag** 的轻量工作流。

## 1. 隔离日常使用与本地开发

- **日常运行环境**：始终从 GitHub 远端稳定版（`main` 或指定 `vX.Y.Z` tag）或已验证的外部市场（如 Vibekits）安装，**不**把日常客户端直接指向本地开发工作区。
- **本地开发与试跑**：
  - 改动一律在特性分支（如 `feat/*`、`refactor/*`、`fix/*`）或独立 `git worktree` 上进行，不把半成品直接留在 `main`。
  - 需要实机测试新 skill 时，在隔离的测试 profile / 测试环境中指向本地目录（例如 DSH 使用 `--profile dev`），验证通过后再合并。

## 2. 分支与版本策略

- **`main` 始终保持可发布状态**：只有经过本地校验与实测的改动才合并进 `main`。
- **每次对外更新必须升级 `version`**：客户端（如 Claude Code / Codex / Antigravity）常依据 `plugin.json` 中的 `version` 判断是否刷新缓存；修改 `sources/project-docs/` 后若希望客户端获取新版本，必须升版本号并同步生成物。
- **不可变 Tag**：每个发版节点打 `vX.Y.Z` tag 并建 GitHub Release，确保每个版本号永久对应一份确定的 `skills/` 快照，随时可对比或回退。

### Skill 仓库的 SemVer 口径

| 级别 | 版本变化 | 适用改动 |
| --- | --- | --- |
| **Patch** | `0.1.x` | 文案精简、补正反例、修错别字/断链、微调提示词（不改技能名、触发策略或默认路径） |
| **Minor** | `0.x.0` | 新增规范类型、模板、辅助脚本或新 harness 适配（向后兼容） |
| **Major** | `x.0.0` | 改技能名、合并/拆分技能入口、改 `disable-model-invocation` 策略或默认文件命名契约 |

## 3. 各 Harness 配合方式

| Harness / 分发入口 | 日常稳定使用 | 本地开发验证 |
| --- | --- | --- |
| **Codex / Claude Code** | 安装远端 `main`；发版升 `version` 后触发更新 | 在分支上运行检查并在隔离会话验证 |
| **Antigravity** | 安装远端稳定版（仓库自带 `.antigravity-plugin/plugin.json`） | `agy plugin validate .` 本地核对（根目录仓库维护用 `AGENTS.md` 会有一条预期 warning，非错误） |
| **DSH** | 生产 profile 安装远端稳定版（可加 `#vX.Y.Z` 锁 tag） | `--profile dev` 指向本地目录试装 |
| **外部市场（如 Vibekits）** | 引用稳定 `main` 或固定 tag | 不引用开发分支 |

## 4. 发版 Checklist

在准备把分支合并到 `main` 并发布 `X.Y.Z` 时按顺序执行：

1. **重建自包含技能**：若改动了 `sources/project-docs/`，运行 `python3 scripts/build_project_docs.py --write`。
2. **升级版本并同步全部元数据**：
   ```bash
   python3 scripts/sync_plugin_metadata.py --set-version X.Y.Z --all
   ```
   （会自动更新 `plugin-catalog.json`、`.codex-plugin/plugin.json`、`.claude-plugin/plugin.json`、`.antigravity-plugin/plugin.json`、两端 marketplace、`package.json`、`cordis.patch.yml` 及 `dsh/` 生成物。）
3. **更新 [CHANGELOG.md](../CHANGELOG.md)**：将 `Unreleased` 中的公开变更归入 `## [X.Y.Z] - YYYY-MM-DD`。
4. **运行全量校验**（环境装有对应工具时）：
   ```bash
   python3 scripts/build_project_docs.py
   python3 scripts/sync_plugin_metadata.py
   python3 scripts/check_codex_install.py --all
   python3 scripts/check_markdown_links.py
   node --check dsh/index.js
   npm pack --dry-run --ignore-scripts
   agy plugin validate .
   ```
5. **合并、打 Tag 并发布**：合并至 `main`，推送 `main` 与 `git tag vX.Y.Z && git push origin vX.Y.Z`，按需创建 GitHub Release。
