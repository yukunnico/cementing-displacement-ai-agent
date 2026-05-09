# Cementing Displacement Efficiency AI Agent

面向油气井固井注替阶段的 **AI Agent + 数值模拟** 示例项目。项目以偏心环空水泥浆顶替效率模拟为核心，将井身结构、流体参数、施工排量、CBL/分段质量数据组织为结构化输入，由 Agent 自动完成参数校验、二维环空输运求解、效率诊断、图表生成和 Markdown 报告输出。

本仓库可用于模型使用申请中的成果展示：它不是简单聊天 Demo，而是把大模型能力接入到一个工程计算闭环中，用于减少人工整理参数、运行模型、解释结果和生成报告的时间。

## 核心能力

- **多井数据输入**：支持 YAML/CSV 输入，每口井可独立配置井段长度、偏心度、环空间隙、泵注排量、流体黏度、密度等参数。
- **二维环空求解**：采用轴向深度 `s` 与周向角 `phi` 的二维网格，刻画宽边/窄边推进差异、通道化和混浆带扩散。
- **1D-2D 耦合接口**：保留套管段一维输运入口，可与环空二维模型进行泵注体积、入口浓度与时间步耦合。
- **AI Agent 工作流**：自动执行“读取数据 → 校验参数 → 调用求解器 → 生成图表 → 诊断异常段 → 输出报告”。
- **可视化输出**：生成效率时间序列、沿深度分布图、二维浓度云图和简易 GIF 动图。
- **报告生成**：自动输出 Markdown 报告，可作为论文、汇报或申请材料的基础。

## 快速运行

```bash
pip install -r requirements.txt
python -m cementing_agent.run_agent --case examples/h101_tail_liner.yaml --output outputs/h101_demo
```

运行后将在 `outputs/h101_demo/` 中生成：

- `summary.json`：计算摘要与诊断指标
- `efficiency_timeseries.csv`：效率随时间变化数据
- `depth_profile.csv`：沿深度分段效率数据
- `report.md`：自动生成的中文报告
- `timeseries.png`、`depth_profile.png`、`concentration_final.png`、`concentration_evolution.gif`：图表和动图

## Agent 结构

```text
User Case YAML/CSV
        │
        ▼
Input Parser ──► Parameter Validator ──► Numerical Solver
        │                                      │
        │                                      ▼
        └──────────────► Diagnostic Engine ◄── Results
                                               │
                                               ▼
                              Chart Generator + Report Writer
                                               │
                                               ▼
                                   GitHub / Application Evidence
```

## 可接入大模型的位置

`cementing_agent/llm_adapter.py` 提供了 OpenAI-compatible API 调用接口。正式接入小米模型后，可用于：

1. 从现场施工记录、PDF 或表格中提取井身与流体参数；
2. 自动判断缺失参数并给出补充建议；
3. 对分段顶替效率、通道化指数和 CBL 对比结果生成工程解释；
4. 自动整理论文式报告、汇报 PPT 提纲和后续优化建议。

未配置 API Key 时，项目会使用本地规则诊断，保证示例可离线运行。

## 目录说明

```text
cementing_agent/      Agent、求解器、可视化与报告代码
examples/             示例井数据
outputs/              示例运行结果
docs/                 申请材料、模型公式和架构说明
tests/                简单单元测试
```

## 申请证明建议

申请表第 5 项可上传以下文件或截图：

- `docs/assets/agent_workflow.svg`：Agent 工作流图
- `outputs/h101_demo/report.md`：自动生成报告截图
- `outputs/h101_demo/timeseries.png`：实时效率曲线
- `outputs/h101_demo/depth_profile.png`：沿深度分段效率图
- `outputs/h101_demo/concentration_evolution.gif`：二维顶替界面推进动图
- GitHub 仓库链接：上传本项目后填写公开仓库地址

## 说明

本项目中的数据为脱敏示例数据，用于展示 Agent 化建模工作流。真实工程应用时，应替换为现场井身结构、流变参数、施工排量和测井解释数据。
