# Voltix — Esports Command Center

Voltix combines a Discord esports bot with a responsive web dashboard and an AI chat API.

## Included in this repository
- Responsive dark/purple/cyan landing page in `web/`
- FastAPI AI endpoint: `POST /api/chat` and health check: `GET /api/health`
- Discord bot commands: `/ai`, `/roster`, `/schedule`, `/suggest`, `/admin`
- Environment-based secrets; no tokens or API keys belong in source control

## Run locally
1. Install Python 3.10+.
2. Run `python -m venv .venv` and activate it.
3. Run `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and fill in secrets privately.
5. Start the API: `uvicorn api:app --reload`.
6. Serve the website from the same origin or configure a reverse proxy. The frontend calls `/api/chat`.
7. Start the Discord bot separately: `python main.py`.

## Required secrets
- `DISCORD_TOKEN`: Discord bot token
- `AI_API_KEY`: API key from your chosen OpenAI-compatible provider

Optional: `AI_BASE_URL`, `AI_MODEL`, `ALLOWED_ORIGINS`, `DATABASE_PATH`.

## Website deployment
The FastAPI service also serves the static website from `web/`, so one web deployment hosts both the page and `/api/*`. The included `render.yaml` is a deployment blueprint; availability and free-tier limits are controlled by the host. The Discord bot is a separate process and must be run on a host that supports a persistent worker, or started locally with `python main.py`.

## Honest status
This is a working starter release, not a finished enterprise platform. AI requires a valid provider key and may incur usage charges. Discord commands require a configured bot token, invited bot, and appropriate permissions. Hosting uptime depends on the selected host; free tiers can sleep or impose limits. Features such as persistent roster management, tournaments, analytics, battle pass, economy, and advanced moderation remain roadmap work.
