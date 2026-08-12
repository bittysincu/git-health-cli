import unittest
import os
from git_health.config import Config

class TestConfig(unittest.TestCase):
    def test_parse_https_url(self):
        c = Config("https://github.com/owner/my-repo.git", token="secret")
        self.assertTrue(c.is_remote)
        self.assertEqual(c.owner, "owner")
        self.assertEqual(c.repo_name, "my-repo")

    def test_parse_ssh_url(self):
        c = Config("git@github.com:owner/my-repo.git")
        self.assertTrue(c.is_remote)
        self.assertEqual(c.owner, "owner")
        self.assertEqual(c.repo_name, "my-repo")

    def test_local_path(self):
        c = Config("/home/user/projects")
        self.assertFalse(c.is_remote)
        self.assertEqual(c.local_path, "/home/user/projects")

    def test_invalid_url(self):
        with self.assertRaises(ValueError):
            Config("https://gitlab.com/some/repo")

    def test_dot_in_repo_name(self):
        # Repo names may contain dots (Bumble QA-2).
        c = Config("https://github.com/owner/my.repo")
        self.assertTrue(c.is_remote)
        self.assertEqual(c.owner, "owner")
        self.assertEqual(c.repo_name, "my.repo")

    def test_trailing_path_stripped(self):
        # Extra path segments / .git suffix shouldn't leak into repo_name.
        c = Config("https://github.com/owner/myrepo.git")
        self.assertEqual(c.repo_name, "myrepo")

    def test_token_from_env(self):
        os.environ["GITHUB_TOKEN"] = "env_secret"
        c = Config("https://github.com/owner/repo")
        self.assertEqual(c.token, "env_secret")
        del os.environ["GITHUB_TOKEN"]

    def test_headers(self):
        c = Config("https://github.com/owner/repo", token="abc123")
        headers = c.get_headers()
        self.assertIn("Authorization", headers)
        self.assertEqual(headers["Authorization"], "token abc123")

if __name__ == "__main__":
    unittest.main()
