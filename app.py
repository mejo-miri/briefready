from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    text = (data.get("request") or "").strip()
    if not text:
        return jsonify({"error": "Please paste a project request."}), 400
    return jsonify({"original": text})

if __name__ == "__main__":
    app.run(debug=True)