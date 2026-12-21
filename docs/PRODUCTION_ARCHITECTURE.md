# PRODUCTION ARCHITECTURE — PROJECT JARVIS
- **Backend**: `jarvis/backend/server.py` (`ThreadingHTTPServer` on `127.0.0.1:8000`) + `jarvis/backend/auth_store.py` (SQLite `data/jarvis_auth.db`).
- **Core Services**: `UnifiedIntelligenceHub` (`JarvisBrain`, `DecisionSupportEngine`, `PersonalizationEngine`, `ResilienceEngine`), `MemoryManager`, `PersistentScheduler`, `GoalManager`, `TaskManager`, `DeviceAuthManager`.
