# Project map & cloud setup guide

This document has two parts:

1. **What each file / folder does** — repository inventory.
2. **Deploy on any cloud** — portable Docker-first setup that works on AWS, GCP, Azure, DigitalOcean, Fly.io, Railway, Render, a VPS, or Kubernetes.

Primary app: Django webhook API that receives TradingView alerts and places Binance Futures orders.

---

## Part 1 — Repository map

### Top-level layout

```
python-trading-bot/
├── manage.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .dockerignore
├── .deployment
├── .gitignore
├── README.md
├── tradingview.txt
├── long alert.png / short alert.png
├── .github/workflows/          # CI / CD
├── .vscode/                    # Editor defaults
├── docs/                       # This guide and related docs
├── scripts/                    # Container entrypoint + perf tooling
├── perf/                       # Performance run outputs
├── static/                     # Source static assets
├── ut_bot_pine_script/         # TradingView Pine scripts
└── python_trading_bot/         # Django project + app code
```

### Root files

| Path | Role |
|---|---|
| **`manage.py`** | Django CLI entry (`migrate`, `runserver`, `createsuperuser`, `check`, etc.). |
| **`requirements.txt`** | Python dependencies: Django, `python-binance`, `psycopg2-binary`, `gunicorn`, `whitenoise`, `requests`. |
| **`Dockerfile`** | Multi-stage production image (Python 3.12 slim): install deps in a venv, run as non-root user, expose `8000`, healthcheck on `/admin/login/`. |
| **`docker-compose.yml`** | Local/prod-like stack: **Postgres 16** + **app** container. App image defaults to GHCR; can `build:` from the Dockerfile. |
| **`.env.example`** | Template for secrets and config (Django, DB, Binance, ports, optional superuser bootstrap). Copy to `.env` — never commit real secrets. |
| **`.dockerignore`** | Keeps git metadata, venvs, docs noise, Pine scripts, and local artifacts out of the image build context. |
| **`.deployment`** | Legacy Azure App Service flag: `SCM_DO_BUILD_DURING_DEPLOYMENT=true` (Oryx builds `requirements.txt` on deploy). Prefer Docker for new clouds. |
| **`.gitignore`** | Ignores `__pycache__`, venvs, `.env`, SQLite/data dirs, `staticfiles/`, image tarballs, etc. |
| **`README.md`** | Product overview, local setup, API contract, Docker/CI overview. |
| **`tradingview.txt`** | Notes / alert JSON examples / EMA study snippets for TradingView configuration. |
| **`long alert.png` / `short alert.png`** | Reference screenshots of TradingView long/short alerts (documentation only; not used at runtime). |

### `.github/` — automation

| Path | Role |
|---|---|
| **`.github/workflows/ci.yml`** | **CI:** on PR/push — install deps, `manage.py check` / migrate / collectstatic; build Docker image; smoke-test container; upload **staticfiles** + **image `.tar.gz` + checksum** artifacts. |
| **`.github/workflows/cd.yml`** | **CD:** on `main` / `v*.*.*` tags / manual dispatch — push image to **GHCR** (`ghcr.io/<owner>/python-trading-bot`), upload release artifacts, optional **SSH deploy** if `DEPLOY_*` secrets exist, GitHub Release on tags. |

### `.vscode/`

| Path | Role |
|---|---|
| **`.vscode/settings.json`** | Workspace editor settings for VS Code / Cursor (local DX only). |

### `docs/`

| Path | Role |
|---|---|
| **`docs/PROJECT_MAP_AND_CLOUD_SETUP.md`** | This file: inventory + multi-cloud deployment guide. |

### `scripts/`

| Path | Role |
|---|---|
| **`scripts/entrypoint.sh`** | Container start: `migrate` → optional `collectstatic` → optional superuser create → **gunicorn** (`python_trading_bot.wsgi`). |
| **`scripts/perf_run.py`** | HTTP load/latency harness; writes `perf/perf_results.xlsx` (+ JSON). Useful for capacity checks after deploy. |

### `perf/`

| Path | Role |
|---|---|
| **`perf/perf_results.xlsx`** | Last performance run workbook (Summary / Raw Samples / Environment). |
| **`perf/perf_results.json`** | Machine-readable summary of the same run. |

