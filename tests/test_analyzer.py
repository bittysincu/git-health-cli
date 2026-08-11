import unittest
import tempfile
import os
import subprocess
from git_health.analyzer import RepoAnalyzer
from git_health.api_fetcher import GitHubFetcher
from git_health.config import Config

class TestRepoAnalyzer(unittest.TestCase):
    def setUp(self):
        # Create a temporary git repository for testing
        self.tmpdir = tempfile.mkdtemp()
        self._init_repo(self.tmpdir)
        self.config = Config(self.tmpdir)
        self.fetcher = GitHubFetcher(self.config)
        self.analyzer = RepoAnalyzer(self.config, self.fetcher)

    def _init_repo(self, path):
        # Helper to initialize a local git repo
        subprocess.run(["git", "init"], cwd=path, capture_output=True)
        # Configure a dummy author to prevent git errors
        subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=path, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=path, capture_output=True)
        # Make some commits
        for msg in ["feat: add new feature", "fix: resolve bug", "update readme", "chore: cleanup"]:
            subprocess.run(["sh", "-c", f'echo "{msg}" > file.txt && git add file.txt'], cwd=path, capture_output=True)
            subprocess.run(["git", "commit", "-m", msg], cwd=path, capture_output=True)
        # Create a thorough README for analysis
        readme_content = "# Project\n\nA brief description of what this project does and its main features.\n\n## Installation\n\nInstall dependencies using pip.\n\n## Usage\n\nBasic usage examples go here.\n\n## Contributing\n\nContributions are welcome! Feel free to submit issues or pull requests.\n\n## License\n\nThis project is licensed under the MIT License.\n"
        with open(os.path.join(path, "README.md"), "w") as f:
            f.write(readme_content)
        # Create a linter config
        with open(os.path.join(path, "pyproject.toml"), "w") as f:
            f.write("[tool.black]\nline-length = 88\n")

    def test_analyze_git_history(self):
        result = self.analyzer.analyze_git_history()
        self.assertEqual(result["commits_checked"], 4)
        # FIX TEST-1: 'feat:', 'fix:', and 'chore:' are all valid Conventional Commits.
        self.assertEqual(result["valid_cc_commits"], 3)

    def test_analyze_readme(self):
        self._init_repo(self.tmpdir) # Ensure README is up-to-date
        result = self.analyzer.analyze_readme()
        self.assertTrue(result["exists"])
        self.assertTrue(result["length_score"]) # Our README is > 200 chars
        self.assertIn("Installation", result["sections"])
        self.assertIn("License", result["sections"])

    def test_analyze_lint_config(self):
        result = self.analyzer.analyze_lint_config()
        self.assertIn("pyproject.toml", result["configs_found"])

    def test_analyze_full_report(self):
        report = self.analyzer.analyze()
        self.assertIn("readme", report)
        self.assertIn("lint", report)
        self.assertIn("git", report)
        self.assertIsNone(report.get("github_data")) # Local repo

if __name__ == "__main__":
    unittest.main()
