# Voltix Bot — Esports Community Bot

Voltix is a Discord bot for esports communities, with a persistent local SQLite database and optional Groq-powered AI.

## Commands included

- AI and strategy: /ai, /strategy, /fortnite-update
- Team and profiles: /roster, /player, /recruit, /teamfinder, /tradingcard
- Match operations: /schedule, /result, /tournament, /scrim, /highlights
- Community: /suggest, /poll, /onboard, /remind
- Progression: /stats, /leaderboard, /performance, /achievements, /battlepass, /economy, /predict
- Moderation and server tools: /administrate, /serverintel, /create

Some features are functional starter implementations, not a complete commercial esports platform. Reminders are saved but are not automatically delivered; predictions use no real money; live Fortnite patch data is not guaranteed by the AI.

## Run on Windows

1. Install Python 3.10 or newer.
2. Download this repository using GitHub's Code → Download ZIP, then extract it.
3. Open the extracted folder in File Explorer.
4. Copy .env.example and rename the copy to .env.
5. Open .env in Notepad and fill in your Discord bot token and Groq API key privately.
6. Open Command Prompt in this folder and run these commands one at a time:

   py -m venv .venv
   .venv\Scripts\activate
   py -m pip install -r requirements.txt
   py main.py

7. Keep the terminal window open while you want the bot online. Close it or press Ctrl+C to stop the bot.

## Environment variables

- DISCORD_TOKEN: Discord bot token. Never share it.
- GROQ_API_KEY: Groq API key. Never share it.
- AI_BASE_URL: defaults to https://api.groq.com/openai/v1.
- AI_MODEL: defaults to openai/gpt-oss-20b; change it if Groq no longer offers that model to your account.
- DATABASE_PATH: optional SQLite path; defaults to voltix.sqlite3.

The bot also accepts AI_API_KEY as a compatibility fallback. Do not commit .env; it is ignored by Git.

## Discord Developer Portal setup

- In Installation / OAuth2, invite the application with the bot and applications.commands scopes.
- Grant only the permissions it needs: View Channels, Send Messages, Embed Links, Read Message History, Add Reactions, and Moderate Members if you want /administrate.
- In Bot settings, make sure the bot token is current. If a token was ever shared publicly, reset it.
- Put the token only in your local .env file.
- After the first successful login, the bot syncs its slash commands globally. Discord may take a short time to display newly synced commands.
- For /administrate, move the Voltix bot role above the members it should moderate.

## Important

This bot does not run just because it exists in the Developer Portal or GitHub. Start python main.py on your PC to connect it to Discord. It will be online only while the process is running and your PC has internet access. The SQLite database is stored locally in the project folder.
