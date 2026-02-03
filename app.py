import os
import json
import threading
import asyncio
from flask import Flask, render_template, request, redirect, url_for
import discord
from discord.ext import commands

# ================= CONFIG =================
DISCORD_BOT_TOKEN = "MTQ2ODAyOTk4NzQxOTMyODU0NA.Gswbzt.TLTkykFgJFYEMfDaavoqRlv-tVvlmAuNcMByFs"
INTENTS = discord.Intents.default()
INTENTS.members = True
INTENTS.message_content = True

USERS_FILE = "users.json"
SKINS_JSON_FILE = "static/skins.json"

# =========================================

app = Flask(__name__)
bot = commands.Bot(command_prefix="!", intents=INTENTS)


# ---------- Usuários ----------
def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)


# ---------- Skins ----------
def get_all_skins():
    """
    Carrega as skins de um JSON local que tem o formato:
    {"status":200,"data":[{...}, {...}, ...]}
    """
    skins = []
    try:
        with open("static/skins.json", "r", encoding="utf-8") as f:
            raw = json.load(f)

        data = raw.get("data", [])
        if not isinstance(data, list):
            print("❌ O campo 'data' não é uma lista!")
            return []

        for item in data:
            name = item.get("displayName")
            image = item.get("displayIcon")
            rarity = item.get("contentTierUuid", "Unknown")  # pode mapear para nome se tiver tabela
            category = "Unknown"  # se quiser pode mapear por themeUuid ou outra lógica

            if name and image:
                skins.append({
                    "name": name,
                    "image": image,
                    "rarity": rarity,
                    "category": category
                })

    except Exception as e:
        print(f"❌ Erro ao carregar skins locais: {e}")

    return skins


# ---------- Rotas ----------
@app.route("/", methods=["GET", "POST"])
def setup():
    """
    Tela inicial: o usuário digita seu Discord antes de acessar a página de skins.
    """
    if request.method == "POST":
        discord_user = request.form.get("discord_user", "").strip().lower()
        if discord_user:
            return redirect(url_for("skins_page", discord_user=discord_user))
    return render_template("setup.html")

@app.route("/skins/<discord_user>", methods=["GET", "POST"])
def skins_page(discord_user):
    users = load_users()
    user_data = users.get(discord_user.lower(), {})
    prefs = user_data.get("prefs", [])
    skins_list = get_all_skins()

    if request.method == "POST":
        selected_skins = request.form.getlist("skins")
        user_data["prefs"] = selected_skins
        users[discord_user.lower()] = user_data
        save_users(users)
        prefs = selected_skins

    return render_template("skins.html", skins=skins_list, prefs=prefs, discord_user=discord_user.lower())


@app.route("/notify", methods=["POST"])
def notify():
    data = request.get_json(force=True) or {}
    discord_user = str(data.get("discord_user", "")).strip().lower()
    skins = data.get("found_skins", [])

    if not discord_user or not skins:
        return {"error": "user/skins vazios"}, 400

    asyncio.run_coroutine_threadsafe(send_dm(discord_user, skins), bot.loop)
    return {"status": "ok"}, 200

@app.route("/status/<discord_user>", methods=["GET"])
def status(discord_user):
    users = load_users()
    user_data = users.get(discord_user.lower(), {})
    notifications = user_data.get("notifications", [])
    return render_template("status.html", discord_user=discord_user.lower(), notifications=notifications)

@app.route("/skins/<discord_user>", methods=["GET", "POST"])
def skins_page(discord_user):
    users = load_users()
    user_data = users.get(discord_user.lower(), {})
    prefs = user_data.get("prefs", [])
    skins_list = get_all_skins()
    
    # Pega skins da loja diária e verifica match
    daily_store_skins = []
    store_skins = get_daily_store_skins()
    user_prefs = set(prefs)
    
    for store_skin in store_skins:
        if store_skin["name"] in user_prefs:
            daily_store_skins.append(store_skin)
    
    if request.method == "POST":
        selected_skins = request.form.getlist("skins")
        user_data["prefs"] = selected_skins
        users[discord_user.lower()] = user_data
        save_users(users)
        prefs = selected_skins
        
        # Envia alerta se há skins na loja diária
        if daily_store_skins:
            discord_id = request.form.get("discord_id", "")
            if discord_id:
                asyncio.create_task(send_skin_alert(discord_id, daily_store_skins, store_skins, discord_user))

    return render_template("skins.html", 
                         skins=skins_list, 
                         prefs=prefs, 
                         discord_user=discord_user.lower(),
                         daily_store_skins=daily_store_skins)

# ---------- Discord ----------
async def send_dm(discord_user, skins):
    user = None
    if discord_user.isdigit():
        try:
            user = await bot.fetch_user(int(discord_user))
        except:
            pass

    if not user:
        for guild in bot.guilds:
            user = discord.utils.find(lambda m: m.name.lower() == discord_user, guild.members)
            if user:
                break

    if not user:
        print(f"❌ User '{discord_user}' não encontrado!")
        return

    try:
        embed = discord.Embed(
            title="🔥 VALORANT SKINS!",
            description="\n".join(f"• **{skin}**" for skin in skins),
            color=0xff4400
        )
        await user.send(embed=embed)
    except Exception as e:
        print(f"❌ Erro DM: {e}")


def run_flask():
    app.run(host="0.0.0.0", port=5000, debug=False)


@bot.event
async def on_ready():
    print(f"✅ Bot: {bot.user}")


if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    bot.run(DISCORD_BOT_TOKEN)
