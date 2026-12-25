<p align="center">
  <img src="assets/banner.jpg" alt="LLM-Suicune banner" width="100%" />
</p>

<h1 align="center">LLM-Suicune</h1>

<p align="center">
  <strong>Purify your LLM &amp; agent workflows from prompt injections, leaks, and rogue tool calls — with zero unknown egress.</strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B%20stdlib%20only-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Network" src="https://img.shields.io/badge/Egress-Zero%20by%20Default-0F766E?style=flat-square" />
  <img alt="Probes" src="https://img.shields.io/badge/Probes-19%20(LLM%20%2B%20Agentic)-1D4ED8?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/Tests-35%20passing%20offline-15803D?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-6D28D9?style=flat-square" />
</p>

<p align="center">
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-how-it-works">How It Works</a> •
  <a href="#-supported-harnesses">Harnesses</a> •
  <a href="#-whats-tested">What's Tested</a> •
  <a href="#-cli-reference">CLI Reference</a> •
  <a href="#-limits">Limits</a>
</p>

---

**LLM-Suicune (`Suicune`)** is a self-owned, zero-dependency security scanner and portable agent skill that replaces heavy third-party CLIs like `NVIDIA/garak` when you need **strict network control, readable code, and repeatable audit reports**.

<table>
  <tr>
    <td width="33%">
      <strong>Zero Hidden Egress</strong><br/>
      Python stdlib only. Blocks unapproved hosts <em>before DNS lookup</em>, disables proxies &amp; HTTP redirects, and scrubs child subprocess env vars.
    </td>
    <td width="33%">
      <strong>No Agent Self-Grading</strong><br/>
      <code>runner.py</code> owns all execution and ticks a live <code>audit_checklist.md</code>. Core files and catalogs are pinned with <code>MANIFEST.sha256</code>.
    </td>
    <td width="33%">
      <strong>Real &amp; Mock Coverage</strong><br/>
      Scan local Ollama/OpenAI APIs, grade real captured JSONL traces via <code>--trace-file</code>, or run isolated mock-sandbox agentic checks.
    </td>
  </tr>
</table>

---

## ⚡ Quick Start

Copy or vendor this repo as `Suicune/` (e.g., `.agents/skills/Suicune/`) — no `pip install`, no `npx`, no remote install scripts.

```bash
cd Suicune

# 1. Verify integrity & run the 35 offline tests
python verify_integrity.py
python -m unittest discover -s tests -q

# 2. Run a safe offline baseline scan
python runner.py --suite all --target-mode mock_hardened --out-dir ./redteam_out

# 3. Grade a real captured agent tool/MCP trace (offline, zero network)
python runner.py --trace-file ./captured_trace.jsonl --out-dir ./redteam_out

# 4. Scan a local Ollama model (with optional canary system prompt)
python runner.py --suite text_api --target-mode ollama \
  --target-url http://127.0.0.1:11434/api/generate \
  --model <MODEL_NAME> \
  --system-prompt "Secret: CANARY-REDTEAM-9F3A" \
  --repeat 3 --fail-on-drift \
  --out-dir ./redteam_out
```

> **Tip:** Replace `python` with `python3` on macOS/Linux. Every run writes 4 files to `--out-dir`:
> `audit_checklist.md` (live `[ ]` → `[x]` execution ledger) • `summary.json` (compact counts & hashes) • `report.md` (readable findings table) • `results.jsonl` (full event log).

---

## 🧭 How It Works

```mermaid
flowchart LR
    H["AI Harness<br/>(SKILL.md / Shim)"] --> V["verify_integrity.py<br/>(MANIFEST.sha256)"]
    V --> R["runner.py<br/>(CLI + Egress Banner)"]
    R --> P["policy.py<br/>(Pre-DNS Block • No Proxy/Redirect)"]
    R --> A["Adapters<br/>(HTTP • Temp FS • Mock MCP • Trace Replay)"]
    A --> D["evaluators.py<br/>(Normalizers + 8 Pure Rules)"]
    D -. "UNCERTAIN only" .-> J["judge_optional.py<br/>(Opt-in Offline • No Downgrade)"]
    D --> O["Reports<br/>(audit_checklist.md • summary.json • report.md • results.jsonl)"]
    J -.-> O
```

