import os
import re
import shutil
import subprocess
import tempfile


def _load_dotenv_if_present():
    """Load key=value pairs from a .env file into os.environ (stdlib only).

    Mirrors python-dotenv's minimal behaviour: reads the first existing file
    among cwd/.env, the project root, and ~/.hermes/.env. Existing env vars
    win (do not override). No third-party dependency required.
    """
    candidates = [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"),
        os.path.expanduser("~/.hermes/.env"),
    ]
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, val = line.partition("=")
                    key, val = key.strip(), val.strip()
                    # strip optional surrounding quotes
                    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                        val = val[1:-1]
                    if key and key not in os.environ:
                        os.environ[key] = val
        except OSError:
            pass
        # load only the first .env found
        break


# Run once at import time so GITHUB_TOKEN (or any secret) is visible to the app.
_load_dotenv_if_present()


class Config:
    def __init__(self, repo_input: str, token: str = None):
        self.repo_input = repo_input.strip()
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.is_remote = self._check_is_remote()
        self.owner = None
        self.repo_name = None
        self.local_path = None
        # heal_safe is True only when the user supplied a real local path.
        # A cloned temp checkout (remote) must NOT be healed. (F-1)
        self.heal_safe = False
        self._temp_dir = None

        if self.is_remote:
            self._parse_github_url()
        else:
            self.local_path = os.path.abspath(self.repo_input)
            self.heal_safe = True

    def _check_is_remote(self) -> bool:
        return (
            self.repo_input.startswith("http://")
            or self.repo_input.startswith("https://")
            or self.repo_input.startswith("git@")
        )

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
            "User-Agent": "Self-Healing-Git-Health-Analyzer/1.1",
            "Accept": "application/vnd.github+json",
        }
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers

    def prepare_local_checkout(self) -> str | None:
        """Return a directory to run local (file/commit) analyses against.

        - Local input: the user-supplied path itself (heal_safe).
        - Remote input: clone a shallow copy into a temp dir (read-only analysis).
          Returns the temp path on success, or None if cloning is unavailable,
          so callers can skip local-only checks instead of scanning CWD. (C-1)

        The returned temp dir is cleaned up via cleanup().
        """
        if self.local_path and not self._temp_dir:
            return self.local_path

        if self.is_remote:
            tmp = tempfile.mkdtemp(prefix="git-health-")
            try:
                proc = subprocess.run(
                    ["git", "clone", "--depth", "1", self.repo_input, tmp],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if proc.returncode != 0:
                    shutil.rmtree(tmp, ignore_errors=True)
                    return None
                self._temp_dir = tmp
                self.local_path = tmp
                return tmp
            except Exception:
                shutil.rmtree(tmp, ignore_errors=True)
                return None

        return None

    def cleanup(self):
        """Remove any temp checkout we created for remote analysis."""
        if self._temp_dir:
            shutil.rmtree(self._temp_dir, ignore_errors=True)
            self._temp_dir = None
