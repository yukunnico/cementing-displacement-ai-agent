from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd

from .config import CaseConfig, SegmentConfig


@dataclass
class SimulationResult:
    case_name: str
    depths_m: np.ndarray
    phi_rad: np.ndarray
    gap_m: np.ndarray
    final_cement: np.ndarray
    final_wall_residue: np.ndarray
    final_efficiency_map: np.ndarray
    times_min: np.ndarray
    efficiency_curve: np.ndarray
    channeling_curve: np.ndarray
    mixing_curve: np.ndarray
    wide_front_curve_m: np.ndarray
    narrow_front_curve_m: np.ndarray
    depth_profile: pd.DataFrame
    segment_summary: pd.DataFrame
    metadata: Dict[str, float | str]


class AnnulusD2DGASolver:
    """Lightweight D2DGA-inspired annular displacement solver.

    This model is intentionally compact for application/demo purposes. It keeps
    the engineering structure used in full solvers: axial-depth grid, azimuthal
    gap heterogeneity, wide/narrow-side front tracking, cleaning decay, weighted
    final displacement efficiency and diagnostic indicators.
    """

    def __init__(self, case: CaseConfig):
        self.case = case
        self.length_m = sum(seg.length_m for seg in case.segments)
        self.top_depth_m = min(seg.top_depth_m for seg in case.segments)
        self.bottom_depth_m = max(seg.bottom_depth_m for seg in case.segments)
        self.sim = case.simulation

    def _segment_for_depth(self, depth: float) -> SegmentConfig:
        for seg in self.case.segments:
            if seg.top_depth_m <= depth <= seg.bottom_depth_m:
                return seg
        return self.case.segments[-1]

    def _build_geometry(self):
        depth_abs = np.linspace(self.top_depth_m, self.bottom_depth_m, self.sim.n_depth)
        depth_rel = depth_abs - self.top_depth_m
        phi = np.linspace(0, 2 * np.pi, self.sim.n_phi, endpoint=False)
        gap = np.zeros((self.sim.n_phi, self.sim.n_depth))
        for j, d in enumerate(depth_abs):
            seg = self._segment_for_depth(float(d))
            mean_gap = seg.mean_gap_mm / 1000.0
            # Convention: phi = 0 is the wide side because cos(phi)=1 gives max gap.
            local_gap = mean_gap * (1.0 + seg.eccentricity * np.cos(phi))
            gap[:, j] = np.clip(local_gap, mean_gap * 0.08, None)
        return depth_abs, depth_rel, phi, gap

    def run(self) -> SimulationResult:
        depth_abs, depth_rel, phi, gap = self._build_geometry()
        sim = self.sim
        schedule = self.case.schedule
        fluids = self.case.fluids
        times = np.linspace(0, sim.total_time_min, sim.time_steps)

        # Gap-driven velocity bias. Larger gap receives more flow and reaches outlet earlier.
        velocity_weight = np.power(gap / np.mean(gap), 1.75)
        velocity_phi = velocity_weight.mean(axis=1)
        velocity_phi = velocity_phi / velocity_phi.mean()

        # Effective annular volume proxy; used only to scale the front speed.
        avg_gap = float(np.mean(gap))
        annular_area_proxy = 2 * np.pi * avg_gap * 0.09  # 0.09 m equivalent hydraulic radius
        volume_capacity = max(annular_area_proxy * self.length_m, 1e-6)
        total_pumped = schedule.cement_volume_m3 + schedule.spacer_volume_m3 + schedule.displacement_volume_m3
        volume_factor = min(total_pumped / volume_capacity, 1.55)
        rheology_factor = np.clip(fluids.mud_viscosity_pa_s / max(fluids.cement_viscosity_pa_s, 1e-6), 0.10, 0.90)
        density_factor = np.clip((fluids.cement_density_kg_m3 - fluids.mud_density_kg_m3) / 900.0, 0.20, 1.15)
        front_base = self.length_m * volume_factor * (0.52 + 0.28 * rheology_factor + 0.12 * density_factor)

        efficiency_curve: List[float] = []
        channeling_curve: List[float] = []
        mixing_curve: List[float] = []
        wide_front_curve: List[float] = []
        narrow_front_curve: List[float] = []
        final_cement = None
        final_wall = None
        final_eff = None

        depth_matrix = depth_rel[None, :]
        gap_weight = gap / gap.sum()
        for t in times:
            progress = t / max(sim.total_time_min, 1e-6)
            ramp = 1 - np.exp(-4.0 * progress)
            front_phi = front_base * velocity_phi * ramp
            front_phi = np.clip(front_phi, 0, self.length_m * 1.25)

            smear = sim.mixing_width_m * (1.0 + 0.35 * progress)
            cement = 1.0 / (1.0 + np.exp((depth_matrix - front_phi[:, None]) / max(smear, 1e-6)))

            shear_proxy = velocity_phi[:, None] * (gap / gap.mean())
            clean_fraction = 1.0 - np.exp(-sim.cleaning_rate * progress * shear_proxy)
            wall_residue = np.clip(1.0 - clean_fraction, 0.02, 1.0)
            efficiency_map = cement * (1.0 - 0.42 * wall_residue)
            efficiency_map = np.clip(efficiency_map, 0.0, 1.0)

            weighted_eff = float(np.sum(efficiency_map * gap_weight))
            spread = float(np.max(front_phi) - np.min(front_phi))
            channeling = spread / max(np.mean(front_phi) + 1e-6, 1e-6)
            mixing = float(np.mean(cement * (1 - cement)) * 4.0)
            wide_idx = int(np.argmax(velocity_phi))
            narrow_idx = int(np.argmin(velocity_phi))

            efficiency_curve.append(weighted_eff)
            channeling_curve.append(channeling)
            mixing_curve.append(mixing)
            wide_front_curve.append(float(min(front_phi[wide_idx], self.length_m)))
            narrow_front_curve.append(float(min(front_phi[narrow_idx], self.length_m)))
            final_cement, final_wall, final_eff = cement, wall_residue, efficiency_map

        assert final_cement is not None and final_wall is not None and final_eff is not None

        depth_eff = (final_eff * gap).sum(axis=0) / gap.sum(axis=0)
        depth_profile = pd.DataFrame({
            "depth_m": depth_abs,
            "relative_depth_m": depth_rel,
            "efficiency": depth_eff,
        })

        rows = []
        for seg in self.case.segments:
            mask = (depth_abs >= seg.top_depth_m) & (depth_abs <= seg.bottom_depth_m)
            seg_eff = float(np.mean(depth_eff[mask])) if mask.any() else float("nan")
            rows.append({
                "segment": seg.name,
                "top_depth_m": seg.top_depth_m,
                "bottom_depth_m": seg.bottom_depth_m,
                "length_m": seg.length_m,
                "mean_gap_mm": seg.mean_gap_mm,
                "eccentricity": seg.eccentricity,
                "avg_efficiency": seg_eff,
            })
        segment_summary = pd.DataFrame(rows)

        final_efficiency = float(efficiency_curve[-1])
        cbl_proxy = float(np.clip(0.84 * final_efficiency + 0.06, 0, 1))
        metadata: Dict[str, float | str] = {
            "final_efficiency": final_efficiency,
            "cbl_quality_proxy": cbl_proxy,
            "channeling_index_final": float(channeling_curve[-1]),
            "mixing_index_final": float(mixing_curve[-1]),
            "wide_front_final_m": float(wide_front_curve[-1]),
            "narrow_front_final_m": float(narrow_front_curve[-1]),
            "geometry_note": "phi=0 is wide side; max gap occurs at cos(phi)=1.",
        }
        return SimulationResult(
            case_name=self.case.well_name,
            depths_m=depth_abs,
            phi_rad=phi,
            gap_m=gap,
            final_cement=final_cement,
            final_wall_residue=final_wall,
            final_efficiency_map=final_eff,
            times_min=times,
            efficiency_curve=np.array(efficiency_curve),
            channeling_curve=np.array(channeling_curve),
            mixing_curve=np.array(mixing_curve),
            wide_front_curve_m=np.array(wide_front_curve),
            narrow_front_curve_m=np.array(narrow_front_curve),
            depth_profile=depth_profile,
            segment_summary=segment_summary,
            metadata=metadata,
        )
