"""CLI entry point for GitHub Skyline."""

from __future__ import annotations

import argparse
import sys

from github_skyline.github_api import fetch_contributions
from github_skyline.stl_generator import export_stl, generate_skyline_mesh


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="github-skyline",
        description="Generate a 3D-printable STL skyline from GitHub contributions.",
    )
    parser.add_argument(
        "--user",
        required=True,
        help="GitHub username",
    )
    parser.add_argument(
        "--year",
        required=True,
        type=int,
        help="Year to generate skyline for",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output STL file path (default: {user}-{year}-github-skyline.stl)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="GitHub personal access token (or set GITHUB_TOKEN env var)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Main entry point."""
    args = parse_args(argv)

    output = args.output or f"{args.user}-{args.year}-github-skyline.stl"

    print(f"Fetching contributions for {args.user} ({args.year})...")
    try:
        data = fetch_contributions(args.user, args.year, args.token)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Total contributions: {data.total_contributions}")
    print(f"Peak day: {data.max_contribution_count} contributions")
    print("Generating 3D skyline mesh...")

    mesh = generate_skyline_mesh(data)
    path = export_stl(mesh, output)

    print(f"Skyline exported to {path}")
