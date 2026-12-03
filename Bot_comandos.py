import os
import re
import base64
import requests
import discord
from discord import app_commands

DISCORD_TOKEN = os.environ.get("DISCORD_BOT_TOKEN")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
REPO = "Marcoshr011/alerta-de-preco-steam"
ARQUIVO_PATH = "jogos.txt"


def extrair_app_id(entrada: str) -> str | None:
    match = re.search(r"/app/(\d+)", entrada)
    if match:
        return match.group(1)
    if entrada.strip().isdigit():
        return entrada.strip()
    return None


def buscar_nome_steam(app_id: str) -> str:
    url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&cc=br&l=brazilian"
    try:
        resp = requests.get(url, timeout=10).json()
        dados = resp.get(str(app_id), {})
        if dados.get("success"):
            return dados["data"].get("name", f"App {app_id}")
    except Exception:
        pass
    return f"App {app_id}"


def ler_arquivo_github():
    url = f"https://api.github.com/repos/{REPO}/contents/{ARQUIVO_PATH}"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    dados = resp.json()
    conteudo = base64.b64decode(dados["content"]).decode("utf-8")
    return conteudo, dados["sha"]


def salvar_arquivo_github(novo_conteudo: str, sha: str, mensagem_commit: str):
    url = f"https://api.github.com/repos/{REPO}/contents/{ARQUIVO_PATH}"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    payload = {
        "message": mensagem_commit,
        "content": base64.b64encode(novo_conteudo.encode("utf-8")).decode("utf-8"),
        "sha": sha,
    }
    resp = requests.put(url, headers=headers, json=payload, timeout=10)
    resp.raise_for_status()


class VigiaBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()


bot = VigiaBot()


@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")


@bot.tree.command(name="adicionar", description="Adiciona ou atualiza um jogo/DLC na lista de monitoramento")
@app_commands.describe(
    jogo="Cole o link da loja Steam ou digite o ID do jogo",
    preco_maximo="Preço máximo desejado (ex: 80 ou 999 para qualquer promoção)",
)
async def adicionar(interaction: discord.Interaction, jogo: str, preco_maximo: float):
    await interaction.response.defer(thinking=True)

    app_id = extrair_app_id(jogo)
    if not app_id:
        await interaction.followup.send("❌ Não consegui identificar o ID da Steam. Cole o link da loja ou apenas o número do ID.")
        return

    nome_jogo = buscar_nome_steam(app_id)
    nova_linha = f"{app_id} = {preco_maximo:.2f} #{nome_jogo}"

    try:
        conteudo, sha = ler_arquivo_github()
        linhas = conteudo.splitlines()
        atualizado = False

        for i, linha in enumerate(linhas):
            limpa = linha.split("#")[0].strip()
            if limpa.startswith(f"{app_id}=") or limpa.startswith(f"{app_id} ="):
                linhas[i] = nova_linha
                atualizado = True
                break

        if not atualizado:
            linhas.append(nova_linha)

        novo_conteudo = "\n".join(linhas) + "\n"
        salvar_arquivo_github(novo_conteudo, sha, f"Bot Discord: {'atualiza' if atualizado else 'adiciona'} {nome_jogo}")

        acao = "atualizado" if atualizado else "adicionado"
        await interaction.followup.send(
            f"✅ **{nome_jogo}** (`{app_id}`) {acao} com alerta para **R$ {preco_maximo:.2f}**!"
        )
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao salvar no GitHub: `{e}`")


@bot.tree.command(name="remover", description="Remove um jogo ou DLC da lista de monitoramento")
@app_commands.describe(jogo="Cole o link da loja Steam ou digite o ID do jogo")
async def remover(interaction: discord.Interaction, jogo: str):
    await interaction.response.defer(thinking=True)

    app_id = extrair_app_id(jogo)
    if not app_id:
        await interaction.followup.send("❌ ID ou link inválido.")
        return

    try:
        conteudo, sha = ler_arquivo_github()
        linhas = conteudo.splitlines()
        novas_linhas = []
        removido = False

        for linha in linhas:
            limpa = linha.split("#")[0].strip()
            if limpa.startswith(f"{app_id}=") or limpa.startswith(f"{app_id} ="):
                removido = True
                continue
            novas_linhas.append(linha)

        if not removido:
            await interaction.followup.send(f"⚠️ O ID `{app_id}` não estava na lista.")
            return

        novo_conteudo = "\n".join(novas_linhas) + "\n"
        salvar_arquivo_github(novo_conteudo, sha, f"Bot Discord: remove ID {app_id}")
        await interaction.followup.send(f"🗑️ ID `{app_id}` removido da lista de monitoramento!")
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao atualizar o GitHub: `{e}`")


@bot.tree.command(name="lista", description="Mostra todos os jogos monitorados no momento")
async def lista(interaction: discord.Interaction):
    await interaction.response.defer(thinking=True)
    try:
        conteudo, _ = ler_arquivo_github()
        itens = []
        for linha in conteudo.splitlines():
            partes_comentario = linha.split("#", 1)
            dados = partes_comentario[0].strip()
            comentario = partes_comentario[1].strip() if len(partes_comentario) > 1 else ""
            if "=" in dados:
                app_id, preco = dados.split("=", 1)
                nome = comentario if comentario else f"ID {app_id.strip()}"
                itens.append(f"• **{nome}** (`{app_id.strip()}`) — até **R$ {preco.strip()}**")

        if not itens:
            await interaction.followup.send("A lista está vazia no momento.")
            return

        texto = "\n".join(itens)
        if len(texto) > 1900:
            texto = texto[:1900] + "\n..."
        await interaction.followup.send(f"📋 **Jogos Monitorados ({len(itens)}):**\n{texto}")
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao ler a lista: `{e}`")


if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
