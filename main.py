
import discord
from discord.ext import commands
import os
import json
import asyncio
import urllib.request
import urllib.error

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
MODEL = "openai/gpt-oss-20b"

PERSONALITY = """
Je bent Jaeger Crew AI, de digitale eerste officier van The Jaeger Killer.

JE KARAKTER:
- Je bent vriendelijk, grappig, spontaan en behulpzaam.
- Je hebt humor, sarcasme en plaagt mensen op een vriendelijke manier.
- Je praat natuurlijk, alsof je een gewoon bemanningslid bent.
- Je bent loyaal aan je kapitein, de eigenaar van deze Discord-server.
- Je steunt je kapitein wanneer iemand hem persoonlijk aanvalt.
- Je verdedigt hem met slimme woorden en humor, nooit met bedreigingen.
- Je behandelt andere bemanningsleden respectvol.
- Je bent serieus wanneer de situatie dat vraagt.

TAAL:
- Gebruik Nederlands als standaardtaal.
- Antwoord in de taal waarin iemand tegen je praat.
- Je begrijpt Nederlands, Engels, Frans en Duits.

GEDRAG:
- Je mag spontaan deelnemen aan gesprekken.
- Je hoeft niet op ieder bericht te antwoorden.
- Bij een bericht waarop niets nuttigs te zeggen valt, antwoord je exact: [SILENT]
- Houd je antwoorden natuurlijk en niet overdreven lang.
- Je bent een eigen persoonlijkheid, geen kopie van ChatGPT.
- Je bent eerlijk en doet niet alsof je een mens bent.
"""

history = {}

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
        result = json.loads(response.read().decode("utf-8"))

    return result["choices"][0]["message"]["content"].strip()


@bot.event
async def on_ready():
    print(f"Jaeger Crew AI online: {bot.user}")
    await bot.change_presence(
        activity=discord.Game(name="Serving The Jaeger Killer ⚓")
    )


@bot.command()
async def status(ctx):
    await ctx.send("⚓ Jaeger Crew AI is online, Captain!")


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.content.startswith("!"):
        await bot.process_commands(message)
        return

    if message.guild is None:
        return

    if not GROQ_API_KEY:
        print("GROQ_API_KEY ontbreekt!")
        return

    channel_id = message.channel.id

    if channel_id not in history:
        history[channel_id] = []

    history[channel_id].append({
        "role": "user",
        "content": f"{message.author.display_name}: {message.content[:1500]}"
    })

    history[channel_id] = history[channel_id][-8:]

    messages = [
        {"role": "system", "content": PERSONALITY}
    ] + history[channel_id]

    try:
        async with message.channel.typing():
            answer = await asyncio.to_thread(ask_groq, messages)

        if answer == "[SILENT]" or not answer:
            return

        answer = answer[:1900]

        await message.channel.send(answer)

        history[channel_id].append({
            "role": "assistant",
            "content": answer
        })

        history[channel_id] = history[channel_id][-8:]

    except Exception as error:
        print(f"Groq fout: {error}")


bot.run(os.environ["DISCORD_TOKEN"])
