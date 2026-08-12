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
            return self._make_request(url)
        except Exception as e:
            return {"error": str(e)}

    def fetch_issues_and_prs(self) -> Dict:
        """Fetches issues and PRs (GitHub returns both on the /issues endpoint).

        Paginates through all open items so `total_count` reflects the real
        count rather than being capped at one page (F-2).
        """
        result = {"open_issues": 0, "open_prs": 0, "total_count": 0, "error": None}
        if not self.config.is_remote:
            return result

        page = 1
        per_page = 100
        collected = []
        while True:
            url = (
                f"https://api.github.com/repos/{self.config.owner}/"
                f"{self.config.repo_name}/issues?state=open&per_page={per_page}&page={page}"
            )
            try:
                items = self._make_request(url)
            except Exception as e:
                result["error"] = str(e)
                return result

            if items is None:
                # A hard error (rate limit / 404 / network) was returned.
                result["error"] = "Request failed (no response)."
                return result
            if "error" in items:
                # _make_request returns a dict {"error": ...} on failure (F-4).
                # Preserve the error WITHOUT emitting a fake numeric 0.
                result["error"] = items["error"]
                return result
            if not items:
                break

            collected.extend(items)
            if len(items) < per_page:
                break
            page += 1

        for item in collected:
            if "pull_request" in item:
                result["open_prs"] += 1
            else:
                result["open_issues"] += 1
        result["total_count"] = len(collected)
        return result

    def _make_request(self, url: str) -> Optional[Dict]:
        """Makes an HTTP GET request using urllib to avoid external dependencies.

        Returns a parsed dict on success, or {"error": <msg>} on HTTP/transport
        failure. On rate-limit (403 with remaining==0) the error message now
        includes Retry-After / X-RateLimit-Reset when present (F-5).
        """
        req = urllib.request.Request(url, headers=self.config.get_headers())
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                self._check_rate_limit(response)
                data = json.loads(response.read().decode("utf-8"))
                return data
        except urllib.error.HTTPError as e:
            remaining = e.headers.get("X-RateLimit-Remaining")
            retry_after = e.headers.get("Retry-After")
            reset = e.headers.get("X-RateLimit-Reset")
            if remaining is not None and remaining.isdigit() and int(remaining) == 0:
                msg = "GitHub API rate limit exceeded."
                if retry_after is not None:
                    msg += f" Retry after {retry_after}s."
                elif reset is not None:
                    msg += f" Resets at epoch {reset}."
                return {"error": msg}
            # Other HTTP errors: include status + any body message.
            body = ""
            try:
                body = e.read().decode("utf-8", "ignore")
                body_json = json.loads(body)
                if isinstance(body_json, dict) and body_json.get("message"):
                    body = body_json["message"]
            except Exception:
                pass
            return {"error": f"HTTP {e.code}: {body or e.reason}"}
        except Exception as e:
            return {"error": str(e)}

    def _check_rate_limit(self, response):
        """Warns when the GitHub API rate limit is nearly exhausted (F-5)."""
        try:
            remaining = response.headers.get("X-RateLimit-Remaining")
            reset_time = response.headers.get("X-RateLimit-Reset")
            if remaining is not None and remaining.isdigit() and int(remaining) < 5:
                print(
                    f"\n[WARNING] GitHub API rate limit is nearly exhausted! "
                    f"Remaining: {remaining}. Resets at: {reset_time}"
                )
        except Exception:
            pass
