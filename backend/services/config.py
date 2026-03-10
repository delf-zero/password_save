import os
import base64
from datetime import datetime, timedelta

# 项目根目录（backend 的上一级）
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CONFIG_PATH = os.path.join(_ROOT, "config", "security.conf")
MAX_LOGIN_ATTEMPTS = 3
LOCK_DURATION_SECONDS = 30


def _get_crypto():
    from . import crypto
    return crypto.crypto_service


class ConfigService:
    def __init__(self, config_path=None):
        self.config_path = config_path or CONFIG_PATH
        os.makedirs(os.path.dirname(self.config_path) or ".", exist_ok=True)

    def _read_config(self) -> dict:
        cfg = {}
        if not os.path.exists(self.config_path):
            return cfg
        with open(self.config_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    cfg[k.strip()] = v.strip()
        return cfg

    def _write_config(self, cfg: dict):
        with open(self.config_path, "w", encoding="utf-8") as f:
            f.write("# 用户认证信息\n")
            for k in [
                "user_id",
                "password_hash",
                "salt",
                "created_at",
                "last_login",
                "failed_attempts",
                "locked_until",
                "use_master_password",
                "encrypted_key",
            ]:
                if k in cfg:
                    f.write(f"{k}={cfg[k]}\n")
            f.write("# 应用配置\n")
            for k in ["auto_logout_minutes", "app_theme", "language"]:
                if k in cfg:
                    f.write(f"{k}={cfg[k]}\n")

    def _set_locked_until(self, value: str):
        cfg = self._read_config()
        cfg["locked_until"] = value
        self._write_config(cfg)

    def is_first_setup(self) -> bool:
        cfg = self._read_config()
        return not cfg.get("user_id") or not cfg.get("password_hash")

    def create_user(
        self,
        password: str,
        use_master_password: bool = True,
        encrypted_key_b64: str = None,
    ) -> bool:
        try:
            crypto = _get_crypto()
            password_hash, salt = crypto.hash_password(password)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cfg = self._read_config()
            cfg.update(
                {
                    "user_id": "default",
                    "password_hash": password_hash,
                    "salt": base64.b64encode(salt).decode("utf-8"),
                    "created_at": now,
                    "last_login": now,
                    "failed_attempts": "0",
                    "locked_until": "",
                    "use_master_password": "true"
                    if use_master_password
                    else "false",
                    "encrypted_key": encrypted_key_b64 or "",
                    "auto_logout_minutes": cfg.get("auto_logout_minutes", "5"),
                }
            )
            self._write_config(cfg)
            return True
        except Exception as e:
            print(f"Error creating user: {e}")
            return False

    def verify_password(self, password: str) -> bool:
        cfg = self._read_config()
        stored_hash = cfg.get("password_hash")
        salt_b64 = cfg.get("salt")
        if not stored_hash or not salt_b64:
            return False
        try:
            salt = base64.b64decode(salt_b64)
        except Exception:
            return False
        crypto = _get_crypto()
        computed_hash, _ = crypto.hash_password(password, salt)
        return computed_hash == stored_hash

    def get_login_status(self) -> dict:
        cfg = self._read_config()
        failed = int(cfg.get("failed_attempts", 0))
        locked_until_str = cfg.get("locked_until", "")
        remaining_attempts = max(0, MAX_LOGIN_ATTEMPTS - failed)
        locked_seconds = 0
        if locked_until_str:
            try:
                locked_until = datetime.strptime(
                    locked_until_str, "%Y-%m-%d %H:%M:%S"
                )
                if locked_until > datetime.now():
                    locked_seconds = int(
                        (locked_until - datetime.now()).total_seconds()
                    )
                else:
                    self._set_locked_until("")
            except Exception:
                pass
        return {
            "remaining_attempts": remaining_attempts,
            "locked_until": locked_until_str,
            "locked_seconds_remaining": locked_seconds,
            "is_locked": locked_seconds > 0,
        }

    def record_login_success(self):
        cfg = self._read_config()
        cfg["last_login"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cfg["failed_attempts"] = "0"
        cfg["locked_until"] = ""
        self._write_config(cfg)

    def record_login_failure(self) -> dict:
        cfg = self._read_config()
        failed = int(cfg.get("failed_attempts", 0)) + 1
        cfg["failed_attempts"] = str(failed)
        if failed > MAX_LOGIN_ATTEMPTS:
            lock_until = datetime.now() + timedelta(seconds=LOCK_DURATION_SECONDS)
            cfg["locked_until"] = lock_until.strftime("%Y-%m-%d %H:%M:%S")
        self._write_config(cfg)
        return self.get_login_status()

    def update_password(self, old_password: str, new_password: str) -> bool:
        if not self.verify_password(old_password):
            return False
        crypto = _get_crypto()
        cfg = self._read_config()
        use_master = cfg.get("use_master_password", "true").lower() == "true"
        encrypted_key_b64 = cfg.get("encrypted_key") or ""

        new_hash, new_salt = crypto.hash_password(new_password)
        old_salt_b64 = cfg.get("salt", "")  # 重加密密钥时用旧盐派生旧主密码的密钥
        cfg["password_hash"] = new_hash
        cfg["salt"] = base64.b64encode(new_salt).decode("utf-8")
        cfg["last_login"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not use_master and encrypted_key_b64:
            try:
                old_salt = base64.b64decode(old_salt_b64) if old_salt_b64 else None
                old_key, _ = crypto.derive_key(old_password, old_salt)
                new_key, _ = crypto.derive_key(new_password, None)
                decrypted_key = crypto.decrypt(encrypted_key_b64, old_key)
                cfg["encrypted_key"] = crypto.encrypt(decrypted_key, new_key)
            except Exception as e:
                print(f"Re-encrypt key error: {e}")
                return False
        else:
            # 使用主密码作为加密密钥时：用旧主密码解密数据文件，再用新主密码（与新 salt）重新加密
            try:
                from .file_manager import file_manager
                old_salt = base64.b64decode(old_salt_b64) if old_salt_b64 else None
                old_key, _ = crypto.derive_key(old_password, old_salt)
                new_key, _ = crypto.derive_key(new_password, new_salt)  # 与登录时派生一致
                passwords = file_manager.read_passwords(old_key)
                file_manager.save_passwords(passwords, new_key)
            except Exception as e:
                print(f"Re-encrypt data file error: {e}")
        self._write_config(cfg)
        return True

    def get_encryption_config(self) -> tuple:
        cfg = self._read_config()
        use_master = (
            cfg.get("use_master_password", "true").lower() == "true"
        )
        enc_key = cfg.get("encrypted_key") or None
        return use_master, enc_key


config_service = ConfigService()
