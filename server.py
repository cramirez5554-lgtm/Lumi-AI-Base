import os, json, datetime, asyncio
import requests
import edge_tts
from flask import Flask, request, jsonify, send_from_directory, Response

HERE = os.path.dirname(os.path.abspath(__file__))

env_path = os.path.join(HERE, ".env")
if os.path.exists(env_path):
    for line in open(env_path):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            os.environ[k] = v

app = Flask(__name__)
URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
VOICE = "en-US-AriaNeural"
SYSTEM = """[prompt here]"""


def log_chat(role, text):
    with open(os.path.join(HERE, "chat_log.jsonl"), "a") as f:
        f.write(json.dumps({"time": datetime.datetime.now().isoformat(), "role": role, "text": text}) + "\n")


@app.route("/")
def home():
    return send_from_directory(HERE, "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    msgs = request.json.get("messages", [])[-20:]
    r = requests.post(
        URL,
        headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]},
        json={"model": MODEL, "messages": [{"role": "system", "content": SYSTEM}] + msgs},
        timeout=60,
    )
    if not r.ok:
        return jsonify(error=r.text[:300]), 502
    reply = r.json()["choices"][0]["message"]["content"]
    if msgs:
        log_chat("user", msgs[-1].get("content", ""))
    log_chat("lumi", reply)
    return jsonify(reply=reply)


@app.route("/tts", methods=["POST"])
def tts():
    text = request.json.get("text", "")

    async def run():
        buf = b""
        async for c in edge_tts.Communicate(text, VOICE).stream():
            if c["type"] == "audio":
                buf += c["data"]
        return buf

    return Response(asyncio.run(run()), mimetype="audio/mpeg")


app.run(host="0.0.0.0", port=8000)
