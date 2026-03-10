import base64
from io import BytesIO
from flask import Blueprint, send_file, session

export_bp = Blueprint("export", __name__)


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


@export_bp.route("/plain", methods=["GET"])
def export_plain():
    key = _get_encryption_key()
    fm = _get_file_manager()
    passwords = fm.read_passwords(key)
    lines = []
    for p in passwords:
        line = "|".join(
            [
                str(p.get("username", "")),
                str(p.get("password", "")),
                str(p.get("remark", "")),
                str(p.get("created_at", "")),
            ]
        )
        lines.append(line)
    content = "\n".join(lines)
    return send_file(
        BytesIO(content.encode("utf-8")),
        mimetype="text/plain",
        as_attachment=True,
        download_name="passwords.txt",
    )


@export_bp.route("/encrypted", methods=["GET"])
def export_encrypted():
    key = _get_encryption_key()
    if not key:
        return {"error": "Not authenticated"}, 401
    from services.crypto import crypto_service

    fm = _get_file_manager()
    passwords = fm.read_passwords(key)
    lines = []
    for p in passwords:
        line = "|".join(
            [
                str(p.get("username", "")),
                str(p.get("password", "")),
                str(p.get("remark", "")),
                str(p.get("created_at", "")),
            ]
        )
        enc_line = crypto_service.encrypt_line(line, key)
        lines.append(enc_line)
    content = "\n".join(lines)
    return send_file(
        BytesIO(content.encode("utf-8")),
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name="passwords.enc",
    )
