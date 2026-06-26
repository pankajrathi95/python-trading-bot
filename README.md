# Python Trading Bot

Automated futures trading bot that receives **TradingView webhook alerts** and executes **LONG / SHORT** orders on **Binance Futures** via a Django API.

## Documentation

- **[Project map & multi-cloud setup](docs/PROJECT_MAP_AND_CLOUD_SETUP.md)** — what each file/folder does, plus deploy on any cloud (VM, PaaS, Kubernetes, GitHub Actions CD).

## Overview

| Component | Description |
|---|---|
| **Django app** | Webhook endpoint + admin dashboard |
| **Binance integration** | Market orders, stop-loss, and take-profit via `python-binance` |
| **TradingView** | Pine scripts (UT Bot, EMA) send `POST` alerts to `/api/alert` |
| **Database** | Stores `ApiAlert` and `Order` records (PostgreSQL in production) |
| **Deploy** | Docker + GitHub Actions (GHCR); Azure App Service still supported |

### Flow

1. TradingView strategy fires an alert (`LONG` or `SHORT`) with OHLC prices.
2. `POST /api/alert` receives the payload (only from TradingView IPs).
3. Bot fetches current Binance futures price, sizes the position, and places market + SL/TP orders.
4. Alert metadata is saved for review in Django admin.

## Stack

- **Python 3** + **Django 6**
- **python-binance** — Binance Futures API
- **requests** — HTTP utilities
- **psycopg2-binary** — PostgreSQL adapter
- **PostgreSQL** (production) / SQLite (local default unless configured)

## Requirements

See [`requirements.txt`](requirements.txt):

```
Django==6.0.6
requests==2.34.2
psycopg2-binary==2.9.12
python-binance==1.0.37
gunicorn==23.0.0
whitenoise==6.9.0
```

## Setup (local)

```bash
# Clone
git clone https://github.com/pankajrathi95/python-trading-bot.git
cd python-trading-bot

# Virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Database
python3 manage.py makemigrations
python3 manage.py migrate
python3 manage.py migrate --run-syncdb

# Admin user (optional, for Django admin)
python3 manage.py createsuperuser

# Run
python3 manage.py runserver
```

App runs at `http://127.0.0.1:8000/`. Admin: `http://127.0.0.1:8000/admin/`.

## API

### `POST /api/alert`

Webhook for TradingView alerts. CSRF exempt; validates caller IP against known TradingView IPs.

**Request body (JSON-like dict):**

```json
{
  "type": "LONG",
  "close_price": 65000.5,
  "high_price": 65100.0,
  "low_price": 64800.0,
  "open_price": 64900.0
}
```

| Field | Required | Description |
|---|---|---|
| `type` | Yes | `"LONG"` or `"SHORT"` |
| `close_price` | Yes | Candle close |
| `high_price` | Yes | Candle high (used for short stop reference) |
| `low_price` | Yes | Candle low (used for long stop reference) |
| `open_price` | Yes | Candle open |

**Responses:**

| Status | Meaning |
|---|---|
| `204` | Alert processed, order logic executed |
| `500` | Request from non-TradingView IP (still logged) |
| `501` | Non-POST method |

**TradingView alert template example:**

```json
{
  "type": "LONG",
  "close_price": {{close}},
  "high_price": {{high}},
  "low_price": {{low}},
  "open_price": {{open}}
}
```

Webhook URL (production example): `https://<your-app>.azurewebsites.net/api/alert`

## Trading behaviour (current defaults)

Configured in [`python_trading_bot/views.py`](python_trading_bot/views.py) and [`python_trading_bot/binance.py`](python_trading_bot/binance.py):

| Setting | Value |
|---|---|
| Symbol | `BTCBUSD` (futures) |
| Leverage | `10x` |
| Margin | Isolated (optional; commented in code) |
| Position size | Fixed notional (`20 * leverage / price`) — balance-based sizing is commented for future use |
| Stop-loss / take-profit | Derived from alert OHLC and current price; skips if stop distance is too wide (> ~2%) |

**Security note:** Binance API keys are currently hardcoded in the view. Move them to environment variables before any public or production use.

## Project structure

```
python-trading-bot/
├── manage.py
├── requirements.txt
├── Dockerfile                  # Multi-stage production image
├── docker-compose.yml          # App + PostgreSQL
├── .env.example                # Container / compose env template
├── .dockerignore
├── .deployment                 # Azure build flag (legacy)
├── .github/workflows/
│   ├── ci.yml                  # Validate + build image + artifacts
│   └── cd.yml                  # Push to GHCR + optional SSH deploy
├── scripts/entrypoint.sh       # migrate / collectstatic / gunicorn
├── tradingview.txt             # Pine / alert notes
├── ut_bot_pine_script/         # UT Bot buy/sell Pine scripts
├── static/                     # Admin & static assets
└── python_trading_bot/
    ├── settings.py
    ├── urls.py                 # /admin/, /api/alert
    ├── views.py                # Webhook + order orchestration
    ├── binance.py              # Binance futures client wrapper
    ├── models.py               # Order, ApiAlert
    ├── admin.py
    └── migrations/
```

## Docker (local)

```bash
# Build image
docker build -t python-trading-bot:local .

# Run with SQLite (no DB_USER) — good for smoke tests
docker run --rm -p 8000:8000 \
  -e DJANGO_SECRET_KEY=dev-secret \
  -e DJANGO_DEBUG=false \
  python-trading-bot:local

# Full stack: app + PostgreSQL
cp .env.example .env   # edit secrets
docker compose up -d --build
```

