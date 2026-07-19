# Twitter Trends Dashboard

![CI](https://github.com/dkessavane/twitter-dashboard/actions/workflows/deploy.yml/badge.svg)

Real-time Twitter/X trending hashtag tracker with sentiment analysis, 24h charts, and Slack spike alerts - deployed automatically via GitHub Actions on an Oracle Cloud free-tier VPS.

## Screenshot

> *(add a screenshot of the running dashboard here)*

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Oracle Cloud VPS                      │
│                                                          │
│  ┌───────────┐   every hour   ┌────────────────────┐     │
│  │APScheduler│ ───────────► │ Nitter scraper       │     │
│  └───────────┘                └────────┬───────────┘     │
│                                       │                  │
│                              ┌────────▼───────────┐      │
│                              │ PostgreSQL         │      │
│                              └────────┬───────────┘      │
│                                       │                  │
│  ┌──────────────────────────────────── ▼ ─────────────┐  │
│  │ Flask API  /api/trends  /api/sentiment /api/history│  │
│  └────────────────────────────────────────────────────┘  │
│                       │                                  │
│              ┌────────▼────────┐                         │
│              │Chart.js frontend│                         │
│              └─────────────────┘                         │
│                                                          │
│  ┌──────────────────────────────────────────────────┐    │
│  │ Spike detector → Slack alert (+500% in 1 hour)   │    │
│  └──────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────┘

GitHub push → Actions: test → build → push Docker Hub → SSH deploy
```

## Features

- Scrapes trending hashtags from Nitter (no API key required)
- VADER sentiment analysis on recent tweets per hashtag
- Interactive Chart.js 24h volume history
- Positive/neutral/negative badges per trend
- Auto-refresh every 60 seconds
- Slack alert when a hashtag spikes +500% in one hour
- Fully automated CI/CD with GitHub Actions

## Local setup

```bash
git clone https://github.com/dkessavane/twitter-dashboard
cd twitter-dashboard
cp .env.example .env          # edit credentials if needed
docker compose up --build
```

Open `http://localhost:5000`

## Running tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

## Importing reviewed X exports

If you already review X/Twitter posts through Xquik or TweetClaw, export the
approved posts as CSV, JSON, JSONL, or NDJSON and import them into the existing
trend and sentiment tables:

```bash
python app/tweetclaw_import.py path/to/tweetclaw-export.jsonl
```

The importer reads common text fields such as `text`, `full_text`, `content`,
and `tweet_text`, extracts hashtags from either a hashtag column or the post
text, runs the existing VADER sentiment scoring, and stores one summary row per
hashtag. Posts without hashtags are grouped under `#imported` so the dashboard
still shows the reviewed source volume.

See the [Xquik MCP documentation](https://docs.xquik.com/mcp/overview) and
[TweetClaw source](https://github.com/Xquik-dev/tweetclaw) for export and setup
details.

Xquik is an independent third-party service. Not affiliated with X Corp.
"Twitter" and "X" are trademarks of X Corp.

## GitHub Actions secrets required

| Secret | Description |
|---|---|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token |
| `VPS_HOST` | IP address of your Oracle Cloud VM |
| `VPS_USER` | SSH user (e.g. `ubuntu`) |
| `VPS_SSH_KEY` | Private SSH key for the VPS |

## VPS setup (Oracle Cloud free tier)

```bash
# On the VPS (Ubuntu 22.04)
sudo apt update && sudo apt install -y docker.io docker-compose-plugin
sudo usermod -aG docker $USER
mkdir ~/twitter-dashboard
# Copy docker-compose.yml + .env to ~/twitter-dashboard/
docker compose up -d
```

## Slack alerts

1. Create a Slack app at https://api.slack.com/apps
2. Add `chat:write` scope under OAuth
3. Install the app to your workspace and copy the Bot Token
4. Set `SLACK_BOT_TOKEN` and `SLACK_CHANNEL` in your `.env`

## Stack

- **Backend**: Python 3.12, Flask, APScheduler, psycopg2, VADER
- **Frontend**: Vanilla JS, Chart.js 4
- **Database**: PostgreSQL 16
- **Infra**: Docker, GitHub Actions, Oracle Cloud (free tier)
- **Alerts**: Slack SDK
