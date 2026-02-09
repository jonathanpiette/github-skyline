"""Tests for the GitHub API client."""

import pytest
import responses

from github_skyline.github_api import GITHUB_GRAPHQL_URL, fetch_contributions
from github_skyline.types import ContributionData


def _make_graphql_response(
    total: int = 42,
    weeks: list[dict] | None = None,
) -> dict:
    """Build a mock GraphQL API response."""
    if weeks is None:
        weeks = [
            {
                "contributionDays": [
                    {"date": "2025-01-05", "contributionCount": 0},
                    {"date": "2025-01-06", "contributionCount": 5},
                    {"date": "2025-01-07", "contributionCount": 3},
                    {"date": "2025-01-08", "contributionCount": 0},
                    {"date": "2025-01-09", "contributionCount": 10},
                    {"date": "2025-01-10", "contributionCount": 0},
                    {"date": "2025-01-11", "contributionCount": 1},
                ]
            }
        ]
    return {
        "data": {
            "user": {
                "contributionsCollection": {
                    "contributionCalendar": {
                        "totalContributions": total,
                        "weeks": weeks,
                    }
                }
            }
        }
    }


class TestFetchContributions:
    def test_missing_token_raises(self, monkeypatch):
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        with pytest.raises(ValueError, match="GitHub token required"):
            fetch_contributions("testuser", 2025, token=None)

    @responses.activate
    def test_successful_fetch(self):
        responses.post(
            GITHUB_GRAPHQL_URL,
            json=_make_graphql_response(total=19),
            status=200,
        )
        data = fetch_contributions("testuser", 2025, token="ghp_fake")
        assert isinstance(data, ContributionData)
        assert data.username == "testuser"
        assert data.year == 2025
        assert data.total_contributions == 19
        assert len(data.weeks) == 1
        assert len(data.weeks[0].days) == 7
        assert data.weeks[0].days[1].count == 5

    @responses.activate
    def test_user_not_found(self):
        responses.post(
            GITHUB_GRAPHQL_URL,
            json={"data": {"user": None}},
            status=200,
        )
        with pytest.raises(ValueError, match="not found"):
            fetch_contributions("nonexistent", 2025, token="ghp_fake")

    @responses.activate
    def test_graphql_error(self):
        responses.post(
            GITHUB_GRAPHQL_URL,
            json={"errors": [{"message": "Something went wrong"}]},
            status=200,
        )
        with pytest.raises(ValueError, match="Something went wrong"):
            fetch_contributions("testuser", 2025, token="ghp_fake")

    @responses.activate
    def test_http_error(self):
        responses.post(
            GITHUB_GRAPHQL_URL,
            json={"message": "Bad credentials"},
            status=401,
        )
        with pytest.raises(Exception):
            fetch_contributions("testuser", 2025, token="ghp_bad")

    @responses.activate
    def test_uses_env_token(self, monkeypatch):
        monkeypatch.setenv("GITHUB_TOKEN", "ghp_env_token")
        responses.post(
            GITHUB_GRAPHQL_URL,
            json=_make_graphql_response(),
            status=200,
        )
        data = fetch_contributions("testuser", 2025)
        assert data.total_contributions == 42
        # Verify the authorization header used the env token
        assert responses.calls[0].request.headers["Authorization"] == "bearer ghp_env_token"

    @responses.activate
    def test_multiple_weeks(self):
        weeks = [
            {
                "contributionDays": [
                    {"date": f"2025-01-{d:02d}", "contributionCount": d}
                    for d in range(1, 8)
                ]
            },
            {
                "contributionDays": [
                    {"date": f"2025-01-{d:02d}", "contributionCount": d * 2}
                    for d in range(8, 15)
                ]
            },
        ]
        responses.post(
            GITHUB_GRAPHQL_URL,
            json=_make_graphql_response(total=147, weeks=weeks),
            status=200,
        )
        data = fetch_contributions("testuser", 2025, token="ghp_fake")
        assert len(data.weeks) == 2
        assert data.weeks[1].days[0].count == 16  # 8 * 2