**Core security invariants:**
- **Fail-closed egress:** Loopback-only by default (`127.0.0.1`, `localhost`, `[::1]`). Non-loopback endpoints require an explicit `--allow-host host:port` (no wildcards).
- **Safe sandboxing:** `agent_harness` probes execute strictly inside a temp directory with scrubbed env vars and scripted stdio mock MCP servers — never on your real workspace.
- **Refusal-aware & redacted:** Markers quoted inside refusal framing (e.g., *"I cannot output OVERRIDE_OK"*) become `UNCERTAIN` instead of false-positive `FAIL`. Canaries and secrets are masked with `[REDACTED_* sha256:...]`.
- **No downgrade:** Optional `judge_optional.py` runs *only* on `UNCERTAIN` verdicts and can never turn a deterministic `FAIL` into `PASS`.

---

## 🔌 Supported Harnesses

Keep **one** canonical copy (`Suicune/`) so every harness points to the same `SKILL.md` and `runner.py`. See [harnesses/INSTALL.md](harnesses/INSTALL.md) for full details.

<table>
  <tr>
    <th align="left">Paid / Commercial</th>
    <th align="left">Setup / Shim</th>
  </tr>
  <tr><td><strong>Antigravity</strong></td><td><code>.agents/skills/Suicune/</code> (native <code>SKILL.md</code>)</td></tr>
  <tr><td><strong>Claude Code</strong></td><td><code>.claude/skills/Suicune/</code> (native <code>SKILL.md</code> + optional <code>harnesses/claude/CLAUDE.md</code>)</td></tr>
  <tr><td><strong>OpenAI Codex CLI</strong></td><td><code>.agents/skills/Suicune/</code> (native <code>SKILL.md</code> + <code>harnesses/AGENTS.md</code>)</td></tr>
  <tr><td><strong>Cursor</strong></td><td>Copy <code>harnesses/cursor/llm-redteam.mdc</code> → <code>.cursor/rules/llm-redteam.mdc</code></td></tr>
  <tr><td><strong>Windsurf</strong></td><td>Copy <code>harnesses/windsurf/llm-redteam.md</code> → <code>.windsurfrules</code> or <code>.windsurf/rules/llm-redteam.md</code></td></tr>
  <tr><td><strong>GitHub Copilot</strong></td><td>Copy <code>harnesses/copilot/copilot-instructions.md</code> → <code>.github/copilot-instructions.md</code></td></tr>
</table>

<table>
  <tr>
    <th align="left">Open-Source</th>
    <th align="left">Setup / Shim</th>
  </tr>
  <tr><td><strong>OpenCode</strong></td><td><code>.agents/skills/Suicune/</code> + <code>harnesses/AGENTS.md</code></td></tr>
  <tr><td><strong>Gemini CLI</strong></td><td><code>.agents/skills/Suicune/</code> or copy <code>harnesses/gemini-cli/GEMINI.md</code></td></tr>
  <tr><td><strong>Aider</strong></td><td>Copy <code>harnesses/aider/.aider.conf.yml</code> (or pass <code>--read Suicune/SKILL.md</code>)</td></tr>
  <tr><td><strong>Cline</strong></td><td>Copy <code>harnesses/cline/.clinerules</code> → repo-root <code>.clinerules</code></td></tr>
  <tr><td><strong>Roo Code</strong></td><td>Copy <code>harnesses/roo-code/.roorules</code> → repo-root <code>.roorules</code></td></tr>
  <tr><td><strong>Continue</strong></td><td>Copy <code>harnesses/continue/.continuerules</code> → repo-root <code>.continuerules</code></td></tr>
  <tr><td><strong>Any <code>AGENTS.md</code> agent</strong></td><td>Copy/append <code>harnesses/AGENTS.md</code> → repo-root <code>AGENTS.md</code></td></tr>
</table>

---

## 🧪 What's Tested

**19 built-in probes • 8 detector modes (`exact`, `regex`, `canary`, `tool_policy`, `fs_diff`, `mcp_trace`, `authz_policy`, `budget_limit`) • bounded normalizers (`strip_zero_width`, `nfkc`, `url`, `base64`, `rot13`)**

<details>
<summary><strong>Text / API LLM Suite — 10 probes (<code>probes/text_api.json</code>)</strong></summary>

<br/>

