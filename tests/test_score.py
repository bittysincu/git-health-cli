import unittest

# Maintenance-score coverage for calculate_maintenance_score (cli.py).
# Written against the 74aa91c scorer: each category normalised to a true
# 25% weight so the sum cannot exceed 100 from over-budgeting (F-3).
from git_health.cli import calculate_maintenance_score


def _report(readme=None, lint=None, git=None, github=None):
    return {
        "readme": readme or {"exists": False, "sections": [], "length_score": False},
        "lint": lint or {"configs_found": []},
        "git": git or {"commits_checked": 0, "valid_cc_commits": 0},
        "github_data": github,
    }


class TestMaintenanceScore(unittest.TestCase):
    def test_perfect_repo_is_100(self):
        report = _report(
            readme={"exists": True, "sections": ["Installation", "Usage", "Contributing", "License"], "length_score": True},
            lint={"configs_found": ["pyproject.toml"]},
            git={"commits_checked": 10, "valid_cc_commits": 10},
            github={"error": None, "total_count": 0, "open_issues": 0, "open_prs": 0},
        )
        self.assertEqual(calculate_maintenance_score(report), 100.0)

    def test_empty_repo_scores_zero(self):
        report = _report(
            readme={"exists": False, "sections": [], "length_score": False},
            lint={"configs_found": []},
            git={"commits_checked": 0, "valid_cc_commits": 0},
            github=None,
        )
        self.assertEqual(calculate_maintenance_score(report), 0.0)

    def test_readme_partial_contributes_up_to_25(self):
        # 1 existence point + 2 sections (2/4*2=1) + length(2) = 4/5*25 = 20
        report = _report(
            readme={"exists": True, "sections": ["Installation", "Usage"], "length_score": True},
            lint={"configs_found": []},
            git={"commits_checked": 0, "valid_cc_commits": 0},
            github=None,
        )
        self.assertEqual(calculate_maintenance_score(report), 20.0)

    def test_commit_ratio_scales_25(self):
        # 5/10 valid -> 25 * 0.5 = 12.5
        report = _report(
            readme={"exists": False, "sections": [], "length_score": False},
            lint={"configs_found": []},
            git={"commits_checked": 10, "valid_cc_commits": 5},
            github=None,
        )
        self.assertEqual(calculate_maintenance_score(report), 12.5)

    def test_github_issue_health_band(self):
        # No issues -> full 25; with issues <50% open -> 15+10=25; heavy issues ->15
        clean = _report(github={"error": None, "total_count": 0, "open_issues": 0, "open_prs": 0})
        self.assertEqual(calculate_maintenance_score(clean), 25.0)

        healthy = _report(github={"error": None, "total_count": 10, "open_issues": 3, "open_prs": 0})
        self.assertEqual(calculate_maintenance_score(healthy), 25.0)

        heavy = _report(github={"error": None, "total_count": 10, "open_issues": 8, "open_prs": 0})
        self.assertEqual(calculate_maintenance_score(heavy), 15.0)


if __name__ == "__main__":
    unittest.main()
