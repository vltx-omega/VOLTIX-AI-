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

## Required secrets and AI settings
- `DISCORD_TOKEN`: Discord bot token (for the separate bot process)
- `AI_API_KEY`: API key from your chosen OpenAI-compatible provider. For Groq, paste your Groq key into this variable in the host dashboard.
- `AI_BASE_URL`: For Groq, use `https://api.groq.com/openai/v1`.
- `AI_MODEL`: For Groq, use a currently available model such as `openai/gpt-oss-20b`.

Never paste secrets into chat, source files, commits, screenshots, or public GitHub issues. Set them only in the hosting provider's private Environment settings.

## Render deployment
The included `render.yaml` deploys the website and AI API as one web service. It is configured for Groq's OpenAI-compatible endpoint. During setup, Render will ask for the secret `AI_API_KEY`; enter your Groq key there.
The Discord bot is a separate Gateway process. Deploy it as a Background Worker with start command `python main.py`, and add `DISCORD_TOKEN` and `AI_API_KEY` as private environment variables to that worker. A continuously running Gateway worker requires paid compute on Render; the free web service is suitable for testing the website/API but can spin down when idle.

## Honest status
This is a working starter release, not a finished enterprise platform. AI requires a valid provider key and may incur usage charges. Discord commands require a configured bot token, invited bot, and appropriate permissions. Hosting uptime depends on the selected host; free tiers can sleep or impose limits. Features such as persistent roster management, tournaments, analytics, battle pass, economy, and advanced moderation remain roadmap work.
