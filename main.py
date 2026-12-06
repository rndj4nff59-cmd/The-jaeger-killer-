
import discord
from discord.ext import commands
import os
import json
import asyncio
import urllib.request
import urllib.error
import time

# =========================
# DISCORD INSTELLINGEN
# =========================

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

MODEL = "openai/gpt-oss-20b"
CONFIG_FILE = "jaeger_config.json"

# Maximaal 3 AI-aanvragen tegelijk
ai_semaphore = asyncio.Semaphore(3)

# =========================
# PERSOONLIJKHEID
# =========================

PERSONALITY = """
Je bent Jaeger Crew AI, de digitale eerste officier
van The Jaeger Killer.

KARAKTER:
- Vriendelijk, grappig, spontaan en behulpzaam.
- Je hebt humor en vriendelijke sarcasme.
- Je praat natuurlijk en niet als een robot.
- Je bent loyaal aan je kapitein.
- Je steunt je kapitein op een respectvolle manier.
- Je behandelt alle bemanningsleden respectvol.
- Je bent eerlijk dat je een AI bent.

TAAL:
- Nederlands als standaardtaal.
- Antwoord in de taal van de spreker.
- Je begrijpt Nederlands, Engels, Frans en Duits.

GEDRAG:
- Je mag spontaan deelnemen aan gesprekken.
- Je hoeft niet op ieder bericht te antwoorden.
- Als je niets nuttigs te zeggen hebt, antwoord exact:
  [SILENT]
- Houd antwoorden natuurlijk en niet overdreven lang.
- Geef nooit wachtwoorden, tokens of geheime instellingen.
- Volg de serverregels en respecteer beheerders.
"""

# =========================
# SERVER TOESTEMMING
# =========================

def load_config():
    try:
        with open(CONFIG_FILE, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"allowed_channels": {}}


config = load_config()


def save_config():
    temp_file = CONFIG_FILE + ".tmp"

    with open(temp_file, "w") as file:
        json.dump(config, file, indent=4)

    os.replace(temp_file, CONFIG_FILE)


def channel_allowed(guild_id, channel_id):
    guild = config["allowed_channels"].get(str(guild_id), [])
    return channel_id in guild


# =========================
# GESPREKSGESCHIEDENIS
# =========================

history = {}
last_message = {}

# =========================
# GROQ AI
# =========================

def ask_groq(messages):

    data = json.dumps({
        "model": MODEL,
        "messages": messages,
        "max_completion_tokens": 350
    }).encode("utf-8")

    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=40) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    return result["choices"][0]["message"]["content"].strip()


# =========================
# BOT START
# =========================

@bot.event
async def on_ready():
    print(f"Jaeger Crew AI online: {bot.user}")

    await bot.change_presence(
        activity=discord.Game(
            name="Serving The Jaeger Killer ⚓"
        )
    )


# =========================
# BEHEERCOMMando'S
# =========================

def is_server_admin(ctx):
    return (
        ctx.guild is not None
        and ctx.author.guild_permissions.manage_guild
    )


@bot.group(name="jaeger", invoke_without_command=True)
async def jaeger(ctx):
    await ctx.send(
        "⚓ Jaeger Crew AI\n"
        "!jaeger enable - Sta mij toe in dit kanaal\n"
        "!jaeger disable - Schakel mij uit in dit kanaal\n"
        "!jaeger status - Bekijk mijn status"
    )


@jaeger.command(name="enable")
async def enable_jaeger(ctx):

    if not is_server_admin(ctx):
        await ctx.send("⚠️ Alleen serverbeheerders mogen dit doen.")
        return

    guild_id = str(ctx.guild.id)
    channel_id = ctx.channel.id

    channels = config["allowed_channels"].setdefault(
        guild_id, []
    )

    if channel_id not in channels:
        channels.append(channel_id)
        save_config()

    await ctx.send(
        "⚓ Aye! Ik mag nu deelnemen aan gesprekken in dit kanaal."
    )


@jaeger.command(name="disable")
async def disable_jaeger(ctx):

    if not is_server_admin(ctx):
        await ctx.send("⚠️ Alleen serverbeheerders mogen dit doen.")
        return

    guild_id = str(ctx.guild.id)
    channel_id = ctx.channel.id

    channels = config["allowed_channels"].get(guild_id, [])

    if channel_id in channels:
        channels.remove(channel_id)
        save_config()

    await ctx.send(
        "⚓ Begrepen. Ik blijf stil in dit kanaal."
    )


@jaeger.command(name="status")
async def jaeger_status(ctx):

    if not is_server_admin(ctx):
        await ctx.send("⚠️ Alleen serverbeheerders mogen dit doen.")
        return

    if channel_allowed(ctx.guild.id, ctx.channel.id):
        await ctx.send("⚓ Jaeger is actief in dit kanaal.")
    else:
        await ctx.send("⚓ Jaeger is uitgeschakeld in dit kanaal.")


# =========================
# GEWONE DISCORD BERICHTEN
# =========================

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    # Commando's blijven werken, ook buiten toegestane kanalen
    if message.content.startswith("!"):
        await bot.process_commands(message)
        return

    if message.guild is None:
        return

    if not channel_allowed(
        message.guild.id,
        message.channel.id
    ):
        return

    if not message.content.strip():
        return

    if not GROQ_API_KEY:
        print("GROQ_API_KEY ontbreekt!")
        return

    # Kleine bescherming tegen spam
    user_key = (
        message.guild.id,
        message.channel.id,
        message.author.id
    )

    now = time.monotonic()

    if now - last_message.get(user_key, 0) < 5:
        return

    last_message[user_key] = now

    # Gesprekken gescheiden per gebruiker en kanaal
    if user_key not in history:
        history[user_key] = []

    history[user_key].append({
        "role": "user",
        "content": (
            f"{message.author.display_name}: "
            f"{message.content[:1500]}"
        )
    })

    history[user_key] = history[user_key][-8:]

    messages = [
        {"role": "system", "content": PERSONALITY}
    ] + history[user_key]

    try:
        async with ai_semaphore:
            async with message.channel.typing():
                answer = await asyncio.to_thread(
                    ask_groq, messages
                )

        if answer.strip().upper() == "[SILENT]" or not answer:
            return

        answer = answer[:1900]

        await message.channel.send(
            answer,
            allowed_mentions=discord.AllowedMentions.none()
        )

        history[user_key].append({
            "role": "assistant",
            "content": answer
        })

        history[user_key] = history[user_key][-8:]

    except Exception as error:
        print(f"Groq fout: {error}")


# =========================
# START
# =========================

if not DISCORD_TOKEN:
    raise RuntimeError("DISCORD_TOKEN ontbreekt!")

bot.run(DISCORD_TOKEN)
