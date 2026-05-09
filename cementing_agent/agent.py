from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import load_case, validate_case
from .llm_adapter import LLMAdapter
from .report import write_report
from .solver import AnnulusD2DGASolver
from .visualization import make_simple_animation, plot_concentration, plot_depth_profile, plot_timeseries


class CementingSimulationAgent:
    """Agent orchestrating input validation, simulation, diagnosis and reporting."""

    def __init__(self):
        self.llm = LLMAdapter()

    def run_case(self, case_path: str | Path, output_dir: str | Path) -> dict:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        case = load_case(case_path)
        warnings = validate_case(case)

        solver = AnnulusD2DGASolver(case)
        result = solver.run()

        timeseries = pd.DataFrame({
            "time_min": result.times_min,
            "efficiency": result.efficiency_curve,
            "channeling_index": result.channeling_curve,
            "mixing_index": result.mixing_curve,
            "wide_front_m": result.wide_front_curve_m,
            "narrow_front_m": result.narrow_front_curve_m,
        })
        timeseries.to_csv(output_dir / "efficiency_timeseries.csv", index=False, encoding="utf-8-sig")
        result.depth_profile.to_csv(output_dir / "depth_profile.csv", index=False, encoding="utf-8-sig")
        result.segment_summary.to_csv(output_dir / "segment_summary.csv", index=False, encoding="utf-8-sig")

        plot_timeseries(result, output_dir / "timeseries.png")
        plot_depth_profile(result, output_dir / "depth_profile.png")
        plot_concentration(result, output_dir / "concentration_final.png")
        make_simple_animation(result, output_dir / "concentration_evolution.gif")
        write_report(case, result, warnings, output_dir / "report.md")

        local_diagnosis = self._rule_based_diagnosis(result)
        llm_note = self.llm.chat([
            {"role": "system", "content": "你是固井顶替效率模拟专家，请基于结构化结果给出工程诊断。"},
            {"role": "user", "content": json.dumps(result.metadata, ensure_ascii=False)},
        ])

        summary = {
            **result.metadata,
            "warnings": warnings,
            "local_diagnosis": local_diagnosis,
            "llm_note": llm_note,
            "output_files": sorted(p.name for p in output_dir.iterdir()),
        }
        (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        (output_dir / "run_log.txt").write_text(self._build_log(case_path, output_dir, summary), encoding="utf-8")
        return summary

    @staticmethod
    def _rule_based_diagnosis(result) -> str:
        eff = float(result.metadata["final_efficiency"])
        channeling = float(result.metadata["channeling_index_final"])
        if eff < 0.70 and channeling > 0.35:
            return "顶替效率偏低且通道化明显，建议优先校核偏心度、扶正器布置和隔离液性能。"
        if eff < 0.80:
            return "顶替效率中等，建议对低效率深度段进行分段复核，并比较 CBL 解释结果。"
        return "顶替效率较高，主要风险来自局部窄边残余和混浆带扩散。"

    @staticmethod
    def _build_log(case_path, output_dir, summary) -> str:
        lines = [
            "Cementing Simulation Agent Run Log",
            f"case_path={case_path}",
            f"output_dir={output_dir}",
            f"final_efficiency={summary['final_efficiency']:.4f}",
            f"cbl_quality_proxy={summary['cbl_quality_proxy']:.4f}",
            f"channeling_index_final={summary['channeling_index_final']:.4f}",
            f"diagnosis={summary['local_diagnosis']}",
        ]
        return "\n".join(lines) + "\n"
