# AI RUNTIME ARCHITECTURE
- `ModelRouter` selects healthy providers with circuit-breaker protection and strict offline guards (never routes to `cloud` when `offline=True`).
