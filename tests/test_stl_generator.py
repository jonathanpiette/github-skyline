"""Tests for the STL generator module."""

import math
import tempfile
from pathlib import Path

import trimesh

from github_skyline.stl_generator import (
    BASE_HEIGHT,
    BASE_PADDING,
    CELL_SIZE,
    MAX_BAR_HEIGHT,
    MIN_BAR_HEIGHT,
    _create_base_plate,
    _create_contribution_bars,
    _normalize_height,
    export_stl,
    generate_skyline_mesh,
)
from github_skyline.types import ContributionData, ContributionDay, ContributionWeek


def _make_contribution_data(
    weeks_data: list[list[int]],
    username: str = "testuser",
    year: int = 2025,
) -> ContributionData:
    """Helper to build ContributionData from a list of weekly count lists."""
    weeks = []
    total = 0
    for week_counts in weeks_data:
        days = [
            ContributionDay(date=f"2025-01-{i + 1:02d}", count=c)
            for i, c in enumerate(week_counts)
        ]
        total += sum(week_counts)
        weeks.append(ContributionWeek(days=days))
    return ContributionData(
        username=username, year=year, weeks=weeks, total_contributions=total
    )


class TestNormalizeHeight:
    def test_zero_count_returns_zero(self):
        assert _normalize_height(0, 100) == 0.0

    def test_zero_max_returns_zero(self):
        assert _normalize_height(5, 0) == 0.0

    def test_max_count_returns_max_height(self):
        height = _normalize_height(100, 100)
        assert height == MIN_BAR_HEIGHT + MAX_BAR_HEIGHT - MIN_BAR_HEIGHT

    def test_sqrt_scaling(self):
        # count=25, max=100 → sqrt(25)/sqrt(100) = 5/10 = 0.5
        height = _normalize_height(25, 100)
        expected = MIN_BAR_HEIGHT + 0.5 * (MAX_BAR_HEIGHT - MIN_BAR_HEIGHT)
        assert math.isclose(height, expected, rel_tol=1e-9)

    def test_small_count_above_minimum(self):
        height = _normalize_height(1, 1000)
        assert height >= MIN_BAR_HEIGHT


class TestCreateBasePlate:
    def test_base_plate_dimensions(self):
        num_weeks = 53
        base = _create_base_plate(num_weeks)
        bounds = base.bounds
        width = bounds[1][0] - bounds[0][0]
        depth = bounds[1][1] - bounds[0][1]
        height = bounds[1][2] - bounds[0][2]

        expected_width = num_weeks * CELL_SIZE + 2 * BASE_PADDING
        expected_depth = 7 * CELL_SIZE + 2 * BASE_PADDING

        assert math.isclose(width, expected_width, rel_tol=1e-6)
        assert math.isclose(depth, expected_depth, rel_tol=1e-6)
        assert math.isclose(height, BASE_HEIGHT, rel_tol=1e-6)

    def test_base_plate_top_at_z_zero(self):
        base = _create_base_plate(10)
        # Top of base should be at z=0
        assert math.isclose(base.bounds[1][2], 0.0, abs_tol=1e-6)

    def test_base_is_watertight(self):
        base = _create_base_plate(53)
        assert base.is_watertight


class TestCreateContributionBars:
    def test_no_bars_for_zero_contributions(self):
        data = _make_contribution_data([[0, 0, 0, 0, 0, 0, 0]])
        bars = _create_contribution_bars(data)
        assert len(bars) == 0

    def test_one_bar_per_contributing_day(self):
        data = _make_contribution_data([[5, 0, 3, 0, 0, 0, 1]])
        bars = _create_contribution_bars(data)
        assert len(bars) == 3

    def test_bars_positioned_above_base(self):
        data = _make_contribution_data([[10, 0, 0, 0, 0, 0, 0]])
        bars = _create_contribution_bars(data)
        assert len(bars) == 1
        # Bar bottom should be at z=0 (on top of base)
        assert bars[0].bounds[0][2] >= -1e-6

    def test_all_bars_are_watertight(self):
        data = _make_contribution_data([[1, 2, 3, 4, 5, 6, 7]])
        bars = _create_contribution_bars(data)
        for bar in bars:
            assert bar.is_watertight


class TestGenerateSkylineMesh:
    def test_generates_valid_mesh(self):
        data = _make_contribution_data(
            [[1, 0, 0, 0, 0, 0, 0], [0, 0, 5, 0, 0, 0, 0]]
        )
        mesh = generate_skyline_mesh(data)
        assert isinstance(mesh, trimesh.Trimesh)
        assert len(mesh.vertices) > 0
        assert len(mesh.faces) > 0

    def test_mesh_with_no_contributions(self):
        data = _make_contribution_data([[0, 0, 0, 0, 0, 0, 0]])
        mesh = generate_skyline_mesh(data)
        # Should still produce a valid mesh (just the base plate)
        assert isinstance(mesh, trimesh.Trimesh)
        assert len(mesh.vertices) > 0


class TestExportStl:
    def test_export_creates_file(self):
        data = _make_contribution_data([[5, 3, 0, 0, 0, 0, 1]])
        mesh = generate_skyline_mesh(data)

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.stl"
            result = export_stl(mesh, path)
            assert result.exists()
            assert result.stat().st_size > 0

    def test_exported_stl_is_loadable(self):
        data = _make_contribution_data([[5, 3, 0, 0, 0, 0, 1]])
        mesh = generate_skyline_mesh(data)

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.stl"
            export_stl(mesh, path)
            loaded = trimesh.load_mesh(str(path))
            assert isinstance(loaded, trimesh.Trimesh)
            assert len(loaded.vertices) > 0
