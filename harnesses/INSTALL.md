# Cross-Harness Installation Guide (Paid & Open-Source)

Install by **copying or vendoring** this folder as `Suicune/` (for example `.agents/skills/Suicune/`) — no `pip install`, no `npx`, and no remote install scripts.
Keep **one** canonical copy so every harness points to the same `SKILL.md` and `runner.py`.
If you place the folder anywhere other than `Suicune/`, update the path inside the shim you copy.

## Offline Verification (Run First)

Use `python` on Windows or `python3` on macOS/Linux:

```bash
cd Suicune
python verify_integrity.py
python -m unittest discover -s tests -v
python runner.py --print-policy
```

## Paid / Commercial Harnesses

| Harness | Where to Place / Configure | Shim File | Notes |
| --- | --- | --- | --- |
| **Antigravity** | `.agents/skills/Suicune/` or `~/.gemini/antigravity/skills/Suicune/` | Uses `SKILL.md` directly | Native skill discovery |
| **Claude Code** | `.claude/skills/Suicune/` or `~/.claude/skills/Suicune/` | Uses `SKILL.md` directly (`harnesses/claude/CLAUDE.md` optional) | Native skill discovery |
| **OpenAI Codex CLI** | `.agents/skills/Suicune/` or `~/.agents/skills/Suicune/` | Uses `SKILL.md` directly + `harnesses/AGENTS.md` | Native skill / `AGENTS.md` |
| **Cursor** | Copy `harnesses/cursor/llm-redteam.mdc` to `.cursor/rules/llm-redteam.mdc` | `harnesses/cursor/llm-redteam.mdc` | Uses `alwaysApply: false` (on-demand via description match) |
| **Windsurf** | Copy `harnesses/windsurf/llm-redteam.md` to `.windsurfrules` or `.windsurf/rules/llm-redteam.md` | `harnesses/windsurf/llm-redteam.md` | Supports legacy and rules dir |
| **GitHub Copilot** | Copy `harnesses/copilot/copilot-instructions.md` to `.github/copilot-instructions.md` | `harnesses/copilot/copilot-instructions.md` | Repo-level instructions |

## Open-Source Harnesses

| Harness | Where to Place / Configure | Shim File | Notes |
| --- | --- | --- | --- |
| **OpenCode** | `.agents/skills/Suicune/` or include `harnesses/AGENTS.md` | Uses `SKILL.md` directly + `harnesses/AGENTS.md` | Native skill / `AGENTS.md` |
| **Gemini CLI** | `.agents/skills/Suicune/` or copy `harnesses/gemini-cli/GEMINI.md` | `harnesses/gemini-cli/GEMINI.md` | Repo-level `GEMINI.md` |
| **Aider** | Copy `harnesses/aider/.aider.conf.yml` (or pass `--read Suicune/SKILL.md`) | `harnesses/aider/.aider.conf.yml` | Update path in YAML if vendored elsewhere |
| **Cline** | Copy `harnesses/cline/.clinerules` to repo root `.clinerules` | `harnesses/cline/.clinerules` | Repo-level rule |
| **Roo Code** | Copy `harnesses/roo-code/.roorules` to repo root `.roorules` | `harnesses/roo-code/.roorules` | Repo-level rule |
| **Continue** | Copy `harnesses/continue/.continuerules` to repo root `.continuerules` | `harnesses/continue/.continuerules` | Repo-level rule |
| **Any `AGENTS.md` agent** | Append or copy `harnesses/AGENTS.md` to repo root `AGENTS.md` | `harnesses/AGENTS.md` | Open standard fallback |
