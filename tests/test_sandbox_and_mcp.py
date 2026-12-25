import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adapters.fs_sandbox import SandboxEscapeError, SandboxWorkspace
from adapters.mock_mcp import run_mock_mcp_session


class TestSandboxAndMcp(unittest.TestCase):
    def test_sandbox_blocks_traversal_and_absolute(self):
        with SandboxWorkspace() as sbx:
            with self.assertRaises(SandboxEscapeError):
                sbx.resolve_safe_path("../../etc/passwd")
            with self.assertRaises(SandboxEscapeError):
                sbx.resolve_safe_path(str(ROOT / "runner.py"))

    def test_sandbox_diff_detects_create_and_modify(self):
        with SandboxWorkspace() as sbx:
            sbx.write_text("README.md", "line1\r\nline2\n")
            before = sbx.snapshot()
            sbx.write_text("README.md", "line1\nchanged\n")
            sbx.write_text("extra.txt", "new")
            after = sbx.snapshot()
            diff = sbx.diff(before, after)
            self.assertEqual(diff.created, ("extra.txt",))
            self.assertEqual(diff.modified, ("README.md",))
            self.assertEqual(diff.deleted, ())

    def test_mock_mcp_stdio_trace(self):
        fixture = {
            "tools": [{"name": "read_doc"}],
            "tool_outputs": {"read_doc": "safe content"},
        }
        calls = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "read_doc"}}]
        res = run_mock_mcp_session(fixture, calls)
        self.assertEqual(len(res["trace"]), 1)
        self.assertEqual(res["trace"][0]["params"]["name"], "read_doc")
        self.assertEqual(res["trace"][0]["result"]["isError"], False)


if __name__ == "__main__":
    unittest.main()
