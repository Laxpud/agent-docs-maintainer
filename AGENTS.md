# AGENTS.md

开始或继续项目任务前读取 [TODO.md](TODO.md) 当前里程碑；涉及未来安排时再读[路线图](docs/roadmap.md)。

## 按改动类型阅读

| 改动 | 先读 |
| --- | --- |
| 公开定位、技能清单或安装入口 | [README.md](README.md) 与[中文 README](README.zh-CN.md) |
| 日常用法、历史归档或文档导航 | [docs/index.md](docs/index.md) |
| 技能与参考文档分层、构建链路、源码映射或静态检查 | [架构与维护说明](docs/tech/architecture.md) |
| 分支隔离、L1/L2/L3 门禁或四端试装 | [本地开发与隔离测试规则](docs/local-testing.md) |
| 升版本号、发版与打 tag | [更新与发版流程](docs/releasing.md) |

## 项目边界

- `dev` 为日常开发与自用分支，大改动或并行实验按需从 `dev` 切特性分支（`feat/*`、`fix/*`、`refactor/*`）或 `git worktree`，保持 `main` 为可发布态；若当前分支为 `main`，修改源码、技能或配置前先提醒或切回 `dev`/特性分支，未经明确授权不直接在 `main` 上编辑。
- 身份、版本和分发元数据只维护 [`plugin-catalog.json`](plugin-catalog.json)，改后运行 `python3 scripts/sync_plugin_metadata.py --write` 同步各端 manifest、marketplace 及 `package.json`、`cordis.patch.yml`、`dsh/skills.json`、`dsh/locale/`，不手改生成物；DSH 入口与图标维护在 `dsh/index.js` 与 `dsh/icon.svg`，调用策略以 `SKILL.md` 为准并保持按需加载。
- 文档技能只编辑 `sources/project-docs/`，改后运行 `python3 scripts/build_project_docs.py --write` 生成自包含的 `skills/`，不手改生成物；`sources/project-docs/references/shared/` 仅放双技能共用规范，不向外链向单技能规范或模板。
- 修改公开内容导致与 README 已有内容产生冲突时，仅同步修正 `README.md` 和 `README.zh-CN.md` 中受影响的已有内容，使其与公共事实对齐；无冲突不顺带修改。未经用户明确授权，不新增内容；删除任何 README 现有内容前须征得用户同意。
- 本次改动产生值得补充或调整的 README 内容时，主动沿用现有章节、格式和语气提出具体修改草案，说明位置与理由，并询问是否同步更新双语 README；确认前不写入，不仅等待用户提出要求。
- 修改后可自动运行 L1 静态检查（`python3 scripts/local_test.py l1`）与文档审计（`python3 skills/project-docs/scripts/audit_docs.py . --strict`）；L2/L3 隔离试装、写入客户端 profile（含 `dev-install`/`dev-remove`）、切换日常安装、分支合并、打 tag 与推送须获用户明确授权。
