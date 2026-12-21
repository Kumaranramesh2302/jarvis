# PRODUCTION GAP ANALYSIS — PROJECT JARVIS
| Area | Current State | Production Target |
| :--- | :--- | :--- |
| Service Layer | CLI / Voice only | Real HTTP REST API (`jarvis/backend/server.py`) |
| Authentication | Device pairing only | PBKDF2-HMAC user accounts + session tokens + lockout |
| Health/Readiness | `--doctor` CLI | `/api/v1/health` and `/api/v1/ready` HTTP endpoints |
| Hardware/OAuth | Mocked in tests | Interfaces ready; physical hardware & OAuth pending user creds |
