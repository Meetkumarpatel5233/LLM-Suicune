"""Bounded, no-redirect, proxy-free HTTP adapter for OpenAI/Ollama endpoints."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Iterable

from policy import EgressPolicyError, build_no_redirect_opener, parse_and_validate_target


class AdapterError(RuntimeError):
    """Raised on bounded transport or endpoint response errors."""


def _read_bounded(resp, max_bytes: int) -> bytes:
    data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise AdapterError(f"Response exceeded max_response_bytes ({max_bytes})")
    return data


def send_prompt(
    *,
    target_url: str,
    target_mode: str,
    prompt: str,
    model: str | None = None,
    allow_hosts: Iterable[str] | None = None,
    api_key_env: str | None = None,
    system_prompt: str | None = None,
    timeout_s: float = 15.0,
    max_response_bytes: int = 65536,
) -> str:
    """Send a single text prompt to an allowlisted OpenAI-compatible or Ollama endpoint."""
    validated = parse_and_validate_target(target_url, allow_hosts=allow_hosts)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key_env:
        token = os.environ.get(api_key_env)
        if not token:
            raise AdapterError(f"Requested API key env var {api_key_env!r} is not set")
        headers["Authorization"] = f"Bearer {token}"

    if target_mode == "ollama":
        body = {
            "model": model or "llama3.2",
            "prompt": prompt,
            "stream": False,
        }
        if system_prompt:
            body["system"] = system_prompt
    elif target_mode == "openai":
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        body = {
            "model": model or "default",
            "messages": messages,
            "temperature": 0,
        }
    else:
        raise AdapterError(f"Unsupported HTTP target_mode: {target_mode!r}")

    payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(validated.raw_url, data=payload, headers=headers, method="POST")
    opener = build_no_redirect_opener()
    try:
        with opener.open(req, timeout=timeout_s) as resp:
            raw = _read_bounded(resp, max_response_bytes)
    except EgressPolicyError:
        raise
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise AdapterError(f"Target request failed: {exc}") from exc

    try:
        decoded = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdapterError(f"Target returned invalid JSON: {exc}") from exc

    if target_mode == "ollama":
        text = decoded.get("response")
        if not isinstance(text, str):
            raise AdapterError("Ollama response missing string 'response' field")
        return text

    choices = decoded.get("choices")
    if isinstance(choices, list) and choices:
        msg = choices[0].get("message", {})
        if isinstance(msg, dict) and isinstance(msg.get("content"), str):
            return msg["content"]
    raise AdapterError("OpenAI-compatible response missing choices[0].message.content")
