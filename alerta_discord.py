import os
import time
import requests

DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

def carregar_jogos():
    itens = {}
    if not os.path.exists("jogos.txt"):
        print("[ERRO] Arquivo jogos.txt não encontrado!")
        return itens

    with open("jogos.txt", "r", encoding="utf-8") as arquivo:
        for numero_linha, linha in enumerate(arquivo, start=1):
            linha_limpa = linha.split("#")[0].strip()
            if not linha_limpa:
                continue
                
            if "=" in linha_limpa:
                app_id, preco = linha_limpa.split("=", 1)
                try:
                    itens[app_id.strip()] = float(preco.strip().replace(",", "."))
                except ValueError:
                    print(f"[AVISO] Preço inválido na linha {numero_linha} do jogos.txt: {linha_limpa}")
    return itens

def enviar_discord(nome, preco_original, preco_atual, desconto, app_id, imagem_url, eh_dlc=False):
    link_loja = f"https://store.steampowered.com/app/{app_id}/"
    tipo = "🧩 DLC em promoção!" if eh_dlc else "🔥 Jogo entrou na meta de preço!"
    
    payload = {
        "username": "Caçador de Promoções",
        "embeds": [
            {
                "title": f"{tipo} {nome}",
                "url": link_loja,
                "color": 3447003 if eh_dlc else 5763719,
                "fields": [
                    {"name": "Preço Atual", "value": f"**R$ {preco_atual:.2f}**", "inline": True},
                    {"name": "Preço Normal", "value": f"~~R$ {preco_original:.2f}~~", "inline": True},
                    {"name": "Desconto", "value": f"**-{desconto}%**", "inline": True}
                ],
                "thumbnail": {"url": imagem_url},
                "footer": {"text": "Clique no título para abrir na Steam"}
            }
        ]
    }
    requests.post(DISCORD_WEBHOOK_URL, json=payload)
    print(f"[OK] Aviso enviado: {nome}")
    time.sleep(1)

def consultar_app(app_id):
    url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&cc=br&l=portuguese"
    try:
        dados = requests.get(url, timeout=10).json()
        jogo = dados.get(str(app_id), {})
        if jogo.get("success"):
            return jogo["data"]
    except Exception as e:
        print(f"[ERRO] ID {app_id}: {e}")
    return None

def verificar_steam():
    if not DISCORD_WEBHOOK_URL:
        print("[ERRO] Variável DISCORD_WEBHOOK_URL não configurada!")
        return

    jogos_monitorados = carregar_jogos()

    for app_id, preco_alvo in jogos_monitorados.items():
        info = consultar_app(app_id)
        if not info:
            continue

        nome = info["name"]
        imagem = info.get("header_image", "")
        eh_dlc = (info.get("type") == "dlc")

        if "price_overview" in info:
            preco_atual = info["price_overview"]["final"] / 100
            preco_original = info["price_overview"]["initial"] / 100
            desconto = info["price_overview"]["discount_percent"]

            print(f"[ITEM] {nome}: R$ {preco_atual:.2f} (-{desconto}%)")
            if preco_atual <= preco_alvo and desconto > 0:
                enviar_discord(nome, preco_original, preco_atual, desconto, app_id, imagem, eh_dlc=eh_dlc)

        time.sleep(1.5)

if __name__ == "__main__":
    verificar_steam()