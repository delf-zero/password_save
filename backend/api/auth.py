import base64
from flask import Blueprint, request, jsonify, session

auth_bp = Blueprint("auth", __name__)


def _get_config():
    from services.config import config_service
    return config_service


def _get_crypto():
    from services.crypto import crypto_service
    return crypto_service


def _get_validator():
    from utils.validator import validate_master_password
    return validate_master_password


@auth_bp.route("/check-setup", methods=["GET"])
def check_setup():
    return jsonify({"is_first_setup": _get_config().is_first_setup()})


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    password = data.get("password")
    if not password:
        return jsonify({"error": "Password is required"}), 400

    config = _get_config()
    if config.is_first_setup():
        return jsonify({"error": "请先完成首次设置", "is_first_setup": True}), 400

    status = config.get_login_status()
    if status["is_locked"]:
        return (
            jsonify(
                {
                    "error": "Account locked",
                    "locked_seconds_remaining": status["locked_seconds_remaining"],
                    "remaining_attempts": 0,
                }
            ),
            423,
        )

    if config.verify_password(password):
        config.record_login_success()
        # 派生加密密钥并存入 session（base64），供密码 API 使用
        crypto = _get_crypto()
        cfg = config._read_config()
        salt_b64 = cfg.get("salt", "")
        salt = base64.b64decode(salt_b64) if salt_b64 else None
        key, _ = crypto.derive_key(password, salt)
        session["encryption_key_b64"] = base64.b64encode(key).decode("utf-8")
        return jsonify({"success": True, "message": "Login successful"})
    else:
        status = config.record_login_failure()
        return (
            jsonify(
                {
                    "error": "Invalid password",
                    "remaining_attempts": status["remaining_attempts"],
                    "locked_until": status["locked_until"],
                    "locked_seconds_remaining": status["locked_seconds_remaining"],
                    "is_locked": status["is_locked"],
                }
            ),
            401,
        )


@auth_bp.route("/setup", methods=["POST"])
def setup():
    data = request.get_json() or {}
    password = data.get("password")
    use_master_password = data.get("use_master_password", True)
    if not password:
        return jsonify({"error": "Password is required"}), 400
    err = _get_validator()(password)
    if err:
        return jsonify({"error": err}), 400
    if _get_config().create_user(password, use_master_password):
        return jsonify({"success": True, "message": "Setup successful"})
    return jsonify({"error": "Setup failed"}), 500


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("encryption_key_b64", None)
    return jsonify({"success": True})


@auth_bp.route("/change-password", methods=["POST"])
def change_password():
    data = request.get_json() or {}
    old_password = data.get("old_password")
    new_password = data.get("new_password")
    if not old_password or not new_password:
        return jsonify({"error": "Old and new passwords are required"}), 400
    err = _get_validator()(new_password)
    if err:
        return jsonify({"error": err}), 400
    if _get_config().update_password(old_password, new_password):
        return jsonify({"success": True, "message": "Password updated"})
    return jsonify({"error": "Failed to update password"}), 400
