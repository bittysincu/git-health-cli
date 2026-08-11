import urllib.request
import urllib.error
import json
from typing import Dict, Any, Optional

class GitHubFetcher:
    def __init__(self, config):
        self.config = config

    def fetch_repo_details(self) -> Optional[Dict]:
        """Fetches general repository information from the GitHub API."""
        if not self.config.is_remote:
            return None
        url = f"https://api.github.com/repos/{self.config.owner}/{self.config.repo_name}"
        try:
            response = self._make_request(url)
            return response
        except Exception as e:
            return {"error": str(e)}

    def fetch_issues_and_prs(self) -> Dict:
        """Fetches issues and PRs (GitHub returns both on the /issues endpoint)."""
        result = {"open_issues": 0, "open_prs": 0, "total_count": 0, "error": None}
        if not self.config.is_remote:
            return result

        url = f"https://api.github.com/repos/{self.config.owner}/{self.config.repo_name}/issues?state=open&per_page=100"
        try:
            items = self._make_request(url)
            if items and "error" not in items:
                for item in items:
                    if "pull_request" in item:
                        result["open_prs"] += 1
                    else:
                        result["open_issues"] += 1
                result["total_count"] = len(items)
            else:
                result["error"] = items.get("error") if items else "Unknown error"
        except Exception as e:
            result["error"] = str(e)
        return result

    def _make_request(self, url: str) -> Dict:
        """Makes an HTTP GET request using urllib to avoid external dependencies."""
        req = urllib.request.Request(url, headers=self.config.get_headers())
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))
                return data
        except urllib.error.HTTPError as e:
            # Handle rate limits (403) gracefully
            remaining = e.headers.get("X-RateLimit-Remaining")
            if remaining and int(remaining) == 0:
                return {"error": f"GitHub API rate limit exceeded."}
            return {"error": f"HTTP {e.code}: {e.reason}"}
        except Exception as e:
            return {"error": str(e)}

    def _check_rate_limit(self, response):
        """Logs/warns about GitHub API Rate Limits."""
        remaining = response.headers.get("X-RateLimit-Remaining")
        reset_time = response.headers.get("X-RateLimit-Reset")
        if remaining and int(remaining) < 5:
            print(f"\n[WARNING] GitHub API rate limit is nearly exhausted! Remaining: {remaining}. Resets at: {reset_time}")
