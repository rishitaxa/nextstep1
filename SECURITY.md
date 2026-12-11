# NextStep Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.x.x   | ✅ Yes    |

## Reporting a Vulnerability

Please report security vulnerabilities to **security@nextstep.example.com**.

Do NOT create public GitHub issues for security vulnerabilities.

We will acknowledge receipt within 48 hours and provide a timeline for fixes.

## Security Measures

### Authentication & Authorization
- **Password Hashing**: Argon2id (via passlib)
- **JWT Tokens**: HS256, 15min access / 7d refresh
- **Token Storage**: HttpOnly, Secure, SameSite=Lax cookies
- **Token Rotation**: Refresh tokens rotated on each use
- **Rate Limiting**: Redis-based on auth endpoints (5/hr register, 10/5min login)
- **Email Verification**: Required before login
- **Password Reset**: Signed expiring tokens (1hr)

### Data Protection
- **Encryption at Rest**: PostgreSQL on encrypted volumes
- **Encryption in Transit**: TLS 1.3 via Caddy (automatic Let's Encrypt)
- **PII Minimization**: Only email stored; resume text processed and discarded
- **AI Data Handling**: No PII sent to LLMs; only structured anonymized data

### Infrastructure Security
- **Container Security**: Non-root users, read-only filesystems where possible
- **Network Isolation**: Internal Docker network, only Caddy exposed
- **Firewall**: UFW (ports 22, 80, 443 only)
- **Fail2Ban**: SSH brute-force protection
- **Secrets Management**: Environment variables, never in code

### Application Security
- **Input Validation**: Pydantic v2 on all API inputs
- **SQL Injection Prevention**: SQLAlchemy ORM, parameterized queries only
- **XSS Prevention**: React auto-escaping, CSP headers
- **CSRF Protection**: SameSite=Lax cookies, CSRF tokens for state changes
- **Security Headers**: HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy
- **CORS**: Restricted to configured frontend origin

### Job Source Security
- **LinkedIn**: Explicitly NOT scraped (ToS violation)
- **ATS Boards**: Only public APIs (Greenhouse, Lever, Ashby, SmartRecruiters)
- **Workday**: Requires explicit ToS review confirmation
- **Partner APIs**: Require signed agreements and env secrets

### Monitoring & Incident Response
- **Error Tracking**: Sentry (optional)
- **Logging**: Structured JSON logs to stdout
- **Health Checks**: `/health` (liveness), `/ready` (readiness with DB/Redis)
- **Audit Logs**: `ingestion_runs` table for observability

## Secure Development Practices

- Dependencies pinned to exact versions
- Regular dependency updates via Dependabot
- SAST via Trivy in CI/CD
- Code review required for all changes
- No secrets in repository (verified by TruffleHog in CI)

## Compliance Considerations

- **GDPR**: Right to erasure (DELETE /me), data portability, consent for emails
- **CCPA**: Similar rights for California residents
- **Data Retention**: Configurable, defaults documented

## Contact

Security Team: security@nextstep.example.com
PGP Key: Available on request