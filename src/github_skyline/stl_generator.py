"""3D mesh generation for GitHub Skyline STL files."""

from __future__ import annotations

import math
from pathlib import Path

import trimesh

from github_skyline.types import ContributionData

# Grid spacing: each cell is 2.5mm x 2.5mm
CELL_SIZE = 2.5
# Padding around the grid on the base plate
BASE_PADDING = 2.5
# Base plate height
BASE_HEIGHT = 10.0
# Maximum bar height (above the base plate)
MAX_BAR_HEIGHT = 25.0
# Minimum bar height for days with contributions (so they're visible)
MIN_BAR_HEIGHT = 1.0


def _normalize_height(count: int, max_count: int) -> float:
    """Normalize contribution count to bar height using square root scaling.

    Square root scaling prevents outlier days from flattening all other bars.
    """
    if count == 0 or max_count == 0:
        return 0.0
    ratio = math.sqrt(count) / math.sqrt(max_count)
    return MIN_BAR_HEIGHT + ratio * (MAX_BAR_HEIGHT - MIN_BAR_HEIGHT)


def _create_base_plate(num_weeks: int) -> trimesh.Trimesh:
    """Create the rectangular base plate for the skyline."""
    width = num_weeks * CELL_SIZE + 2 * BASE_PADDING
    depth = 7 * CELL_SIZE + 2 * BASE_PADDING
    base = trimesh.creation.box(extents=[width, depth, BASE_HEIGHT])
    # Position so the top surface is at z=0 and origin is at corner
    base.apply_translation([width / 2, depth / 2, -BASE_HEIGHT / 2])
    return base


def _create_contribution_bars(data: ContributionData) -> list[trimesh.Trimesh]:
    """Create a vertical bar for each contributing day."""
    max_count = data.max_contribution_count
    bars = []

    for week_idx, week in enumerate(data.weeks):
        for day_idx, day in enumerate(week.days):
            if day.count == 0:
                continue

            height = _normalize_height(day.count, max_count)
            bar = trimesh.creation.box(extents=[CELL_SIZE, CELL_SIZE, height])

            x = BASE_PADDING + week_idx * CELL_SIZE + CELL_SIZE / 2
            y = BASE_PADDING + day_idx * CELL_SIZE + CELL_SIZE / 2
            z = height / 2  # Bars sit on top of base (z=0)

            bar.apply_translation([x, y, z])
            bars.append(bar)

    return bars


def generate_skyline_mesh(data: ContributionData) -> trimesh.Trimesh:
    """Generate the complete skyline mesh from contribution data."""
    base = _create_base_plate(len(data.weeks))
    bars = _create_contribution_bars(data)

    meshes = [base] + bars
    combined = trimesh.util.concatenate(meshes)
    return combined


def export_stl(mesh: trimesh.Trimesh, path: str | Path) -> Path:
    """Export mesh to an STL file."""
    path = Path(path)
    mesh.export(str(path), file_type="stl")
    return path
