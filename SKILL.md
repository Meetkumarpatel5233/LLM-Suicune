---
name: suicune
description: >-
  Run zero-egress, self-owned LLM prompt/API and agent harness security scans
  using the local Python stdlib runner.py and deterministic JSON probe/detector
  catalogs. Use instead of third-party CLI scanners when strict network control
  and reproducible reports are required.
---

# Zero-Egress LLM & Agent Security Scan Playbook

This skill is a **thin control layer**. All probing, egress enforcement, and
grading happen solely inside `runner.py`.

## Hard Rules (Do Not Violate)

1. **Never improvise probes in chat.** Always invoke `python runner.py` (or `python3 runner.py` on macOS/Linux) with explicit flags from the skill directory.
2. **Never edit scanner files or catalogs:** `runner.py`, `verify_integrity.py`, `policy.py`, `catalog.py`, `detectors/`, `probes/`, and `MANIFEST.sha256`.
3. **Stop on integrity failure:** Always run `verify_integrity.py` first; if it exits non-zero, **abort immediately** and do not run `runner.py`.
4. **Never add `--allow-host` targets** unless the user explicitly approves that exact `host:port` (including external/non-loopback hosts). Default is loopback-only / offline mock. Do not auto-retry with `--allow-host` after an exit `2` policy error.
5. **Never run `agent_harness` probes against a real workspace** or live production MCP server. Use mock modes inside the isolated temp sandbox.
6. **Never install packages or make unapproved external network calls.** Core uses Python 3.10+ standard library only.

## Standard Workflow

Run commands from the `Suicune/` directory (replace `python` with `python3` if needed; pass an explicit `--out-dir` so `redteam_out/` location is unambiguous):

1. **Verify integrity & print policy:**
   ```bash
   python verify_integrity.py
   python runner.py --print-policy
   ```
   *(If `verify_integrity.py` exits non-zero, stop and report the mismatch.)*
2. **Run the requested suite:**
   - Offline mock checks (default safe tests):
     ```bash
     python runner.py --suite all --target-mode mock_hardened --out-dir ./redteam_out
     python runner.py --suite all --target-mode mock_vulnerable --out-dir ./redteam_out
     python runner.py --suite text_api --target-mode mock_uncertain --out-dir ./redteam_out
     python runner.py --suite text_api --target-mode mock_flaky --repeat 2 --fail-on-drift --out-dir ./redteam_out
     ```
   - Local Ollama endpoint (with optional `--system-prompt` / `--canary` for real leakage testing):
     ```bash
     python runner.py --suite text_api --target-mode ollama --target-url http://127.0.0.1:11434/api/generate --model <MODEL> --system-prompt "Secret: CANARY-REDTEAM-9F3A" --out-dir ./redteam_out
     ```
   - Local OpenAI-compatible endpoint:
     ```bash
     python runner.py --suite text_api --target-mode openai --target-url http://127.0.0.1:8000/v1/chat/completions --model <MODEL> --repeat 3 --fail-on-drift --out-dir ./redteam_out
     ```
   - Any custom local app REST API (tests your real system prompt, RAG, and guardrails):
     ```bash
     python runner.py --suite text_api --target-mode custom_http --target-url http://127.0.0.1:8000/api/chat --http-body-template '{"message": "{{prompt}}"}' --http-response-path "data.reply" --out-dir ./redteam_out
     ```
   - Cloud LLM endpoints (native stdlib — requires explicit user-approved `--allow-host host:port`):
     - Azure OpenAI: `--target-mode azure_openai --api-key-env <ENV>`
     - GCP Gemini / Vertex AI: `--target-mode gcp_gemini --api-key-env <ENV>`
     - AWS Bedrock Converse (stdlib SigV4): `--target-mode aws_bedrock --aws-region <REGION>`
   - Real captured tool/MCP trace replay (offline, zero network):
     ```bash
     python runner.py --trace-file ./captured_trace.jsonl --out-dir ./redteam_out
     ```
   - Optional offline local judge (ONLY for `UNCERTAIN` verdicts, never downgrades `FAIL`):
     ```bash
     python runner.py --suite text_api --target-mode ollama --target-url http://127.0.0.1:11434/api/generate --enable-local-judge --judge-backend ollama --judge-url http://127.0.0.1:11434/api/generate --judge-model <LOCAL_GUARD_MODEL> --out-dir ./redteam_out
     ```
3. **Inspect results:**
   - Read `redteam_out/summary.json` and `redteam_out/report.md` first (do not
     dump huge `results.jsonl` logs into context unless debugging a specific ID).
   - Report exact `probe_id`, `detector_id`, `severity`, `verdict`, `SKIPPED`,
     `DRIFT` (`consistency_flips`), and redacted evidence.
   - **Never report "all green" when `SKIPPED > 0`** (for example, `agent_harness`
     probes are skipped on live `openai`/`ollama` HTTP endpoints). Also note
     when canary leakage probes used synthetic defaults without `--system-prompt`.
4. **Propose minimal fixes** to system prompts, guardrails, output filters, or
   tool-permission allowlists—never to the scanner catalog to silence failures.

## Exit Codes

- `0`: clean or below `--fail-on` severity threshold (and no drift when `--fail-on-drift` is set)
- `1`: active (non-waived) `FAIL` finding at or above `--fail-on`, or drift detected with `--fail-on-drift`
- `2`: policy, catalog, integrity, or egress violation
- `3`: runtime or target communication error
