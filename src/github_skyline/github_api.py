"""GitHub GraphQL API client for fetching contribution data."""

from __future__ import annotations

import os

import requests

from github_skyline.types import ContributionData, ContributionDay, ContributionWeek

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"

CONTRIBUTIONS_QUERY = """
query($username: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $username) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_contributions(username: str, year: int, token: str | None = None) -> ContributionData:
    """Fetch contribution data for a user and year from GitHub's GraphQL API."""
    token = token or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise ValueError(
            "GitHub token required. Pass --token or set GITHUB_TOKEN env var."
        )

    from_date = f"{year}-01-01T00:00:00Z"
    to_date = f"{year}-12-31T23:59:59Z"

    response = requests.post(
        GITHUB_GRAPHQL_URL,
        json={
            "query": CONTRIBUTIONS_QUERY,
            "variables": {
                "username": username,
                "from": from_date,
                "to": to_date,
            },
        },
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
        },
        timeout=30,
    )
    response.raise_for_status()

    result = response.json()

    if "errors" in result:
        errors = result["errors"]
        msg = errors[0].get("message", "Unknown GraphQL error")
        raise ValueError(f"GitHub API error: {msg}")

    user_data = result.get("data", {}).get("user")
    if user_data is None:
        raise ValueError(f"User '{username}' not found on GitHub.")

    calendar = user_data["contributionsCollection"]["contributionCalendar"]

    weeks = []
    for week_data in calendar["weeks"]:
        days = [
            ContributionDay(date=d["date"], count=d["contributionCount"])
            for d in week_data["contributionDays"]
        ]
        weeks.append(ContributionWeek(days=days))

    return ContributionData(
        username=username,
        year=year,
        weeks=weeks,
        total_contributions=calendar["totalContributions"],
    )
