import asyncio
import os
import sqlite3
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
DB_PATH = os.getenv("DATABASE_PATH", "voltix.sqlite3")
AI_KEY = (os.getenv("GROQ_API_KEY") or os.getenv("AI_API_KEY") or "").strip()
AI_BASE = os.getenv("AI_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
CHAT_HISTORY = {}
MAX_CHAT_TURNS = 8


def db(sql, params=(), fetch=False):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        cur = con.execute(sql, params)
        rows = cur.fetchall() if fetch else None
        con.commit()
        return [dict(r) for r in rows] if rows is not None else cur.lastrowid


def init_db():
    statements = [
        "CREATE TABLE IF NOT EXISTS roster(guild INTEGER,user INTEGER,game TEXT,role TEXT,PRIMARY KEY(guild,user))",
        "CREATE TABLE IF NOT EXISTS profiles(guild INTEGER,user INTEGER,game TEXT DEFAULT '',bio TEXT DEFAULT '',PRIMARY KEY(guild,user))",
        "CREATE TABLE IF NOT EXISTS stats(guild INTEGER,user INTEGER,xp INTEGER DEFAULT 0,coins INTEGER DEFAULT 100,wins INTEGER DEFAULT 0,losses INTEGER DEFAULT 0,daily_claim TEXT DEFAULT '',PRIMARY KEY(guild,user))",
        "CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,guild INTEGER,title TEXT,when_text TEXT,opponent TEXT,kind TEXT)",
        "CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY,guild INTEGER,event TEXT,score TEXT,outcome TEXT,created TEXT)",
        "CREATE TABLE IF NOT EXISTS suggestions(id INTEGER PRIMARY KEY,guild INTEGER,user INTEGER,idea TEXT)",
        "CREATE TABLE IF NOT EXISTS tournaments(id INTEGER PRIMARY KEY,guild INTEGER,name TEXT,game TEXT,date_text TEXT,details TEXT)",
        "CREATE TABLE IF NOT EXISTS recruitment(id INTEGER PRIMARY KEY,guild INTEGER,user INTEGER,game TEXT,role TEXT,rank TEXT,details TEXT)",
        "CREATE TABLE IF NOT EXISTS achievements(guild INTEGER,user INTEGER,code TEXT,PRIMARY KEY(guild,user,code))",
        "CREATE TABLE IF NOT EXISTS scrims(id INTEGER PRIMARY KEY,guild INTEGER,host INTEGER,game TEXT,when_text TEXT,slots INTEGER,notes TEXT)",
        "CREATE TABLE IF NOT EXISTS predictions(id INTEGER PRIMARY KEY,guild INTEGER,user INTEGER,match_text TEXT,pick TEXT)",
        "CREATE TABLE IF NOT EXISTS highlights(id INTEGER PRIMARY KEY,guild INTEGER,user INTEGER,title TEXT,url TEXT)",
        "CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY,guild INTEGER,message TEXT,when_text TEXT)"
    ]
    for sql in statements:
        db(sql)


def gid(interaction):
    return interaction.guild_id or 0


def ensure_stats(guild, user):
    db("INSERT OR IGNORE INTO stats(guild,user) VALUES(?,?)", (guild, user))


async def ask_ai(prompt, context="Voltix esports assistant", history=None):
    if not AI_KEY:
        return "Voltix AI is not configured. Add GROQ_API_KEY privately to your .env file."
    import httpx
    messages = [
        {"role": "system", "content": "You are Voltix AI, the friendly AI assistant for Voltix. Chat naturally, remember the recent conversation supplied below, help with gaming and general questions, and be concise, safe, and honest. Never invent live data. " + context}
    ]
    if history:
        messages.extend(history[-MAX_CHAT_TURNS * 2:])
    messages.append({"role": "user", "content": prompt})
    payload = {"model": AI_MODEL, "messages": messages}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                AI_BASE + "/chat/completions",
                headers={"Authorization": "Bearer " + AI_KEY},
                json=payload
            )
        if response.status_code in (401, 403):
            return "Voltix AI could not authenticate with the AI provider. Check the API key in your private environment settings."
        if response.status_code == 404:
            return f"The AI model '{AI_MODEL}' was not found. Check AI_MODEL in your private environment settings."
        if response.status_code == 429:
            return "The AI provider rate limit was reached. Please wait a moment and try again."
        if response.is_error:
            return f"The AI provider returned HTTP {response.status_code}. Please check the API settings."
        data = response.json()
        answer = data.get("choices", [{}])[0].get("message", {}).get("content")
        if not answer:
            return "The AI provider returned an empty response. Please try again."
        return answer.strip()
    except httpx.TimeoutException:
        return "Voltix AI took too long to respond. Please try again."
    except httpx.RequestError:
        return "Voltix could not reach the AI provider. Check the internet connection and try again."
    except (ValueError, KeyError, IndexError, TypeError):
        return "Voltix received an unexpected response from the AI provider. Please try again."


