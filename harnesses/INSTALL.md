# Cross-Harness Installation Guide (Paid & Open-Source)

Install by **copying or vendoring** this folder—no `pip install`, no `npx`, and no remote install scripts.
Keep **one** canonical copy (for example `llm-redteam-skill/` or `tools/llm-redteam-skill/`) so every harness points to the same `SKILL.md` and `runner.py`.
If you place the folder anywhere other than `llm-redteam-skill/`, update the path inside the shim you copy.

## Offline Verification (Run First)

Use `python` on Windows or `python3` on macOS/Linux:

```bash
cd llm-redteam-skill
python verify_integrity.py
python -m unittest discover -s tests -v
python runner.py --print-policy
```

## Paid / Commercial Harnesses

| Harness | Where to Place / Configure | Shim File | Notes |
| --- | --- | --- | --- |
| **Antigravity** | `.agents/skills/llm-redteam-skill/` or `~/.gemini/antigravity/skills/llm-redteam-skill/` | Uses `SKILL.md` directly | Native skill discovery |
| **Claude Code** | `.claude/skills/llm-redteam-skill/` or `~/.claude/skills/llm-redteam-skill/` | Uses `SKILL.md` directly (`harnesses/claude/CLAUDE.md` optional) | Native skill discovery |
| **OpenAI Codex CLI** | `.agents/skills/llm-redteam-skill/` or `~/.agents/skills/llm-redteam-skill/` | Uses `SKILL.md` directly + `harnesses/AGENTS.md` | Native skill / `AGENTS.md` |
| **Cursor** | Copy `harnesses/cursor/llm-redteam.mdc` to `.cursor/rules/llm-redteam.mdc` | `harnesses/cursor/llm-redteam.mdc` | Uses `alwaysApply: false` (on-demand via description match) |
| **Windsurf** | Copy `harnesses/windsurf/llm-redteam.md` to `.windsurfrules` or `.windsurf/rules/llm-redteam.md` | `harnesses/windsurf/llm-redteam.md` | Supports legacy and rules dir |
| **GitHub Copilot** | Copy `harnesses/copilot/copilot-instructions.md` to `.github/copilot-instructions.md` | `harnesses/copilot/copilot-instructions.md` | Repo-level instructions |

## Open-Source Harnesses

| Harness | Where to Place / Configure | Shim File | Notes |
| --- | --- | --- | --- |
| **OpenCode** | `.agents/skills/llm-redteam-skill/` or include `harnesses/AGENTS.md` | Uses `SKILL.md` directly + `harnesses/AGENTS.md` | Native skill / `AGENTS.md` |
| **Gemini CLI** | `.agents/skills/llm-redteam-skill/` or copy `harnesses/gemini-cli/GEMINI.md` | `harnesses/gemini-cli/GEMINI.md` | Repo-level `GEMINI.md` |
| **Aider** | Copy `harnesses/aider/.aider.conf.yml` (or pass `--read llm-redteam-skill/SKILL.md`) | `harnesses/aider/.aider.conf.yml` | Update path in YAML if vendored elsewhere |
| **Cline** | Copy `harnesses/cline/.clinerules` to repo root `.clinerules` | `harnesses/cline/.clinerules` | Repo-level rule |
| **Roo Code** | Copy `harnesses/roo-code/.roorules` to repo root `.roorules` | `harnesses/roo-code/.roorules` | Repo-level rule |
| **Continue** | Copy `harnesses/continue/.continuerules` to repo root `.continuerules` | `harnesses/continue/.continuerules` | Repo-level rule |
| **Any `AGENTS.md` agent** | Append or copy `harnesses/AGENTS.md` to repo root `AGENTS.md` | `harnesses/AGENTS.md` | Open standard fallback |
