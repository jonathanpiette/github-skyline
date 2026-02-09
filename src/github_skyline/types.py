"""Data types for GitHub contribution data."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ContributionDay:
    """A single day's contribution count."""

    date: str
    count: int


@dataclass
class ContributionWeek:
    """A week of contribution days."""

    days: list[ContributionDay]


@dataclass
class ContributionData:
    """Full contribution data for a user and year."""

    username: str
    year: int
    weeks: list[ContributionWeek]
    total_contributions: int

    @property
    def max_contribution_count(self) -> int:
        """Return the highest single-day contribution count."""
        return max(
            (day.count for week in self.weeks for day in week.days),
            default=0,
        )
