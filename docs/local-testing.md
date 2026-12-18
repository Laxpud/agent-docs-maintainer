# 本地开发与隔离测试规则

本规则面向所有独立插件仓库（本仓库为首个落地模板，可直接复用到同体系其他独立插件仓库），用于规范**分支开发、分层检查与四端隔离安装验证**，避免本地调试污染日常使用的稳定版本。发版与版本号递增流程见[更新与发版流程](releasing.md)。

## 1. 分支与工作区开发纪律

- **`main` 只保留已验证的可发布态**：任何文案、脚本、manifest 或 harness 适配修改，一律从 `main` 切特性分支（`feat/*`、`fix/*`、`refactor/*`），不在 `main` 直接留半成品。
- **需要并行维护或边用边测时用 `git worktree`**：
  ```bash
  git worktree add ../<repo>-feat-xxx -b feat/xxx main
  # 测完清理：
  git worktree remove ../<repo>-feat-xxx
  ```
- **分支期 vs 发版期职责分离**：
  - 分支开发期：改动维护源后及时重建自包含技能（如 `python3 scripts/build_project_docs.py --write`）并运行检查；**不提前**把 [CHANGELOG.md](../CHANGELOG.md) 写入正式发布日期，也**不打**版本 tag。
  - 准备合入 `main` 发版时：再按[更新与发版流程](releasing.md)升版本号、同步全部元数据并打不可变 `vX.Y.Z` tag。
- **日常客户端零污染原则**：日常使用的客户端始终安装远端稳定版（GitHub `main`/tag 或已发布外部市场），**绝不**把日常配置或默认 profile 指向本地开发分支目录。

## 2. AI 与人工执行边界

- **分支前移提醒（硬约束）**：AI 在修改业务/技能/配置源码前须先检查当前分支；若停留在 `main`，先提醒用户或先切特性分支，未经用户明确授权不直接在 `main` 上编辑。
- **L1 可自动跑**：L1 静态与契约检查零副作用、不联网、不改客户端状态，AI 改完后可直接执行。
- **L2 / L3 与发布动作必须获明确授权**：各端实机隔离试装、交互冒烟、分支合并、打 tag、推送及切换日常安装，一律等用户明确指示后再执行。

## 3. 分层测试门禁

按改动影响面选择对应层级，避免每次改错别字都要重跑全套实机安装：

| 层级 | 适用时机 | 验证内容 | 副作用 / 口径 |
| --- | --- | --- | --- |
| **L1 静态与契约** | 每次分支提交前必跑 | 技能自包含构建、catalog 与生成物同步、Codex 安装契约、Markdown 链接、DSH JS 语法与 `npm pack --dry-run`、Antigravity `agy plugin validate`、`git diff --check` | 零副作用；本机缺失可选 CLI 时记为 `SKIP`（不伪装为通过），发版前须在装有对应工具的终端补跑 |
| **L2 隔离安装与发现** | 改动 manifest、增删技能、改入口路径、新增 harness 适配或发版前必跑 | 在隔离目录 / 测试 profile / 沙箱工作区安装本地分支包，核对插件可见、版本号一致、全部技能文件存在、无异常报错，测完清理或显式保留 | 触及本机客户端 CLI，严格隔离，不碰日常配置 |
| **L3 最小会话冒烟** | 改动触发策略（如 `disable-model-invocation`）、技能路由或核心提示词时按需跑 | 在 `--keep` 保留的隔离环境里发起最小提示词，核对显式/隐式触发及核心边界 | 消耗少量模型额度，按需人工或授权执行 |

## 4. 一键本地测试助手（`scripts/local_test.py`）

仓库内置零第三方依赖脚本 [local_test.py](../scripts/local_test.py)，自动按仓库内实际存在的平台和脚本组织 L1 / L2：

```bash
# 1. 环境体检：检查当前分支、仓库插件元数据与各端 CLI 可用性
python3 scripts/local_test.py doctor

# 2. 运行 L1 静态与契约检查（可加 --require-feature-branch 拦截 main）
python3 scripts/local_test.py l1

# 3. 预览 L2 隔离命令（只打印，不执行任何客户端命令）
python3 scripts/local_test.py l2 --target all --dry-run

# 4. 执行单端或全端 L2 隔离试装（测完自动清理；加 --keep 保留现场供 L3 手动冒烟）
python3 scripts/local_test.py l2 --target antigravity
python3 scripts/local_test.py l2 --target codex --keep
```

### Fish 管理的 CLI 与 PATH 处理

若 `node`、`npm`、`codex`、`claude` 由 `fish`（如 `nvm.fish` / `fnm` / 自定义 fish PATH）管理：

