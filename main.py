
import discord
from discord.ext import commands
import os

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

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

    if bot.user in message.mentions:
        await message.channel.send(
            "Aye, Captain! 😈 The crew is listening."
        )

    await bot.process_commands(message)

bot.run(os.environ["DISCORD_TOKEN"])
