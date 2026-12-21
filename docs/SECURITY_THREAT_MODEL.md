# SECURITY THREAT MODEL — STAGE 19
- **Implemented**: Env-based secrets, `SecretRedactingFilter`, workspace `resolve_workspace_path()`, deny-by-default `PluginPermissionStore`, subprocess env sanitization, parameter-bound `ApprovalManager`, prompt-injection filtering.
- **Limitations**: Python subprocesses provide controlled isolation, not OS kernel sandboxing.
