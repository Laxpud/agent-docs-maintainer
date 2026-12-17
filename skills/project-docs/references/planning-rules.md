# 项目规划文档规范

## 默认位置

| 位置 | 唯一负责的内容 |
| --- | --- |
| `TODO.md` | 当前里程碑目标、完成条件、任务与必要方案链接；下一个里程碑只放名称和 roadmap 链接 |
| `docs/roadmap.md` | 已完成里程碑链接、当前入口、未来里程碑和 Backlog |
| `docs/plans/`、`docs/specs/` | 需长期引用的未完成 plan/spec |
| `docs/archive/` | 已结束的 milestone、plan、spec 原文 |
| `docs/evidence/` | 用户要求或后续判断、测量、复现依赖的材料 |

结构见[规划模板](planning-templates.md)；不默认建独立 backlog、current-plan、STATUS 或 HANDOFF 文件。

## 当前与未来

- **任务拆分**：遵循[需求定义与实施规划](common-writing-rules.md#需求定义与实施规划)，按可交付或可验证结果拆任务（不按单次编辑/函数拆）；简要方案放条目下，详细方案用链接（共同方案放里程碑层，局部方案放任务层）。
- **最小进度更新**：完成默认只打勾；确有后续价值时最多附一句短验证（对象与结论，材料用链接），不写命令清单、日志、哈希或修复过程。必要验证未完成不打勾，不删弱完成条件。
- **未来与 Backlog**：近期里程碑沿用 TODO 格式，启用时直接移动；远期只写预期结果和必要依赖。Backlog 记未承诺候选价值、初步思路与待决问题（讨论过方案 ≠ 授权实施）。
- **不交叉复制**：当前详情只在 TODO，未来详情只在 roadmap，已完成详情只在 archive。roadmap 已完成列表只列名称与链接（最新在前，多时按年分组）。

## 外部任务系统协作

若团队已用 GitHub Issues / Projects、Linear、Jira 等作为日常任务与排期的单一事实源，不在仓库内新建或复制 `TODO.md`：
- 仓库内聚焦随代码版本评审的材料：`docs/specs/`（或 RFC）、`docs/tech/`、`docs/adr/`、`CHANGELOG.md`。
- 需要引用任务或排期时直接链接外部 Issue / PR，不抄回 Markdown。

## 文档同步节点

每个里程碑保留“核对并同步本里程碑影响的项目文档”条目（复杂阶段可设中途节点，发布时查覆盖）。执行时，若文档记录了上次核对的 Git 标签或短提交，优先用 `git diff <baseline>..HEAD --stat` 锁定变更面，否则按里程碑任务核对。只更新受影响事实，不每完一个代码任务就重写 architecture。

暂停、取消、共享方案与归档按[生命周期](planning-lifecycle-rules.md)处理。
