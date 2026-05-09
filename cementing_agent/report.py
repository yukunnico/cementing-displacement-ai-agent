from __future__ import annotations

from pathlib import Path

from .config import CaseConfig
from .solver import SimulationResult


def _percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def build_markdown_report(case: CaseConfig, result: SimulationResult, warnings: list[str]) -> str:
    warning_text = "\n".join(f"- {item}" for item in warnings) if warnings else "- 未发现阻断性输入问题。"
    segment_rows = []
    for _, row in result.segment_summary.iterrows():
        segment_rows.append(
            f"| {row['segment']} | {row['top_depth_m']:.1f} | {row['bottom_depth_m']:.1f} | "
            f"{row['eccentricity']:.2f} | {_percent(float(row['avg_efficiency']))} |"
        )
    segment_table = "\n".join(segment_rows)

    return f"""# {case.well_name} 固井顶替效率 Agent 计算报告

## 1. 项目说明

{case.description}

本报告由 Agent 自动生成，流程包括：读取井筒与流体参数、校验输入、调用二维环空顶替效率模型、输出时序指标、沿深度效率剖面、二维浓度场和诊断结论。

## 2. 输入检查

{warning_text}

## 3. 关键结果

- 最终顶替效率：**{_percent(float(result.metadata['final_efficiency']))}**
- CBL 等效质量代理值：**{_percent(float(result.metadata['cbl_quality_proxy']))}**
- 最终通道化指数：**{_percent(float(result.metadata['channeling_index_final']))}**
- 最终混浆指数：**{_percent(float(result.metadata['mixing_index_final']))}**
- 宽边推进距离：**{float(result.metadata['wide_front_final_m']):.1f} m**
- 窄边推进距离：**{float(result.metadata['narrow_front_final_m']):.1f} m**

## 4. 分段效率

| 井段 | 顶深/m | 底深/m | 偏心度 | 平均顶替效率 |
|---|---:|---:|---:|---:|
{segment_table}

## 5. 工程解释

模型结果显示，偏心环空中宽边间隙较大，局部流速更高，水泥浆界面会优先沿宽边推进；窄边由于速度低、剪切清洗弱，容易形成残余钻井液与低效率段。若最终效率曲线已进入平台期但窄边前缘仍明显滞后，说明继续增加少量泵注体积对全井平均效率的提升有限，应优先从扶正度、隔离液流变性、排量制度与施工安全窗口等方面优化。

## 6. 图表文件

- `timeseries.png`：实时顶替效率、通道化指数变化曲线
- `depth_profile.png`：沿深度顶替效率分布
- `concentration_final.png`：最终二维水泥浓度场
- `concentration_evolution.gif`：顶替界面推进动图

## 7. 注意事项

本仓库为申请与研究展示版，使用脱敏示例数据。正式论文或工程应用中，应使用现场完整井身结构、排量曲线、流变参数、密度数据、扶正器布置、井斜方位和测井解释数据进行校正。
"""


def write_report(case: CaseConfig, result: SimulationResult, warnings: list[str], output: str | Path) -> None:
    output = Path(output)
    output.write_text(build_markdown_report(case, result, warnings), encoding="utf-8")
