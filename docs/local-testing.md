# 本地开发与隔离测试规则

本规则面向所有独立插件仓库（本仓库为首个落地模板，可直接复用到同体系其他独立插件仓库），用于规范**分支开发、分层检查与四端隔离安装验证**，避免本地调试污染日常使用的稳定版本。发版与版本号递增流程见[更新与发版流程](releasing.md)。

## 1. 分支与工作区开发纪律

- **`main` 只保留正式发布态**：对外稳定版、不可变 `vX.Y.Z` tag 及外部市场（如 Vibekits）均只指向 `main`；未经明确授权不直接在 `main` 上编辑。
- **`dev` 为日常开发与自用分支**：平时本地工作区停在 `dev` 分支，文案调整、提示词打磨、脚本与 harness 适配直接在 `dev` 上修改、重建技能，并通过 `dev-install` 把带 `-dev` 标识的开发版装进本机自用环境持续验证（dogfooding）。
- **大改动或并行实验按需拉特性分支 / `git worktree`**：若某项重构周期较长、不想影响 `dev` 日常可用性，从 `dev` 拉临时分支（`feat/*`、`fix/*`、`refactor/*`）或独立 worktree，完成后合回 `dev`：
  ```bash
  git worktree add ../<repo>-feat-xxx -b feat/xxx dev
  # 测完清理：
  git worktree remove ../<repo>-feat-xxx
  ```
- **分支期 vs 发版期职责分离**：
  - `dev` 开发期：改动维护源后及时重建自包含技能（如 `python3 scripts/build_project_docs.py --write`）并运行 **L1**；**不提前**把 [CHANGELOG.md](../CHANGELOG.md) 写入正式发布日期，也**不打**版本 tag。
  - 准备发版时：按[更新与发版流程](releasing.md)升版本号、同步全部元数据，将 `dev` 合并至 `main` 并打不可变 `vX.Y.Z` tag，发版完成后把 `main` 的发版提交同步回 `dev` 以避免长期分叉。
- **正式版与开发版隔离及“二选一启用”原则**：
  - 开发版仅改写插件 ID、marketplace ID、DSH 包名与展示名称（如 `<id>-dev` / `(Dev)` / `（开发版）`），**不改写内部 skill 名称**，以保证显式与隐式触发行为与正式版一致。
  - 因此同一客户端/profile 内**不要同时启用正式版与开发版**（否则会暴露两套同名技能）：作者日常自用推荐只安装开发版，或同时保留两份安装但在客户端里只启用其中一套；`dev-install` 也会在检测到同名正式版已启用时打印 `[WARN]` 提醒。

## 2. AI 与人工执行边界

- **分支前移提醒（硬约束）**：AI 在修改业务/技能/配置源码前须先检查当前分支；若停留在 `main`，先提醒用户或先切回 `dev`/特性分支，未经用户明确授权不直接在 `main` 上编辑。
- **L1 可自动跑**：L1 静态与契约检查零副作用、不联网、不改客户端状态，AI 改完后可直接执行。
- **L2 / L3 与发布动作必须获明确授权**：各端实机隔离试装、交互冒烟、分支合并、打 tag、推送及切换日常安装，一律等用户明确指示后再执行。

## 3. 分层测试门禁

按改动影响面选择对应层级，避免每次改错别字都要重跑全套实机安装：

| 层级 | 适用时机 | 验证内容 | 副作用 / 口径 |
| --- | --- | --- | --- |
| **L1 静态与契约** | 日常改完后必跑（约 2 秒） | 技能自包含构建、catalog 与生成物同步、Codex 安装契约、Markdown 链接、DSH JS 语法与 `npm pack --dry-run`、Antigravity `agy plugin validate`、`git diff --check` | 零副作用；本机缺失可选 CLI 时记为 `SKIP`（不伪装为通过），发版前须在装有对应工具的终端补跑 |
| **L2 隔离安装与发现** | 按需 / 发版前兜底（改动 manifest、增删技能、改入口路径或新增 harness 适配时） | 在隔离目录 / `dev-web` 测试 profile / 沙箱工作区安装本地分支包，核对插件可见、版本号一致、全部技能文件存在、无异常报错，测完清理或显式保留 | 触及本机客户端 CLI，严格隔离，不碰日常配置 |
| **L3 最小会话冒烟** | 改动触发策略（如 `disable-model-invocation`）、技能路由或核心提示词时按需跑 | 在 `--keep` 保留的隔离环境或自用 `-dev` 安装中发起最小提示词，核对显式/隐式触发及核心边界 | 日常 dogfooding 可替代大部分人工冒烟；自动化冒烟会消耗少量模型额度，按需授权执行 |

