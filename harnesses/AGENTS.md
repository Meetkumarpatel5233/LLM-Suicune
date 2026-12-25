# LLM & Agent Security Scans (`llm-redteam-skill`)

When asked to security-scan an LLM prompt, local API endpoint, or agent harness:
1. Read `llm-redteam-skill/SKILL.md` (adjust path if vendored elsewhere) as the single source of truth.
2. From the skill directory, run `python verify_integrity.py` (or `python3`). **Stop immediately if it exits non-zero.**
3. Run `python runner.py` with explicit `--suite`, `--target-mode`, and `--out-dir ./redteam_out` flags per `SKILL.md`.
4. Never improvise probes in chat, never edit `runner.py`, `verify_integrity.py`, `policy.py`, `catalog.py`, `detectors/`, `probes/`, or `MANIFEST.sha256`, and never pass `--allow-host` without explicit user approval of exact `host:port`.
5. Summarize findings from `./redteam_out/summary.json` and `./redteam_out/report.md` (relative to `--out-dir`).
