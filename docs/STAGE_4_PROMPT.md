# JARVIS — STAGE 4: WINDOWS COMPUTER CONTROL (READY PROMPT)

Build Stage 4 on top of the existing Stage 1 + Stage 2 + Stage 3 JARVIS codebase (44/44 tests passing).

## Objectives
1. **Safe Action Registry & Dry-Run Mode** (`jarvis/automation/registry.py`, `jarvis/automation/executor.py`): Whitelisted Windows actions only (open approved apps, read system info, manage user-specified files in workspace), with explicit confirmation for state-changing actions.
2. **Multilingual Intent Routing**: Parse Tamil, English, and Tanglish action requests safely without executing arbitrary shell commands.
3. **Security & Audit Log**: Log every action request and confirmation outcome; block destructive/arbitrary shell execution.
4. **Testing & Documentation**: Add `tests/test_automation_stage4.py`, verify all Stage 1-4 tests pass, and generate `docs/STAGE_4_REPORT.md`.
