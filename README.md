# Voltix Bot — Esports Community Bot

Voltix is a Discord bot for esports communities, with a persistent SQLite database and optional Groq-powered AI.

## Add Voltix to your Discord server

**[Install Voltix](https://discord.com/oauth2/authorize?client_id=1586617564975464511&scope=bot%20applications.commands&permissions=1099514858560)**

The link requests these bot permissions only: View Channels, Send Messages, Embed Links, Read Message History, Add Reactions, and Moderate Members (needed for /administrate), Connect, and Speak (needed for /speak). The person installing the bot must have permission to manage the server.

## Commands included

- AI and strategy: /ai, /strategy, /fortnite-update
- Conversational chat: mention @Voltix in a server or DM Voltix for an AI reply (recent chat context is kept in memory while the bot runs).
- Voice: /speak asks Voltix AI and plays its answer in your current voice channel; /leavevoice disconnects it.
- Team and profiles: /roster, /player, /recruit, /teamfinder, /tradingcard
- Match operations: /schedule, /result, /tournament, /scrim, /highlights
- Community: /suggest, /poll, /onboard, /remind
- Progression: /stats, /leaderboard, /performance, /achievements, /battlepass, /economy, /predict
- Moderation and server tools: /administrate, /serverintel, /create

These are starter implementations, not a complete commercial esports platform. Reminders are saved but not automatically delivered; predictions use virtual points only; live Fortnite patch data is not guaranteed by the AI.

## Important: GitHub Secrets are not local .env

If you chose **B** and added your keys under GitHub → Settings → Secrets and variables → Actions, that is a good place for workflows. However, GitHub Actions secrets are **not automatically available** to a bot running on your Windows computer. The local bot needs its own private `.env` file.

Never put real keys in source files, commits, screenshots, or chat. Keep `.env` on your computer; it is excluded by `.gitignore`. If a key was ever committed to a public repository, revoke it and replace it.

## Run on Windows

1. Install Python 3.10 or newer.
2. Download this repository using GitHub's Code → Download ZIP, then extract it.
3. Open the extracted folder in File Explorer.
4. Double-click `START_VOLTIX.bat`.
5. On first launch, enter your Discord token in the hidden prompt. Enter your Groq key in the next hidden prompt (or press Enter to skip AI). The prompts run locally; the keys are saved to your ignored `.env` file and are not printed.
6. Keep the terminal window open while you want the bot online. Close it or press Ctrl+C to stop it.

If you prefer manual setup, copy `.env.example` to `.env`, fill in `DISCORD_TOKEN` and `GROQ_API_KEY`, then run:

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py main.py
```

## Environment variables

- `DISCORD_TOKEN`: Discord bot token. Never share it.
- `GROQ_API_KEY`: Groq API key. Never share it. AI commands need this key.
- `AI_BASE_URL`: defaults to `https://api.groq.com/openai/v1`.
- `AI_MODEL`: defaults to `openai/gpt-oss-20b`; change it if that model is unavailable to your Groq account.
- `DATABASE_PATH`: optional SQLite path; defaults to `voltix.sqlite3`.

The bot also accepts `AI_API_KEY` as a compatibility fallback.

## Discord Developer Portal settings

I cannot sign in to your Developer Portal or change account settings on your behalf. Set these once:

1. Open **Installation**.
2. Enable **Guild Install**. Select **Discord Provided Link**.
3. Under Guild Install → Default Install Settings, add the `bot` and `applications.commands` scopes.
4. Set the bot permissions to View Channels, Send Messages, Embed Links, Read Message History, Add Reactions, and Moderate Members.
5. Save changes. Use the install link above to add/re-authorize Voltix in your server.
6. Under **Bot → Privileged Gateway Intents**, enable **Message Content Intent** so Voltix can answer when mentioned and in DMs. Keep the bot token private. Save changes.
7. For `/administrate`, move the Voltix bot role above the members it should moderate.

The code syncs its slash commands to each server when the bot starts, then syncs globally. Discord can take a little while to display global commands. Commands such as /schedule, /result, /create, /tournament, /remind, /performance, and /serverintel require the person using them to have the relevant server-management permission. /poll requires Manage Messages from the person using it.

## Online status

GitHub stores the code; it does not keep the Discord bot process running. With the included Windows launcher, Voltix is online only while your computer is on, connected to the internet, and the terminal window remains open. GitHub Actions secrets alone do not host a persistent Discord bot.
