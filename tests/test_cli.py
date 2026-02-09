"""Tests for the CLI module."""

import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from github_skyline.cli import main, parse_args
from github_skyline.types import ContributionData, ContributionDay, ContributionWeek


def _make_mock_data() -> ContributionData:
    """Create mock contribution data for CLI tests."""
    weeks = [
        ContributionWeek(
            days=[
                ContributionDay(date=f"2025-01-{d:02d}", count=d)
                for d in range(1, 8)
            ]
        )
    ]
    return ContributionData(
        username="testuser", year=2025, weeks=weeks, total_contributions=28
    )


class TestParseArgs:
    def test_required_args(self):
        args = parse_args(["--user", "octocat", "--year", "2025"])
        assert args.user == "octocat"
        assert args.year == 2025
        assert args.output is None
        assert args.token is None

    def test_all_args(self):
        args = parse_args([
            "--user", "octocat",
            "--year", "2024",
            "--output", "my-skyline.stl",
            "--token", "ghp_test",
        ])
        assert args.user == "octocat"
        assert args.year == 2024
        assert args.output == "my-skyline.stl"
        assert args.token == "ghp_test"

    def test_missing_user_exits(self):
        with pytest.raises(SystemExit):
            parse_args(["--year", "2025"])

    def test_missing_year_exits(self):
        with pytest.raises(SystemExit):
            parse_args(["--user", "octocat"])


class TestMain:
    @patch("github_skyline.cli.fetch_contributions")
    def test_generates_stl_file(self, mock_fetch):
        mock_fetch.return_value = _make_mock_data()

        with tempfile.TemporaryDirectory() as tmpdir:
            output = str(Path(tmpdir) / "test-skyline.stl")
            main(["--user", "testuser", "--year", "2025", "--output", output])

            assert Path(output).exists()
            assert Path(output).stat().st_size > 0

    @patch("github_skyline.cli.fetch_contributions")
    def test_default_output_filename(self, mock_fetch):
        mock_fetch.return_value = _make_mock_data()

        with tempfile.TemporaryDirectory() as tmpdir:
            import os
            original_dir = os.getcwd()
            try:
                os.chdir(tmpdir)
                main(["--user", "octocat", "--year", "2025"])
                expected = Path(tmpdir) / "octocat-2025-github-skyline.stl"
                assert expected.exists()
            finally:
                os.chdir(original_dir)

    @patch("github_skyline.cli.fetch_contributions")
    def test_api_error_exits(self, mock_fetch):
        mock_fetch.side_effect = ValueError("GitHub token required")

        with pytest.raises(SystemExit) as exc_info:
            main(["--user", "testuser", "--year", "2025"])
        assert exc_info.value.code == 1
