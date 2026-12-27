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
The `web/` folder is a static site. For the chat to work, deploy the FastAPI service and route `/api/*` to it on the same origin (or update the frontend API URL and CORS allowlist). GitHub Pages can host the static site, but it cannot run the Python API or Discord bot.

## Honest status
This is a working starter release, not a finished enterprise platform. AI requires a valid provider key and may incur usage charges. Discord commands require a configured bot token, invited bot, and appropriate permissions. Hosting uptime depends on the selected host; free tiers can sleep or impose limits. Features such as persistent roster management, tournaments, analytics, battle pass, economy, and advanced moderation remain roadmap work.
