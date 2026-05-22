# Flor de Maria AI

Asistente virtual inteligente multiplataforma orientado a automatizacion del sistema operativo, productividad y asistencia de programacion con enfoque local-first y seguridad por diseño.

## Stack
- Backend: Python 3.12, FastAPI, AsyncIO, WebSockets, SQLAlchemy, SQLite
- Desktop: Electron, React, TypeScript, TailwindCSS
- AI ready: Ollama (local), OpenAI (optional), LangChain placeholders
- Speech ready: Whisper/Vosk and Coqui TTS placeholders
- Cloud ready: PostgreSQL, Firebase/Supabase, AWS S3 adapters planned

## Monorepo Structure
- apps/backend
- apps/desktop
- packages/shared
- packages/plugins
- infra
- scripts
- docs

## Quick Start (Windows 10/11)
1. Install Python 3.12+ and Node.js 20+.
2. Copy `.env.example` to `.env` and set secrets.
3. Run bootstrap:
   - PowerShell: `./scripts/bootstrap.ps1`
4. Start development:
   - PowerShell: `./scripts/run-dev.ps1`

Backend URL: `http://127.0.0.1:8000`
Desktop dev UI: `http://127.0.0.1:5173` (embedded in Electron)

## Backend Endpoints (Initial)
- `GET /api/v1/health`
- `POST /api/v1/auth/login`
- `POST /api/v1/command/execute` (admin token required)
- `GET /api/v1/memory` (admin token required)
- `POST /api/v1/memory` (admin token required)
- `WS /ws/realtime`

## Security Baseline
- RBAC on protected routes
- Command allowlist policy
- Local-first memory
- Protected environment secrets
- See `docs/security.md` and `docs/threat-model.md`

## Offline Mode Notes
- Current scaffold includes AI router placeholders for local models.
- Recommended local runtime: Ollama (`OLLAMA_BASE_URL`).
- Planned offline capabilities:
  - voice commands
  - local transcription
  - local intent parsing

## Current Plugins
- Browser opener (safe mock)
- File manager (safe mock)

## CI and Infra
- GitHub Actions CI: `.github/workflows/ci.yml`
- Docker compose: `infra/docker-compose.yml`

## Roadmap
1. Voice activation hotwords and low-latency streaming STT.
2. Advanced OS automation with secure consent flows.
3. Programming assistant actions (project generation, refactor, diagnostics).
4. Biometric auth module (face/voice with anti-spoofing).
5. Cloud sync connectors (Firebase/Supabase/S3).
6. Universal installer with guided onboarding.

## Legal and Ethical Constraints
This project must only execute authorized actions and use official APIs. No evasion techniques, unauthorized access, or credential extraction are allowed.
