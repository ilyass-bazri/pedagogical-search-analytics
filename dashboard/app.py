"""Dashboard: Flask JSON API + one HTML page.

Usage (in the VM, from the repo root): python dashboard/app.py   -> http://0.0.0.0:5000
"""
import sys
from pathlib import Path

from flask import Flask, jsonify, request
from pymongo.errors import PyMongoError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "load"))  # reuse load/queries.py
from load_mongo import get_collection  # noqa: E402
from queries import evolution, top_zero_rate, volume_per_week  # noqa: E402


def create_app(coll=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    coll = coll if coll is not None else get_collection()

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/grille")
    def grille():
        """Every theme+week document: rate and volume (R8)."""
        return jsonify(list(coll.find({}, {"_id": 0}).sort([("thème_id", 1), ("semaine", 1)])))

    @app.get("/api/top")
    def top():
        return jsonify(top_zero_rate(coll, request.args.get("n", 5, type=int)))

    @app.get("/api/evolution/<theme_id>")
    def evo(theme_id):
        return jsonify(evolution(coll, theme_id))

    @app.get("/api/volume")
    def volume():
        return jsonify(volume_per_week(coll))

    @app.errorhandler(PyMongoError)
    def mongo_down(_err):
        return jsonify(erreur="La base MongoDB ne répond pas. Vérifiez que le service mongod tourne."), 503

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000)  # 0.0.0.0 so the VirtualBox port forward can reach it
