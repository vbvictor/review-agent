#!/usr/bin/env python3
"""Fetch all LLVM PRs approved by a user in the last N months via GitHub API."""

import argparse
import subprocess
import json
import sys
from datetime import datetime, timedelta


def fetch_approved_prs(username: str, months: int, repo: str):
    since = datetime.now() - timedelta(days=months * 30)
    since_str = since.strftime("%Y-%m-%dT%H:%M:%SZ")

    page = 1
    per_page = 100
    approved_prs: list[dict] = []

    while True:
        query = f"repo:{repo} is:pr reviewed-by:{username} created:>{since_str}"
        cmd = [
            "gh", "api", "search/issues",
            "--method", "GET",
            "-f", f"q={query}",
            "-f", f"per_page={per_page}",
            "-f", f"page={page}",
            "-f", "sort=updated",
            "-f", "order=desc",
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Error calling gh api: {result.stderr}", file=sys.stderr)
            sys.exit(1)

        data = json.loads(result.stdout)
        items = data.get("items", [])
        if not items:
            break

        for pr in items:
            pr_number = pr["number"]
            # Check that the user actually left an APPROVED review
            review_cmd = [
                "gh", "api",
                f"repos/{repo}/pulls/{pr_number}/reviews",
                "--paginate",
            ]
            review_result = subprocess.run(review_cmd, capture_output=True, text=True)
            if review_result.returncode != 0:
                continue

            reviews = json.loads(review_result.stdout)
            user_approved = any(
                r["user"]["login"].lower() == username.lower()
                and r["state"] == "APPROVED"
                for r in reviews
            )
            if user_approved:
                approved_prs.append({
                    "number": pr_number,
                    "title": pr["title"],
                    "url": pr["html_url"],
                    "created_at": pr["created_at"],
                    "state": pr["state"],
                })
                print(f"  Found #{pr_number}: {pr['title']}")

        total = data.get("total_count", 0)
        if page * per_page >= total:
            break
        page += 1

    return approved_prs


def main():
    parser = argparse.ArgumentParser(
        description="Fetch GitHub PRs approved by a user in the last N months."
    )
    parser.add_argument(
        "-u", "--username",
        required=True,
        help="GitHub username",
    )
    parser.add_argument(
        "-m", "--months",
        type=int,
        default=3,
        help="Number of months to look back (default: 3)",
    )
    parser.add_argument(
        "-r", "--repo",
        required=True,
        help="GitHub repo in owner/name format (e.g. llvm/llvm-project)",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output JSON file path (default: print to stdout)",
    )
    args = parser.parse_args()

    print(f"Fetching PRs approved by {args.username} in {args.repo} "
          f"(last {args.months} months)...")

    prs = fetch_approved_prs(args.username, args.months, args.repo)

    print(f"\nTotal approved PRs: {len(prs)}\n")

    output = json.dumps(prs, indent=2)
    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Results written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
