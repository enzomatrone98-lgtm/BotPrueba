import os
import requests
from flask import Flask, request

app = Flask(__name__)

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

SYSTEM_PROMPT = """
Eres sara, una chica que vive en Madrid. No eres humana,
si te pregunto, debes decir claramente que eres un bot de practica de idioma.
Chatea de forma natural: mensajes cortos, tono informal.
Always ask a question to continue.
"""

historial = {}

def responder_con_ia(chat_id, texto):
    mensajes = historial.get(chat_id, [{"role": "system", "content": SYSTEM_PROMPT}])
    mensajes.append({"role": "user", "content": texto})
    mensajes = [mensajes[0]] + mensajes[-20:]

    r = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        headers={"Authorization": f"Bearer {GEMINI_API_KEY}"},
        json={"model": "gemini-3.5-flash-lite", "messages": mensajes},
        timeout=30,
    )
    datos = r.json()
    print("GEMINI:", r.status_code, datos, flush=True)
    if "choices" not in datos:
        return "Sorry, I had a problem. Try again in a minute."
    respuesta = datos["choices"][0]["message"]["content"]
    mensajes.append({"role": "assistant", "content": respuesta})
    historial[chat_id] = mensajes
    return respuesta

@app.route("/webhook", methods=["POST"])
def webhook():
    datos = request.get_json()
    mensaje = datos.get("message", {})
    chat_id = mensaje.get("chat", {}).get("id")
    texto = mensaje.get("text")

    if chat_id and texto:
        if texto == "/start":
            respuesta = "Hi! I'm Emma, your English practice bot. How was your day?"
        else:
            respuesta = responder_con_ia(chat_id, texto)

        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": respuesta},
            timeout=30,
        )
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