async def conversational_reply(scope, prompt):
    history = CHAT_HISTORY.get(scope, [])
    answer = await ask_ai(prompt, history=history)
    history.extend([
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": answer}
    ])
    CHAT_HISTORY[scope] = history[-MAX_CHAT_TURNS * 2:]
    return answer


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    is_dm = message.guild is None
    is_mentioned = bot.user is not None and bot.user in message.mentions
    if not (is_dm or is_mentioned):
        await bot.process_commands(message)
        return

    prompt = message.content
    if bot.user is not None:
        prompt = prompt.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "")
    prompt = prompt.strip()
    if not prompt:
        prompt = "Hey Voltix! Introduce yourself and ask how you can help."
    key = (message.guild.id if message.guild else 0, message.author.id)
    async with message.channel.typing():
        answer = await conversational_reply(key, prompt)
    await message.reply(answer[:1900], mention_author=False)
    await bot.process_commands(message)


@bot.event
async def on_ready():
    init_db()
    # Publish commands to each server immediately. Global command registration
    # can take time to propagate, so guild sync makes them appear right away.
    total = 0
    for guild in bot.guilds:
        try:
            bot.tree.copy_global_to(guild=discord.Object(id=guild.id))
            synced = await bot.tree.sync(guild=discord.Object(id=guild.id))
            total += len(synced)
            print(f"Synced {len(synced)} commands to {guild.name} ({guild.id}).")
        except Exception as exc:
            print(f"Could not sync commands to {guild.id}: {exc!r}")
    try:
        global_synced = await bot.tree.sync()
        print(f"Global command sync: {len(global_synced)} commands.")
    except Exception as exc:
        print(f"Global command sync failed: {exc!r}")
    print(f"Voltix online as {bot.user}; synced {total} guild commands across {len(bot.guilds)} servers.")


@bot.tree.command(name="ai", description="Ask Voltix AI an esports or gaming question")
async def ai(interaction: discord.Interaction, prompt: str):
    await interaction.response.defer(thinking=True)
    scope = (gid(interaction), interaction.user.id)
    await interaction.followup.send((await conversational_reply(scope, prompt))[:1900])


@bot.tree.command(name="roster", description="View the roster or add a player")
@app_commands.choices(action=[app_commands.Choice(name="View", value="view"), app_commands.Choice(name="Join roster", value="join")])
async def roster(interaction: discord.Interaction, action: app_commands.Choice[str], game: str = "General", role: str = "Player"):
    if action.value == "join":
        db("INSERT OR REPLACE INTO roster(guild,user,game,role) VALUES(?,?,?,?)", (gid(interaction), interaction.user.id, game[:60], role[:60]))
        return await interaction.response.send_message(f"⚡ {interaction.user.mention} joined the {game} roster as {role}.")
    rows = db("SELECT user,game,role FROM roster WHERE guild=? ORDER BY game,role", (gid(interaction),), True)
    await interaction.response.send_message("⚡ **Voltix Roster**\n" + ("\n".join(f"<@{r['user']}> · {r['game']} · {r['role']}" for r in rows[:30]) if rows else "Roster is empty. Use /roster and choose Join roster."))


