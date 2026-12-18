# 路线图

## 已完成里程碑

- [外部市场发布与分发验证][m3]
- [v0.1.0 基线发布][m2]
- [独立建仓、四端适配与双技能收敛][m1]

## 当前里程碑

当前无进行中的里程碑，入口见 [TODO][current]。

## Backlog

### 技能行为回归评测集（原 P4-3）

来源：[技能审查与分阶段改进规划][plan-2026-12-08]（已暂缓）。
价值：调整指令措辞或切换模型时，客观检查是否出现越界写入 spec、局部修链接顺带改版、勾选任务写长日志等行为退化。
初步思路：准备 6～8 个最小 Fixture 仓库与检查清单，用于关键改版前后抽检。
待决问题：评测集放在不参与打包的开发目录，还是仅维护手工验收剧本？

[m3]: archive/milestone-2026-12-18-21-40-external-marketplace-and-distribution.md
[m2]: archive/milestone-2026-12-18-21-15-v0.1.0-release.md
[m1]: archive/milestone-2026-12-18-21-05-standalone-repo-and-dual-skill.md
[current]: ../TODO.md
[plan-2026-12-08]: archive/plan-2026-12-08-17-19.md
