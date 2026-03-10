import os
from datetime import datetime

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CREATED_AT_FMT = "%Y-%m-%d %H:%M:%S"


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


def _entry_to_line(entry: dict) -> str:
    return "|".join(
        [
            str(entry.get("username", "")),
            str(entry.get("password", "")),
            str(entry.get("remark", "")),
            str(entry.get("created_at", "")),
        ]
    )


def _get_crypto():
    from . import crypto
    return crypto.crypto_service


class FileManager:
    def __init__(self):
        self.data_file = os.path.join(_ROOT, "data", "passwords.dat")
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        temp_dir = os.path.join(_ROOT, "data", "temp")
        os.makedirs(temp_dir, exist_ok=True)

    def read_passwords(self, encryption_key: bytes = None) -> list:
        if not os.path.exists(self.data_file):
            return []
        with open(self.data_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines:
            return []
        use_encryption = self._is_encrypted_file(lines)
        crypto = _get_crypto()
        if use_encryption:
            if not encryption_key:
                return []
            passwords = []
            for line in lines:
                if not line.strip():
                    continue
                try:
                    plain = crypto.decrypt_line(line.strip(), encryption_key)
                    passwords.append(_line_to_entry(plain))
                except Exception as e:
                    print(f"Error decrypting line: {e}")
                    continue
            return passwords
        return [_line_to_entry(ln) for ln in lines if ln.strip()]

    def save_passwords(self, passwords: list, encryption_key: bytes = None) -> bool:
        try:
            use_encryption = encryption_key is not None
            crypto = _get_crypto()
            with open(self.data_file, "w", encoding="utf-8") as f:
                for pwd in passwords:
                    line = _entry_to_line(pwd)
                    if use_encryption:
                        f.write(crypto.encrypt_line(line, encryption_key) + "\n")
                    else:
                        f.write(line + "\n")
            return True
        except Exception as e:
            print(f"Error saving passwords: {e}")
            return False

    def _is_encrypted_file(self, lines: list) -> bool:
        if not lines or not lines[0].strip():
            return False
        parts = lines[0].strip().split("|")
        return len(parts) == 4 and all(len(p) > 0 for p in parts)

    def add_password(
        self,
        username: str,
        password: str,
        remark: str = "",
        encryption_key: bytes = None,
    ) -> bool:
        try:
            passwords = self.read_passwords(encryption_key)
            new_entry = {
                "username": username,
                "password": password,
                "remark": remark or "",
                "created_at": datetime.now().strftime(CREATED_AT_FMT),
            }
            passwords.append(new_entry)
            return self.save_passwords(passwords, encryption_key)
        except Exception as e:
            print(f"Error adding password: {e}")
            return False

    def update_password(
        self,
        index: int,
        username: str,
        password: str,
        remark: str,
        encryption_key: bytes = None,
    ) -> bool:
        try:
            passwords = self.read_passwords(encryption_key)
            if 0 <= index < len(passwords):
                passwords[index].update(
                    {
                        "username": username,
                        "password": password,
                        "remark": remark
                        if remark is not None
                        else passwords[index].get("remark", ""),
                    }
                )
                return self.save_passwords(passwords, encryption_key)
            return False
        except Exception as e:
            print(f"Error updating password: {e}")
            return False

    def delete_password(self, index: int, encryption_key: bytes = None) -> bool:
        try:
            passwords = self.read_passwords(encryption_key)
            if 0 <= index < len(passwords):
                passwords.pop(index)
                return self.save_passwords(passwords, encryption_key)
            return False
        except Exception as e:
            print(f"Error deleting password: {e}")
            return False


file_manager = FileManager()