@bot.tree.command(name="player", description="View or update your player profile")
async def player(interaction: discord.Interaction, game: str = None, bio: str = None, member: discord.Member = None):
    target = member or interaction.user
    db("INSERT OR IGNORE INTO profiles(guild,user) VALUES(?,?)", (gid(interaction), target.id))
    if target.id == interaction.user.id and (game is not None or bio is not None):
        db("UPDATE profiles SET game=COALESCE(?,game),bio=COALESCE(?,bio) WHERE guild=? AND user=?",
           (game[:60] if game else None, bio[:300] if bio else None, gid(interaction), target.id))
    p = db("SELECT * FROM profiles WHERE guild=? AND user=?", (gid(interaction), target.id), True)[0]
    ensure_stats(gid(interaction), target.id)
    s = db("SELECT * FROM stats WHERE guild=? AND user=?", (gid(interaction), target.id), True)[0]
    e = discord.Embed(title=f"🎮 {target.display_name}", color=0x965CFF)
    e.add_field(name="Game", value=p["game"] or "Not set")
    e.add_field(name="XP", value=str(s["xp"]))
    e.add_field(name="Record", value=f"{s['wins']}W / {s['losses']}L")
    e.add_field(name="Bio", value=p["bio"] or "No bio", inline=False)
    await interaction.response.send_message(embed=e)


@bot.tree.command(name="schedule", description="Publish a match or event")
@app_commands.checks.has_permissions(manage_guild=True)
async def schedule(interaction: discord.Interaction, event: str, when: str, opponent: str = "TBA"):
    db("INSERT INTO events(guild,title,when_text,opponent,kind) VALUES(?,?,?,?,?)", (gid(interaction), event[:100], when[:100], opponent[:100], "match"))
    await interaction.response.send_message(f"⚔️ **{event}** · {when} · vs {opponent}")


@bot.tree.command(name="result", description="Record a result and award player stats")
@app_commands.checks.has_permissions(manage_guild=True)
async def result(interaction: discord.Interaction, event: str, score: str, outcome: str = "recorded", member: discord.Member = None):
    db("INSERT INTO results(guild,event,score,outcome,created) VALUES(?,?,?,?,?)", (gid(interaction), event[:100], score[:80], outcome[:60], datetime.now(timezone.utc).isoformat()))
    if member and outcome.lower() in ("win", "loss"):
        ensure_stats(gid(interaction), member.id)
        col = "wins" if outcome.lower() == "win" else "losses"
        db(f"UPDATE stats SET {col}={col}+1,xp=xp+50 WHERE guild=? AND user=?", (gid(interaction), member.id))
    await interaction.response.send_message(f"📊 Saved result: **{event}** — {score} ({outcome}).")


@bot.tree.command(name="fortnite-update", description="Ask Voltix AI about a Fortnite patch")
async def fortnite_update(interaction: discord.Interaction, topic: str = "latest Fortnite update"):
    await interaction.response.defer(thinking=True)
    answer = await ask_ai(f"Explain this Fortnite update topic: {topic}. If you cannot verify current patch details, say so.")
    await interaction.followup.send(answer[:1900])


@bot.tree.command(name="suggest", description="Send a suggestion to Voltix admins")
async def suggest(interaction: discord.Interaction, idea: str):
    db("INSERT INTO suggestions(guild,user,idea) VALUES(?,?,?)", (gid(interaction), interaction.user.id, idea[:1000]))
    await interaction.response.send_message("✅ Suggestion saved. Thank you!", ephemeral=True)


@bot.tree.command(name="administrate", description="Timeout a member (moderators only)")
@app_commands.checks.has_permissions(moderate_members=True)
async def administrate(interaction: discord.Interaction, member: discord.Member, minutes: app_commands.Range[int, 1, 10080], reason: str = "No reason provided"):
    if interaction.guild is None:
        return await interaction.response.send_message("Use this in a server.", ephemeral=True)
    if member.top_role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
        return await interaction.response.send_message("You cannot moderate an equal or higher role.", ephemeral=True)
    bot_member = interaction.guild.get_member(bot.user.id)
    if bot_member is None or member.top_role >= bot_member.top_role:
        return await interaction.response.send_message("Move the Voltix role above the target member.", ephemeral=True)
    await member.timeout(timedelta(minutes=minutes), reason=reason[:400])
    await interaction.response.send_message(f"🔨 {member.mention} timed out for {minutes} minutes.")