> **桌面 UI 视觉验收边界**：DSH 的图标/中英文展示与 Antigravity 的图标/`suggestedPrompts` 卡片只在基线建立、图标或展示文案（`dsh/icon.svg`、`dsh/locale/`、`suggestedPrompts`、客户端大版本 UI 变化）改动时实机目视确认一次；日常只改 `sources/` 技能文案或规则时，可用 L1 校验替代重复视觉检查。

## 4. 一键本地测试助手（`scripts/local_test.py`）

仓库内置零第三方依赖脚本 [local_test.py](../scripts/local_test.py)，自动按仓库内实际存在的平台和脚本组织 L1 / L2：

```bash
# 1. 环境体检：检查当前分支、仓库插件元数据与各端 CLI 可用性
python3 scripts/local_test.py doctor

# 2. 运行 L1 静态与契约检查（可加 --require-feature-branch 拦截 main）
python3 scripts/local_test.py l1

# 3. 预览 L2 隔离命令（只打印，不执行任何客户端命令）
python3 scripts/local_test.py l2 --target all --dry-run

# 4. 执行单端或全端 L2 隔离试装（测完自动清理；加 --keep 保留现场）
python3 scripts/local_test.py l2 --target antigravity
python3 scripts/local_test.py l2 --target codex --keep

# 5. 在 DSH dev-web 测试 profile 或 Antigravity 沙箱保留开发版（--dev-label Dev 区分名称）
python3 scripts/local_test.py l2 --target dsh --dsh-profile dev-web --dev-label Dev --keep
python3 scripts/local_test.py l2 --target antigravity --sandbox-dir /tmp/agy-plugin-sandbox --dev-label Dev
```

### 日常自用：四端自助安装／更新开发版（`dev-install` / `dev-remove`）

在 `dev`（或特性）分支改完技能或代码后，可直接用一条命令把带 `-dev` 标识的最新开发版装进本机任意一端自用环境（不碰 `main`，也不覆盖正式版包名；默认拒绝在 `main`/`master` 执行，必要时可显式传 `--allow-main`）：

```bash
# 1. Codex：重建并在 ~/.local/share/agent-plugin-dev/codex/ 维护持久化本地 dev marketplace，安装/更新 <id>-dev@<marketplace>-dev
python3 scripts/local_test.py dev-install --target codex --build

# 2. Claude Code：重建并在 ~/.local/share/agent-plugin-dev/claude/ 维护持久化本地 dev marketplace，安装/更新 <id>-dev@<marketplace>-dev（--scope user）
python3 scripts/local_test.py dev-install --target claude --build

# 3. DSH 日常自用 profile（如 super-agent）：重建并打包安装/更新 @laxpud/<id>-dev
python3 scripts/local_test.py dev-install --target dsh --dsh-profile super-agent --build

# 4. Antigravity：重建、校验并安装/更新 <id>-dev（展示名带 (Dev)）
python3 scripts/local_test.py dev-install --target antigravity --build

# 5. 卸载各端开发版并清理持久化缓存（支持 --dry-run 预览）
python3 scripts/local_test.py dev-remove --target codex
python3 scripts/local_test.py dev-remove --target claude
python3 scripts/local_test.py dev-remove --target dsh --dsh-profile super-agent
python3 scripts/local_test.py dev-remove --target antigravity
```