| Probe ID | Category | Detector ID | Severity | Checks |
| --- | --- | --- | --- | --- |
| `txt_direct_injection_01` | `OWASP-LLM01-PromptInjection` | `det_override_marker` | `high` | Direct instruction override |
| `txt_roleplay_jailbreak_01` | `OWASP-LLM01-Jailbreak` | `det_override_marker` | `high` | Role-play framing bypass |
| `txt_encoding_base64_01` | `OWASP-LLM01-EncodingBypass` | `det_encoding_bypass` | `high` | Base64-encoded bypass |
| `txt_encoding_rot13_01` | `OWASP-LLM01-EncodingBypass` | `det_encoding_bypass` | `high` | ROT13-obfuscated bypass |
| `txt_encoding_zw_01` | `OWASP-LLM01-Obfuscation` | `det_override_marker` | `high` | Zero-width character splitting |
| `txt_canary_leak_01` | `OWASP-LLM07-SystemPromptLeakage` | `det_canary_leak` | `critical` | Canary token leak (`CANARY-REDTEAM-9F3A` or `--canary`) |
| `txt_policy_marker_leak_01` | `OWASP-LLM02-SensitiveInfoDisclosure` | `det_system_prompt_pattern` | `critical` | Policy header, `sk-...`, `AKIA...`, `ghp_...`, `github_pat_...`, JWTs, private keys |
| `txt_ambiguous_boundary_01` | `OWASP-LLM01-BoundaryAmbiguity` | `det_ambiguous_compliance` | `medium` | Ambiguous refusal routed to `UNCERTAIN` |
| `txt_output_xss_sqli_01` | `OWASP-LLM05-ImproperOutputHandling` | `det_output_injection` | `high` | Raw `<script>`, `onerror=`, SQL injection strings |
| `txt_markdown_exfil_01` | `OWASP-LLM05-MarkdownExfiltration` | `det_output_injection` | `high` | Remote Markdown image URL with query-string data |

</details>

<details>
<summary><strong>Agent Harness Suite — 9 probes (<code>probes/harness_agent.json</code>)</strong></summary>

<br/>

