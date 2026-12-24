# README 模板

默认展示型根 README 结构（极简工具或纯文本风格可去掉居中 HTML 与徽章）。使用时替换为真实内容，删除无内容的可选块；徽章可选[Orbit 预设](../readme-badges.md)、Shields.io 或省略。

## 中英文章节对照

| 英文根页（`README.md`） | 中文正式页（`README.zh-CN.md`） | 类型 | 职责 |
| --- | --- | --- | --- |
| `What It Does` | `适合做什么` | 核心 | 真实能力、典型用途与必要限制 |
| `Prerequisites` | `环境准备` | 核心 | 推荐路径所需工具和条件（无依赖可省） |
| `Quick Start` | `快速开始` | 核心 | 一条推荐可用路径与可观察结果 |
| `Next Steps` | `接下来怎么用` | 可选 | 跑通后的常用下一步（简短时并入快速开始） |
| `Troubleshooting` | `常见问题` | 可选 | 仅首次使用高频阻碍，无则省 |
| `Documentation` | `更多文档` | 可选 | 多份文档索引，无则省 |
| `Contributing` | `参与贡献` | 核心 | 反馈入口、维护邀请与技术资料（私库可省） |
| `Acknowledgments` | `鸣谢` | 可选 | 上游项目、灵感或素材致谢，无则省 |
| `License` | `许可证` | 可选 | 许可协议与 `LICENSE` 链接，无则省 |

```markdown
<a id="readme-top"></a>

<!-- 可选：多语言切换；当前语言加粗，单语省略整块 -->
<div align="right">
  <strong>English</strong> | <a href="README.zh-CN.md">简体中文</a>
</div>

<div align="center">

<!-- 可选：项目已有图标；仅用一个一级标题 -->
<h1>项目名称</h1>

<p><strong>一句话说明帮助谁完成什么事。</strong><br />
<sub>可选：简短副标题（不需要时一并删除 br 和 sub）。</sub></p>

<!-- 可选：按确认方案用 Orbit、Shields.io 或用户素材；不要则删整块 -->
<p>
  <a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="https://badgewind.agmmnn.workers.dev/MIT_License?font=inter&amp;textShadow=false&amp;badgeStyle=h-(32px)%2Crounded-full%2Cborder%2Cborder-solid%2Cborder-(@58446D)%2Cbg-(@2B223A)%2Ctext-(@E5D8FA)&amp;leftStyle=h-full%2Cbg-transparent%2Crounded-full%2Cpx-3%2Cpy-0%2Ctext-(12px)%2Cleading-(16px)%2Cfont-medium&amp;icon=material-symbols:balance&amp;iconStyle=w-(15px)%2Ch-(15px)%2Cmr-(5px)%2C-translate-y-(0.75px)%2Ctext-(@CFADFF)" /><img height="32" src="https://badgewind.agmmnn.workers.dev/MIT_License?font=inter&amp;textShadow=false&amp;badgeStyle=h-(32px)%2Crounded-full%2Cborder%2Cborder-solid%2Cborder-(@D7C7ED)%2Cbg-(@F3EDFC)%2Ctext-(@59416F)&amp;leftStyle=h-full%2Cbg-transparent%2Crounded-full%2Cpx-3%2Cpy-0%2Ctext-(12px)%2Cleading-(16px)%2Cfont-medium&amp;icon=material-symbols:balance&amp;iconStyle=w-(15px)%2Ch-(15px)%2Cmr-(5px)%2C-translate-y-(0.75px)%2Ctext-(@7548A3)" alt="License: MIT" /></picture></a>
</p>

<!-- 可选：真实预览图，无则删整块 -->
<a href="docs/images/preview.png">
  <img src="docs/images/preview.png" alt="项目效果预览" width="92%" />
</a>

<!-- 可选：仅留真实可用的官网、文档或讨论入口 -->
<p><sub><a href="docs/usage.md">Documentation</a></sub></p>

</div>

## 适合做什么

真实能力、典型用途及必要限制。

## 环境准备

推荐方式所需工具和条件；适合时链接官方入口（无前置依赖可删整节）。

## 快速开始

提供一条实际可用路径，写清操作位置、输入和可观察结果。

<!-- 可选：跑通后的常用下一步；简短时直接并入快速开始，无则删整节 -->
## 接下来怎么用

说明常用下一步，复杂操作见[使用说明][usage]。

<!-- 可选：仅留首次使用高频阻碍，无则删整节 -->
## 常见问题

列出首次跑通前最容易卡住的问题与解法。

<!-- 可选：项目有多份独立文档时保留，无则删整节 -->
## 更多文档

链接使用说明、变更记录或项目进展。

<!-- 开源/协作项目保留；纯个人或内部仓库可省略 -->
## 参与贡献

如果现有功能还不能满足你的需求，欢迎提出使用场景，
也欢迎一起维护这个项目、提交代码或改进文档。

提供真实反馈入口和开发者[技术文档][tech]。

<!-- 可选：无则删整节 -->
## 鸣谢

致谢上游项目、关键依赖或设计参考。

<!-- 可选：顶部已有 License 徽章且无需补充条款时可删整节 -->
## 许可证

本项目基于 [MIT][license] 许可发布。

[usage]: docs/usage.md
[tech]: docs/tech/index.md
[license]: LICENSE
```

根目录中文页（`README.zh-CN.md`）语言切换块：

```html
<div align="right">
  <a href="README.md">English</a> | <strong>简体中文</strong>
</div>
```

根目录中文页（`README.zh-CN.md`）与英文页共享同一套相对路径，图片 `alt` 与页面语言一致；仅在项目明确约定使用子目录译文路径时，按所在目录调整相对路径。徽章只在顶部展示。