Not required in production images (excluded via `.dockerignore` patterns for most of `perf/` content depending on context; keep for analysis in git if committed).

### `static/`

| Path | Role |
|---|---|
| **`static/`** | Source static files (admin CSS/JS/fonts/img, polls sample assets). Copied into the image; collected at runtime into `staticfiles/` and served by **WhiteNoise**. |

### `ut_bot_pine_script/`

| Path | Role |
|---|---|
| **`ut_bot_buy.pine`** | TradingView Pine Script — UT Bot **buy** variant (alert source). |
| **`ut_bot_sell.pine`** | TradingView Pine Script — UT Bot **sell** variant. |
| **`ut_bot_buy_sell_with_stc.md`** | Notes for combined buy/sell + STC settings. |

These are **not** executed by Django; they run on TradingView and POST alerts to your deployed `/api/alert` URL.

### `python_trading_bot/` — Django project & app

| Path | Role |
|---|---|
| **`python_trading_bot/__init__.py`** | Package marker. |
| **`python_trading_bot/settings.py`** | Django settings: `SECRET_KEY` / `DEBUG` / hosts / CSRF from env; Postgres if `DB_USER` set else **SQLite** under `data/`; WhiteNoise static files; IST timezone. |
| **`python_trading_bot/urls.py`** | URL routes: `/admin/`, `/api/alert`, plus static URL wiring. |
| **`python_trading_bot/wsgi.py`** | WSGI application (used by **gunicorn** in Docker). |
| **`python_trading_bot/asgi.py`** | ASGI application (async servers; optional; default deploy uses WSGI). |
| **`python_trading_bot/apps.py`** | Django app config (`python_trading_bot`). |
| **`python_trading_bot/models.py`** | ORM models: **`Order`** (trade lifecycle / PnL helpers), **`ApiAlert`** (logged webhooks). |
| **`python_trading_bot/admin.py`** | Django admin registrations for `Order` and `ApiAlert`. |
| **`python_trading_bot/views.py`** | Thin re-export of API views for backward compatibility. |
| **`python_trading_bot/binance.py`** | Legacy / compatibility module path for Binance client (prefer `trading/binance_client.py`). |
| **`python_trading_bot/Terminology.md`** | Domain notes / trading terminology for maintainers. |
| **`python_trading_bot/api/__init__.py`** | API package. |
| **`python_trading_bot/api/views.py`** | **`alert` webhook**: IP allow-list (TradingView defaults), parse OHLC payload, log `ApiAlert`, size position, call `long_order` / `short_order` via Binance client. Env: `BINANCE_*`, `TRADE_*`, `ALLOWED_ALERT_IPS`. |
| **`python_trading_bot/trading/__init__.py`** | Trading package exports. |
| **`python_trading_bot/trading/binance_client.py`** | Binance Futures wrapper (price, leverage, market / SL / TP orders). |
| **`python_trading_bot/trading/orders.py`** | Long/short orchestration (stop distance checks, quantity split, SL/TP placement). |
| **`python_trading_bot/migrations/0001_initial.py`** | Initial DB schema migration for `Order` and `ApiAlert`. |
| **`python_trading_bot/migrations/__init__.py`** | Migrations package. |

### Runtime-generated / not always in git

| Path | Role |
|---|---|
| **`data/db.sqlite3`** | SQLite DB when `DB_USER` is unset (local/smoke). Gitignored. |
| **`staticfiles/`** | Output of `collectstatic` (WhiteNoise serves this). Gitignored. |
| **`dist/*.tar.gz`** | Optional Docker image export artifacts. Gitignored. |
| **`.env`** | Live secrets for compose/host. Gitignored — create from `.env.example`. |

---

## Part 2 — Deploy on any cloud

Design goal: **one portable unit = Docker image + env vars + (recommended) managed Postgres**.  
CI builds the image; CD can push to **GHCR**. Any cloud that runs containers can host it.

### Architecture (cloud-agnostic)

