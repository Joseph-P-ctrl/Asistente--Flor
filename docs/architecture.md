# Flor de Maria AI Architecture

## Monorepo
- apps/backend: FastAPI async backend, websocket, memory and command APIs
- apps/desktop: Electron + React + TypeScript dashboard
- packages/shared: plugin and cross-module type contracts
- packages/plugins: sample plugins (browser, file manager)
- infra: docker compose for postgres/redis/backend

## Runtime Modes
- Offline-first mode with local automation and local model routing placeholders
- Hybrid mode for optional cloud APIs and sync providers

## Planned Integrations
- Ollama (Llama3/Qwen/Mistral)
- Whisper/Vosk STT
- Coqui TTS
- Firebase/Supabase sync adapters
