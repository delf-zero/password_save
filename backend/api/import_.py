import base64
from flask import Blueprint, request, jsonify, session

import_bp = Blueprint("import", __name__)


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


def _line_to_entry(line: str) -> dict:
    parts = line.strip().split("|", 3)
    if len(parts) < 4:
        raise ValueError("Invalid line format")
    return {
        "username": parts[0],
        "password": parts[1],
        "remark": parts[2],
        "created_at": parts[3],
    }


@import_bp.route("/plain", methods=["POST"])
def import_plain():
    if "file" not in request.files:
        return jsonify({"error": "文件不存在"}), 404
    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "文件格式错误"}), 400
    try:
        content = f.read().decode("utf-8")
    except Exception:
        return jsonify({"error": "字符编码错误"}), 400
    key = _get_encryption_key()
    fm = _get_file_manager()
    existing = fm.read_passwords(key)
    n = len(existing)
    for line in content.splitlines():
        if not line.strip():
            continue
        try:
            entry = _line_to_entry(line)
            if not entry.get("username") or not entry.get("password"):
                return jsonify({"error": "必填字段不能为空"}), 400
            existing.append(entry)
        except ValueError:
            return jsonify({"error": "文件格式错误"}), 400
    if not fm.save_passwords(existing, key):
        return jsonify({"error": "权限不足"}), 403
    return jsonify({"success": True, "imported": len(existing) - n})


@import_bp.route("/encrypted", methods=["POST"])
def import_encrypted():
    if "file" not in request.files:
        return jsonify({"error": "文件不存在"}), 404
    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "文件格式错误"}), 400
    key = _get_encryption_key()
    if not key:
        return jsonify({"error": "Not authenticated"}), 401
    try:
        content = f.read().decode("utf-8")
    except Exception:
        return jsonify({"error": "字符编码错误"}), 400
    from services.crypto import crypto_service

    fm = _get_file_manager()
    existing = fm.read_passwords(key)
    count = 0
    for line in content.splitlines():
        if not line.strip():
            continue
        try:
            plain = crypto_service.decrypt_line(line.strip(), key)
            entry = _line_to_entry(plain)
            if not entry.get("username") or not entry.get("password"):
                return jsonify({"error": "必填字段不能为空"}), 400
            existing.append(entry)
            count += 1
        except ValueError:
            return jsonify({"error": "密码格式错误提示格式不正确"}), 400
        except Exception:
            return jsonify({"error": "数据损坏或解密失败"}), 400
    if not fm.save_passwords(existing, key):
        return jsonify({"error": "权限不足"}), 403
    return jsonify({"success": True, "imported": count})
