# NextStep

An agentic job discovery, matching, and alert platform for students. Built with a modern, production-ready stack.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              NextStep Architecture                            │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Student    │────▶│   Frontend   │────▶│    Caddy     │────▶│     API      │
│  (Browser)   │     │  (Next.js)   │     │  (Reverse    │     │  (FastAPI)   │
└──────────────┘     └──────────────┘     │   Proxy,     │     └──────┬───────┘
                                           │   HTTPS,     │            │
                                           │   Headers)   │            │
                                           └──────────────┘            │
                                                                       ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Email      │◀───│  Notifier    │◀───│   Matching   │◀───│   Ingestion  │
│  (SendGrid)  │     │  (Celery)    │     │  (LangGraph) │     │  (LangGraph) │
└──────────────┘     └──────────────┘     └──────┬───────┘     └──────┬───────┘
                                                  │                  │
                                           ┌──────▼───────┐     ┌─────▼──────┐
                                           │  PostgreSQL  │     │  Connectors│
                                           │  (pgvector,  │     │ (Greenhouse,│
                                           │   pg_trgm)   │     │  Lever,    │
                                           └──────────────┘     │  Ashby,    │
                                                                │  SmartRec, │
                                           ┌──────────────┐     │  Workday,  │
                                           │    Redis     │     │  Feed,     │
                                           │  (Cache,     │     │  Partner)  │
                                           │   Broker,    │     └────────────┘
                                           │  Rate Limit) │
                                           └──────────────┘
```

## Quick Start (Local)

```bash
# 1. Clone and enter directory
git clone <repo-url> nextstep
cd nextstep

# 2. Copy environment file
cp .env.example .env

# 3. Start all services
docker compose up --build -d

