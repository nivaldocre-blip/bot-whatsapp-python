import os
import requests
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse

app = FastAPI()

# Essas chaves você vai colocar nas variáveis de ambiente do Render (não precisa colar na mão no código)
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "meu_token_secreto_123")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "")


@app.get("/webhook")
async def verificar_webhook(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(content=challenge, status_code=200)
    return PlainTextResponse(content="Token invalido", status_code=403)


@app.post("/webhook")
async def receber_mensagem(request: Request):
    body = await request.json()

    try:
        entry = body["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]

        if "messages" not in value:
            return {"status": "sem_mensagem"}

        msg = value["messages"][0]
        if msg.get("type") != "text":
            return {"status": "nao_e_texto"}

        remetente = msg["from"]
        texto = msg["text"]["body"].strip().lower()

        # Regras básicas do bot (edite aqui as respostas do seu FAQ)
        if texto in ["oi", "ola", "olá", "menu"]:
            resposta = (
                "Olá! Como posso ajudar?\n"
                "1 - Horário de atendimento\n"
                "2 - Preços e serviços\n"
                "3 - Falar com atendente"
            )
        elif texto == "1":
            resposta = "Nosso atendimento funciona de segunda a sexta, das 8h às 18h."
        elif texto == "2":
            resposta = "Temos opções a partir de R$ 100. Quer saber de algum serviço específico?"
        elif texto == "3":
            resposta = "Certo! Vou encaminhar sua mensagem para um atendente humano."
        else:
            resposta = "Não entendi. Digite *menu* para ver as opções."

        enviar_whatsapp(remetente, resposta)
        return {"status": "respondido"}

    except Exception as erro:
        return {"status": "erro", "detalhe": str(erro)}


def enviar_whatsapp(para_numero: str, mensagem: str):
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        return

    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": para_numero,
        "type": "text",
        "text": {"body": mensagem},
    }
    requests.post(url, headers=headers, json=payload, timeout=10)