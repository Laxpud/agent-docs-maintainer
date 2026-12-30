# 更新迭代与发版流程

本仓库同时面向 Codex、Claude Code、Antigravity 与 DSH（以及外部市场如 Vibekits）分发插件。为避免本地调试改动污染正在使用的某个版本下的具体 skill，采用**开发/运行隔离 + `main` 即稳定版 + 不可变 SemVer Tag** 的轻量工作流。

## 1. 隔离日常使用与本地开发

日常使用与本地开发隔离、特性分支/`git worktree` 纪律及四端隔离测试细则统一维护在[本地开发与隔离测试规则](local-testing.md)。本页聚焦版本策略与发版步骤。

## 2. 分支与版本策略

- **`main` 始终保持可发布状态**：日常开发与自用验证在 `dev` 分支进行（大改动按需从 `dev` 切特性分支），只有经过本地 L1/L2 校验的改动才合并进 `main`。
- **每次对外更新必须升级 `version`**：客户端（如 Claude Code / Codex / Antigravity）常依据 `plugin.json` 中的 `version` 判断是否刷新缓存；修改 `sources/project-docs/` 后若希望客户端获取新版本，必须升版本号并同步生成物。
- **不可变 Tag**：每个发版节点打 `vX.Y.Z` tag 并建 GitHub Release，确保每个版本号永久对应一份确定的 `skills/` 快照，随时可对比或回退。
- **起号说明**：本仓库在双技能收敛（[ADR 0002](adr/0002-consolidate-explicit-doc-skills.md)）后有意以 `0.1.0` 重新起号；曾安装旧 7 技能版（如 `2.0.0`）的客户端不要依赖 SemVer 自动覆盖升级，需卸载旧版后再安装新版。

### Skill 仓库的 SemVer 口径

| 级别 | 版本变化 | 适用改动 |
| --- | --- | --- |
| **Patch** | `0.1.x` | 文案精简、补正反例、修错别字/断链、微调提示词（不改技能名、触发策略或默认路径） |
| **Minor** | `0.x.0` | 新增规范类型、模板、辅助脚本或新 harness 适配（向后兼容） |
| **Major** | `x.0.0` | 改技能名、合并/拆分技能入口、改 `disable-model-invocation` 策略或默认文件命名契约 |

## 3. 各 Harness 配合方式

| Harness / 分发入口 | 日常稳定使用 | 本地开发验证 |
| --- | --- | --- |
| **Codex / Claude Code** | 安装远端 `main`；发版升 `version` 后触发更新 | 在 `dev` 分支运行检查、用 `dev-install` 自用（勿与正式版同时启用）或在隔离会话验证 |
| **Antigravity** | 安装远端稳定版（仓库自带 `.antigravity-plugin/plugin.json`） | `agy plugin validate .`（根 `AGENTS.md` 有 1 条预期 warning），隔离挂载或 `dev-install` 见[本地开发与隔离测试规则](local-testing.md) |
| **DSH** | 生产 profile 安装远端稳定版（可加 `#vX.Y.Z` 锁 tag） | `--profile dev-web` 试装验收，或用 `dev-install`（`-dev` 包名）装入自用 profile（见[本地开发与隔离测试规则](local-testing.md)） |
| **外部市场（如 Vibekits）** | 引用稳定 `main` 或固定 tag | 不引用开发分支 |

## 4. 发版 Checklist

在准备把 `dev` 分支合并到 `main` 并发布 `X.Y.Z` 时按顺序执行：

1. **重建自包含技能**：若改动了 `sources/project-docs/`，运行 `python3 scripts/build_project_docs.py --write`。
2. **升级版本并同步全部元数据**：
   ```bash
   python3 scripts/sync_plugin_metadata.py --set-version X.Y.Z --all
   ```
   （会自动更新 `plugin-catalog.json`、`.codex-plugin/plugin.json`、`.claude-plugin/plugin.json`、`.antigravity-plugin/plugin.json`、两端 marketplace、`package.json`、`cordis.patch.yml` 及 `dsh/` 生成物。）
3. **更新 [CHANGELOG.md](../CHANGELOG.md) 与 [CHANGELOG.zh-CN.md](../CHANGELOG.zh-CN.md)**：将 `Unreleased` 中的公开变更同步归入两份文件的 `## [X.Y.Z] - YYYY-MM-DD`。
4. **运行全量 L1 校验与受影响端 L2 隔离安装**（细则见[本地开发与隔离测试规则](local-testing.md)）：
   ```bash
   python3 scripts/local_test.py l1 --strict-tools
   # 若改动涉及 manifest / 技能增删 / 入口或新端适配，按需对受影响端补跑 L2：
   # python3 scripts/local_test.py l2 --target all
   ```
5. **合并、打 Tag、发布 Release 并同步回 `dev`**：将 `dev` 合并至 `main`，推送 `main` 与 `git tag vX.Y.Z && git push origin vX.Y.Z`，并创建与 `main` 同提交的正式 GitHub Release（`Laxpud/my-awesome-vibekits` 据此自动拉取市场快照；需立即触发同步时见其[市场维护指南](https://github.com/Laxpud/my-awesome-vibekits/blob/main/docs/maintenance.md)）；最后切回 `dev` 同步 `main` 的发版提交（如 `git checkout dev && git merge --ff-only main` 或常规 merge），保持双分支基线对齐。
