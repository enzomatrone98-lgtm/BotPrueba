import os
import requests
from flask import Flask, request

app = Flask(__name__)

# --- Tus datos (los pondremos como variables, no aquí dentro) ---
VERIFY_TOKEN = os.environ["VERIFY_TOKEN"]          # una contraseña que inventas tú
WHATSAPP_TOKEN = os.environ["WHATSAPP_TOKEN"]      # token de Meta
PHONE_NUMBER_ID = os.environ["PHONE_NUMBER_ID"]    # ID del número de prueba
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]      # clave de tu IA

# --- El personaje para practicar ---
SYSTEM_PROMPT = """
You are Emma, a friendly English practice bot. You are NOT a human,
and if asked, you clearly say you are a bot for language practice.
Chat naturally like on WhatsApp: short messages, informal tone.
The user is learning English (intermediate level).
Correct important mistakes gently in [brackets] and keep the conversation going.
Always ask a question to continue.
"""

# Memoria simple por usuario (se borra si se reinicia el servidor)
historial = {}

def responder_con_ia(numero, texto):
    mensajes = historial.get(numero, [{"role": "system", "content": SYSTEM_PROMPT}])
    mensajes.append({"role": "user", "content": texto})
    mensajes = [mensajes[0]] + mensajes[-20:]  # últimos 20 mensajes

    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
        json={"model": "gpt-4o-mini", "messages": mensajes},
        timeout=30,
    )
    respuesta = r.json()["choices"][0]["message"]["content"]
    mensajes.append({"role": "assistant", "content": respuesta})
    historial[numero] = mensajes
    return respuesta

def enviar_whatsapp(numero, texto):
    requests.post(
        f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages",
        headers={"Authorization": f"Bearer {WHATSAPP_TOKEN}"},
        json={
            "messaging_product": "whatsapp",
            "to": numero,
            "type": "text",
            "text": {"body": texto},
        },
        timeout=30,
    )

@app.route("/webhook", methods=["GET"])
def verificar():
    # Meta llama aquí una vez para comprobar que el servidor es tuyo
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge"), 200
    return "Token incorrecto", 403

@app.route("/webhook", methods=["POST"])
def recibir():
    datos = request.get_json()
    try:
        mensaje = datos["entry"][0]["changes"][0]["value"]["messages"][0]
        numero = mensaje["from"]
        texto = mensaje["text"]["body"]
        respuesta = responder_con_ia(numero, texto)
        enviar_whatsapp(numero, respuesta)
    except (KeyError, IndexError):
        pass  # era una notificación de estado, no un mensaje
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
