# README 模板

以下展示展示型根 README 的默认结构，说明文字以中文占位；开源新项目默认根目录输出英文 `README.md` 与正式中文页 `README.cn.md`（内部/私有新项目默认单语）。极简工具或用户要求纯文本风格时，可省略居中 HTML 与徽章改用左对齐纯 Markdown。替换全部占位信息和相对路径，删除无内容的可选部分。徽章若选用 [Orbit 展示型预设](readme-badge-rules.md)可复用下方 URL 模板（也可改用 Shields.io 或省略）；示例 MIT 仅展示许可证入口，不替项目选择许可证。

## 中英文章节标题对照

| 英文根页（`README.md`） | 中文正式页（`README.cn.md`） | 章节职责 |
| --- | --- | --- |
| `What It Does` | `适合做什么` | 真实能力、典型用途及必要限制 |
| `Prerequisites` | `环境准备` | 使用推荐方式真正需要的工具和条件 |
| `Quick Start` | `快速开始` | 一条推荐的可用路径与可观察结果 |
| `Next Steps` | `接下来怎么用` | 常用下一步，按需链接使用说明 |
| `Troubleshooting` | `常见问题` | 仅首次使用的常见阻碍，没有则省略 |
| `Documentation` | `更多文档` | 用户使用说明与项目进展入口 |
| `Contributing` | `参与贡献` | 真实反馈入口、维护邀请与开发者技术资料 |

```markdown
<a id="readme-top"></a>

<!-- 1. 多语言项目保留切换；当前语言加粗，单语言项目省略整块。 -->
<div align="right">
  <strong>English</strong> | <a href="README.cn.md">简体中文</a>
</div>

<div align="center">

<!-- 2. 可选：项目已有图标；项目名仅使用一个一级标题。 -->
<h1>项目名称</h1>

<p><strong>一句话说明帮助谁完成什么事。</strong><br />
<sub>可选：补充项目特点或个性的简短副标题。</sub></p>

<!-- 3. 可选：按用户确认的方案使用 Orbit 预设、Shields.io 或用户素材；用户不要徽章时删除整块，不生成本地文件。 -->
<p>
  <a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="https://badgewind.agmmnn.workers.dev/MIT_License?font=inter&amp;textShadow=false&amp;badgeStyle=h-(32px)%2Crounded-full%2Cborder%2Cborder-solid%2Cborder-(@58446D)%2Cbg-(@2B223A)%2Ctext-(@E5D8FA)&amp;leftStyle=h-full%2Cbg-transparent%2Crounded-full%2Cpx-3%2Cpy-0%2Ctext-(12px)%2Cleading-(16px)%2Cfont-medium&amp;icon=material-symbols:balance&amp;iconStyle=w-(15px)%2Ch-(15px)%2Cmr-(5px)%2C-translate-y-(0.75px)%2Ctext-(@CFADFF)" /><img height="32" src="https://badgewind.agmmnn.workers.dev/MIT_License?font=inter&amp;textShadow=false&amp;badgeStyle=h-(32px)%2Crounded-full%2Cborder%2Cborder-solid%2Cborder-(@D7C7ED)%2Cbg-(@F3EDFC)%2Ctext-(@59416F)&amp;leftStyle=h-full%2Cbg-transparent%2Crounded-full%2Cpx-3%2Cpy-0%2Ctext-(12px)%2Cleading-(16px)%2Cfont-medium&amp;icon=material-symbols:balance&amp;iconStyle=w-(15px)%2Ch-(15px)%2Cmr-(5px)%2C-translate-y-(0.75px)%2Ctext-(@7548A3)" alt="License: MIT" /></picture></a>
</p>

<!-- 4. 可选：替换为有助于理解项目的真实预览图；没有就删除整块。 -->
<a href="docs/images/preview.png">
  <img src="docs/images/preview.png" alt="项目效果预览" width="92%" />
</a>

<!-- 5. 可选：只保留真实可用的官网、文档、演示或讨论入口。 -->
<p><sub><a href="docs/usage.md">Documentation</a></sub></p>

</div>

## 适合做什么

真实能力、典型用途及必要限制。

## 环境准备

使用推荐方式所需的工具和条件；适合时链接官方获取入口。

## 快速开始

按本项目实际提供一个推荐路径，写清操作位置、必要输入和可观察结果。

## 接下来怎么用

说明常用下一步，较复杂操作见[使用说明][usage]。

## 常见问题

只保留首次使用常见阻碍，没有则省略。

## 更多文档

链接用户需要的使用说明和项目进展。

## 参与贡献

如果现有功能还不能满足你的需求，欢迎提出使用场景，
也欢迎一起维护这个项目、提交代码或改进文档。

提供真实反馈入口和开发者[技术文档][tech]。

[usage]: docs/usage.md
[tech]: docs/tech/index.md
```

根目录中文页（`README.cn.md`）的切换区使用：

```html
<div align="right">
  <a href="README.md">English</a> | <strong>简体中文</strong>
</div>
```

中文页与英文根页同处仓库根目录时，在线徽章 URL、本地链接与可选预览图路径保持一致（如 `LICENSE`、`docs/images/preview.png`）；仅当既有项目将中文页保留在 `docs/README.cn.md` 等子目录时，按所在目录调整相对路径（如 `../README.md`、`../LICENSE`、`images/preview.png`）。图片替代文字与页面语言一致。无需副标题时一并删除 `<br />` 和 `<sub>`，无需预览或快捷链接时删除整个可选块，不保留空容器或占位路径。徽章不在末尾重复。
