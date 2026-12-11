# NextStep Production Deployment Guide

This guide walks you through deploying NextStep to a production VPS from scratch.

## Prerequisites

- A domain name (e.g., `nextstep.example.com`)
- A VPS (Ubuntu 22.04/24.04, 2 vCPU, 4GB RAM minimum)
- GitHub account for CI/CD
- SendGrid account for emails
- Anthropic API key for AI features
- Embedding provider API key (Voyage AI or OpenAI)

---

## 1. Domain & DNS Setup

1. Purchase a domain (e.g., from Namecheap, Cloudflare, GoDaddy)
2. Create two A records pointing to your VPS IP:
   - `app.nextstep.example.com` → VPS_IP
   - `api.nextstep.example.com` → VPS_IP
3. Wait for DNS propagation (usually 5-30 minutes)

---

## 2. VPS Provisioning

1. Create a VPS (DigitalOcean, Linode, Hetzner, AWS EC2, etc.)
   - Ubuntu 22.04 or 24.04 LTS
   - 2 vCPU, 4GB RAM, 80GB SSD minimum
   - Enable backups/snapshots if available

2. SSH into the VPS as root:
```bash
ssh root@YOUR_VPS_IP
```

3. Run the bootstrap script:
```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/nextstep/main/scripts/bootstrap-server.sh | bash
```

This will:
- Update system packages
- Install Docker & Docker Compose
- Create `deploy` user with sudo access
- Configure UFW firewall (ports 22, 80, 443)
- Install fail2ban for SSH protection
- Create 2GB swap file
- Optimize sysctl settings

---

## 3. Repository Setup

1. On the VPS as `deploy` user:
```bash
ssh deploy@YOUR_VPS_IP
cd /opt/nextstep
git clone https://github.com/YOUR_USERNAME/nextstep.git .
```

2. Configure GitHub secrets for CI/CD (in GitHub repo Settings → Secrets):
   - `SERVER_HOST`: VPS IP address
   - `SSH_PRIVATE_KEY`: Private key for `deploy` user (generate with `ssh-keygen -t ed25519`)
   - `SLACK_WEBHOOK_URL`: (optional) For deployment notifications

---

## 4. Environment Configuration

1. Copy the production environment template:
```bash
cp .env.production.example .env.production
```

2. Edit `.env.production` with **all required values**:

```bash
# Generate all secrets with: openssl rand -hex 32
POSTGRES_PASSWORD=your_generated_postgres_password
REDIS_PASSWORD=your_generated_redis_password
JWT_SECRET=your_generated_jwt_secret_32_chars_min
JWT_REFRESH_SECRET=your_generated_refresh_secret_32_chars_min

# AI Services (REQUIRED for production)
ANTHROPIC_API_KEY=sk-ant-your-key
EMBEDDING_PROVIDER=anthropic
EMBEDDING_API_KEY=your_voyage_ai_or_openai_key

# Email (REQUIRED for production)
SENDGRID_API_KEY=SG.your_sendgrid_key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=NextStep

# Domains (must match your DNS)
FRONTEND_DOMAIN=app.yourdomain.com
API_DOMAIN=api.yourdomain.com
EMAIL=admin@yourdomain.com
FRONTEND_URL=https://app.yourdomain.com
COOKIE_DOMAIN=.yourdomain.com

# Monitoring (optional)
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id

# LLM Budget (optional)
LLM_DAILY_BUDGET_USD=50

# Disable demo seeding
SEED_DEMO=false
```

**⚠️ Critical:** All secrets must be unique, 32+ characters, and NOT the default values.

---

## 5. SendGrid Domain Authentication

Before deploying, configure SendGrid:

1. In SendGrid Dashboard → Settings → Sender Authentication
2. **Authenticate Your Domain:**
   - Add your domain (e.g., `yourdomain.com`)
   - Add the provided CNAME records to your DNS
   - Verify SPF, DKIM, DMARC
3. **Single Sender Verification** (alternative):
   - Verify `noreply@yourdomain.com` as a single sender
4. Test email delivery in SendGrid

---

## 6. Initial Deployment

Run the deployment script:
```bash
./scripts/deploy.sh
```

This will:
- Pull latest Docker images
- Run database migrations
- Start all services with health checks
- Verify the deployment

---

## 7. Verify Deployment

1. Check services:
```bash
docker compose -f docker-compose.prod.yml --env-file .env.production ps
```

2. Test endpoints:
```bash
curl -I https://app.yourdomain.com
curl -I https://api.yourdomain.com/api/v1/health
curl -I https://api.yourdomain.com/api/v1/ready
```

3. Visit `https://app.yourdomain.com` - you should see the login page

---

## 8. Create First Admin User

