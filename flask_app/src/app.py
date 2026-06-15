"""
app.py — Annuities Flask Application Entry Point
"""
import os
from pathlib import Path
from flask import Flask
from views import register_routes

# Project root = 3 levels above this file: src/ -> flask_app/ -> annuities-platform/
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-annuities-key")
    app.config["DATA_FILE"] = os.getenv(
        "DATA_FILE", str(PROJECT_ROOT / "data" / "annuities.csv")
    )
    register_routes(app)
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
