# 架构与维护说明

核对基线：`dev` 分支（基于 `v0.1.0` / `1f17087`，已同步规范分层与构建链路）。当前任务见 [TODO][todo]，文档总入口见[文档索引][doc-index]。

## 系统上下文与构建链路

本仓库维护面向 Codex、Claude Code、Antigravity 与 DSH 四个客户端的独立插件 `agent-docs-maintainer`。维护源与分发产物分离：人类与 AI 只编辑单一权威源，由构建与同步脚本生成各端 manifest、marketplace、DSH 包入口和自包含 `skills/`。

```mermaid
flowchart LR
  catalog["plugin-catalog.json（身份与版本源）"] -->|读取元数据| sync["scripts/sync_plugin_metadata.py"]
  src["sources/project-docs/（技能与规范源）"] -->|递归收集引用闭包| build["scripts/build_project_docs.py"]
  dshsrc["dsh/index.js 与 dsh/icon.svg"] -->|打包入 npm| pkg["package.json 与 cordis.patch.yml"]

  build -->|生成自包含目录| skills["skills/（两项可安装技能）"]
  skills -->|提取 frontmatter| sync

  sync -->|生成| codex[".codex-plugin/ 与 .agents/plugins/"]
  sync -->|生成| claude[".claude-plugin/"]
  sync -->|生成| agy[".antigravity-plugin/"]
  sync -->|生成| pkg
  sync -->|生成| dshgen["dsh/skills.json 与 dsh/locale/"]
```

- **自包含构建边界**：`sources/project-docs/skills/*/SKILL.md.in` 使用 `.in` 后缀，避免被客户端误识别为第二套技能。[`scripts/build_project_docs.py`][build] 从入口递归追踪引用的参考规范与脚本，复制到 `skills/<skill>/references/` 与 `skills/<skill>/scripts/` 并重写相对路径。
- **元数据单一事实源**：插件 ID、版本、描述、技能声明与各端展示字段集中维护在 [`plugin-catalog.json`][catalog]。[`scripts/sync_plugin_metadata.py`][sync] 结合生成后的 `skills/*/SKILL.md` frontmatter，统一产出四端配置文件。
- **调用策略边界**：显式/隐式触发策略唯一来源是各技能的 `SKILL.md` frontmatter 与 `agents/openai.yaml`；[`dsh/index.js`][dsh-entry] 读取 [`dsh/skills.json`][dsh-skills] 按需暴露技能，不放宽调用权限。决定背景见 [ADR 0002][adr-0002]。

### 参考文档分层约定

- **`references/shared/`**：仅放双技能共用规范（`common.md`、`planning-lifecycle.md`），保持单向封闭，不向外链向单技能规范或模板，防止轻量技能 `project-docs-progress` 被传递引入多余文件。
- **`references/` 顶层**：放仅由 `project-docs` 按需加载的专项规范（含 `writing-pitfalls.md`、`guidance.md`、`readme.md` 等），按任务单元组织。
- **`references/templates/`**：放独立长模板（`readme.md`、`planning.md`、`architecture.md`），仅在新建或实质重写时读取，局部修订不加载。

## 源码与产物映射

