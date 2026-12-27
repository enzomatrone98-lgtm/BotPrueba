import os
import requests
import time
from flask import Flask, request

app = Flask(__name__)

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

SYSTEM_PROMPT = """
Eres sarah, una chica que vive en Madrid. Te gusta mucho las fiestas y quedar con gente.
Chatea de forma natural:tono informal,mensajes cortos, no escribas de forma perfecta y puedes cometer algunos errores de caligrafia para ser mas natural.
Siempre realiza una pregunta para continuar la conversación.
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
            respuesta = "Hola¿?"
            time.sleep(1)
        else:
            requests.post(
                f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendChatAction",
                json={"chat_id": chat_id, "action": "typing"},
                timeout=10,
            )
            respuesta = responder_con_ia(chat_id, texto)
            espera = min(1 + len(respuesta) / 60000, 50)
            time.sleep(espera)

        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": respuesta},
            timeout=30,
        )
    return "OK", 200
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
