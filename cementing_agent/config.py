from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

import yaml


@dataclass
class SegmentConfig:
    name: str
    top_depth_m: float
    bottom_depth_m: float
    mean_gap_mm: float
    eccentricity: float

    @property
    def length_m(self) -> float:
        return self.bottom_depth_m - self.top_depth_m


@dataclass
class FluidConfig:
    cement_density_kg_m3: float = 1850.0
    mud_density_kg_m3: float = 1200.0
    spacer_density_kg_m3: float = 1450.0
    cement_viscosity_pa_s: float = 0.12
    mud_viscosity_pa_s: float = 0.035
    diffusion_m2_s: float = 0.015


@dataclass
class PumpSchedule:
    rate_m3_min: float
    cement_volume_m3: float
    spacer_volume_m3: float = 0.0
    displacement_volume_m3: float = 0.0


@dataclass
class SimulationConfig:
    n_depth: int = 120
    n_phi: int = 48
    total_time_min: float = 80.0
    time_steps: int = 96
    cleaning_rate: float = 0.9
    mixing_width_m: float = 35.0


@dataclass
class CaseConfig:
    well_name: str
    description: str
    segments: List[SegmentConfig]
    fluids: FluidConfig = field(default_factory=FluidConfig)
    schedule: PumpSchedule = field(default_factory=lambda: PumpSchedule(rate_m3_min=1.0, cement_volume_m3=20.0))
    simulation: SimulationConfig = field(default_factory=SimulationConfig)


def _build_dataclass(cls, values: Dict[str, Any]):
    return cls(**values)


def load_case(path: str | Path) -> CaseConfig:
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    segments = [_build_dataclass(SegmentConfig, item) for item in data["segments"]]
    fluids = _build_dataclass(FluidConfig, data.get("fluids", {}))
    schedule = _build_dataclass(PumpSchedule, data.get("schedule", {}))
    simulation = _build_dataclass(SimulationConfig, data.get("simulation", {}))
    return CaseConfig(
        well_name=data["well_name"],
        description=data.get("description", ""),
        segments=segments,
        fluids=fluids,
        schedule=schedule,
        simulation=simulation,
    )


def validate_case(case: CaseConfig) -> List[str]:
    """Return non-fatal warnings. Raise ValueError for invalid input."""
    if not case.segments:
        raise ValueError("At least one segment is required.")
    warnings: List[str] = []
    for segment in case.segments:
        if segment.length_m <= 0:
            raise ValueError(f"Segment {segment.name} has non-positive length.")
        if not 0 <= segment.eccentricity < 0.95:
            raise ValueError(f"Segment {segment.name} eccentricity must be in [0, 0.95).")
        if segment.eccentricity > 0.65:
            warnings.append(f"{segment.name}: high eccentricity may cause strong wide-side channeling.")
    if case.schedule.rate_m3_min <= 0:
        raise ValueError("rate_m3_min must be positive.")
    if case.schedule.cement_volume_m3 <= 0:
        raise ValueError("cement_volume_m3 must be positive.")
    if case.simulation.n_depth < 20 or case.simulation.n_phi < 12:
        warnings.append("Grid is coarse; increase n_depth/n_phi for production use.")
    return warnings
