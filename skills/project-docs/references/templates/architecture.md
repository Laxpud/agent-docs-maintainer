# 架构与技术文档模板

按需取用，不要求建齐所有页面；组件、版本与路径须替换为真实内容。

## 技术入口

```markdown
# 技术文档

核对基线：批量导出里程碑（可选附 Git 标签或短提交，如 `v0.2.0 / a1b2c3d`）。后续工作见[TODO][todo]。

先读[架构总览][architecture]，再按问题选择组件或流程说明。

- [导出组件][export]：输入如何变成输出，以及失败如何处理。

[todo]: ../../TODO.md
[architecture]: architecture.md
[export]: export.md
```

## 架构总览片段

````markdown
# 架构总览

[返回技术入口][index]

## 系统上下文（C4 L1）

```mermaid
flowchart LR
  user[使用者] -->|提交输入并获取结果| system[导出系统]
  system -->|调用建模接口| cad[外部 CAD 软件]
```

## 容器与组件

按实际应用和进程展示 L2；需要时链接容器内的 L3 组件图。

[index]: index.md
````

## 组件页片段

````markdown
# 导出组件

[返回架构总览][parent]

## 主要过程

```mermaid
flowchart LR
  input[读取输入] -->|参数| validate[验证参数]
  validate -->|有效参数| export[调用导出后端]
  export -->|结果或错误| result[收集单项结果]
```

单项失败后继续处理其他输入，最终返回各项结果。

## 源码对应关系

| 文件或分组 | 职责与关系 |
| --- | --- |
| [入口][entry] | 接收输入，调用验证与后端。 |
| [验证][validation] | 拒绝不符合约定的参数。 |
| 辅助文件：`paths.py`、`names.py` | 统一输出位置和命名；由入口使用。 |
| `tests/export/` | 覆盖本组件输入、失败和输出行为。 |

## 依赖与限制

说明后端依赖的用途、必要版本及会影响理解的约束。

[parent]: architecture.md
[entry]: ../../src/export.py
[validation]: ../../src/validation.py
````

## 开发者实操片段（按需）

````markdown
## 本地开发与验证

前提：已安装项目要求的运行时与包管理工具（版本见配置入口）。

- 安装依赖与构建：`<已核实的构建命令>`
- 运行单元测试与快速子集：`<已核实的测试命令>`
- 本地联调或挂载验证：`<已核实的本地运行或调试入口>`
- 已知环境限制：说明平台差异、沙箱限制或需要额外准备的本地服务。
````
