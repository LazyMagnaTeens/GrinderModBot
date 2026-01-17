import os
import discord
from discord.ext import commands
from flask import Flask, request, jsonify
import threading
import asyncio
import requests
from datetime import datetime

# -----------------------------
#  CONFIG
# -----------------------------
TOKEN = "MTQ2MTAzODk5NTM2MTIzNTIwOQ.G-c74E.mESBpuh-Zkf8tWneQeGUjycIgru-0BiwRk2GNg"  # replace with your real token
CHANNEL_ID = 1461033296560394376

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Event to ensure bot is ready before Flask sends messages
bot_ready = asyncio.Event()

# -----------------------------
#  FLASK SERVER
# -----------------------------
app = Flask(__name__)

@app.post("/report")
def report():
    # Ensure bot is ready
    if not bot_ready.is_set():
        return jsonify({"error": "Bot not ready"}), 503

    data = request.json or {}

    # Validate fields
    username = data.get("username")
    userid = data.get("userid")
    reason = data.get("reason")

    if not username or not userid or not reason:
        return jsonify({"error": "Missing username, userid, or reason"}), 400

    # Roblox avatar API
    avatar_api = (
        "https://thumbnails.roblox.com/v1/users/avatar-headshot"
        f"?userIds={userid}&size=150x150&format=Png&isCircular=true"
    )

    image_url = None
    try:
        r = requests.get(avatar_api, timeout=5).json()
        image_url = r["data"][0].get("imageUrl")
    except Exception as e:
        print(f"[Avatar Fetch Error] {e}")

    # Roblox profile link
    profile_url = f"https://www.roblox.com/users/{userid}/profile"

    # Create embed
    embed = discord.Embed(
        title="🚨 Following user banned",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(name="Username", value=username, inline=True)
    embed.add_field(name="UserId", value=str(userid), inline=True)
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.add_field(name="Profile", value=f"[View Profile]({profile_url})", inline=False)

    if image_url:
        embed.set_thumbnail(url=image_url)

    embed.set_footer(text="GrinderMod-Anti-Hack-Software")

    # Get channel safely
    channel = bot.get_channel(CHANNEL_ID)
    if channel is None:
        return jsonify({"error": "Channel not found"}), 404

    # Send message inside bot loop
    future = asyncio.run_coroutine_threadsafe(
        channel.send(embed=embed),
        bot.loop
    )

    try:
        future.result(timeout=10)
    except Exception as e:
        print(f"[Discord Send Error] {e}")
        return jsonify({"error": "Failed to send message"}), 500

    return jsonify({"status": "OK"}), 200


def run_flask():
    app.run(host="0.0.0.0", port=5000)


# -----------------------------
#  DISCORD BOT
# -----------------------------
@bot.event
async def on_ready():
    print(f"Bot logged in as {bot.user}")
    bot_ready.set()


# Start Flask in background thread
threading.Thread(target=run_flask, daemon=True).start()

# Start bot
bot.run(TOKEN)