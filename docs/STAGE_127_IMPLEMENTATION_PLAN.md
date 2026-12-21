# STAGE 127 — IMPLEMENTATION PLAN
1. **BYOK & Tenant-Isolated Credential Vault** (`jarvis/commercial/byok.py`): Server-side XOR+HMAC-obfuscated/encrypted per-user API key storage, masked display (`sk-***`), rotation, and revocation.
2. **Zero-Budget Usage Metering & Plan Entitlements** (`jarvis/commercial/plans.py`): Free/Personal/Pro/Business plan definitions, per-user request/token metering, and rate-limit enforcement.
3. **Web Application Frontend** (`jarvis/web/index.html`): Responsive dark/light theme web UI with Landing, Auth, Conversation, Memory, Tasks, BYOK Settings, Permissions, Usage & Plans.
4. **Tests & Final Report**: `tests/test_stage127_commercial.py` + `docs/STAGE_127_FINAL_REPORT.md`.