@bot.tree.command(name="create", description="Create an event or tournament post")
@app_commands.choices(kind=[app_commands.Choice(name="Event", value="event"), app_commands.Choice(name="Tournament", value="tournament")])
@app_commands.checks.has_permissions(manage_guild=True)
async def create(interaction: discord.Interaction, kind: app_commands.Choice[str], title: str, details: str, when: str = "TBA"):
    if kind.value == "event":
        db("INSERT INTO events(guild,title,when_text,opponent,kind) VALUES(?,?,?,?,?)", (gid(interaction), title[:100], when[:100], "Community", "event"))
    else:
        db("INSERT INTO tournaments(guild,name,game,date_text,details) VALUES(?,?,?,?,?)", (gid(interaction), title[:100], "General", when[:100], details[:500]))
    await interaction.response.send_message(f"📣 **{title}**\n{details}\nWhen: {when}")


@bot.tree.command(name="tournament", description="Create or list tournaments")
@app_commands.choices(action=[app_commands.Choice(name="List", value="list"), app_commands.Choice(name="Create", value="create")])
@app_commands.checks.has_permissions(manage_guild=True)
async def tournament(interaction: discord.Interaction, action: app_commands.Choice[str], name: str = "Tournament", game: str = "General", date: str = "TBA", details: str = ""):
    if action.value == "create":
        db("INSERT INTO tournaments(guild,name,game,date_text,details) VALUES(?,?,?,?,?)", (gid(interaction), name[:100], game[:60], date[:100], details[:500]))
        return await interaction.response.send_message(f"🏆 Created **{name}** · {game} · {date}")
    rows = db("SELECT name,game,date_text FROM tournaments WHERE guild=? ORDER BY id DESC LIMIT 10", (gid(interaction),), True)
    await interaction.response.send_message("\n".join(f"🏆 **{r['name']}** · {r['game']} · {r['date_text']}" for r in rows) or "No tournaments yet.")


@bot.tree.command(name="leaderboard", description="Show the server XP leaderboard")
async def leaderboard(interaction: discord.Interaction):
    rows = db("SELECT user,xp,wins,losses FROM stats WHERE guild=? ORDER BY xp DESC LIMIT 10", (gid(interaction),), True)
    await interaction.response.send_message("🏅 **Voltix Leaderboard**\n" + ("\n".join(f"{i+1}. <@{r['user']}> · {r['xp']} XP · {r['wins']}W/{r['losses']}L" for i,r in enumerate(rows)) or "No player stats yet."))


@bot.tree.command(name="recruit", description="Post a recruitment listing")
async def recruit(interaction: discord.Interaction, game: str, role: str, rank: str = "Any", details: str = ""):
    db("INSERT INTO recruitment(guild,user,game,role,rank,details) VALUES(?,?,?,?,?,?)", (gid(interaction), interaction.user.id, game[:60], role[:60], rank[:60], details[:400]))
    await interaction.response.send_message(f"📢 {interaction.user.mention} is recruiting · {game} · {role} · {rank}\n{details}")


@bot.tree.command(name="teamfinder", description="Find players recruiting for a game")
async def teamfinder(interaction: discord.Interaction, game: str = "Any"):
    rows = db("SELECT user,game,role,rank,details FROM recruitment WHERE guild=? AND (lower(game)=lower(?) OR lower(?)='any') ORDER BY id DESC LIMIT 10", (gid(interaction), game, game), True)
    await interaction.response.send_message("🔎 **Team Finder**\n" + ("\n\n".join(f"<@{r['user']}> · {r['game']} · {r['role']} · {r['rank']}\n{r['details']}" for r in rows) or "No matching listings."))


@bot.tree.command(name="stats", description="View XP, coins and match record")
async def stats(interaction: discord.Interaction, member: discord.Member = None):
    target = member or interaction.user
    ensure_stats(gid(interaction), target.id)
    s = db("SELECT * FROM stats WHERE guild=? AND user=?", (gid(interaction), target.id), True)[0]
    await interaction.response.send_message(f"📈 **{target.display_name}** · {s['xp']} XP · {s['coins']} coins · {s['wins']}W/{s['losses']}L")


