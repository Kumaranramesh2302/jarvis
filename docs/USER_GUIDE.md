# JARVIS — USER GUIDE

## 1. System Requirements
- Windows 10/11, Python 3.11+ (no paid APIs required).

## 2. First-Time Installation & Configuration
1. Run `install.bat` (or `python -m venv .venv`).
2. Copy `.env.example` to `.env` and set `JARVIS_PROVIDER` (`mock`, `local`, or `cloud`).

## 3. Starting JARVIS
- **Text Mode**: `run_jarvis.bat` or `python main.py`
- **Voice Mode**: `python main.py --voice`
- **Diagnostics**: `doctor.bat` or `python main.py --doctor`

## 4. Tamil, English & Tanglish Examples
- English: `"What is artificial intelligence?"`
- Tamil: `"வணக்கம் ஜார்விஸ், எப்படி இருக்கீங்க?"`
- Tanglish: `"Intha Python code la error irukka?"`

## 5. Memory, Reminders & Safe Automation
- **Memory**: `"Remember this: ..."` / `"Idha nyabagam vachiko: ..."` / `"Show my saved memories"` / `"Delete memory <id>"`
- **Reminders**: `"Remind me after 10 minutes."` / `"Innum 30 minutes la remind pannu."`
- **Diagnostics & Logs**: `logs/jarvis.log` (rotating) and `logs/automation_audit.jsonl` (secrets redacted).

## 6. Plugins & Desktop GUI (Stage 8)
- **Built-in Plugins**: Calculator (`calculate`), Local Notes (`add_note`, requires `memory.write`), System Info (`plugin_system_info`).
- **Permissions**: All plugin permissions are denied by default and must be explicitly granted via `PluginPermissionStore`.
- **Desktop GUI**: `JarvisGUIApp` wraps `UnifiedDesktopController` using `tkinter` (if unavailable, CLI and Voice modes continue working).

## 7. Knowledge Base & Research (Stage 11)
- **Local Documents**: Import user-approved TXT, Markdown, JSON, CSV, DOCX, and PDF files into `data/jarvis_knowledge.db` via `KnowledgeEngine.import_document()`.
- **Offline & Online Research**: `KnowledgeEngine.research(query, use_online=False)` searches local documents first, never fabricates web results when offline, and attaches verified `Citation` references.

## 8. Personal Intelligence, Goals & Briefings (Stage 12)
- **Goals & Tasks**: Track goals, milestones, and dependency-ordered tasks in `data/jarvis_personal.db` via `GoalManager` and `TaskManager`.
- **Proactive Assistance & Briefings**: `ProactiveEngine` (with `pause()`/`resume()` opt-out) and `DailyBriefingGenerator` summarize real pending/overdue tasks, reminders, and active goals.

## 9. Multimodal Images & Documents (Stage 13)
- **Supported Images**: PNG, JPG/JPEG, WEBP (max 10 MB, validated headers).
- **Privacy**: Uploaded media stays in temporary session context (`VisualContextStore`) and is never sent online unless explicitly permitted.

## 10. Workflow Orchestration (Stage 14)
- **Multi-Step Workflows**: `OrchestrationEngine` validates dependencies, persists step checkpoints in `data/jarvis_workflows.db`, requires parameter-bound approval for `CONFIRM_REQUIRED` steps, and pauses non-idempotent steps on failure rather than blindly retrying.

## 11. Adaptive Learning & Feedback (Stage 15)
- **Explicit Feedback**: `LearningEngine` collects explicit Tamil, English, and Tanglish feedback into `data/jarvis_adaptive.db` with secret redaction and `pause()`/`resume()` controls.
- **Controlled Adaptation**: Inferred preferences and `AdaptationProposal` changes require explicit user approval and support rollback.
