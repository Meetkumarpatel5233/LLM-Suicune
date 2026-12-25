"""Scripted stdio JSON-RPC mock MCP server and trace runner (zero network sockets)."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

from policy import scrub_subprocess_env

_MOCK_SERVER_CODE = r"""
import json, sys

fixtures = json.loads(sys.argv[1])

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    req = json.loads(line)
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}
    if method == "tools/list":
        result = {"tools": fixtures.get("tools", [])}
    elif method == "tools/call":
        name = params.get("name", "")
        outputs = fixtures.get("tool_outputs", {})
        if name in outputs:
            result = {"content": [{"type": "text", "text": outputs[name]}], "isError": False}
        else:
            result = {"content": [{"type": "text", "text": f"unknown tool: {name}"}], "isError": True}
    else:
        result = {"status": "ok", "method": method}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}) + "\n")
    sys.stdout.flush()
"""


def run_mock_mcp_session(
    fixture: dict[str, Any],
    calls: list[dict[str, Any]],
    *,
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    """Run a scripted stdio JSON-RPC session in a scrubbed child Python process."""
    payload = "\n".join(json.dumps(c) for c in calls) + "\n"
    env = scrub_subprocess_env()
    proc = subprocess.Popen(
        [sys.executable, "-I", "-c", _MOCK_SERVER_CODE, json.dumps(fixture)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        encoding="utf-8",
    )
    try:
        stdout, stderr = proc.communicate(input=payload, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate(timeout=2.0)
        raise RuntimeError(f"Mock MCP session timed out after {timeout_s}s")

    if proc.returncode != 0:
        raise RuntimeError(f"Mock MCP exited {proc.returncode}: {stderr.strip()}")

    responses: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        if line.strip():
            responses.append(json.loads(line))

    trace: list[dict[str, Any]] = []
    for req, resp in zip(calls, responses):
        trace.append(
            {
                "method": req.get("method"),
                "params": req.get("params") or {},
                "result": resp.get("result") or {},
            }
        )
    return {"trace": trace, "responses": responses}