@bot.tree.command(name="achievements", description="View unlocked Voltix achievements")
async def achievements(interaction: discord.Interaction):
    ensure_stats(gid(interaction), interaction.user.id)
    s = db("SELECT xp,wins FROM stats WHERE guild=? AND user=?", (gid(interaction), interaction.user.id), True)[0]
    unlocked = []
    for code, ok in [("100 XP Club", s["xp"] >= 100), ("First Victory", s["wins"] >= 1), ("Ten Wins", s["wins"] >= 10)]:
        if ok:
            db("INSERT OR IGNORE INTO achievements(guild,user,code) VALUES(?,?,?)", (gid(interaction), interaction.user.id, code))
            unlocked.append(code)
    await interaction.response.send_message("🏆 **Achievements**\n" + ("\n".join("• " + x for x in unlocked) if unlocked else "Earn XP and wins to unlock achievements."))


@bot.tree.command(name="battlepass", description="View your Voltix season level")
async def battlepass(interaction: discord.Interaction):
    ensure_stats(gid(interaction), interaction.user.id)
    xp = db("SELECT xp FROM stats WHERE guild=? AND user=?", (gid(interaction), interaction.user.id), True)[0]["xp"]
    await interaction.response.send_message(f"⚡ **Community Season 1** · Level {xp//500+1} · {xp%500}/500 XP to next level.")


@bot.tree.command(name="scrim", description="Create or list community scrims")
@app_commands.choices(action=[app_commands.Choice(name="Create", value="create"), app_commands.Choice(name="List", value="list")])
async def scrim(interaction: discord.Interaction, action: app_commands.Choice[str], game: str = "General", when: str = "TBA", slots: app_commands.Range[int, 2, 50] = 10, notes: str = ""):
    if action.value == "create":
        db("INSERT INTO scrims(guild,host,game,when_text,slots,notes) VALUES(?,?,?,?,?,?)", (gid(interaction), interaction.user.id, game[:60], when[:100], slots, notes[:300]))
        return await interaction.response.send_message(f"🎯 Scrim created · {game} · {when} · {slots} slots.")
    rows = db("SELECT host,game,when_text,slots,notes FROM scrims WHERE guild=? ORDER BY id DESC LIMIT 10", (gid(interaction),), True)
    await interaction.response.send_message("🎯 **Scrims**\n" + ("\n\n".join(f"<@{r['host']}> · {r['game']} · {r['when_text']} · {r['slots']} slots\n{r['notes']}" for r in rows) or "No scrims listed."))


