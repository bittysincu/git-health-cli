import os
import re
import subprocess
from git_health.api_fetcher import GitHubFetcher


class RepoAnalyzer:
    def __init__(self, config, fetcher: GitHubFetcher):
        self.config = config
        self.fetcher = fetcher
        # Resolve a real directory to analyze for file/commit checks.
        # For a remote URL this clones a shallow copy; for a local path it is
        # the path itself. May be None if cloning is unavailable (C-1).
        self.local_path = config.prepare_local_checkout()

    def analyze(self) -> dict:
        """Performs a deep analysis of the repository."""
        readme = self.analyze_readme()
        lint = self.analyze_lint_config()
        git = self.analyze_git_history()
        github_data = self.fetcher.fetch_issues_and_prs() if self.config.is_remote else None

        # If the local checkout was unavailable (e.g. git/network missing for a
        # remote repo), the readme/lint/git checks returned "skipped" markers.
        # Don't let a skipped git read appear as a spurious error.
        if self.local_path is None:
            git = {
                "commits_checked": 0,
                "valid_cc_commits": 0,
                "recent_commit_messages": [],
                "skipped": True,
            }

        report = {
            "readme": readme,
            "lint": lint,
            "git": git,
            "github_data": github_data,
        }
        return report

    def analyze_readme(self) -> dict:
        """Checks README.md quality. Skipped if no local checkout (C-1)."""
        if self.local_path is None:
            return {"exists": False, "sections": [], "length_score": False, "skipped": True}
        readme_path = os.path.join(self.local_path, "README.md")
        result = {"exists": False, "sections": [], "length_score": False}
        if os.path.exists(readme_path):
            result["exists"] = True
            with open(readme_path, "r", encoding="utf-8") as f:
                content = f.read()
            result["length_score"] = len(content) > 200
            required_sections = ["Installation", "Usage", "Contributing", "License"]
            found_sections = []
            for section in required_sections:
                if re.search(rf"(?i)^#+\s*{section}", content, re.MULTILINE):
                    found_sections.append(section)
            result["sections"] = found_sections
        return result

    def analyze_lint_config(self) -> dict:
        """Checks for common linter/formatter configurations (C-1)."""
        if self.local_path is None:
            return {"configs_found": [], "skipped": True}
        config_files = {".eslintrc", "pyproject.toml", "setup.cfg", "ruff.toml", ".flake8"}
        found_configs = [c for c in config_files if os.path.exists(os.path.join(self.local_path, c))]
        return {"configs_found": found_configs}

    def analyze_git_history(self, limit: int = 50) -> dict:
        """Analyzes recent commit messages for Conventional Commits format (C-1)."""
        result = {"commits_checked": 0, "valid_cc_commits": 0, "recent_commit_messages": []}
        if self.local_path is None:
            result["skipped"] = True
            return result
        try:
            # Use explicit --max-count=<n>; passes command as a list (no shell).
            cmd = ["git", "log", f"--max-count={limit}", "--pretty=format:%s", "HEAD"]
            proc = subprocess.run(cmd, capture_output=True, text=True, cwd=self.local_path, timeout=10)
            if proc.returncode == 0:
                commits = [c for c in proc.stdout.strip().split("\n") if c]
                result["commits_checked"] = len(commits)
                # Conventional Commits regex
                cc_re = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?!?: .+")
                for commit in commits:
                    result["recent_commit_messages"].append(commit)
                    if cc_re.match(commit):
                        result["valid_cc_commits"] += 1
            else:
                result["error"] = proc.stderr.strip()
        except Exception as e:
            result["error"] = str(e)
        return result