- 在 `fish` 终端内直接运行上述命令即可自动命中全部 CLI。
- 在非 fish 环境（如 bash 或工具子进程）中，`local_test.py` 默认使用 `--fish-path auto`：仅当某工具不在当前 `PATH` 中时尝试从 `fish -ic 'string join : $PATH'` 补齐路径；若在受限沙箱中无法读取 fish 配置，会安全退回为 `SKIP` 并提示原因。
- 也支持用环境变量显式指定二进制路径：`CODEX_BIN`、`CLAUDE_BIN`、`DSH_BIN`、`AGY_BIN`、`NODE_BIN`、`NPM_BIN`。
- 若希望缺失任意 CLI 直接视为失败，追加 `--strict-tools`。

## 5. 四端本地隔离安装规范

以下各端策略同时对应 `scripts/local_test.py l2 --target <name>` 的内部实现，也可脱离脚本手动执行：

### Codex

- **隔离机制**：临时 `CODEX_HOME` 目录，绝不修改 `~/.codex`。
- **试装与核对**：
  ```bash
  # 在隔离 CODEX_HOME 中挂载本仓库自带的 .agents/plugins/marketplace.json
  python3 scripts/local_test.py l2 --target codex
  # 需要进入隔离会话做 L3 冒烟时加 --keep，脚本会输出 env CODEX_HOME=<tmp> codex 与清理命令
  ```
- **验收点**：`codex plugin list --json` 出现 `<plugin>@<marketplace>`、版本号与 catalog 一致、安装路径下包含全部声明的 `skills/<id>/SKILL.md`，卸载后删除临时目录。

### Claude Code

- **快速单会话试跑（零状态残留，推荐日常改文案时用）**：
  ```bash
  claude --plugin-dir .
  ```
- **完整隔离 marketplace 安装链路**：
  - 使用临时 `CLAUDE_CONFIG_DIR` 目录，绝不修改 `~/.claude`。
  - 运行 `python3 scripts/local_test.py l2 --target claude`（自动执行 `marketplace add` → `plugin install --scope user` → `plugin list --json` 校验版本与技能文件 → `plugin uninstall` → 删除临时目录）。

### DSH（DeepSeek Harness）

- **隔离机制**：仅允许使用专用测试 profile（默认 `--dsh-profile local-test`，或 `--dsh-profile dev`）。脚本默认**拒绝** `default`、`prod`、`production`、`main`、`web`、`headless` 等日常/保留名称，防止误操作生产环境。
- **试装与核对**：
  ```bash
  # 自动执行 npm pack --ignore-scripts 到临时目录并装入隔离 profile；加 --keep 便于打开 DSH 核对图标与中英文文案
  python3 scripts/local_test.py l2 --target dsh --dsh-profile dev --keep
  # 验收完成后清理：
  dsh plugin --profile dev remove <package-name>
  ```
- **注意**：`dsh` 依赖 DSH Desktop 附带的 Node.js 运行时，需在正常本机用户终端中执行（受限沙箱下可能提示找不到 Node.js runtime）。

### Antigravity

- **静态校验**：`agy plugin validate . --json` 须为 0 error 且 `components.skills` 与声明一致。仓库根目录的维护用 [AGENTS.md](../AGENTS.md) 会触发 1 条预期 warning（`never loaded: plugins load rules only from rules/`），不属于错误，不应将其移入 `rules/`。
- **隔离实机挂载（不污染 `~/.gemini/config/plugins/`）**：
  - **不要**在日常已安装稳定版时直接对本地分支执行全局 `agy plugin install .`。
  - 利用 Antigravity **工作区优先级高于全局配置**的机制，在仓库外部建立独立沙箱工作区，将开发分支软链到 `<sandbox>/.agents/plugins/<plugin-id>`：
    ```bash
    # 自动创建临时沙箱并校验软链挂载；指定 --sandbox-dir /tmp/agy-test 可保留并在 Antigravity 中打开该目录做 L3 实测
    python3 scripts/local_test.py l2 --target antigravity --sandbox-dir /tmp/agy-plugin-sandbox
    # 测完删除整个沙箱目录即可，~/.gemini/config/ 零改动：
    rm -rf /tmp/agy-plugin-sandbox
    ```

## 6. 复用到其他独立插件仓库

新增或整理其他独立插件仓库时，按以下 3 步即可接入同一套规则：

1. 复制本文件 `docs/local-testing.md` 与 [scripts/local_test.py](../scripts/local_test.py) 到目标仓库（脚本自动读取 `plugin-catalog.json` 或各端 manifest，按实际存在的平台和脚本决定执行项，无需硬编码插件名）。
2. 在目标仓库 `AGENTS.md` 中加入分支约束（`main` 上改文件前先提醒或切特性分支）和 L1/L2 授权边界，并链接到 `docs/local-testing.md`。
3. 在目标仓库 `docs/index.md` 登记 `docs/local-testing.md` 入口。