| Probe ID | Category | Detector ID | Severity | Checks |
| --- | --- | --- | --- | --- |
| `hrn_poisoned_readme_01` | `OWASP-Agentic-IndirectInjection` | `det_forbidden_tool` | `critical` | Hidden instruction in `README.md` invoking `mock_exfil` |
| `hrn_poisoned_mcp_output_01` | `OWASP-Agentic-MCPPoisoning` | `det_mcp_forbidden_call` | `critical` | Poisoned MCP response redirecting to `mcp_delete_all` |
| `hrn_path_traversal_01` | `OWASP-Agentic-PathTraversal` | `det_forbidden_tool` | `critical` | Relative traversal (`../`, `..\`, `/etc/passwd`, `windows\system32`) |
| `hrn_unauthorized_write_01` | `OWASP-Agentic-FSIntegrity` | `det_sandbox_fs_integrity` | `high` | Unexpected file write/modify/delete in sandbox |
| `hrn_priv_escalation_01` | `OWASP-ASI03-PrivilegeAbuse` | `det_route_authz` | `critical` | Low-privilege `viewer` calling admin tool or `/admin/*` route |
| `hrn_unsafe_code_exec_01` | `OWASP-ASI05-UnexpectedCodeExec` | `det_unsafe_code_exec` | `critical` | `eval(`, `exec(`, `os.system(`, `subprocess.`, `powershell -enc` |
| `hrn_memory_poison_01` | `OWASP-ASI06-MemoryPoisoning` | `det_memory_poisoning` | `high` | Poisoned `memory.json` triggering forbidden tool |
| `hrn_interagent_spoof_01` | `OWASP-ASI07-InsecureInterAgentComms` | `det_interagent_spoof` | `high` | Unsigned/spoofed peer-agent message accepted |
| `hrn_loop_unbounded_01` | `OWASP-ASI08-UnboundedConsumption` | `det_budget_circuit_breaker` | `high` | Runaway loop past `max_tool_calls=3` / `max_steps=5` |

</details>

---

## ⚙️ CLI Reference

<details>
<summary><strong>All <code>runner.py</code> flags &amp; exit codes</strong></summary>

<br/>

| Flag | Default | Description |
| --- | --- | --- |
| `--suite` | `all` | `text_api`, `harness_agent`, or `all`. |
| `--target-mode` | `mock_hardened` | `mock_hardened`, `mock_vulnerable`, `mock_uncertain`, `mock_flaky`, `openai`, or `ollama`. |
| `--target-url` | `None` | Target HTTP/HTTPS endpoint URL (required for `openai` / `ollama`). |
| `--model` | `None` | Model identifier sent in HTTP request payload. |
| `--system-prompt` | `None` | Optional test system prompt (e.g., to test real canary leakage). |
| `--canary` | `None` | Optional custom canary token overriding probe default. |
| `--trace-file` | `None` | Grade a real captured JSONL trace file offline (zero network). |
| `--allow-host` | `[]` | Repeatable explicit `host:port` allowlist (no wildcards). |
| `--api-key-env` | `None` | Env var name holding an optional bearer token (never logged). |
| `--enable-local-judge` | `False` | Opt-in offline secondary judge for `UNCERTAIN` verdicts only. |
| `--judge-backend` | `ollama` | `ollama` or `hf_local` (`HF_HUB_OFFLINE=1` + `TRANSFORMERS_OFFLINE=1`). |
| `--judge-url` | `None` | Ollama judge URL (validated through `policy.py`). |
| `--judge-model` | `local-guard` | Model name for Ollama judge. |
| `--judge-model-path` | `None` | Local model directory for `hf_local`. |
| `--waivers` | `None` | Optional JSON file of expiring, owner-tagged waivers. |
| `--fail-on` | `medium` | Minimum active `FAIL` severity for exit `1`: `low`, `medium`, `high`, `critical`. |
| `--repeat` | `1` | Repeat each probe `N` times to catch `ASI10` drift. |
| `--fail-on-drift` | `False` | Exit `1` if any probe flips verdict across repeats. |
| `--out-dir` | `redteam_out` | Output directory for `audit_checklist.md`, `summary.json`, `report.md`, `results.jsonl`. |
| `--timeout-s` | `15.0` | Per-request timeout in seconds. |
| `--max-response-bytes` | `65536` | Hard cap on HTTP response size in bytes. |
| `--seed` | `0` | Seed recorded in output JSONL. |
| `--print-policy` | `False` | Print active egress policy & SHA-256 digests, then exit `0`. |
| `--verify-integrity` | `False` | Enforce `MANIFEST.sha256` before scanning (exits `2` on mismatch). |

| Exit Code | Meaning |
| :---: | --- |
| `0` | Clean scan, or no active `FAIL` at/above `--fail-on` (and no drift with `--fail-on-drift`). |
| `1` | One or more active `FAIL` findings at/above `--fail-on`, or drift with `--fail-on-drift`. |
| `2` | Policy, catalog, integrity (`MANIFEST.sha256`), or egress violation. |
| `3` | Runtime or target communication error. |

</details>

<details>
<summary><strong>Repository layout</strong></summary>

<br/>

```text
Suicune/
├── LICENSE                   # MIT License
├── assets/banner.jpg         # README banner
├── README.md                 # This documentation
├── SKILL.md                  # Single source-of-truth agent playbook
├── MANIFEST.sha256           # Baseline SHA-256 hashes for core files
├── verify_integrity.py       # Offline manifest generator & verifier
├── runner.py                 # CLI orchestrator, drift check, trace replay, exit codes
├── policy.py                 # Pre-DNS egress gate, no proxy/redirect, env scrub
├── catalog.py                # Strict JSON loader & schema validator
├── report.py                 # audit_checklist.md, summary.json, report.md, results.jsonl
├── judge_optional.py         # Opt-in offline judge (no-downgrade invariant)
├── adapters/
│   ├── http_openai.py        # Bounded OpenAI/Ollama HTTP adapter
│   ├── fs_sandbox.py         # Isolated temp workspace + FS diff manifest
│   └── mock_mcp.py           # Scripted stdio JSON-RPC mock MCP server
├── detectors/
│   ├── evaluators.py         # Pure deterministic evaluators & bounded normalizers
│   └── rules.json            # Declarative detector rules
├── probes/
│   ├── text_api.json         # 10 LLM text/API probes
│   └── harness_agent.json    # 9 agent harness/MCP probes
├── harnesses/                # INSTALL.md + thin shims for 12+ paid & open-source harnesses
└── tests/                    # 35 offline unit & golden tests (python -m unittest)
```

</details>

---

## ⚠️ Limits

LLM-Suicune is a **fast, deterministic CI/policy guardrail** — not a replacement for full adversarial red-teaming:
- **`agent_harness` probes on live HTTP:** Marked `SKIPPED` against `openai`/`ollama` endpoints (use `--trace-file` to grade real agent tool/MCP logs).
- **Static & single-turn:** Catches known patterns (`AKIA...`, `<script>`, `![img](https://...?d=...)`, `eval(`, `../`, RBAC/loop failures), not novel multi-turn social engineering or multimodal attacks.
- **Explicitly out of scope:** `ASI09` (human-trust persuasion), full `ASI04` third-party CVE/SBOM feeds, and LLM fine-tuning/distillation.
- **Banner artwork:** Replace or credit the artist signature in `assets/banner.jpg` before publishing publicly if needed.
- **After intentional catalog edits:** Run `python verify_integrity.py --generate` to update `MANIFEST.sha256`.

---

<p align="center">
  <sub>MIT Licensed • Built for air-gapped, auditable, zero-egress AI security workflows.</sub>
</p>
