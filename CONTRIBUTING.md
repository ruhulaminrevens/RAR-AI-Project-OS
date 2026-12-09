# Contributing to RAR AI Project OS

Thank you for contributing to RAR AI Project OS. This repository is a **Python standard-library-only** (Python 3.11–3.13) local engineering workflow framework.

## Core Principles

1. **Zero core dependencies:** `rar.py`, `install.py`, `publish.py`, and `rar_os/` must run on Python 3.11–3.13 standard library only. Optional tools (Playwright/Chromium, Bandit, Node.js, PHP, Impeccable binary) remain strictly opt-in.
2. **Task branch workflow:** Never push directly to `main` and never force-push shared history. Use a named branch (e.g., `ai/<topic>` or `fix/<topic>`).
3. **Fail closed & honest reporting:** A skipped or unexecuted check is `NOT_RUN`, never `PASS`. Never fabricate test outputs, visual reviews, or release approvals.
4. **Synthetic fixtures only:** Never commit real customer data, private business names, secrets, tokens, or production dumps in code, tests, docs, or screenshots.
5. **Mirror parity:** Skill files under `template/.agents/skills/*/SKILL.md` and `template/.claude/skills/*/SKILL.md` must remain byte-identical.

## Local Verification Commands

```bash
# 1. Bytecode compile check
python3 -m compileall -q rar.py install.py publish.py rar_os tests template/.rar-ai/impeccable_qa.py

# 2. Full unit test suite
python3 -m unittest discover -s tests -v

# 3. Optional Playwright Chromium visual/UI suite (when playwright==1.65.3 is installed)
RAR_BROWSER_SMOKE=1 python3 -m unittest discover -s tests -v

# 4. Optional Bandit 1.9.4 SAST review (in an isolated venv)
python3 -m unittest tests/test_phase3_audit.py -v
python3 -m rar_os.services.release_security_review

# 5. Reproducible source candidate verification
python3 -m rar_os.services.release_candidate --out /tmp/rar-candidate-check
```

## UI & Design Changes

For changes to the Engineering Command Center or visual templates, apply `CRAFT-01`–`CRAFT-07` in [`template/.rar-ai/DESIGN_GUIDE.md`](template/.rar-ai/DESIGN_GUIDE.md) §7, verify WCAG AA contrast (`>= 4.5:1`) in light and dark themes, preserve `prefers-reduced-motion` and PulsoIcon behavior, and verify zero horizontal overflow at desktop (`1280px`) and mobile (`390px`) viewports.

## Release Governance

`VERSION` bumps, release gate changes (`docs/v3/RELEASE_GATE.json`), and release publications require explicit repository owner authorization, recorded in the release gate. Independent human review is expected; if the owner waives it, the waiver must be recorded there (as for v3.0.0).
