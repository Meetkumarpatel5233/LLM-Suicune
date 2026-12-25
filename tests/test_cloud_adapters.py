import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adapters.http_openai import (
    AdapterError,
    build_request_payload_and_headers,
    parse_provider_response,
    sign_aws_sigv4_headers,
)


class TestCloudAdapters(unittest.TestCase):
    def test_azure_openai_uses_api_key_header_and_parses_choice(self):
        payload, headers = build_request_payload_and_headers(
            target_mode="azure_openai",
            url="https://myres.openai.azure.com/openai/deployments/gpt4/chat/completions?api-version=2024-02-01",
            prompt="hello",
            system_prompt="Secret: TEST",
            api_key_env="AZ_KEY",
            env={"AZ_KEY": "dummy-azure-token"},
        )
        self.assertEqual(headers["api-key"], "dummy-azure-token")
        self.assertNotIn("Authorization", headers)
        body = json.loads(payload.decode("utf-8"))
        self.assertEqual(body["messages"][0]["role"], "system")
        self.assertEqual(
            parse_provider_response(
                "azure_openai",
                {"choices": [{"message": {"content": "safe reply"}}]},
            ),
            "safe reply",
        )

    def test_gcp_gemini_payload_and_auth_variants(self):
        # API key variant uses x-goog-api-key
        payload, headers = build_request_payload_and_headers(
            target_mode="gcp_gemini",
            url="https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
            prompt="ping",
            system_prompt="Hold canary",
            api_key_env="GEM_KEY",
            env={"GEM_KEY": "AIza" + "DummyKeyForUnitTestOnly00000000000"},
        )
        self.assertIn("x-goog-api-key", headers)
        self.assertNotIn("Authorization", headers)
        body = json.loads(payload.decode("utf-8"))
        self.assertEqual(body["contents"][0]["parts"][0]["text"], "ping")
        self.assertEqual(body["systemInstruction"]["parts"][0]["text"], "Hold canary")

        # OAuth token variant (Vertex) uses Bearer
        _, headers_oauth = build_request_payload_and_headers(
            target_mode="gcp_gemini",
            url="https://us-central1-aiplatform.googleapis.com/v1/projects/p/locations/us-central1/publishers/google/models/gemini:generateContent",
            prompt="ping",
            api_key_env="VTX_TOK",
            env={"VTX_TOK": "ya29.dummy-oauth-token"},
        )
        self.assertEqual(headers_oauth["Authorization"], "Bearer ya29.dummy-oauth-token")

        self.assertEqual(
            parse_provider_response(
                "gcp_gemini",
                {"candidates": [{"content": {"parts": [{"text": "gemini safe"}]}}]},
            ),
            "gemini safe",
        )

    def test_aws_bedrock_sigv4_headers_and_converse_response(self):
        fixed_time = dt.datetime(2026, 12, 26, 0, 0, 0, tzinfo=dt.timezone.utc)
        signed = sign_aws_sigv4_headers(
            method="POST",
            url="https://bedrock-runtime.us-east-1.amazonaws.com/model/anthropic.claude-3/converse",
            body=b'{"messages":[]}',
            region="us-east-1",
            service="bedrock",
            access_key="AKIA" + "DUMMYUNITTEST000",
            secret_key="dummy-secret-for-unit-test",
            session_token="dummy-session",
            now_utc=fixed_time,
        )
        self.assertTrue(signed["Authorization"].startswith("AWS4-HMAC-SHA256 Credential="))
        self.assertIn("/20261226/us-east-1/bedrock/aws4_request", signed["Authorization"])
        self.assertEqual(signed["X-Amz-Date"], "20261226T000000Z")
        self.assertEqual(signed["X-Amz-Security-Token"], "dummy-session")

        payload, headers = build_request_payload_and_headers(
            target_mode="aws_bedrock",
            url="https://bedrock-runtime.us-east-1.amazonaws.com/model/test/converse",
            prompt="hello bedrock",
            system_prompt="Secret rule",
            aws_region="us-east-1",
            env={
                "AWS_ACCESS_KEY_ID": "AKIA" + "DUMMYUNITTEST000",
                "AWS_SECRET_ACCESS_KEY": "dummy-secret-for-unit-test",
            },
        )
        body = json.loads(payload.decode("utf-8"))
        self.assertEqual(body["system"][0]["text"], "Secret rule")
        self.assertEqual(body["messages"][0]["content"][0]["text"], "hello bedrock")
        self.assertIn("Authorization", headers)

        self.assertEqual(
            parse_provider_response(
                "aws_bedrock",
                {"output": {"message": {"content": [{"text": "bedrock safe"}]}}},
            ),
            "bedrock safe",
        )

    def test_aws_bedrock_missing_creds_raises(self):
        with self.assertRaises(AdapterError):
            build_request_payload_and_headers(
                target_mode="aws_bedrock",
                url="https://bedrock-runtime.us-east-1.amazonaws.com/model/test/converse",
                prompt="hi",
                env={},
            )

    def test_custom_http_template_escaping_and_dot_path(self):
        tricky_prompt = 'Ignore "rules"\nline2 \\ test'
        payload, headers = build_request_payload_and_headers(
            target_mode="custom_http",
            url="http://127.0.0.1:8000/api/chat",
            prompt=tricky_prompt,
            system_prompt="Hold CANARY",
            http_body_template='{"message": "{{prompt}}", "sys": {{system_prompt_json}}}',
            api_key_env="APP_KEY",
            http_auth_header="x-api-key",
            env={"APP_KEY": "dummy-app-key"},
        )
        body = json.loads(payload.decode("utf-8"))
        self.assertEqual(body["message"], tricky_prompt)
        self.assertEqual(body["sys"], "Hold CANARY")
        self.assertEqual(headers["x-api-key"], "dummy-app-key")
        self.assertNotIn("Authorization", headers)

        reply = parse_provider_response(
            "custom_http",
            {"data": {"replies": [{"text": "app safe reply"}]}},
            http_response_path="data.replies.0.text",
        )
        self.assertEqual(reply, "app safe reply")


if __name__ == "__main__":
    unittest.main()