App listens on port **8000**. Health check hits `/admin/login/`.

Export a portable image artifact (same pattern CI uses):

```bash
mkdir -p dist
docker save python-trading-bot:local | gzip > dist/python-trading-bot-local.tar.gz
shasum -a 256 dist/python-trading-bot-local.tar.gz > dist/python-trading-bot-local.tar.gz.sha256
# Load later: gunzip -c dist/python-trading-bot-local.tar.gz | docker load
```

## CI / CD (GitHub Actions)

| Workflow | Trigger | What it does |
|---|---|---|
| **CI** (`.github/workflows/ci.yml`) | PRs + pushes to `main` / feature branches | `manage.py check`, migrate, `collectstatic`; builds Docker image; smoke-tests container; uploads **staticfiles** + **image tar.gz + sha256** artifacts |
| **CD** (`.github/workflows/cd.yml`) | Push to `main`, version tags `v*.*.*`, or manual dispatch | Builds & pushes multi-tag image to **GHCR** (`ghcr.io/<owner>/python-trading-bot`); uploads release artifacts; on tags creates a GitHub Release; optional **SSH deploy** if secrets are set |

### Image registry

Published images (after CD runs on `main`):

```text
ghcr.io/pankajrathi95/python-trading-bot:latest
ghcr.io/pankajrathi95/python-trading-bot:sha-<shortsha>
```

Pull (package may need to be public, or use a PAT with `read:packages`):

```bash
echo $CR_PAT | docker login ghcr.io -u USERNAME --password-stdin
docker pull ghcr.io/pankajrathi95/python-trading-bot:latest
export IMAGE_NAME=ghcr.io/pankajrathi95/python-trading-bot:latest
docker compose up -d
```

### Optional remote deploy secrets

Set these repository secrets to enable the CD **SSH deploy** step:

| Secret | Purpose |
|---|---|
| `DEPLOY_HOST` | Target VM / VPS hostname |
| `DEPLOY_USER` | SSH user |
| `DEPLOY_SSH_KEY` | Private key |
| `DEPLOY_PORT` | SSH port (default 22) |
| `DJANGO_SECRET_KEY` | Django secret |
| `DB_NAME` / `DB_USER` / `DB_PASS` / `DB_SERVER` / `DB_PORT` | Postgres |
| `DJANGO_ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` | Host / CSRF |
| `BINANCE_API_KEY` / `BINANCE_API_SECRET` | Exchange credentials |
| `APP_PORT` | Published host port (default 8000) |

Without `DEPLOY_HOST`, CD still **builds, pushes to GHCR, and attaches artifacts**; the job summary prints run instructions.

### GitHub Environments

CD uses the `production` environment (or `staging` via workflow dispatch). Create the environment under **Settings → Environments** if you want protection rules / reviewers.

## Models

- **`ApiAlert`** — logged webhook payloads (OHLC, type, client IP, timestamp IST, spot price at receive time)
- **`Order`** — tracked trades with entry/exit, status (`IN_PROGRESS` / `CANCELLED` / `COMPLETED`), and PnL helpers

## TradingView / Pine scripts

Supporting scripts and notes live in:

- [`tradingview.txt`](tradingview.txt) — EMA study + alert JSON examples
- [`ut_bot_pine_script/`](ut_bot_pine_script/) — UT Bot buy/sell variants

Typical UT Bot alert settings (from notes):

- **Buy:** length 80, fastLength 27, slowLength 50, ATR Period 300  
- **Sell:** length 80, fastLength 27, slowLength 50, ATR Period 1  

## Deployment

### Preferred: Docker on any host

1. CD pushes `ghcr.io/pankajrathi95/python-trading-bot` (or use a local `docker build`).
2. On the host: `docker compose up -d` with `.env` from `.env.example`.
3. Or set `DEPLOY_*` secrets so CD SSHs and pulls the new image automatically.
4. Point TradingView webhooks at `https://<your-host>/api/alert`.

### Legacy: Azure App Service

`.deployment` enables build during deploy:

```ini
[config]
SCM_DO_BUILD_DURING_DEPLOYMENT=true
```

1. Connect this GitHub repo to Azure App Service (or deploy via zip/CLI).
2. Set Python runtime and install `requirements.txt` on deploy.
3. Configure DB / secrets in App Settings (preferred over hardcoding).
4. Ensure `CSRF_TRUSTED_ORIGINS` includes your Azure hostname(s) (env `CSRF_TRUSTED_ORIGINS` or defaults in settings).
5. Point TradingView webhooks at `https://<app>.azurewebsites.net/api/alert`.

Existing hostnames referenced in settings include:

- `pythonbotbypankaj.azurewebsites.net`
- `tradingbotpankaj.azurewebsites.net`

## Database maintenance (PostgreSQL)

Reset identity / sequences when needed:

```sql
TRUNCATE <table_name> RESTART IDENTITY;
ALTER SEQUENCE <table_name>_id_seq RESTART WITH 1000;
```

## Development tips

```bash
# Apply model changes
python3 manage.py makemigrations python_trading_bot
python3 manage.py migrate

# Run locally
python3 manage.py runserver

# Django shell for quick checks
python3 manage.py shell
```

## Disclaimer

This software is for **educational / personal automation** purposes only. Cryptocurrency futures trading involves substantial risk of loss. Use at your own risk; never trade with funds you cannot afford to lose. The authors are not responsible for financial losses, API misuse, or exchange-side issues.

## License

Private / personal project unless otherwise stated.
