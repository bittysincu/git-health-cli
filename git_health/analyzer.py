import os
import re
import subprocess
from git_health.api_fetcher import GitHubFetcher

class RepoAnalyzer:
    def __init__(self, config, fetcher: GitHubFetcher):
        self.config = config
        self.fetcher = fetcher

    def analyze(self) -> dict:
        """Performs a deep analysis of the repository."""
        report = {
            "readme": self.analyze_readme(),
            "lint": self.analyze_lint_config(),
            "git": self.analyze_git_history(),
            "github_data": self.fetcher.fetch_issues_and_prs() if self.config.is_remote else None
        }
        return report

    def analyze_readme(self) -> dict:
        """Checks README.md quality."""
        readme_path = os.path.join(self.config.local_path or ".", "README.md")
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
        """Checks for common linter/formatter configurations."""
        path = self.config.local_path or "."
        config_files = {".eslintrc", "pyproject.toml", "setup.cfg", "ruff.toml", ".flake8"}
        found_configs = []
        for cfile in config_files:
            if os.path.exists(os.path.join(path, cfile)):
                found_configs.append(cfile)
        return {"configs_found": found_configs}

    def analyze_git_history(self, limit: int = 50) -> dict:
        """Analyzes recent commit messages for Conventional Commits format."""
        repo_path = self.config.local_path
        result = {"commits_checked": 0, "valid_cc_commits": 0, "recent_commit_messages": []}

        try:
            # Use standard git command for reliability
            # FIX QA-1: Use explicit --max-count=<n> to avoid any shell metacharacter interpretation.
            cmd = ["git", "log", f"--max-count={limit}", "--pretty=format:%s", "HEAD"]
            proc = subprocess.run(cmd, capture_output=True, text=True, cwd=repo_path or ".", timeout=10)
            
            if proc.returncode == 0:
                commits = proc.stdout.strip().split('\n')
                result["commits_checked"] = len(commits)
                # Conventional Commits regex
                cc_re = re.compile(r'^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?!?: .+')
                for commit in commits:
                    if commit:
                        result["recent_commit_messages"].append(commit)
                        if cc_re.match(commit):
                            result["valid_cc_commits"] += 1
            else:
                result["error"] = proc.stderr.strip()
        except Exception as e:
            result["error"] = str(e)

        return result