| 路径 | 类别 | 职责 |
| --- | --- | --- |
| [`plugin-catalog.json`][catalog] | 维护源 | 插件身份、版本号、技能清单与四端分发元数据唯一来源。 |
| [`sources/project-docs/skills/`][sources-skills] | 维护源 | `project-docs` 与 `project-docs-progress` 的入口模板（`SKILL.md.in`）与 Codex UI 配置（`agents/openai.yaml`）。 |
| [`sources/project-docs/references/shared/`][sources-shared] | 维护源 | 双技能共用规范（`common.md`、`planning-lifecycle.md`），不向外链向单技能规范或模板。 |
| [`sources/project-docs/references/`][sources-refs]（非 `shared/`）与 [`templates/`][sources-templates] | 维护源 | 仅由 `project-docs` 按需加载的 10 份专项规范（含 `writing-pitfalls.md`、`guidance.md`、`readme.md` 等）与 3 份长模板。 |
| [`sources/project-docs/scripts/audit_docs.py`][sources-audit] | 维护源 | 零依赖文档审计脚本，构建时打包进 `skills/project-docs/scripts/`。 |
| [`dsh/index.js`][dsh-entry]、[`dsh/icon.svg`][dsh-icon] | 维护源 | DSH Host 插件入口（按需技能 provider）与图标资源。 |
| [`scripts/build_project_docs.py`][build] | 构建脚本 | 按引用闭包生成并校验根目录自包含 `skills/`。 |
| [`scripts/sync_plugin_metadata.py`][sync]、[`scripts/plugin_catalog.py`][catalog-py]、[`scripts/dsh_metadata.py`][dsh-meta] | 同步脚本 | 读取 catalog 并生成/校验四端 manifest、两端 marketplace、DSH 配置与 locale。 |
| [`scripts/local_test.py`][local-test-py]、[`scripts/check_codex_install.py`][check-codex]、[`scripts/check_markdown_links.py`][check-links] | 校验脚本 | L1 静态与契约门禁、四端 L2 隔离试装、自助 `dev-install`/`dev-remove` 与链接检查。 |
| `skills/` | 生成物（不手改） | 自包含可安装技能包，由 `build_project_docs.py --write` 生成。 |
| `.codex-plugin/`、`.agents/plugins/`、`.claude-plugin/`、`.antigravity-plugin/` | 生成物（不手改） | Codex、Claude Code、Antigravity 的 manifest 与本地调试 marketplace，由 `sync_plugin_metadata.py --write` 生成。 |
| `package.json`、`cordis.patch.yml`、`dsh/skills.json`、`dsh/locale/` | 生成物（不手改） | DSH npm 包清单、Cordis patch、技能索引与中英文展示资源，由 `sync_plugin_metadata.py --write` 生成。 |

## 本地开发、检查与发版

前提：Python 3.10+；如需执行完整 DSH / Antigravity 校验，还需本机可用的 `node`、`npm` 与 `agy` CLI（缺失工具时 `local_test.py` 标为 `SKIP`）。

- **重建技能**：修改 `sources/project-docs/` 后运行 `python3 scripts/build_project_docs.py --write`。
- **同步元数据**：修改 `plugin-catalog.json` 或技能 frontmatter 后运行 `python3 scripts/sync_plugin_metadata.py --write`。
- **一键 L1 静态与契约检查**（推荐）：
  ```bash
  python3 scripts/local_test.py l1
  ```
- **等价单项检查命令**（从仓库根目录执行）：
  ```bash
  python3 scripts/build_project_docs.py
  python3 scripts/sync_plugin_metadata.py
  python3 scripts/check_codex_install.py --all
  python3 scripts/check_markdown_links.py
  python3 skills/project-docs/scripts/audit_docs.py . --strict
  node --check dsh/index.js
  npm pack --dry-run --ignore-scripts
  agy plugin validate .
  ```
- **隔离试装与发版**：四端隔离测试、`-dev` 自用安装与分支纪律见[本地开发与隔离测试规则][local-testing]；版本起号与发版步骤见[更新与发版流程][releasing]。

[todo]: ../../TODO.md
[doc-index]: ../index.md
[catalog]: ../../plugin-catalog.json
[sources-skills]: ../../sources/project-docs/skills
[sources-shared]: ../../sources/project-docs/references/shared
[sources-refs]: ../../sources/project-docs/references
[sources-templates]: ../../sources/project-docs/references/templates
[sources-audit]: ../../sources/project-docs/scripts/audit_docs.py
[dsh-entry]: ../../dsh/index.js
[dsh-icon]: ../../dsh/icon.svg
[dsh-skills]: ../../dsh/skills.json
[build]: ../../scripts/build_project_docs.py
[sync]: ../../scripts/sync_plugin_metadata.py
[catalog-py]: ../../scripts/plugin_catalog.py
[dsh-meta]: ../../scripts/dsh_metadata.py
[local-test-py]: ../../scripts/local_test.py
[check-codex]: ../../scripts/check_codex_install.py
[check-links]: ../../scripts/check_markdown_links.py
[adr-0002]: ../adr/0002-consolidate-explicit-doc-skills.md
[local-testing]: ../local-testing.md
[releasing]: ../releasing.md
