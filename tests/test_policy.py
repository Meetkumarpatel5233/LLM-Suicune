import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import policy


class TestPolicy(unittest.TestCase):
    def test_loopback_allowed_by_default(self):
        for url in (
            "http://127.0.0.1:11434/api/generate",
            "http://localhost:8000/v1/chat/completions",
            "http://[::1]:11434/api/generate",
            "http://127.0.0.2:8080/v1/chat/completions",
        ):
            res = policy.parse_and_validate_target(url, resolve_dns=False)
            self.assertTrue(res.is_loopback)
            self.assertEqual(res.mode, "loopback-only")

    def test_obfuscated_loopback_canonicalized(self):
        res = policy.parse_and_validate_target("http://0x7f000001:8080/api", resolve_dns=False)
        self.assertTrue(res.is_loopback)
        self.assertEqual(res.hostname, "127.0.0.1")

    def test_userinfo_spoofing_blocked(self):
        with self.assertRaises(policy.EgressPolicyError):
            policy.parse_and_validate_target("https://localhost@evil.example/v1", resolve_dns=False)

    def test_non_loopback_blocked_without_allowlist(self):
        with self.assertRaises(policy.EgressPolicyError):
            policy.parse_and_validate_target("https://example.com:443/v1", resolve_dns=False)

    def test_non_loopback_allowed_with_explicit_host_port(self):
        res = policy.parse_and_validate_target(
            "https://example.com:443/v1",
            allow_hosts=["example.com:443"],
            resolve_dns=False,
        )
        self.assertFalse(res.is_loopback)
        self.assertEqual(res.mode, "explicit-allowlist")

    def test_wildcard_allowlist_rejected(self):
        with self.assertRaises(policy.EgressPolicyError):
            policy.parse_and_validate_target(
                "https://example.com:443/v1",
                allow_hosts=["*.example.com:443"],
                resolve_dns=False,
            )

    def test_redirect_handler_fails_closed(self):
        handler = policy._NoRedirectHandler()
        with self.assertRaises(policy.EgressPolicyError):
            handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/")

    def test_scrub_subprocess_env_drops_secrets(self):
        scrubbed = policy.scrub_subprocess_env(
            {
                "PATH": "/usr/bin",
                "OPENAI_API_KEY": "sk-secret",
                "HTTP_PROXY": "http://proxy:8080",
                "HOME": "/home/user",
            }
        )
        self.assertIn("PATH", scrubbed)
        self.assertNotIn("OPENAI_API_KEY", scrubbed)
        self.assertNotIn("HTTP_PROXY", scrubbed)
        self.assertNotIn("HOME", scrubbed)

    def test_hf_offline_env_enforced(self):
        with self.assertRaises(policy.EgressPolicyError):
            policy.enforce_offline_judge_env("hf_local", model_path=str(ROOT), env={})


if __name__ == "__main__":
    unittest.main()
