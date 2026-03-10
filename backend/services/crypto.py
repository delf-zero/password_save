from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import os
import base64


class CryptoService:
    def __init__(self):
        self.backend = default_backend()

    def derive_key(self, password: str, salt: bytes = None) -> tuple:
        if salt is None:
            salt = os.urandom(32)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=self.backend,
        )
        key = kdf.derive(password.encode("utf-8"))
        return key, salt

    def encrypt(self, data: str, key: bytes) -> str:
        iv = os.urandom(12)
        cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=self.backend)
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(data.encode("utf-8")) + encryptor.finalize()
        return base64.b64encode(iv + encryptor.tag + ciphertext).decode("utf-8")

    def decrypt(self, encrypted_data: str, key: bytes) -> str:
        data = base64.b64decode(encrypted_data)
        iv, tag, ciphertext = data[:12], data[12:28], data[28:]
        dec = Cipher(
            algorithms.AES(key), modes.GCM(iv, tag), backend=self.backend
        ).decryptor()
        return (dec.update(ciphertext) + dec.finalize()).decode("utf-8")

    def encrypt_line(self, plaintext: str, key: bytes) -> str:
        salt = os.urandom(32)
        iv = os.urandom(12)
        cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=self.backend)
        enc = cipher.encryptor()
        ct = enc.update(plaintext.encode("utf-8")) + enc.finalize()
        return "|".join(
            [
                base64.b64encode(ct).decode("utf-8"),
                base64.b64encode(salt).decode("utf-8"),
                base64.b64encode(iv).decode("utf-8"),
                base64.b64encode(enc.tag).decode("utf-8"),
            ]
        )

    def decrypt_line(self, line_enc: str, key: bytes) -> str:
        parts = line_enc.strip().split("|", 3)
        if len(parts) != 4:
            raise ValueError("Invalid encrypted line format")
        ct = base64.b64decode(parts[0])
        iv = base64.b64decode(parts[2])
        tag = base64.b64decode(parts[3])
        decryptor = Cipher(
            algorithms.AES(key), modes.GCM(iv, tag), backend=self.backend
        ).decryptor()
        return (decryptor.update(ct) + decryptor.finalize()).decode("utf-8")

    def hash_password(self, password: str, salt: bytes = None) -> tuple:
        if salt is None:
            salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=64,
            salt=salt,
            iterations=100000,
            backend=self.backend,
        )
        hash_value = kdf.derive(password.encode("utf-8"))
        return base64.b64encode(hash_value).decode("utf-8"), salt


crypto_service = CryptoService()
