# review-agent

Tools for extracting code review knowledge from GitHub PRs. Fetches a reviewer's comments and approved PRs, producing structured data that can be distilled into review guidelines.

The included [Review.md](Review.md) is an example output: ~100 guidelines extracted from real LLVM/clang-tidy code reviews.

## Prerequisites

- [GitHub CLI](https://cli.github.com/) (`gh`) installed and authenticated

## Usage

### 1. Fetch PRs approved by a reviewer

```bash
python3 fetch_approved_prs.py -u <github-username> -r <owner/repo> -m 6 -o prs.json
```

| Flag | Description | Default |
|------|-------------|---------|
| `-u` | GitHub username | required |
| `-r` | Repo (`owner/name`) | required |
| `-m` | Months to look back | 3 |
| `-o` | Output file | stdout |

### 2. Fetch all review comments from those PRs

```bash
python3 fetch_pr_comments.py -i prs.json -u <github-username> -r <owner/repo> -o comments.json
```

| Flag | Description | Default |
|------|-------------|---------|
| `-i` | Input JSON from step 1 | required |
| `-u` | GitHub username | required |
| `-r` | Repo (`owner/name`) | required |
| `-o` | Output file | stdout |

### 3. Distill into guidelines

Feed `comments.json` to an LLM and ask it to extract recurring review patterns, grouped by category. See [Review.md](Review.md) for an example of what this produces.