```text
TradingView  --POST /api/alert-->  Load balancer / HTTPS  -->  App container (gunicorn :8000)
                                                              |
                                                              +--> Postgres (managed or sidecar)
                                                              |
                                                              +--> Binance Futures API (egress HTTPS)
```

| Component | Recommendation |
|---|---|
| **App** | Container from `Dockerfile` or `ghcr.io/<you>/python-trading-bot:<tag>` |
| **Process** | `scripts/entrypoint.sh` → gunicorn on **8000** |
| **DB** | Managed PostgreSQL (RDS, Cloud SQL, Azure Database, Neon, Supabase, DO Managed DB, …) |
| **Static files** | WhiteNoise inside the app (no CDN required for admin UI) |
| **TLS** | Terminate at cloud LB / ingress / platform proxy |
| **Secrets** | Cloud secret manager or platform env vars — never bake into the image |
| **Health check** | `GET /admin/login/` (returns 200 when app is up) |
| **Webhook URL** | `https://<your-public-host>/api/alert` in TradingView |

### Prerequisites

1. Docker (local) or a registry image (`ghcr.io/...`).
2. Binance Futures API key + secret with trade permission (restrict by IP if the exchange allows).
3. Public HTTPS endpoint reachable from TradingView.
4. (Strongly recommended) Postgres instance and credentials.
5. A long random `DJANGO_SECRET_KEY`.

### Environment variables (all clouds)

Copy from `.env.example` and set on the **app** service:

| Variable | Required | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | **Yes** | Django secret; generate a long random string. |
| `DJANGO_DEBUG` | No | `false` in production. |
| `DJANGO_ALLOWED_HOSTS` | **Yes** | Comma-separated hostnames (e.g. `bot.example.com,.azurewebsites.net`). Use `*` only for quick tests. |
| `CSRF_TRUSTED_ORIGINS` | Prod admin | Full origins with scheme, e.g. `https://bot.example.com`. |
| `DB_NAME` | With Postgres | Database name (default `tradebot`). |
| `DB_USER` | **Yes for Postgres** | If unset, app uses SQLite (OK for smoke tests, **not** multi-instance prod). |
| `DB_PASS` | With Postgres | Password. |
| `DB_SERVER` | With Postgres | Hostname of DB (private hostname preferred). |
| `DB_PORT` | No | Default `5432`. |
| `BINANCE_API_KEY` | **Yes to trade** | Exchange key. |
| `BINANCE_API_SECRET` | **Yes to trade** | Exchange secret. |
| `PORT` | Platform may set | Container listens on `8000` by default; map LB → 8000. |
| `GUNICORN_WORKERS` | No | Default `2`; raise on larger CPU (e.g. `2–4 × vCPU`). |
| `GUNICORN_THREADS` | No | Default `4`. |
| `GUNICORN_TIMEOUT` | No | Default `60`. |
| `TRADE_SYMBOL` | No | Default `BTCBUSD`. |
| `TRADE_LEVERAGE` | No | Default `10`. |
| `TRADE_NOTIONAL_USD` | No | Default `20` (base notional before leverage sizing in code). |
| `ALLOWED_ALERT_IPS` | No | Comma-separated; defaults to known TradingView IPs. |
| `CREATE_SUPERUSER` | No | `1` to create admin on first boot (with username/password below). |
| `DJANGO_SUPERUSER_USERNAME` | Optional | Admin user. |
| `DJANGO_SUPERUSER_PASSWORD` | Optional | Admin password. |
| `DJANGO_SUPERUSER_EMAIL` | Optional | Admin email. |
| `ALERT_TIMEZONE` | No | Default `Asia/Kolkata` for alert timestamps. |

**Networking**

- Inbound: **443** (HTTPS) to LB; LB → container **8000**.
- Outbound: HTTPS to Binance and (if applicable) package registries only at build time.
- DB: private network / VPC security group — app SG → Postgres SG on **5432**.

---

### Path A — Fastest: Docker Compose on a VM (any cloud VPS)

Works on **AWS EC2, GCP Compute Engine, Azure VM, DigitalOcean Droplet, Hetzner, Linode**, etc.

