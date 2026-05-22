# Security and Privacy Baseline

## Core Rules
- No unauthorized access to systems or third-party services.
- No token extraction or credential scraping.
- Only official APIs and approved automation paths.
- Explicit user consent required for privileged commands.

## Controls
- JWT authentication and role-based authorization.
- Command allowlist for OS automation.
- Protected logs and environment-based secrets.
- Local-first memory with optional encrypted storage (next phase: AES at rest).

## Data Handling
- Conversation and preference memory remain local by default.
- Cloud sync is optional and disabled by default.
- Telemetry is opt-in and can be fully disabled.
