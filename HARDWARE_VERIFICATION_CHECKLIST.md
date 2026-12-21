# HARDWARE VERIFICATION CHECKLIST — STAGES 137 & 139

## Stage 137 — Voice Interaction (Windows PC)
- [ ] Install optional audio dependencies: `pip install sounddevice faster-whisper openwakeword`
- [ ] Verify physical microphone input detection (`python main.py --doctor`)
- [ ] Test speech-to-text accuracy in English and Tamil
- [ ] Test Windows SAPI text-to-speech output on physical speakers/headphones
- [ ] Test continuous conversational voice session and voice interruption
- [ ] Test wake-word detection ("Hey JARVIS") and measure idle CPU/RAM usage

## Stage 139 — Android Phone Companion (Poco Device)
- [ ] Enable USB Debugging / Local Wi-Fi pairing on Poco phone
- [ ] Build and install Android companion app onto Poco device
- [ ] Verify secure pairing & bearer token exchange with `jarvis.backend.server`
- [ ] Verify battery level & charging status reporting from Poco
- [ ] Verify Wi-Fi SSID/state reporting
- [ ] Verify app launch & Android Settings navigation
- [ ] Grant explicit Notification Access & Usage Stats permissions and verify OS-permitted telemetry