1. **Create a VM** (Ubuntu 22.04+), open ports **22** (SSH) and **80/443** (or only 443 if you terminate TLS on a LB).
2. Install Docker Engine + Compose plugin.
3. Clone the repo (or only copy `docker-compose.yml` + `.env` if you pull a prebuilt image).
4. Create `.env` from `.env.example` and fill secrets. For a **managed DB**, set `DB_SERVER` to the managed hostname and you can **remove the `db` service** or leave it unused; point `DB_SERVER` at the managed instance and set `DB_USER`/`DB_PASS`.
5. Log in to GHCR (if using the published image):

   ```bash
   echo "$CR_PAT" | docker login ghcr.io -u YOUR_GITHUB_USER --password-stdin
   export IMAGE_NAME=ghcr.io/pankajrathi95/python-trading-bot:latest
   ```

6. Start:

   ```bash
   docker compose pull   # if using registry image
   # or: docker compose build
   docker compose up -d
   docker compose ps
   curl -fsS http://127.0.0.1:8000/admin/login/
   ```

7. Put **Caddy**, **nginx**, or a **cloud load balancer** in front with TLS and proxy to `127.0.0.1:8000`.
8. Point TradingView webhook to `https://<your-domain>/api/alert`.

**Minimal single-container (SQLite — demo only):**

```bash
docker run -d --name python-trading-bot --restart unless-stopped \
  -p 8000:8000 \
  -e DJANGO_SECRET_KEY='…' \
  -e DJANGO_DEBUG=false \
  -e DJANGO_ALLOWED_HOSTS='bot.example.com' \
  -e CSRF_TRUSTED_ORIGINS='https://bot.example.com' \
  -e BINANCE_API_KEY='…' \
  -e BINANCE_API_SECRET='…' \
  ghcr.io/pankajrathi95/python-trading-bot:latest
```

Prefer Postgres for anything that must survive container replacement.

---

### Path B — GitHub Actions CD → SSH VM (built-in)

If you already have a VM with Docker:

1. Merge workflows to `main` so **CD** runs.
2. In GitHub → **Settings → Secrets and variables → Actions**, set:

   - `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, optional `DEPLOY_PORT`
   - `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`
   - `DB_*`, `BINANCE_API_KEY`, `BINANCE_API_SECRET`
3. Create Environment **`production`** (optional protection rules).
4. On each push to `main`, CD builds, pushes GHCR, SSHs in, writes `.env`, runs `docker compose up -d` or `docker run`.

Image: `ghcr.io/<owner>/<repo>:sha-<shortsha>` and `:latest` on default branch.

---

### Path C — Platform PaaS (Render / Railway / Fly.io / Cloud Run / Container Apps)

Common pattern on **all** of these:

1. **Build** from `Dockerfile` (connect GitHub repo) **or** deploy prebuilt GHCR image.
2. Set **port** `8000` (or map platform `PORT` — this image defaults to 8000; if the platform injects `PORT`, entrypoint respects `PORT` for gunicorn bind).
3. Attach **managed Postgres** or external Neon/Supabase; set `DB_*`.
4. Set env vars from the table above.
5. Health check path: `/admin/login/`.
6. Enable **HTTPS** hostname from the platform UI.
7. Add hostname to `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.

**Platform-specific notes**

| Platform | Tips |
|---|---|
| **AWS ECS / Fargate** | Task definition runs the image; ALB target group port 8000; health check `/admin/login/`; secrets from SSM/Secrets Manager; RDS Postgres in same VPC. |
| **AWS App Runner** | Point at ECR/GHCR image; set env; use RDS or external Postgres. |
| **GCP Cloud Run** | Deploy container; set CPU/memory; Cloud SQL Proxy or private IP for Cloud SQL; allow unauthenticated if TradingView must POST without auth header (IP allow-list remains in app). |
| **GCP GKE / GKE Autopilot** | Deployment + Service + Ingress; use Secret for env; Cloud SQL. |
| **Azure Container Apps / App Service (container)** | Deploy image from GHCR/ACR; App Settings = env vars; Azure Database for PostgreSQL; set `CSRF_TRUSTED_ORIGINS` to `https://<app>.azurewebsites.net`. |
| **Azure App Service (code, legacy)** | Uses `.deployment` + `requirements.txt` (no Docker). Prefer container path above for parity with CI. |
| **DigitalOcean App Platform** | Dockerfile deploy; attach DO Managed Postgres; set env; use DO hostname in allowed hosts. |
| **Fly.io** | `fly launch` with Dockerfile; `fly postgres` or external DB; `fly secrets set …`. |
| **Railway / Render** | Connect repo; Dockerfile; add Postgres plugin; set env; public URL → TradingView. |
| **Kubernetes (generic)** | Deployment (1+ replicas only if using **shared Postgres**, not SQLite), Service, Ingress (TLS), ConfigMap/Secret, optional HPA. |

