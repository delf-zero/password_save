import base64
from flask import Blueprint, request, jsonify, session

password_bp = Blueprint("password", __name__)


def _get_encryption_key():
    b64 = session.get("encryption_key_b64")
    if not b64:
        return None
    try:
        return base64.b64decode(b64)
    except Exception:
        return None


def _get_file_manager():
    from services.file_manager import file_manager
    return file_manager


@password_bp.route("/list", methods=["GET"])
def list_passwords():
    key = _get_encryption_key()
    passwords = _get_file_manager().read_passwords(key)
    return jsonify(passwords)


@password_bp.route("/add", methods=["POST"])
def add_password():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    remark = data.get("remark", "")
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    key = _get_encryption_key()
    success = _get_file_manager().add_password(username, password, remark, key)
    if success:
        return jsonify({"success": True, "message": "Password added"})
    return jsonify({"error": "Failed to add password"}), 500


@password_bp.route("/update", methods=["POST"])
def update_password():
    data = request.get_json() or {}
    index = data.get("index")
    username = data.get("username")
    password = data.get("password")
    remark = data.get("remark")
    if index is None or not username or not password:
        return jsonify({"error": "Missing required fields"}), 400
    key = _get_encryption_key()
    success = _get_file_manager().update_password(
        index, username, password, remark, key
    )
    if success:
        return jsonify({"success": True, "message": "Password updated"})
    return jsonify({"error": "Failed to update password"}), 500


@password_bp.route("/delete", methods=["POST"])
def delete_password():
    data = request.get_json() or {}
    index = data.get("index")
    if index is None:
        return jsonify({"error": "Index is required"}), 400
    key = _get_encryption_key()
    success = _get_file_manager().delete_password(index, key)
    if success:
        return jsonify({"success": True, "message": "Password deleted"})
    return jsonify({"error": "Failed to delete password"}), 500
