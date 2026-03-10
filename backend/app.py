import os
from flask import Flask, jsonify, request, send_from_directory, session
from flask_cors import CORS

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
CORS(app, supports_credentials=True)

from api import auth_bp, password_bp, export_bp, import_bp

app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(password_bp, url_prefix="/api/password")
app.register_blueprint(export_bp, url_prefix="/api/export")
app.register_blueprint(import_bp, url_prefix="/api/import")

PUBLIC_ROUTES = {
    "/api/auth/login",
    "/api/auth/check-setup",
    "/api/auth/setup",
    "/api/auth/logout",
}


def is_authenticated():
    # 简单检查：有 session 且含 encryption_key_b64 即视为已登录（使用 Flask 的 session）
    return bool(session.get("encryption_key_b64"))


@app.before_request
def check_auth():
    # 仅对 API 请求做认证；前端页面（/、/login.html、/setup.html、/css/*、/js/* 等）无需登录
    if not request.path.startswith("/api/"):
        return
    path_normalized = request.path.rstrip("/") or request.path
    if path_normalized in PUBLIC_ROUTES:
        return
    if not is_authenticated():
        return jsonify({"error": "Not authenticated"}), 401


def _root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


@app.route("/")
def index():
    return send_from_directory(os.path.join(_root(), "frontend"), "index.html")


@app.route("/<path:path>")
def frontend(path):
    return send_from_directory(os.path.join(_root(), "frontend"), path)


if __name__ == "__main__":
    root = _root()
    for name in ["config", "data", "logs", os.path.join("data", "temp")]:
        path = os.path.join(root, name)
        if name == "config" or name == "data" or name == "logs":
            os.makedirs(path, exist_ok=True)
        else:
            os.makedirs(path, exist_ok=True)
    app.run(host="127.0.0.1", port=8080, debug=True)