---

### Path D — Kubernetes (sketch)

```yaml
# Conceptual — adjust names/registry
apiVersion: apps/v1
kind: Deployment
metadata:
  name: python-trading-bot
spec:
  replicas: 2
  selector:
    matchLabels:
      app: python-trading-bot
  template:
    metadata:
      labels:
        app: python-trading-bot
    spec:
      containers:
        - name: app
          image: ghcr.io/pankajrathi95/python-trading-bot:latest
          ports:
            - containerPort: 8000
          envFrom:
            - secretRef:
                name: trading-bot-secrets
          readinessProbe:
            httpGet:
              path: /admin/login/
              port: 8000
            initialDelaySeconds: 15
            periodSeconds: 10
          livenessProbe:
            httpGet:
              path: /admin/login/
              port: 8000
            initialDelaySeconds: 40
            periodSeconds: 30
          resources:
            requests:
              cpu: "100m"
              memory: 256Mi
            limits:
              cpu: "1"
              memory: 512Mi
```

Back with a `Service` + `Ingress` (cert-manager for TLS). Store `DJANGO_*`, `DB_*`, `BINANCE_*` in a Kubernetes **Secret**. Use a managed Postgres **outside** the pod (or Helm Bitnami Postgres for non-prod).

---

### Database checklist (managed Postgres)

1. Create DB user/database (`tradebot` / dedicated user).
2. Allow app subnet / security group on **5432** (prefer private IP; SSL if required by provider — may need extra Django `OPTIONS` for SSL in advanced setups).
3. Set `DB_USER` (this switches Django from SQLite to Postgres).
4. On first deploy, entrypoint runs **`migrate`** automatically.
5. Optional: one-off job for `createsuperuser` or set `CREATE_SUPERUSER=1` once.

**Do not** run multiple app replicas with **SQLite** — use Postgres.

---

### TLS & domain

1. Create DNS **A/AAAA** or **CNAME** to LB / platform hostname.
2. Issue certificate (ACM, Google-managed cert, Azure App Service cert, Let’s Encrypt via Caddy/cert-manager).
3. Force HTTPS redirect at the edge.
4. Update:

   ```bash
   DJANGO_ALLOWED_HOSTS=bot.example.com
   CSRF_TRUSTED_ORIGINS=https://bot.example.com
   ```

5. Redeploy / restart the app so settings reload.

---

### TradingView configuration

1. Deploy app and confirm `GET https://<host>/admin/login/` returns **200**.
2. In TradingView alert, set webhook URL:

   ```text
   https://<host>/api/alert
   ```

3. Message body example (must match parser expectations):

   ```json
   {
     "type": "LONG",
     "close_price": {{close}},
     "high_price": {{high}},
     "low_price": {{low}},
     "open_price": {{open}}
   }
   ```

   Use `"SHORT"` for shorts. Load Pine scripts from `ut_bot_pine_script/` as needed.

4. Ensure outbound TradingView IPs are allowed (defaults in `ALLOWED_ALERT_IPS` / `api/views.py`). If TradingView changes IPs, update the env var and restart.
5. Non-allow-listed IPs still get logged but respond **500** — useful for security, important when testing from `curl` (you will see 500 unless you add your IP).

---

### Post-deploy verification

