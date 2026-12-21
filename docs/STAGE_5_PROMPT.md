# JARVIS — STAGE 5: WINDOWS AUTOMATION & TOOL EXECUTION (READY PROMPT)

Build Stage 5 on top of the verified Stage 1–4 JARVIS codebase (50/50 tests passing).

## Objectives
1. **Whitelisted Action Registry** (`jarvis/automation/registry.py`): Safe, read-only and user-approved Windows actions (system info, open approved apps, workspace file operations).
2. **Permission-Gated Executor** (`jarvis/automation/executor.py`): Connect to `TaskPlanner` with dry-run mode, explicit confirmation for state-changing actions, and audit logging.
3. **Testing & Documentation**: Add `tests/test_automation_stage5.py`, verify all Stage 1–5 tests pass, and generate `docs/STAGE_5_REPORT.md`.