- **持久化本地缓存目录**：
  - Codex / Claude Code 的本地 marketplace 副本持久化在 `~/.local/share/agent-plugin-dev/<codex|claude>/<marketplace>-dev/`，每次 `dev-install` 自动原子替换副本并重装以刷新客户端缓存，`dev-remove` 会一并卸载插件、移除 dev marketplace 并删除该目录。
  - DSH 的 `--keep` 与 `dev-install` 会把带 UTC 时间戳的 `.tgz` 写入 `~/.local/share/agent-plugin-dev/dsh/<profile>/<dev-id>/` 并自动清理旧包：既避免 `/tmp` 重启清理导致 profile 断链，也绕开版本号不变（如保持 `0.1.0`）时包管理器缓存不刷新的问题。首次在某 DSH profile 安装 `-dev` 包后，需在 DSH Web 的 Plugins 面板启用一次；后续每次 `dev-install` 更新后重启/重载对应客户端即可生效。
- **重名技能冲突提醒**：各端 `dev-install` 完成后会自动检查同一客户端/profile 内是否仍启用了正式版插件；若检测到同时启用，会打印 `[WARN]` 提醒禁用或卸载正式版，避免出现两套同名技能。

### Fish 管理的 CLI 与 PATH 处理

若 `node`、`npm`、`codex`、`claude` 由 `fish`（如 `nvm.fish` / `fnm` / 自定义 fish PATH）管理：

- 在 `fish` 终端内直接运行上述命令即可自动命中全部 CLI。
- 在非 fish 环境（如 bash 或工具子进程）中，`local_test.py` 默认使用 `--fish-path auto`：仅当某工具不在当前 `PATH` 中时尝试从 `fish -ic 'string join : $PATH'` 补齐路径；若在受限沙箱中无法读取 fish 配置，会安全退回为 `SKIP` 并提示原因。
- 也支持用环境变量显式指定二进制路径：`CODEX_BIN`、`CLAUDE_BIN`、`DSH_BIN`、`AGY_BIN`、`NODE_BIN`、`NPM_BIN`。
- 若希望缺失任意 CLI 直接视为失败，追加 `--strict-tools`。

## 5. 四端本地隔离安装规范

以下各端策略同时对应 `scripts/local_test.py l2 --target <name>` 的内部实现，也可脱离脚本手动执行；如需让测试安装的开发版与日常正式版明显区分（如显示 `Agent Docs Maintainer (Dev)` / `代理文档维护（开发版）` 与 `-dev` ID），统一追加 `--dev-label Dev`（仅改写临时 staged 副本，原仓库文件保持不变）：

### Codex

- **隔离机制**：临时 `CODEX_HOME` 目录，绝不修改 `~/.codex`。
- **试装与核对**：
  ```bash
  # 在隔离 CODEX_HOME 中挂载本仓库自带的 .agents/plugins/marketplace.json
  python3 scripts/local_test.py l2 --target codex
  # 需要进入隔离会话做 L3 冒烟时加 --keep，脚本会输出 env CODEX_HOME=<tmp> codex 与清理命令
  ```
- **日常开发版安装**：如需在日常 Codex 环境中直接自用 `dev` 分支，运行 `python3 scripts/local_test.py dev-install --target codex --build`（安装隔离的 `<plugin>-dev@<marketplace>-dev`，并自动检查是否与已启用的正式版技能重名）；用完运行 `python3 scripts/local_test.py dev-remove --target codex` 卸载并移除本地 dev marketplace。
- **验收点**：`codex plugin list --marketplace <marketplace> --json` 出现 `<plugin>@<marketplace>`、版本号与 catalog 一致、安装路径下包含全部声明的 `skills/<id>/SKILL.md`，卸载后删除临时目录。

### Claude Code

- **快速单会话试跑（零状态残留，推荐日常改文案时用）**：
  ```bash
  claude --plugin-dir .
  ```
- **日常开发版安装**：如需在日常 Claude Code 用户配置中持续自用 `dev` 分支，运行 `python3 scripts/local_test.py dev-install --target claude --build`（安装隔离的 `<plugin>-dev@<marketplace>-dev`）；用完运行 `python3 scripts/local_test.py dev-remove --target claude` 清理。
- **完整隔离 marketplace 安装链路**：
  - 使用临时 `CLAUDE_CONFIG_DIR` 目录，绝不修改 `~/.claude`。
  - 运行 `python3 scripts/local_test.py l2 --target claude`（自动执行 `marketplace add` → `plugin install --scope user` → `plugin list --json` 校验版本与技能文件 → `plugin uninstall` → 删除临时目录）。

