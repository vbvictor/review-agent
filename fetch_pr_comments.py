#!/usr/bin/env python3
"""Fetch all review comments a user left on PRs from fetch_approved_prs output."""

import argparse
import subprocess
import json
import sys


def fetch_comments_for_pr(repo: str, pr_number: int, username: str) -> list[dict]:
    """Fetch both review comments (on diffs) and issue comments for a PR."""
    comments = []

    # Review comments (inline on diffs)
    review_cmd = [
        "gh", "api",
        f"repos/{repo}/pulls/{pr_number}/comments",
        "--paginate",
    ]
    result = subprocess.run(review_cmd, capture_output=True, text=True)
    if result.returncode == 0:
        for c in json.loads(result.stdout):
            if c["user"]["login"].lower() == username.lower():
                comments.append({
                    "type": "review_comment",
                    "body": c["body"],
                    "path": c.get("path"),
                    "diff_hunk": c.get("diff_hunk"),
                    "created_at": c["created_at"],
                    "url": c["html_url"],
                })

    # Issue comments (general PR conversation)
    issue_cmd = [
        "gh", "api",
        f"repos/{repo}/issues/{pr_number}/comments",
        "--paginate",
    ]
    result = subprocess.run(issue_cmd, capture_output=True, text=True)
    if result.returncode == 0:
        for c in json.loads(result.stdout):
            if c["user"]["login"].lower() == username.lower():
                comments.append({
                    "type": "issue_comment",
                    "body": c["body"],
                    "created_at": c["created_at"],
                    "url": c["html_url"],
                })

    # Review bodies (the top-level review summary text)
    reviews_cmd = [
        "gh", "api",
        f"repos/{repo}/pulls/{pr_number}/reviews",
        "--paginate",
    ]
    result = subprocess.run(reviews_cmd, capture_output=True, text=True)
    if result.returncode == 0:
        for r in json.loads(result.stdout):
            if r["user"]["login"].lower() == username.lower() and r.get("body"):
                comments.append({
                    "type": "review_body",
                    "body": r["body"],
                    "state": r["state"],
                    "created_at": r["submitted_at"],
                    "url": r["html_url"],
                })

    return comments


def main():
    parser = argparse.ArgumentParser(
        description="Fetch all comments a user left on PRs from fetch_approved_prs output."
    )
    parser.add_argument(
        "-i", "--input",
        required=True,
        help="Input JSON file from fetch_approved_prs.py",
    )
    parser.add_argument(
        "-u", "--username",
        required=True,
        help="GitHub username",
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

    with open(args.input) as f:
        prs = json.load(f)

    print(f"Fetching comments by {args.username} on {len(prs)} PRs...")

    results = []
    for pr in prs:
        pr_number = pr["number"]
        comments = fetch_comments_for_pr(args.repo, pr_number, args.username)
        if comments:
            results.append({
                "pr_number": pr_number,
                "pr_title": pr["title"],
                "pr_url": pr["url"],
                "comments": comments,
            })
            print(f"  #{pr_number}: {len(comments)} comments")
        else:
            print(f"  #{pr_number}: no comments")

    total = sum(len(r["comments"]) for r in results)
    print(f"\nTotal: {total} comments across {len(results)} PRs\n")

    output = json.dumps(results, indent=2)
    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Results written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
