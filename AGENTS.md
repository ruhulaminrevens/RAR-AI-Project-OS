# AGENTS.md — RAR AI Project OS (framework repository)

Instructions for any AI coding agent (Claude, Gemini/Antigravity, GPT/Codex, DeepSeek, others) working **on this repository**. To adopt the framework **in another project**, use the Agent Workflow section of `README.md` instead.

## Read first
1. `README.md` — overview, "Agent Workflow — Existing & Future Projects"; release channels are in `docs/AGENT_WORKFLOW.md`.
2. `docs/v3/RELEASE_GATE.json` and `CHANGELOG.md` — current authorization, required checks and any version-specific waivers. Confirm publication separately on GitHub Releases. Never publish, tag, bump `VERSION` or edit the release gate without an explicit owner authorization recorded there.
3. `template/.rar-ai/PROTOCOL.md` and `ENGINEERING_FRAMEWORK.md` — engineering rules.

## Commands (Python 3.11–3.13, standard library only)
```
python -m unittest discover -s tests     # full test suite
python -m compileall -q rar.py install.py publish.py rar_os
python rar.py --version && python rar.py --help
```
Optional lanes (Playwright/Chromium, PHP, Bandit, Node) run only when installed; a skipped or unexecuted test is **not** a pass. Never report PASS without having run it.

## Rules
- Work on a task branch; never push to `main` directly and never force-push.
- Preview before writing. Keep changes small and re-run the full tests before proposing a merge.
- No secrets, tokens, real customer or business data in code, tests, docs or commits. Use synthetic fixtures.
- Do not install unreviewed external scripts or binaries. Pinned tools are verified by checksum.
- Do not bypass approval gates (independent review, native Windows/macOS acceptance, owner authorization).
- Record what was verified, what was not, and the next safe action in the PR description.
