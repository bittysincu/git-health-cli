# Self-Healing GitHub Repository Health Analyzer CLI

This project is a **Phase 1 (Planning)** and **Phase 2 (Research)-informed implementation** of a robust, self-healing CLI tool for analyzing the health of GitHub repositories or local code projects.

## Features

- **Multi-source Input**: Analyzes both remote GitHub repositories (`https://github.com/owner/repo`) and local directories (`/path/to/repo`).
- **Comprehensive Health Checks**:
  - **Commit Health**: Verifies commit message quality against Conventional Commits standards.
  - **README & Documentation**: Validates the existence and quality of documentation sections.
  - **Project Structure**: Detects and validates presence of linter/formatter configuration files.
  - **GitHub Issues & PRs**: Queries the GitHub API for open issues and pull requests (requires `GITHUB_TOKEN`).
- **Self-Healing Mode (`--heal`)**: The tool can actively improve the repository:
  - Generates a `README.md` template if it is missing.
  - Creates default linter configurations (e.g., `pyproject.toml`) for projects lacking structure.
  - Runs automatic code fixers (`ruff --fix`, `black`) if available on the system.
- **Markdown Reporting**: Produces a clean, detailed Markdown report with a calculated "Maintenance Score".
- **Zero Hard Dependencies**: Built using only Python's standard library (`argparse`, `subprocess`, `requests`) for maximum reliability and portability.

## Usage

To run a full analysis on a repository with self-healing enabled:

```bash
python run.py <REPO_URL_OR_PATH> --heal --output health_report.md
```

For a basic analysis only (no modifications to files):

```bash
# Local repository
python run.py /path/to/my/project

# Remote repository (with optional token for higher rate limits)
GITHUB_TOKEN=your_token_here python run.py https://github.com/owner/repo
```

### Arguments

| Argument        | Flag         | Description                                         |
| :-------------- | :----------- | :-------------------------------------------------- |
| `repo`          | (positional) | The GitHub repository URL or local path.            |
| `--token`       | `-t`         | GitHub Personal Access Token (or use `GITHUB_TOKEN`). |
| `--heal`        |              | Flag to enable self-healing mode.                   |
| `--output`      | `-o`         | Path to save the generated Markdown report.         |

## Project Structure

This code implements the architecture from our Phase 1 **PLANNING** phase:

```text
git-health-cli/
├── run.py                     # Simple CLI runner
├── README.md                  # This file
└── git_health/                # Main package
    ├── cli.py                 # CLI entry point and report generation logic
    ├── config.py              # Handles repo input (URL/path) and API token loading
    ├── api_fetcher.py         # Dedicated GitHub REST API interaction and rate-limit handling
    ├── analyzer.py            # Core analysis engine (commits, readme, lint)
    └── healer.py              # Self-healing motor (creates/fixes files, runs formatters)
```

## Maintenance Score Calculation

The tool calculates a `Maintenance Score` out of 100 based on:

- **README Quality (25%)**: Points for existence, depth, and completeness of required sections.
- **Lint/Project Structure (25%)**: Points for the presence of linter/formatter configuration files.
- **Commit Quality (25%)**: Percentage of commits that follow Conventional Commits conventions.
- **Issue Health (25%)**: Active development (PRs) and a healthy ratio of open/closed issues.
