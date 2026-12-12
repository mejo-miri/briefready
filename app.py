import os
import json
import re
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

app = Flask(__name__)

INSTRUCTIONS = """You review a project request sent by a client to a freelancer.
Use ONLY what the request actually says. Never invent or assume details.

Return JSON only, in exactly this shape:
{
  "items": [
    {"category": "...", "status": "confirmed|unclear|missing", "point": "...", "quote": "..."}
  ],
  "questions": [
    {"question": "...", "priority": "high|medium|low"}
  ]
}

Rules for items:
- category is one of: deliverable, feature, constraint, date, responsibility, vague_term, decision.
- "confirmed": the request clearly states it. Quote the exact words from the request.
- "unclear": the wording is vague or ambiguous (for example modern, simple, quickly, ASAP, nice, user-friendly). Quote the exact words.
- "missing": an important decision the request does not settle, such as number of pages, features, who provides content, deadline, definition of done, budget, platform. Use quote "" for missing items, and only list things that are truly absent.
- Every quote must be copied character for character from the request.
- Write "point" as a short plain-language description.

Rules for questions:
- Short questions the freelancer can send to the client, one per unclear or missing item.
- High priority = blocks the start of work. Order the list from high to low priority."""

def norm(s):
    s = (s or "").replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip().lower()

def validate(items, original):
    original_n = norm(original)
    kept, removed = [], 0
    for it in items:
        if not isinstance(it, dict):
            removed += 1
            continue
        status = it.get("status")
        quote = norm(it.get("quote"))
        if status in ("confirmed", "unclear"):
            if not quote or quote not in original_n:
                removed += 1
                continue
        elif status != "missing":
            removed += 1
            continue
        kept.append(it)
    return kept, removed

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    text = (data.get("request") or "").strip()
    if not text:
        return jsonify({"error": "Please paste a project request."}), 400
    if len(text) > 4000:
        return jsonify({"error": "Request is too long. Keep it under 4000 characters."}), 400
    try:
        resp = client.models.generate_content(
            model=MODEL,
            contents=text,
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCTIONS,
                response_mime_type="application/json",
                temperature=0,
            ),
        )
        result = json.loads(resp.text)
    except Exception:
        return jsonify({"error": "The review failed. Please try again."}), 502
    items, removed = validate(result.get("items", []), text)
    return jsonify({
        "original": text,
        "items": items,
        "questions": result.get("questions", []),
        "removed": removed,
    })

if __name__ == "__main__":
    app.run(debug=True)