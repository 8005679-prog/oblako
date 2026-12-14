import os, time, base64, io
from flask import Flask, request, jsonify
from openai import OpenAI

app = Flask(__name__)
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

state = {"id": 0, "text": "Жду фото...", "ts": time.time()}

PROMPT = (
    "На фото — задание (математика, физика, тест, вопрос и т.п.). "
    "Реши его и дай только короткий итоговый ответ без лишних пояснений, "
    "максимум несколько строк, чтобы уместилось на маленький экран."
)

@app.route("/upload", methods=["POST"])
def upload():
    if "photo" not in request.files:
        return jsonify({"error": "no photo field"}), 400

    img_bytes = request.files["photo"].read()
    b64 = base64.b64encode(img_bytes).decode("utf-8")

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                ]
            }],
            max_tokens=300
        )
        answer = resp.choices[0].message.content.strip()
    except Exception as e:
        answer = f"Ошибка: {e}"

    state["id"] += 1
    state["text"] = answer
    state["ts"] = time.time()
    return jsonify({"ok": True, "id": state["id"], "text": answer})

@app.route("/latest", methods=["GET"])
def latest():
    return jsonify(state)

@app.route("/", methods=["GET"])
def index():
    return "Server is alive"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
