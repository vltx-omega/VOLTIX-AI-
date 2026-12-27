import asyncio
import os
from datetime import timedelta
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    synced = await bot.tree.sync()
    print(f"Voltix Bot online as {bot.user}; synced {len(synced)} commands.")

@bot.tree.command(name="ai", description="Ask Voltix AI a gaming or esports question")
@app_commands.describe(prompt="What do you want to ask?")
async def ai(interaction: discord.Interaction, prompt: str):
    await interaction.response.defer(thinking=True)
    try:
        from api import ask_ai
        answer = await ask_ai(prompt, f"Discord server: {interaction.guild.name if interaction.guild else 'DM'}")
        await interaction.followup.send(answer[:1900])
    except Exception:
        await interaction.followup.send("Voltix AI is unavailable. Check that the AI provider key and settings are configured.")

@bot.tree.command(name="roster", description="View the Voltix esports roster")
async def roster(interaction: discord.Interaction):
    embed = discord.Embed(title="⚡ Voltix Esports Roster", description="The roster has not been published yet.", color=0x965CFF)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="schedule", description="Publish an upcoming match or event")
@app_commands.checks.has_permissions(manage_guild=True)
async def schedule(interaction: discord.Interaction, event: str, when: str, opponent: str = "TBA"):
    embed = discord.Embed(title="⚔️ Upcoming Match", color=0x38DDE5)
    embed.add_field(name="Event", value=event, inline=False)
    embed.add_field(name="When", value=when, inline=True)
    embed.add_field(name="Opponent", value=opponent, inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="suggest", description="Send a private suggestion to the Voltix team")
async def suggest(interaction: discord.Interaction, idea: str):
    await interaction.response.send_message("Your suggestion was received privately.", ephemeral=True)
    print(f"Suggestion from {interaction.user}: {idea}")

@bot.tree.command(name="admin", description="Timeout a member")
@app_commands.checks.has_permissions(moderate_members=True)
async def admin(interaction: discord.Interaction, member: discord.Member, minutes: app_commands.Range[int, 1, 10080], reason: str = "No reason provided"):
    if interaction.guild is None:
        return await interaction.response.send_message("Use this command in a server.", ephemeral=True)
    if member.top_role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
        return await interaction.response.send_message("You cannot moderate a member with an equal or higher role.", ephemeral=True)
    bot_member = interaction.guild.get_member(bot.user.id)
    if bot_member is None or member.top_role >= bot_member.top_role:
        return await interaction.response.send_message("Move the Voltix bot role above the target member's role.", ephemeral=True)
    await member.timeout(timedelta(minutes=minutes), reason=reason)
    await interaction.response.send_message(f"{member.mention} timed out for {minutes} minutes.")

@bot.tree.error
async def command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    msg = "You do not have permission to use this command." if isinstance(error, app_commands.MissingPermissions) else "The command failed. Check the bot logs."
    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)

async def run():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing. Add it to your private host environment variables.")
    async with bot:
        await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(run())
