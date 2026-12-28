[English](README.md) | **简体中文**

# Agent Docs Maintainer

面向项目的最小进度跟踪与 plan/spec/讨论文档管理，并提供共享文档规范与零依赖审计脚本，用于显式执行 README、使用/契约参考、变更记录、规划、架构、指导文件与文档整理等工作流。

本仓库维护面向 Codex、Claude Code、Antigravity 和 DSH 的独立插件 `agent-docs-maintainer`。

## 技能

- [project-docs](skills/project-docs/SKILL.md)：仅显式调用的专项文档入口，用于初始化、整理、审查或维护各类项目文档，内置零依赖审计脚本 `audit_docs.py`。
- [project-docs-progress](skills/project-docs-progress/SKILL.md)：允许隐式调用的轻量技能，用于继续已授权任务、维护最小 `TODO.md` 进度，以及保存或归档 plan、spec 或讨论文档。

## 安装

使用下方命令从 `Laxpud/agent-docs-maintainer` 安装。

在终端添加 Codex marketplace：

~~~bash
codex plugin marketplace add Laxpud/agent-docs-maintainer
~~~

在 Codex 输入区打开列表，安装 `agent-docs-maintainer`：

~~~text
/plugins
~~~

在 Claude Code 输入区依次执行：

~~~text
/plugin marketplace add Laxpud/agent-docs-maintainer
/plugin install agent-docs-maintainer@laxpud-agent-docs-maintainer
~~~

在终端安装 DSH 插件，将 `<profile>` 替换为使用的 profile 名称：

~~~bash
dsh plugin --profile <profile> add github:Laxpud/agent-docs-maintainer
~~~

在终端安装 Antigravity 插件：

~~~bash
agy plugin install https://github.com/Laxpud/agent-docs-maintainer
~~~

也可以通过 `npx skills` 直接安装独立技能：

~~~bash
# 正式版（默认跟踪 main 分支，或通过 #vX.Y.Z 锁定发版 tag）
npx skills add Laxpud/agent-docs-maintainer
npx skills add Laxpud/agent-docs-maintainer#vX.Y.Z

# 开发版（跟踪 dev 分支；指定分支须用 #dev 而非 @dev）
npx skills add Laxpud/agent-docs-maintainer#dev
~~~

正式版与开发版使用相同技能名，在同一作用域先后安装会直接覆盖；如需并存，请区分作用域（如全局 `-g` 与项目级）或对单个技能使用 `--rename`。

## 接下来怎么用

安装并启用插件后，新开会话即可使用：

- 直接要求继续 `TODO.md` 中的任务，或保存讨论好的 plan、spec 或需求/设计讨论文档，`project-docs-progress` 可自动参与或显式指定。
- 需要初始化、整理、审查或更新专项文档时，显式调用 `project-docs`（例如在 Codex 中使用 `$agent-docs-maintainer:project-docs`）。

常用提示词、plan/spec/讨论文档命名规则与排查见[使用说明](docs/usage.md)。

## 更多文档

- [使用说明](docs/usage.md)
- [文档入口](docs/index.md)
- [当前工作](TODO.md) · [路线图](docs/roadmap.md)
- [变更记录](CHANGELOG.zh-CN.md)

## 参与贡献

欢迎反馈实际使用场景，也欢迎提交代码或改进文档。本仓库的构建链路、源码映射、校验命令与发版规则见[架构与维护说明](docs/tech/architecture.md)、[本地开发与隔离测试规则](docs/local-testing.md)与[更新与发版流程](docs/releasing.md)。

## 许可证

[MIT](LICENSE)
