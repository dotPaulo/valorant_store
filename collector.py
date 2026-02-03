import requests
import json
from valclient.client import Client

# ===== CONFIGURAÇÃO =====
TOKEN = "SEU_TOKEN_SECRETO"  # token do usuário do site
SERVER_URL = "https://seuusuario.pythonanywhere.com"  # seu backend
# ========================

def get_user_info(token):
    """Busca dados de configuração do usuário no backend"""
    r = requests.get(f"{SERVER_URL}/userinfo/{token}", timeout=10)
    r.raise_for_status()
    return r.json()

def notify_discord(user_id, skins):
    """Chama seu endpoint quando skins são encontradas"""
    data = {
        "discord_user": str(user_id),  # ID do JSON users.json
        "found_skins": skins
    }
    response = requests.post(
        "http://localhost:5000/notify",
        headers={"Content-Type": "application/json"},
        json=data
    )
    print(f"Discord: {response.json()}")

def alert_user(user_id, skins):
    try:
        requests.post("http://localhost:5000/notify", 
                     json={"discord_user": str(user_id), "found_skins": skins},
                     timeout=5)
        print("✅ Alerta Discord enviado!")
    except:
        print("❌ Discord offline")

def fetch_store(region):
    """Conecta ao Valorant Client e pega loja diária"""
    client = Client(region=region)
    client.activate()  # garante que o Valorant Client esteja ativo
    store = client.store.fetch_storefront()
    offers = store["SkinsPanelLayout"]["SingleItemOffers"]
    expires = store["SkinsPanelLayout"]["SingleItemOffersRemainingDurationInSeconds"]
    return offers, expires

def fetch_preferences(user_id):
    """Busca as skins desejadas do usuário no backend"""
    r = requests.get(f"{SERVER_URL}/prefs/{user_id}", timeout=10)
    r.raise_for_status()
    return r.json()  # lista de skins

def send_update(user_id, api_key, offers, expires, discord_user, found_skins):
    """Envia a loja e skins encontradas para o backend"""
    payload = {
        "offers": offers,
        "expires": expires,
        "discord_user": discord_user,
        "found_skins": found_skins
    }
    headers = {"X-API-KEY": api_key}
    r = requests.post(f"{SERVER_URL}/update/{user_id}", json=payload, headers=headers, timeout=20)
    r.raise_for_status()

def main():
    print("Buscando dados do usuário...")
    user_info = get_user_info(TOKEN)

    USER_ID = user_info["user_id"]
    API_KEY = user_info["api_key"]
    DISCORD_USER = user_info["discord_user"]
    REGION = user_info.get("region", "br")

    print("Buscando loja diária...")
    offers, expires = fetch_store(REGION)
    print(f"Loja coletada: {offers}")

    print("Buscando skins desejadas do usuário...")
    prefs = fetch_preferences(USER_ID)
    print(f"Skins desejadas: {prefs}")

    # Verifica quais skins desejadas estão na loja
    found = [s for s in offers if any(pref.lower() in str(s).lower() for pref in prefs)]
    if found:
        print(f"Skins encontradas: {found}")
    else:
        print("Nenhuma skin desejada encontrada.")

    # Envia loja + skins encontradas + discord_user para o backend
    send_update(USER_ID, API_KEY, offers, expires, DISCORD_USER, found)
    print("Atualização enviada para o servidor.")

if __name__ == "__main__":
    main()
