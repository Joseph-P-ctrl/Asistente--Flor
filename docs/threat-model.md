# Threat Model (Initial)

## Assets
- User commands and routines
- Local memory database
- API keys and auth tokens
- Desktop automation permissions

## Threats
- Unauthorized command execution
- Token leakage
- Prompt injection through external content
- Biometric spoofing (future biometric module)

## Mitigations
- RBAC + signed JWT for protected routes
- Strict command allowlist and deny-by-default policy
- Secret management through environment variables
- Audit logs for high-risk operations
- Planned anti-spoofing checks for facial/voice auth
