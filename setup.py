from getpass import getpass
from pathlib import Path

env_path = Path(".env")
if env_path.exists():
    print("A .env file already exists. Keeping it unchanged.")
    raise SystemExit(0)

print("\nVoltix first-time setup")
print("Your keys are entered locally and are not sent to ChatGPT or GitHub.\n")

token = getpass("Paste your Discord bot token (input stays hidden): ").strip()
if not token:
    print("A Discord bot token is required. Nothing was saved.")
    raise SystemExit(1)

groq = getpass("Paste your Groq API key (press Enter to skip AI): ").strip()

lines = [
    "DISCORD_TOKEN=" + token,
    "GROQ_API_KEY=" + groq,
    "AI_BASE_URL=https://api.groq.com/openai/v1",
    "AI_MODEL=openai/gpt-oss-20b",
    "DATABASE_PATH=voltix.sqlite3",
]
env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\nPrivate .env file created. Your secrets were not printed.")
print("Starting Voltix next...")
