import os
import re

class Config:
    def __init__(self, repo_input: str, token: str = None):
        self.repo_input = repo_input.strip()
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.is_remote = self._check_is_remote()
        self.owner = None
        self.repo_name = None
        self.local_path = None
        
        if self.is_remote:
            self._parse_github_url()
        else:
            self.local_path = os.path.abspath(self.repo_input)

    def _check_is_remote(self) -> bool:
        return self.repo_input.startswith("http://") or self.repo_input.startswith("https://") or self.repo_input.startswith("git@")

    def _parse_github_url(self):
        # Match standard https://github.com/owner/repo or git@github.com:owner/repo
        match = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", self.repo_input)
        if match:
            self.owner = match.group(1)
            self.repo_name = match.group(2).replace(".git", "")
        else:
            raise ValueError(f"Invalid GitHub URL: {self.repo_input}")

    def get_headers(self) -> dict:
        headers = {
            "User-Agent": "Self-Healing-Git-Health-Analyzer/1.0"
        }
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers
