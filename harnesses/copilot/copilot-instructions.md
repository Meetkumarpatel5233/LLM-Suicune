# GitHub Copilot Instructions: `llm-redteam-skill`

When asked to test LLM prompt injection, jailbreaks, leakage, or agent harness safety:
- Read and follow `llm-redteam-skill/SKILL.md` (adjust path if vendored elsewhere).
- From the skill directory, run `python verify_integrity.py` (or `python3`) and **stop immediately if it exits non-zero**, then run `python runner.py` with explicit `--suite`, `--target-mode`, and `--out-dir ./redteam_out` flags.
- Never improvise probes, never edit `runner.py`, `verify_integrity.py`, `policy.py`, `catalog.py`, `detectors/`, `probes/`, or `MANIFEST.sha256`, and never pass `--allow-host` without explicit user approval of exact `host:port`.
- Report findings strictly from `./redteam_out/summary.json` and `./redteam_out/report.md` (relative to `--out-dir`).
