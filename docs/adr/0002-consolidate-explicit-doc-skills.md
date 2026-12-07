# 0002：将六个显式专项技能收敛为单一入口

状态：已接受（替代 [ADR 0001](0001-split-project-docs-by-user-intent.md)）

决定：将原六个仅显式调用的专项技能（bootstrap、refactor、readme、planning、architecture、guidance）合并为单一显式技能 `project-docs`，保留允许隐式调用的轻量进度技能 `project-docs-progress`。

原因：共享规范已抽离到按需读取的 `references/`，且专项技能均已改为显式调用，当初拆分为六个技能以防止自动路由冲突和单文件上下文膨胀的前提不再成立；保留两个技能即可在协议层硬隔离日常隐式进度与显式文档治理，同时消除六处重复路由镜像并降低显式调用的记忆与选择成本。

代价：调用专项文档维护时不再通过窄技能 ID 物理隔离单类规范，模糊请求需依赖用户提示词范围与路由表约束；可发现性改为通过插件 `defaultPrompt` 与[使用说明](../usage.md)承接。
