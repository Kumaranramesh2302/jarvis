# STAGE 128 — IMPLEMENTATION PLAN
1. Add HMAC-SHA256 authenticated encryption tag + `threading.Lock` to `BYOKVault` (`jarvis/commercial/byok.py`).
2. Add `threading.Lock` atomic updates + `record_error` accounting to `UsageMeter` (`jarvis/commercial/plans.py`).
3. Add `tests/test_stage128_security_and_integration.py` for tamper detection, concurrent metering, and tenant isolation.
4. Run full `unittest` suite and generate `docs/STAGE_128_FINAL_REPORT.md`.