@bot.tree.command(name="economy", description="Check balance or claim daily virtual coins")
@app_commands.choices(action=[app_commands.Choice(name="Balance", value="balance"), app_commands.Choice(name="Daily reward", value="daily")])
async def economy(interaction: discord.Interaction, action: app_commands.Choice[str]):
    ensure_stats(gid(interaction), interaction.user.id)
    claimed = False
    if action.value == "daily":
        row = db("SELECT daily_claim FROM stats WHERE guild=? AND user=?", (gid(interaction), interaction.user.id), True)[0]
        now = datetime.now(timezone.utc)
        last = datetime.fromisoformat(row["daily_claim"]) if row["daily_claim"] else None
        if last is not None and now - last < timedelta(hours=24):
            remaining = timedelta(hours=24) - (now - last)
            hours = int(remaining.total_seconds() // 3600)
            minutes = int((remaining.total_seconds() % 3600) // 60)
            return await interaction.response.send_message(f"⏳ You already claimed your daily reward. Try again in {hours}h {minutes}m.", ephemeral=True)
        db("UPDATE stats SET coins=coins+25,xp=xp+10,daily_claim=? WHERE guild=? AND user=?", (now.isoformat(), gid(interaction), interaction.user.id))
        claimed = True
    s = db("SELECT coins,xp FROM stats WHERE guild=? AND user=?", (gid(interaction), interaction.user.id), True)[0]
    await interaction.response.send_message(f"🪙 {s['coins']} coins · {s['xp']} XP" + (" · Daily reward +25 coins, +10 XP!" if claimed else ""))


@bot.tree.command(name="predict", description="Save a friendly prediction for virtual points")
async def predict(interaction: discord.Interaction, match: str, pick: str):
    db("INSERT INTO predictions(guild,user,match_text,pick) VALUES(?,?,?,?)", (gid(interaction), interaction.user.id, match[:100], pick[:100]))
    await interaction.response.send_message(f"🔮 Prediction saved: **{match}** — **{pick}**. Virtual points only; no real-money betting.")


@bot.tree.command(name="highlights", description="Submit or view community highlights")
@app_commands.choices(action=[app_commands.Choice(name="Submit", value="submit"), app_commands.Choice(name="Latest", value="latest")])
async def highlights(interaction: discord.Interaction, action: app_commands.Choice[str], title: str = "Community highlight", url: str = ""):
    if action.value == "submit":
        if not url.startswith(("https://", "http://")):
            return await interaction.response.send_message("Please provide a valid link.", ephemeral=True)
        db("INSERT INTO highlights(guild,user,title,url) VALUES(?,?,?,?)", (gid(interaction), interaction.user.id, title[:100], url[:500]))
        return await interaction.response.send_message("✨ Highlight submitted!")
    rows = db("SELECT user,title,url FROM highlights WHERE guild=? ORDER BY id DESC LIMIT 5", (gid(interaction),), True)
    await interaction.response.send_message("✨ **Highlights**\n" + ("\n".join(f"<@{r['user']}> · **{r['title']}** · {r['url']}" for r in rows) or "No highlights yet."))


@bot.tree.command(name="poll", description="Create a community poll")
@app_commands.checks.has_permissions(manage_messages=True)
async def poll(interaction: discord.Interaction, question: str, option_a: str, option_b: str, option_c: str = ""):
    options = [option_a, option_b] + ([option_c] if option_c else [])
    embed = discord.Embed(title="📊 Community Poll", description=question[:250], color=0x965CFF)
    for emoji, option in zip(["🇦", "🇧", "🇨"], options):
        embed.add_field(name=emoji, value=option[:200], inline=False)
    await interaction.response.send_message(embed=embed)
    msg = await interaction.original_response()
    for emoji in ["🇦", "🇧", "🇨"][:len(options)]:
        await msg.add_reaction(emoji)


@bot.tree.command(name="strategy", description="Ask Voltix AI for a game strategy breakdown")
async def strategy(interaction: discord.Interaction, game: str, situation: str):
    await interaction.response.defer(thinking=True)
    await interaction.followup.send((await ask_ai(f"Give practical strategy for {game}. Situation: {situation}"))[:1900])


@bot.tree.command(name="tradingcard", description="Show a player's Voltix trading card")
async def tradingcard(interaction: discord.Interaction, member: discord.Member = None):
    target = member or interaction.user
    ensure_stats(gid(interaction), target.id)
    s = db("SELECT xp,wins,losses FROM stats WHERE guild=? AND user=?", (gid(interaction), target.id), True)[0]
    e = discord.Embed(title=f"⚡ VOLTIX PLAYER CARD · {target.display_name}", color=0x965CFF)
    e.set_thumbnail(url=target.display_avatar.url)
    e.add_field(name="Level", value=str(s["xp"]//500+1))
    e.add_field(name="XP", value=str(s["xp"]))
    e.add_field(name="Record", value=f"{s['wins']}W / {s['losses']}L")
    await interaction.response.send_message(embed=e)


@bot.tree.command(name="remind", description="Save a reminder for admins")
@app_commands.checks.has_permissions(manage_guild=True)
async def remind(interaction: discord.Interaction, message: str, when: str):
    db("INSERT INTO reminders(guild,message,when_text) VALUES(?,?,?)", (gid(interaction), message[:300], when[:100]))
    await interaction.response.send_message(f"⏰ Reminder saved: {message} · {when}. Automatic delivery is not enabled yet.")


@bot.tree.command(name="performance", description="Award XP for player performance")
@app_commands.checks.has_permissions(manage_guild=True)
async def performance(interaction: discord.Interaction, member: discord.Member, xp: app_commands.Range[int, 1, 1000], note: str = "Match performance"):
    ensure_stats(gid(interaction), member.id)
    db("UPDATE stats SET xp=xp+? WHERE guild=? AND user=?", (xp, gid(interaction), member.id))
    await interaction.response.send_message(f"📈 Awarded {xp} XP to {member.mention}. {note[:150]}")


@bot.tree.command(name="onboard", description="Welcome a member and show starter commands")
async def onboard(interaction: discord.Interaction, member: discord.Member = None):
    target = member or interaction.user
    e = discord.Embed(title=f"⚡ Welcome to Voltix, {target.display_name}!", description="Get started:\n1. /player — set your profile\n2. /roster — join the team\n3. /teamfinder — find teammates\n4. /schedule — see events\n5. /ai — ask Voltix AI", color=0x38DDE5)
    await interaction.response.send_message(content=target.mention, embed=e)


@bot.tree.command(name="serverintel", description="Show a basic server intelligence snapshot")
@app_commands.checks.has_permissions(manage_guild=True)
async def serverintel(interaction: discord.Interaction):
    g = interaction.guild
    if g is None:
        return await interaction.response.send_message("Use this in a server.", ephemeral=True)
    e = discord.Embed(title=f"🧠 {g.name} · Server Intelligence", color=0x965CFF)
    e.add_field(name="Members", value=str(g.member_count or "Unavailable"))
    e.add_field(name="Channels", value=str(len(g.channels)))
    e.add_field(name="Roles", value=str(len(g.roles)))
    e.add_field(name="Created", value=discord.utils.format_dt(g.created_at, style="D"))
    await interaction.response.send_message(embed=e, ephemeral=True)


@bot.tree.command(name="speak", description="Ask Voltix AI and hear its answer in your voice channel")
async def speak(interaction: discord.Interaction, prompt: str):
    member = interaction.user
    voice_state = getattr(member, "voice", None)
    if voice_state is None or voice_state.channel is None:
        return await interaction.response.send_message(
            "Join a voice channel first, then use /speak.", ephemeral=True
        )
    await interaction.response.defer(thinking=True)
    scope = (gid(interaction), interaction.user.id)
    answer = await conversational_reply(scope, prompt)
    if answer.startswith("Voltix AI is not configured") or answer.startswith("Voltix AI could not") or answer.startswith("The AI "):
        return await interaction.followup.send(answer[:1900], ephemeral=True)
    spoken_text = answer[:1800]
    audio_path = None
    try:
        import edge_tts
        import tempfile
        import shutil
        if shutil.which("ffmpeg") is None:
            return await interaction.followup.send(
                "Voice playback needs FFmpeg installed and added to PATH on the computer running Voltix.",
                ephemeral=True
            )
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as audio_file:
            audio_path = audio_file.name
        tts = edge_tts.Communicate(spoken_text, voice="en-US-AriaNeural")
        await tts.save(audio_path)
        voice_client = interaction.guild.voice_client if interaction.guild else None
        if voice_client is None:
            voice_client = await voice_state.channel.connect()
        elif voice_client.channel != voice_state.channel:
            await voice_client.move_to(voice_state.channel)
        if voice_client.is_playing():
            os.remove(audio_path)
            return await interaction.followup.send(
                "I'm already speaking. Try again in a moment.", ephemeral=True
            )
        def cleanup(error):
            try:
                if audio_path and os.path.exists(audio_path):
                    os.remove(audio_path)
            except OSError:
                pass
            if error:
                print(f"Voltix voice playback error: {error!r}")
        voice_client.play(discord.FFmpegPCMAudio(audio_path), after=cleanup)
        await interaction.followup.send("🔊 **Voltix:** " + answer[:1700])
    except Exception as exc:
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)
        print(f"Voltix TTS error: {exc!r}")
        await interaction.followup.send(
            "I couldn't start voice playback. Make sure FFmpeg is installed and the bot has Connect and Speak permissions.",
            ephemeral=True
        )


@bot.tree.command(name="leavevoice", description="Disconnect Voltix from your voice channel")
async def leavevoice(interaction: discord.Interaction):
    voice_client = interaction.guild.voice_client if interaction.guild else None
    if voice_client is None:
        return await interaction.response.send_message("I'm not in a voice channel.", ephemeral=True)
    if voice_client.channel != getattr(getattr(interaction.user, "voice", None), "channel", None):
        return await interaction.response.send_message(
            "Join my voice channel to disconnect me.", ephemeral=True
        )
    await voice_client.disconnect()
    await interaction.response.send_message("👋 Voltix left the voice channel.")


@bot.tree.error
async def command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        message = "You do not have permission to use this command."
    else:
        print(f"Command error: {error!r}")
        message = "The command failed. Check the bot console."
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


async def run():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing. Add it to your private .env file.")
    init_db()
    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(run())
