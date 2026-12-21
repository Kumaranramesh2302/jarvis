# JARVIS — STAGE 3: PERSISTENT MEMORY & PERSONALIZATION (READY PROMPT)

Build Stage 3 on top of the existing Stage 1 + Stage 2 JARVIS codebase without breaking any of the 38 passing tests.

## Objectives
1. **Persistent Memory Store** (`jarvis/memory/persistent_store.py`): SQLite-backed local storage (`data/jarvis_memory.db`, gitignored) for user preferences, facts, and conversation summaries.
2. **Memory Retrieval & Context Injection**: Automatically retrieve relevant user facts/preferences and inject them into `ConversationManager` without bloating the prompt.
3. **Privacy Controls**: `/forget`, `/memory list`, `/memory clear`, and explicit opt-out for sensitive inputs.
4. **Testing & Documentation**: Add automated tests in `tests/test_memory_stage3.py`, verify all Stage 1 + 2 + 3 tests pass, and generate `docs/STAGE_3_REPORT.md`.