# 4. Wait for services to be healthy (30-60 seconds), then visit:
#    Frontend: http://localhost:3000
#    API Docs: http://localhost:8000/docs
#    API Health: http://localhost:8000/health
```

### Demo Credentials (Development Only)

When `SEED_DEMO=true` (default in `.env.example`), a demo user is created:

```
Email:    demo@nextstep.local
Password: DemoPass123!
```

**Note:** The demo user is automatically disabled when `APP_ENV=production` unless `SEED_DEMO=true` is explicitly set.

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `APP_ENV` | Yes | `development` or `production` |
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `REDIS_URL` | Yes | Redis connection string |
| `JWT_SECRET` | Yes | Access token secret (32+ chars, `openssl rand -hex 32`) |
| `JWT_REFRESH_SECRET` | Yes | Refresh token secret (32+ chars) |
| `ANTHROPIC_API_KEY` | No* | Anthropic API key for LLM agents |
| `EMBEDDING_API_KEY` | No* | Embedding provider API key |
| `SENDGRID_API_KEY` | No* | SendGrid API key for emails |
| `FRONTEND_URL` | Yes | Frontend origin for CORS |
| `COOKIE_DOMAIN` | Yes | Cookie domain (`localhost` or `.yourdomain.com`) |

*Optional for local development (deterministic fakes used). Required for production.

See `.env.example` and `.env.production.example` for complete lists.

## Adding a Job Source

1. Edit `backend/app/sources/sources.json` and add a new entry:
```json
{
  "connector_class": "GreenhouseConnector",
  "company_name": "Example Corp",
  "config": { "board_token": "example-corp" },
  "enabled": true,
  "legal_basis": "public_api"
}
```

2. Restart the beat worker: `docker compose restart beat`

3. Or trigger manually: `docker compose exec api python -c "from app.workers.tasks_ingest import ingest_source; ingest_source.delay('source-uuid')"`

### Supported Connectors

| Connector | Config Fields | Legal Basis | Status |
|-----------|---------------|-------------|--------|
| `GreenhouseConnector` | `board_token`, `company_name?` | `public_api` | ✅ Ready |
| `LeverConnector` | `site`, `company_name?` | `public_api` | ✅ Ready |
| `AshbyConnector` | `board_name`, `company_name?` | `public_api` | ✅ Ready |
| `SmartRecruitersConnector` | `company_id`, `company_name?` | `public_api` | ✅ Ready |
| `WorkdayConnector` | `tenant`, `search_text?`, `applied_facets?`, `tos_verdict="permitted"`, `tos_reviewed_on` | `tos_permitted` | ⚠️ Requires ToS review |
| `FeedConnector` | `feed_url`, `format?`, `json_path?`, `field_map?`, `company_name?` | `public_api` | ✅ Ready |
| `IndeedPartnerConnector` | `endpoint`, `agreement_ref`, `secret_env` | `partner_agreement` | 🚫 Not usable (partner only) |
| `UnstopPartnerConnector` | `endpoint`, `agreement_ref`, `secret_env` | `partner_agreement` | 🚫 Not usable (partner only) |

## LinkedIn Policy (Important)

**NEVER scrape LinkedIn Jobs.** The LinkedIn User Agreement explicitly prohibits scraping. Doing so risks:
- Breach of contract lawsuits
- Permanent account bans
- IP blocking

The official LinkedIn Jobs/Talent API is **partner-only** and not available for general use.

**Allowed alternatives implemented in NextStep:**
- Companies' own ATS boards (Greenhouse, Lever, Ashby, SmartRecruiters, Workday)
- Public RSS/Atom/JSON feeds from company career pages
- Partner APIs (Indeed, Unstop) when agreements are in place

**Students can:** Set up LinkedIn's own email job alerts manually (official, allowed).

## LLM Cost Notes

- **Embeddings:** ~$0.01-0.10 per 1K tokens depending on provider
- **Matching explanations:** ~$0.001-0.01 per job (only top 20 matches per user)
- **Ingestion understanding:** Only runs when fields are missing (~10-30% of jobs)
- **Daily budget cap:** Set `LLM_DAILY_BUDGET_USD` (default $50)

Estimated monthly cost for 10K active students, 50K jobs: **$200-800**

## Assumptions

1. **Resume parsing:** Only text extraction (PDF, DOCX, TXT); no OCR for scanned PDFs
2. **Skill taxonomy:** Seeded with 300+ common skills; aliases handled (js=javascript, py=python)
3. **Salary parsing:** Supports USD, EUR, INR; assumes annual unless "hourly" or "monthly" specified
4. **Seniority detection:** From title keywords (intern, junior, senior, lead, principal, staff)
5. **Location matching:** City + country exact match; remote_ok overrides location requirement
6. **Graduation year:** Used as proxy for experience when years_experience not specified
7. **Deduplication:** canonical_hash (exact) → rapidfuzz 92% → embedding 0.95 cosine
8. **Matching weights:** Skills 40%, Role 25%, Embedding 20%, Location 10%, Freshness 5%
9. **Notification batching:** Max 1 email/hour for instant; daily at 8 AM user TZ; weekly Monday 8 AM
10. **Job expiry:** Marked inactive after 3 consecutive ingestion runs without being seen
11. **Partner connectors:** Indeed/Unstop require signed agreements and env secrets; refuse to start without them
12. **Workday ToS:** Must explicitly set `tos_verdict="permitted"` and `tos_reviewed_on` date
13. **Timezone:** All internal timestamps UTC; user timezone only for notification scheduling
14. **HTTPS:** Caddy handles automatic Let's Encrypt; no manual cert management
15. **Secrets:** Never in repo; app refuses to start in production with default/empty JWT secrets

## Troubleshooting

| Issue | Check |
|-------|-------|
| Services won't start | `docker compose logs -f`; check port conflicts (5432, 6379, 8000, 3000) |
| Database connection failed | `docker compose exec db pg_isready -U nextstep` |
| Migrations failed | `docker compose exec api alembic upgrade head` |
| No jobs appearing | Check beat logs: `docker compose logs beat`; verify sources.json |
| No matches | Run matching manually: `docker compose exec api python -c "from app.workers.tasks_match import match_all_users; match_all_users.delay()"` |
| Emails not sending | Check SendGrid API key; verify sender domain; check API logs |
| High LLM costs | Set `LLM_DAILY_BUDGET_USD`; check ingestion_runs table for llm_cost |
| Certificate not issued | Check Caddy logs; ensure DNS A records point to VPS; ports 80/443 open |

## License

MIT License - see LICENSE file for details."# nextstep1" 