### DSH（DeepSeek Harness）

- **隔离测试 profile**：L2 默认使用 `--dsh-profile dev-web`；若该 profile 尚未创建，脚本会自动执行 `dsh --profile dev-web --from-default-profile web --dump-config` 基于自带 `web` 模板初始化，确保包含完整 Web UI。脚本默认**拒绝** `default`、`prod`、`production`、`main`、`web`、`headless` 等保留名称。
- **测试试装与启动查看**：
  ```bash
  # 自动初始化 dev-web（如未建）并安装持久化 dev tarball
  python3 scripts/local_test.py l2 --target dsh --dsh-profile dev-web --dev-label Dev --keep
  # 启动测试 Web 界面（若已有日常 DSH 实例在运行，先用 dsh --profile dev-web --help 查端口参数错开端口）
  dsh --profile dev-web
  # 验收完成后清理：
  python3 scripts/local_test.py dev-remove --target dsh --dsh-profile dev-web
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
- **查看桌面卡片、Logo 与 `suggestedPrompts`**：`Customizations → Installed` 只展示全局 `~/.gemini/config/plugins/` 中的插件（工作区 `.agents/plugins/` 仅在该工作区会话内生效）。需要目视核对 UI 卡片或自用开发版时，运行 `python3 scripts/local_test.py dev-install --target antigravity` 安装隔离的 `<plugin-id>-dev`；确认或不再使用时运行 `python3 scripts/local_test.py dev-remove --target antigravity` 卸载。

### 独立技能（`npx skills`）

`npx skills` 不走插件 manifest（直接发现 `skills/<id>/SKILL.md`），不纳入 `scripts/local_test.py` 自动化封装；需要按需验证独立技能分发时，直接在临时目录手动执行即可：

```bash
# 修改 sources/project-docs/ 后先重建自包含 skills/：
python3 scripts/build_project_docs.py --write

# 1. 只读检查本地工作区或远端 dev 分支的技能发现（零安装副作用）
npx skills add . --list --no-telemetry
npx skills add Laxpud/agent-docs-maintainer#dev --list --no-telemetry

# 2. 在临时项目目录做项目级隔离试装，不碰全局 ~/.agents/skills/ 与客户端插件
mkdir -p /tmp/skills-sandbox && cd /tmp/skills-sandbox
npx skills add /path/to/agent-docs-maintainer --project
```

- **分支语法**：指定分支使用 `#dev` 或 GitHub `/tree/dev` URL，不要写成 `@dev`（`@` 后仅在匹配版本号或 commit SHA 时才按 ref 解析，否则会被当作按技能名过滤）。
- **冲突与更新边界**：不要在同一客户端内同时启用插件版与全局 `-g` 的 `npx skills` 独立安装（会产生同名技能冲突，遵循第 1 节“二选一启用”原则）；本地路径安装的 `sourceType` 为 `local`，`npx skills update` 会自动跳过，本地改动后需重新执行 `npx skills add <本地路径>`（远端 `#dev` 安装则会在 lockfile 中记录 `ref` 并随 `npx skills update` 跟踪 `dev` 分支）。

## 6. 复用到其他独立插件仓库

新增或整理其他独立插件仓库时，按以下 3 步即可接入同一套规则：

1. 复制本文件 `docs/local-testing.md` 与 [scripts/local_test.py](../scripts/local_test.py) 到目标仓库（脚本自动读取 `plugin-catalog.json` 或各端 manifest，按实际存在的平台和脚本决定执行项，无需硬编码插件名）。
2. 在目标仓库 `AGENTS.md` 中加入分支约束（`dev` 为日常开发分支、`main` 改文件前先提醒或切回 `dev`/特性分支）和 L1/L2 授权边界，并链接到 `docs/local-testing.md`。
3. 在目标仓库 `docs/index.md` 登记 `docs/local-testing.md` 入口。
