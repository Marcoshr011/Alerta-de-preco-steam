# 🎮 Steam Price Alert Bot (Discord Webhook)

Automação desenvolvida em Python para monitorar preços de jogos e DLCs na loja da Steam (região Brasil) e disparar notificações formatadas para um canal do Discord.

## 🚀 Funcionalidades
- **Monitoramento Colaborativo:** Lista de desejos gerenciada via arquivo externo (`jogos.txt`), permitindo que membros do servidor adicionem ou removam títulos sem alterar o código-fonte.
- **Identificação Automática (Jogo vs. DLC):** Consulta a API pública da Steam e adapta automaticamente o título, ícone e cor do card no Discord caso o item seja um jogo base ou uma DLC.
- **Notificações Ricas (Embeds):** Envia cards contendo preço promocional, preço original riscado, percentual de desconto, imagem de capa e link direto para a página da loja.
- **Automação na Nuvem:** Pipeline configurado via GitHub Actions para execução diária agendada (Cron) e disparos manuais sob demanda, mantendo a URL do Webhook protegida via GitHub Secrets.

## 🛠️ Tecnologias Utilizadas
- **Python 3**
- **Biblioteca `requests`** (Consumo de API REST e envio de requisições POST)
- **Steam Storefront API** (`appdetails`)
- **Discord Webhooks**
- **GitHub Actions** (Agendamento automatizado na nuvem)

## ⚙️ Como configurar sua própria cópia

1. Faça um **Fork** deste repositório ou clone para sua máquina:
   ```bash
   git clone [https://github.com/SEU-USUARIO/steam-price-alert.git](https://github.com/SEU-USUARIO/steam-price-alert.git)