```bash
# Health
curl -fsS https://<host>/admin/login/ | head

# Webhook from an allowed IP only succeeds fully; from laptop expect 500 unless ALLOWED_ALERT_IPS includes you
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://<host>/api/alert \
  -H 'Content-Type: application/json' \
  -d '{"type":"LONG","close_price":1,"high_price":1,"low_price":1,"open_price":1}'

# Logs
docker logs -f python-trading-bot
# or platform log stream / kubectl logs

# Optional perf baseline (from a machine that can reach the host)
python3 scripts/perf_run.py --base-url https://<host> --output perf/cloud_perf.xlsx
```

Check Django admin for **ApiAlert** rows and Binance for orders (start with small `TRADE_NOTIONAL_USD` / testnet if you adapt the client).

---

### Security checklist

- [ ] `DJANGO_DEBUG=false`
- [ ] Strong `DJANGO_SECRET_KEY`
- [ ] Restrict `DJANGO_ALLOWED_HOSTS` (no `*` in real prod)
- [ ] Secrets only in platform secret store / GH Actions secrets — not in git
- [ ] Postgres not publicly open (or IP-restricted)
- [ ] Binance API key limited (IP bind / withdraw disabled)
- [ ] HTTPS only for webhook URL
- [ ] Review `ALLOWED_ALERT_IPS`
- [ ] Run app as non-root (default in Dockerfile)
- [ ] Prefer private image registry access controls on GHCR

---

### Scaling & reliability notes

| Topic | Guidance |
|---|---|
| **Horizontal scale** | Safe with **shared Postgres**; sticky sessions not required for webhook. |
| **Workers** | Increase `GUNICORN_WORKERS` before adding many replicas on small boxes. |
| **DB connections** | Each worker opens connections — watch Postgres `max_connections` or add PgBouncer later. |
| **Idempotency** | Alerts can retry; design/monitor for duplicate orders if TV resends. |
| **Backups** | Enable automated backups on managed Postgres. |
| **Rollbacks** | Redeploy previous image tag (`sha-…`) via CD input `image_tag` or platform rollback. |

---

### Build & promote your own image (any registry)

```bash
# Build
docker build -t YOUR_REGISTRY/python-trading-bot:1.0.0 .

# Push (Docker Hub, ECR, GCR, ACR, GHCR, …)
docker push YOUR_REGISTRY/python-trading-bot:1.0.0

# Run
docker run -d -p 8000:8000 --env-file .env YOUR_REGISTRY/python-trading-bot:1.0.0
```

CI already produces a **gzipped `docker save` artifact** on each CI run — you can load it offline:

```bash
gunzip -c python-trading-bot-<sha>.tar.gz | docker load
```

---

### Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Container exits on start | DB unreachable / bad credentials | Check `DB_*`, security groups, migrate logs |
| `DisallowedHost` | Host not in allow list | Set `DJANGO_ALLOWED_HOSTS` |
| CSRF on admin login | Missing trusted origin | Set `CSRF_TRUSTED_ORIGINS=https://…` |
| Webhook always 500 | Client IP not in allow list | Expected off-TV; add IP to `ALLOWED_ALERT_IPS` for tests |
| 501 on `/api/alert` | Not a POST | Use POST |
| No trades | Missing Binance env | Set `BINANCE_API_KEY` / `BINANCE_API_SECRET` |
| Static 404 in admin | collectstatic failed | Check entrypoint logs; ensure write perms on `staticfiles` |
| GHCR pull denied | Private package | PAT with `read:packages` or make package public |

---

### Quick decision tree

```text
Need it running today on a VM?
  → Path A (Compose + Caddy/nginx) + managed Postgres

Already on GitHub and have a VPS?
  → Path B (CD SSH secrets)

Want least ops (no VM)?
  → Path C (Cloud Run / Container Apps / Render / Railway / Fly)

Enterprise / multi-service mesh?
  → Path D (Kubernetes) + managed Postgres
```

---

### Related docs in-repo

- [`README.md`](../README.md) — product overview and API contract  
- [`.env.example`](../.env.example) — env template  
- [`docker-compose.yml`](../docker-compose.yml) — reference compose stack  
- [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) / [`cd.yml`](../.github/workflows/cd.yml) — automation  

**Disclaimer:** Futures trading is risky. Use small size, understand exchange rules, and treat this stack as personal automation infrastructure—not financial advice.
