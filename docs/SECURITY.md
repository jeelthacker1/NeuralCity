# Security and threat model

## Trust boundaries

Browser -> Next proxy -> FastAPI -> local database. Video uploads enter an untrusted codec boundary. Optional Kafka/Redis services are outside the verified local boundary. The local default binds only to loopback.

## Implemented protections

- Argon2id password hashes; usernames validated and passwords at least 12 characters.
- Random bootstrap token supplied at launch, never a hardcoded admin password.
- Opaque random session cookies, hash stored in SQLite, eight-hour expiry, HttpOnly and SameSite=Strict.
- Secure cookie flag available for HTTPS deployments; off only for local HTTP.
- CSRF token required on authenticated mutations; optional Origin header checked against configured allowed origins.
- Authorization checked server-side, including model promotion and user management.
- Parameterized SQL; React-escaped displayed strings; no user-controlled HTML renderer.
- Per-process sliding-window request limits with separate authentication limits.
- Random video filenames, extension allowlist, streamed 20 MB limit, aggregate-only output and deletion after analysis.
- No arbitrary URL ingestion in the web API, preventing that path from becoming an SSRF proxy.
- Tracked credentials/database/uploads excluded from Git; audit records avoid passwords/tokens.
- Dependency audit and Trivy configuration in GitHub Actions.

## Threat scenarios and residual risk

| Threat | Protection | Remaining work |
|---|---|---|
| Credential guessing | Argon2id, auth rate limit | MFA, recovery, distributed rate limit, account lockout |
| Session theft | HttpOnly, expiry, hashed token | TLS ingress, key rotation procedures, device/session UI |
| CSRF | Session-bound token, SameSite, origin allowlist | Review proxy headers before internet exposure |
| SQL injection | Bound parameters | Independent penetration test |
| Stored XSS | React text escaping | Strict CSP and browser security review |
| Malicious video | Size limit, local temporary files, discard frames | Sandbox codec processes and enforce CPU/time budgets |
| SSRF | No user-supplied network streams | Authorized RTSP allowlist and isolated egress if introduced |
| Data loss | Transactions, WAL | Encrypted backups and tested recovery |
| Training poisoning | Restricted ingestion, approval gate | Dataset provenance signing and robust validation |
| Insider actions | Audit trail | Append-only external audit sink; local admins can edit SQLite |

At-rest encryption is delegated to an encrypted host volume (BitLocker/LUKS); SQLite itself is not encrypted. TLS is not configured by the local launcher. Bootstrap tokens are shown only in the local terminal. The system has not had an independent security audit and is not internet-hardened. No public safety decision should rely on it.

Report vulnerabilities privately to the repository owner; do not publish credentials or raw camera recordings in issues.
