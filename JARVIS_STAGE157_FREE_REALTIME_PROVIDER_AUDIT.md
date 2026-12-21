# JARVIS STAGE 157 — FREE REAL-TIME VOICE PROVIDER AUDIT

## Classification Summary
| Provider / Option | Classification | Evidence & Notes |
|---|---|---|
| **Google Gemini Live API (`bidiGenerateContent`)** | **FREE BUT REQUIRES ACTIVATION** | Official docs list a Free Tier in Google AI Studio, but querying `/v1beta/models` on `Default Gemini Project` (`gen-lang-client-0608588414`) returned `BIDI_MODELS: []`. Requires enabling/using a `bidiGenerateContent`-capable model in Google AI Studio. |
| **OpenAI Realtime API** | **PAID** | No permanent free tier; requires prepaid credit balance (minimum `$5`). |
| **Local Open-Source S2S (`Pipecat` / `LiveKit` + local Whisper/LLM/TTS)** | **UNSUPPORTED** | Heavyweight local models cannot run reliably within `3.77 GB` total Windows RAM. |
| **Current JARVIS Pipeline (`sounddevice` + `SpeechRecognition` + `gemini-3.5-flash-lite` + Windows SAPI)** | **FREE AND ACCESSIBLE** | `$0.00` cost, `~30 MB` RAM, Windows 10 + Python 3.11 compatible; turn-based/chunked rather than full-duplex bidirectional audio. |

## Recommendation
- **Best Genuinely Free Option:** Keep the current `$0.00` lightweight pipeline for daily use on `3.77 GB` RAM, and check Google AI Studio for a `bidiGenerateContent`-enabled Gemini Live model when/if your account/region grants access.
