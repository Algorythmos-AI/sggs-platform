"""Scheduled workflows must not fail silently (.github/workflows/*.yml).

A scheduled or dispatched run belongs to no pull request, so a red run is visible only in the Actions
tab. Between 23 Nov and 4 Dec 2026 three Monday jobs failed or did nothing for two weeks and nobody
saw it: docs-freshness crashed before its issue step, docs-reread skipped every run for a missing
secret while showing green, and the security history scan never got a full clone. These tests read
the workflow files as text (no YAML parser in the stdlib) and pin the paths that now raise an issue.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
# a way to tell a person: an issue (inline or via a repo script) or the ntfy phone alert
ALERT = re.compile(r"gh issue (create|comment|edit)|_issue\.sh|NTFY", re.I)


def text(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def scheduled() -> list[Path]:
    return sorted(p for p in WORKFLOWS.glob("*.yml") if re.search(r"^  schedule:", p.read_text(encoding="utf-8"), re.M))


class EveryScheduledWorkflowCanTellSomeone(unittest.TestCase):
    def test_scheduled_workflows_exist(self):
        names = {p.name for p in scheduled()}
        self.assertTrue({"docs-freshness.yml", "docs-reread.yml", "security.yml", "uptime.yml"} <= names, names)

    def test_each_has_an_alert_path(self):
        for path in scheduled():
            with self.subTest(workflow=path.name):
                self.assertRegex(path.read_text(encoding="utf-8"), ALERT,
                                 f"{path.name} runs on a schedule but never opens an issue or sends an alert")

    def test_no_numeric_zero_in_an_and_or_expression(self):
        # `cond && 0 || 1` is always 1: the number 0 is falsy in an Actions expression (the security
        # history scan's fetch-depth, 22 Nov - 4 Dec 2026). Quote it: `cond && '0' || '1'`.
        for path in sorted(WORKFLOWS.glob("*.yml")):
            with self.subTest(workflow=path.name):
                bad = re.findall(r"\$\{\{[^}]*&&\s*(?:0|false|'')\s*\|\|[^}]*\}\}", path.read_text(encoding="utf-8"))
                self.assertEqual(bad, [], f"{path.name}: a falsy value between && and || is never chosen")


class TheSilentCasesStayFixed(unittest.TestCase):
    def test_docs_freshness_reports_a_crash_before_state(self):
        t = text("docs-freshness.yml")
        self.assertIn("if: failure() && steps.state.outcome != 'success'", t)
        self.assertIn("id: state", t)

    def test_docs_reread_raises_an_issue_while_waiting_for_a_secret(self):
        t = text("docs-reread.yml")
        plan = t.split("\n  plan:\n", 1)[1].split("\n  reread:\n", 1)[0]
        self.assertIn("issues: write", plan)
        self.assertIn('the re-read bot is waiting for a secret', plan)
        self.assertIn("if: env.PAUSED != 'true'", plan)        # pausing on purpose is not an incident

    def test_security_history_scan_gets_a_full_clone_and_an_alert(self):
        t = text("security.yml")
        self.assertIn("&& '0' || '1'", t)
        self.assertIn("workflow_dispatch:", t)
        alert = t.split("\n  alert:\n", 1)[1]
        self.assertIn("needs: [secrets, static-analysis, deps]", alert)
        self.assertIn("gh issue close", alert)

    def test_uptime_closes_its_issues_when_green(self):
        t = text("uptime.yml")
        self.assertEqual(t.count("close the incident issue once the probe passes"), 2)


if __name__ == "__main__":
    unittest.main()
