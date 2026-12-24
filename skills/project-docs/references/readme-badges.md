# README 徽章规范（Orbit 展示型预设）

可选视觉预设，非强制；项目也可按需用 Shields.io、自有样式或省略徽章。头部布局见[README 模板](templates/readme.md)，徽章素材确认见[README 约定](readme.md)。

## 视觉基线（极光紫单区块胶囊）

| 项目 | 默认值 |
| --- | --- |
| 高度 / 圆角 / 边框 | 32px / 完全圆角 / 1px 实线 |
| 内边距 / 图文间距 | 左右各 12px / 间距 5px |
| 字体 / 图标 | Inter 500 12px（行框 16px）/ 图标 15px、上移 0.75px |

| 用途 | 浅色主题 | 深色主题 |
| --- | --- | --- |
| 胶囊底色 | `#F3EDFC` | `#2B223A` |
| 边框 | `#D7C7ED` | `#58446D` |
| 文字 | `#59416F` | `#E5D8FA` |
| 通用图标 | `#7548A3` | `#CFADFF` |

## 图标与品牌色

- 由 AI 找图标时统一从 [Iconify](https://icon-sets.iconify.design/) 选择，兼顾语义、辨识度与协调性。
- 品牌图标保留自带配色或使用官方品牌色；通用图标用主题紫。

## Badgewind URL 模板

依次为浅色、深色在线 URL 模板（直接引用，不下载 SVG/PNG 到仓库）：

```text
https://badgewind.agmmnn.workers.dev/TEXT?font=inter&textShadow=false&badgeStyle=h-(32px)%2Crounded-full%2Cborder%2Cborder-solid%2Cborder-(@D7C7ED)%2Cbg-(@F3EDFC)%2Ctext-(@59416F)&leftStyle=h-full%2Cbg-transparent%2Crounded-full%2Cpx-3%2Cpy-0%2Ctext-(12px)%2Cleading-(16px)%2Cfont-medium&icon=ICON_ID&iconStyle=w-(15px)%2Ch-(15px)%2Cmr-(5px)%2C-translate-y-(0.75px)%2Ctext-(@ICON_COLOR)

https://badgewind.agmmnn.workers.dev/TEXT?font=inter&textShadow=false&badgeStyle=h-(32px)%2Crounded-full%2Cborder%2Cborder-solid%2Cborder-(@58446D)%2Cbg-(@2B223A)%2Ctext-(@E5D8FA)&leftStyle=h-full%2Cbg-transparent%2Crounded-full%2Cpx-3%2Cpy-0%2Ctext-(12px)%2Cleading-(16px)%2Cfont-medium&icon=ICON_ID&iconStyle=w-(15px)%2Ch-(15px)%2Cmr-(5px)%2C-translate-y-(0.75px)%2Ctext-(@ICON_COLOR)
```

- **占位符**：`TEXT` 为单段文字（空格写 `_`，连字符写 `--`）；`ICON_ID` 为 Iconify `集合:名称`；`ICON_COLOR` 不带 `#`（固定配色图标可能不受颜色参数影响）。
- **转义**：URL 中逗号编码为 `%2C`（避免被 `srcset` 拆分）；HTML 属性中 `&` 写 `&amp;`。
- **降级**：Badgewind 不可用、受内网/CSP 限制或偏好高稳定性时，直接改用 Shields.io 或省略徽章；动态状态徽章保持真实数据源。
