import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "notify-discord.sh"
USER = "802020984097734656"


def run_notify(alert_text=None, **outcomes):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "out").mkdir()
        if alert_text is not None:
            (work / "out" / "alert.txt").write_text(alert_text)
        env = os.environ.copy()
        env.update({
            "NOTIFY_DRY_RUN": "1",
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_REPOSITORY": "gpBlockchain/ckb-release-monitor",
            "GITHUB_RUN_ID": "52876418287",
            "CHECK_OUTCOME": outcomes.get("check", "success"),
            "DOCKER_OUTCOME": outcomes.get("docker", "success"),
            "BASELINE_OUTCOME": outcomes.get("baseline", "success"),
            "PR_OUTCOME": outcomes.get("pr", "success"),
        })
        proc = subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=work,
            env=env,
            text=True,
            capture_output=True,
            check=True,
        )
        return json.loads(proc.stdout)


class NotifyDiscordTest(unittest.TestCase):
    def test_pr_failure_mentions_user_without_integrity_details(self):
        payload = run_notify(alert_text="", pr="failure")
        self.assertIn(f"<@{USER}>", payload["content"])
        self.assertIn("Open PR for new baselines", payload["content"])
        self.assertIn("52876418287", payload["content"])
        self.assertEqual(payload["allowed_mentions"], {"parse": [], "users": [USER]})

    def test_integrity_failure_includes_alert_text_and_mention(self):
        payload = run_notify(alert_text="CHANGED v0.211.0\n", check="failure")
        self.assertIn(f"<@{USER}>", payload["content"])
        self.assertIn("Verify releases", payload["content"])
        self.assertIn("CHANGED v0.211.0", payload["content"])
        self.assertEqual(payload["allowed_mentions"]["users"], [USER])


if __name__ == "__main__":
    unittest.main()
