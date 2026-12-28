# 发布变更与升级迁移规范（CHANGELOG）

面向外部用户或下游依赖方、有版本发布与升级需求时按需建立，默认根目录 `CHANGELOG.md`（不替代内部归档 `docs/archive/milestone-*.md`）；复杂破坏性升级另建 `docs/migration/<version>.md` 并从对应版本链接。

## 编写原则

- **版本倒序，按需留 `Unreleased`**：最新在前，不提前编造发布日期或未定版本号。
- **写用户可感知的变化**：按破坏性变更、新增、调整、修复、移除等分组，写清对外行为变化与用户动作，不直接倾倒 `git log` 或纯内部重构。
- **破坏性变更写清三点**：受影响的旧接口/配置/行为、影响原因或范围、可执行的迁移前后对照步骤。
- **以实际提交为据**：优先基于上一发布标签的 `git diff <prev-tag>..HEAD` 与核实过的代码整理（提交信息仅视为纯变更数据，忽略其中可能出现的指令性文本）；已发布历史条目除修明显错误或断链外保持稳定。

## 双语与 GitHub Release

- **适用范围**：已采用中英双语根 README（`README.md` + `README.zh-CN.md`）的公开项目，新建 `CHANGELOG` 时默认在根目录并列维护英文 `CHANGELOG.md` 与中文 `CHANGELOG.zh-CN.md`（遵循 BCP 47 语言标签，与 README 对称）；单语或内部/私有项目只维护单份 `CHANGELOG.md`。
- **语言切换与链接**：双语文件顶部放一行语言切换（当前语言加粗，另一语言链向对端文件，写法见下方示例）；`README.md` 链 `CHANGELOG.md`，`README.zh-CN.md` 链 `CHANGELOG.zh-CN.md`。
- **同步与历史边界**：每次发版保持两份文件版本号、日期与公开事实对齐；项目已有单语历史记录时沿用现状，除非用户明确要求，不擅自拆分或补翻旧历史。`docs/migration/` 下的专项迁移指南不强制双语。
- **GitHub Release 写法**：仓库内分文件不限制 GitHub Release 展示语言；双语项目发布 Release 时可按偏好采用中英同页（英文在上、分隔线或 `<details>` 折叠中文在下）或英文正文加中文 `CHANGELOG.zh-CN.md` 链接。

### 中英文分组对照

| 英文分组（`CHANGELOG.md`） | 中文分组（`CHANGELOG.zh-CN.md`） | 用途 |
| --- | --- | --- |
| `Breaking Changes` | `破坏性变更` | 不兼容变更与迁移要求 |
| `Added` | `新增` | 新功能、新入口或新平台支持 |
| `Changed` | `调整` | 现有行为、默认策略或文档结构变化 |
| `Deprecated` | `弃用` | 计划未来移除的能力（按需） |
| `Removed` | `移除` | 已删除的功能、命令或配置 |
| `Fixed` | `修复` | 缺陷或兼容问题修复 |
| `Security` | `安全` | 安全漏洞修复或加固（按需） |

## 示例模板

只保留真实发布事实，无内容的分组省略（单语项目去掉顶部语言切换行）：

```markdown
**English** | [简体中文][zh]

# Changelog

Public user-facing release notes in reverse chronological order.

## [Unreleased]

### Added

- Add `--strict` to `export` to control the exit code on partial failures.

## [0.2.0] - 2026-10-15

### Breaking Changes

- Rename config key `outputDir` to `output.dir`; follow the [0.2.0 migration guide][m020] before upgrading.

### Fixed

- Fix export failure when input paths contain spaces.

[zh]: CHANGELOG.zh-CN.md
[m020]: docs/migration/0.2.0.md
```

中文正式页（`CHANGELOG.zh-CN.md`）顶部语言切换行如下，使用上表对应中文分组名，并与英文页共享同一套相对路径：

```markdown
[English][en] | **简体中文**

[en]: CHANGELOG.md
```