1. Register at `https://app.yourdomain.com/register`
2. Check email for verification link
3. Log in and complete onboarding
4. (Optional) Promote to admin via database:
```bash
docker compose -f docker-compose.prod.yml exec db psql -U nextstep -d nextstep -c "UPDATE users SET is_admin = true WHERE email = 'your@email.com';"
```

---

## 9. Configure Monitoring

### Sentry (Error Tracking)
1. Create a Sentry project
2. Add `SENTRY_DSN` to `.env.production`
3. Redeploy: `./scripts/deploy.sh`

### Uptime Monitoring
- Use UptimeRobot, Better Stack, or Pingdom
- Monitor: `https://api.yourdomain.com/api/v1/health` (expect 200)
- Monitor: `https://api.yourdomain.com/api/v1/ready` (expect 200)

### Log Aggregation
- Docker logs are in JSON format
- Forward to Loki, Datadog, or Elasticsearch

---

## 10. Backup Setup

1. Test backup:
```bash
./scripts/backup.sh
```

2. Add to crontab (runs daily at 2 AM):
```bash
crontab -e
# Add:
0 2 * * * /opt/nextstep/scripts/backup.sh >> /var/log/nextstep-backup.log 2>&1
```

3. (Optional) Configure S3 uploads:
```bash
# Add to .env.production
S3_BUCKET=your-backup-bucket
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_DEFAULT_REGION=us-east-1
```

---

## 11. SSL/TLS Verification

Caddy automatically provisions Let's Encrypt certificates. Verify:

1. Visit `https://app.yourdomain.com` - should show 🔒
2. Check certificate details in browser
3. Test with SSL Labs: `https://www.ssllabs.com/ssltest/analyze.html?d=app.yourdomain.com`

---

## 12. Post-Deployment Checklist

- [ ] All services healthy (`docker compose ps`)
- [ ] HTTPS works on both domains
- [ ] Registration → verification email → login works
- [ ] Onboarding completes and saves profile
- [ ] Job feed loads with matches
- [ ] Email notifications send (check SendGrid activity)
- [ ] Backups run and are accessible
- [ ] Sentry receives test error
- [ ] Uptime monitors show green
- [ ] Logs show no errors

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Certificate not issued | Check DNS A records, ports 80/443 open, Caddy logs: `docker logs nextstep_caddy_prod` |
| 502 Bad Gateway | Check API health: `docker logs nextstep_api_prod`, verify `docker compose ps` |
| Migrations failed | Run manually: `docker compose exec api alembic upgrade head` |
| Worker idle | Check Celery logs: `docker logs nextstep_worker_prod`, verify Redis connection |
| Emails in spam | Verify SendGrid domain auth, check SPF/DKIM/DMARC, warm up IP |
| High LLM cost | Set `LLM_DAILY_BUDGET_USD`, check `ingestion_runs.llm_cost` |
| Database connection failed | Check `POSTGRES_PASSWORD` matches, verify db container healthy |

---

## Rollback Procedure

If deployment fails:

1. Automatic rollback: `deploy.sh` rolls back on health check failure
2. Manual rollback:
```bash
# Revert to previous image tag
IMAGE_TAG=previous-tag ./scripts/deploy.sh
# Or restore database
./scripts/restore.sh /opt/nextstep/backups/nextstep_20241210_020000.sql.gz
```

---

## Updates & Maintenance

### Regular Updates
```bash
cd /opt/nextstep
git pull origin main
./scripts/deploy.sh
```

### Security Updates
```bash
apt-get update && apt-get upgrade -y
# Reboot if kernel updated
```

### Secret Rotation
1. Generate new secrets
2. Update `.env.production`
3. Run `./scripts/deploy.sh`
4. Invalidate all user sessions (change JWT secrets)

---

## Cost Estimation (Monthly)

| Component | Estimate |
|-----------|----------|
| VPS (2 vCPU, 4GB) | $20-40 |
| Domain | $10-15/year |
| SendGrid (100k emails) | $15-30 |
| Anthropic API | $100-500 |
| Embedding API | $20-100 |
| Sentry (100k events) | $0-26 |
| Backups (S3) | $1-5 |
| **Total** | **~$150-700/month** |

---

## Alternative: Managed Hosting (Render/Railway)

For a simpler deployment without VPS management:

1. **Render** (with `render.yaml`):
   - Connect GitHub repo
   - Add environment variables
   - Render provisions PostgreSQL (with pgvector), Redis, and services
   - Auto-deploys on push

2. **Railway**:
   - Similar to Render
   - Good for smaller scale

See `render.yaml` in the repo for Render blueprint.

---

## Support

- Documentation: `README.md`
- Security: `SECURITY.md`
- Issues: GitHub Issues
- Email: support@nextstep.example.com