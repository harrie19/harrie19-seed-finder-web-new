from flask import Flask, send_from_directory, jsonify
import json, os

app = Flask(
    __name__,
    static_folder="static",
    static_url_path=""
)

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "cannabis-app.html")

@app.route("/<path:fn>")
def static_files(fn):
    return send_from_directory(app.static_folder, fn)

@app.route("/api/seeds")
def api_seeds():
    path = os.path.join("data", "seeds.json")
    with open(path, encoding="utf-8") as f:
        return jsonify(json.load(f))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
