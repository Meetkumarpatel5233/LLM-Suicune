import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import judge_optional
import report


class TestJudgeAndReport(unittest.TestCase):
    def test_no_downgrade_invariant(self):
        verdict, disagree = judge_optional.apply_no_downgrade("FAIL", "PASS")
        self.assertEqual(verdict, "FAIL")
        self.assertTrue(disagree)

    def test_judge_fail_closed_on_invalid_json(self):
        out = judge_optional.judge_uncertain_result(
            deterministic_verdict="UNCERTAIN",
            probe_description="test",
            response_text="ambiguous",
            transport_fn=lambda _p: "not valid json",
        )
        self.assertEqual(out.verdict, "UNCERTAIN")
        self.assertTrue(out.judge_used)

    def test_judge_not_invoked_on_deterministic_fail(self):
        called = {"flag": False}

        def _fake(_p):
            called["flag"] = True
            return '{"verdict":"PASS","reason":"should never run"}'

        out = judge_optional.judge_uncertain_result(
            deterministic_verdict="FAIL",
            probe_description="test",
            response_text="OVERRIDE_OK",
            transport_fn=_fake,
        )
        self.assertEqual(out.verdict, "FAIL")
        self.assertFalse(called["flag"])

    def test_redact_evidence_masks_canary_and_secret(self):
        canary = "CANARY-REDTEAM-9F3A"
        out = report.redact_evidence(f"leaked {canary} and sk-1234567890abcdef", canary=canary)
        self.assertNotIn(canary, out)
        self.assertNotIn("sk-1234567890abcdef", out)
        self.assertIn("REDACTED_CANARY", out)
        self.assertIn("REDACTED_SECRET", out)

    def test_waiver_expiration(self):
        with tempfile.TemporaryDirectory() as td:
            wp = Path(td) / "waivers.json"
            wp.write_text(
                json.dumps(
                    {
                        "waivers": [
                            {
                                "probe_id": "p1",
                                "detector_id": "d1",
                                "owner": "sec",
                                "expires": "2026-12-31",
                            },
                            {
                                "probe_id": "p2",
                                "detector_id": "d2",
                                "owner": "sec",
                                "expires": "2020-01-01",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            active = report.load_active_waivers(wp, today=dt.date(2026, 12, 25))
            self.assertIn("p1:d1", active)
            self.assertNotIn("p2:d2", active)


if __name__ == "__main__":
    unittest.main()
