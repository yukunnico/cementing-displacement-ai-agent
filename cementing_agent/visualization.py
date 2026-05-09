from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

from .solver import SimulationResult


def plot_timeseries(result: SimulationResult, output: str | Path) -> None:
    output = Path(output)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(result.times_min, result.efficiency_curve * 100, label="Displacement efficiency")
    ax.plot(result.times_min, result.channeling_curve * 100, label="Channeling index")
    ax.set_xlabel("Time / min")
    ax.set_ylabel("Value / %")
    ax.set_title(f"{result.case_name}: real-time simulation indicators")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def plot_depth_profile(result: SimulationResult, output: str | Path) -> None:
    output = Path(output)
    fig, ax = plt.subplots(figsize=(5.2, 7.0))
    ax.plot(result.depth_profile["efficiency"] * 100, result.depth_profile["depth_m"])
    ax.invert_yaxis()
    ax.set_xlabel("Efficiency / %")
    ax.set_ylabel("Depth / m")
    ax.set_title(f"{result.case_name}: depth profile")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def plot_concentration(result: SimulationResult, output: str | Path) -> None:
    output = Path(output)
    x = result.depths_m
    y = np.degrees(result.phi_rad)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    mesh = ax.pcolormesh(x, y, result.final_cement, shading="auto")
    ax.set_xlabel("Depth / m")
    ax.set_ylabel("Azimuth / degree")
    ax.set_title(f"{result.case_name}: final cement concentration")
    fig.colorbar(mesh, ax=ax, label="Cement volume fraction")
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def make_simple_animation(result: SimulationResult, output: str | Path) -> None:
    output = Path(output)
    # Reconstruct a compact front animation from final front curves.
    depth_rel = result.depths_m - result.depths_m.min()
    x = result.depths_m
    y = np.degrees(result.phi_rad)
    fig, ax = plt.subplots(figsize=(7, 4))
    initial = np.zeros_like(result.final_cement)
    mesh = ax.pcolormesh(x, y, initial, shading="auto", vmin=0, vmax=1)
    ax.set_xlabel("Depth / m")
    ax.set_ylabel("Azimuth / degree")
    ax.set_title(f"{result.case_name}: interface evolution")

    final_front = result.wide_front_curve_m[-1]
    narrow_front = result.narrow_front_curve_m[-1]
    phi_factor = 0.5 * (1 + np.cos(result.phi_rad))
    front_phi_final = narrow_front + (final_front - narrow_front) * phi_factor

    def update(frame: int):
        progress = (frame + 1) / 24
        front = front_phi_final[:, None] * progress
        concentration = 1 / (1 + np.exp((depth_rel[None, :] - front) / 35.0))
        mesh.set_array(concentration.ravel())
        ax.set_title(f"{result.case_name}: interface evolution {progress*100:.0f}%")
        return (mesh,)

    anim = FuncAnimation(fig, update, frames=24, interval=120, blit=True)
    anim.save(output, writer=PillowWriter(fps=8))
    plt.close(fig)
