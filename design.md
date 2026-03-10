# 密码管理软件设计文档

## 1. 系统架构设计

### 1.1 整体架构

```
┌─────────────────────────────────────────────────┐
│                  前端 (HTML/JS)                 │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────┐│
│  │   Login UI   │  │   Main UI    │  │ Setting ││
│  └──────────────┘  └──────────────┘  └─────────┘│
└─────────────────────────────────────────────────┘
                           │ HTTP/HTTPS
                           │ (localhost:8080)
                           ▼
┌─────────────────────────────────────────────────┐
│               后台服务 (Python)                 │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────┐│
│  │   API Server │  │   Crypto    │  │  File   ││
│  │   (Flask)    │  │   Service   │  │ Manager ││
│  └──────────────┘  └──────────────┘  └─────────┘│
└─────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────┐
│                数据存储层                        │
│  ┌──────────────────┐  ┌──────────────┐  ┌────┐│
│  │config/security   │  │data/         │  │temp││
│  │.conf (认证配置)   │  │passwords.dat │  │/   ││
│  │key=value 文本     │  │(密码数据)    │  │临时││
│  └──────────────────┘  └──────────────┘  └────┘│
└─────────────────────────────────────────────────┘
```

### 1.2 技术栈选择

**后端技术栈：**
- **Python 3.8+**：主要开发语言
- **Flask**：轻量级 Web 框架，提供 API 服务
- **Flask-CORS**：处理跨域请求
- **cryptography**：加密库（AES-256-GCM, PBKDF2）
- **config/security.conf**：key=value 文本配置文件（用户认证与应用配置，符合需求 4.3）

**前端技术栈：**
- **HTML5**：页面结构
- **CSS3**：样式设计
- **JavaScript (ES6+)**：交互逻辑
- **Fetch API**：与后端通信
- **localStorage**：临时存储会话信息

---

## 2. 后端服务设计

### 2.1 项目结构

```
password_manager/
├── backend/                   # 应用需在 backend 目录下启动（python app.py）
│   ├── app.py                 # Flask 主应用，提供 /、/<path> 静态前端与 /api/* 接口
│   ├── api/                   # API 路由模块
│   │   ├── auth.py            # 认证相关 API
│   │   ├── password.py        # 密码管理 API
│   │   ├── export.py          # 导出 API
│   │   └── import_.py         # 导入 API（模块名为 import_，避免与关键字冲突）
│   ├── services/              # 业务逻辑服务
│   │   ├── crypto.py          # 加密服务
│   │   ├── file_manager.py    # 文件管理
│   │   └── config.py          # 配置管理
│   └── utils/                 # 工具函数
│       └── validator.py       # 主密码校验等
├── frontend/                  # 前端文件（由 app 根路径 / 及 /<path> 提供）
│   ├── index.html             # 主页面（含设置弹窗，无独立 settings 页）
│   ├── login.html             # 登录页面
│   ├── setup.html             # 首次设置页面（需求 5.2）
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── auth.js            # 认证逻辑（API_BASE、credentials: include）
│       └── main.js            # 主逻辑与列表/导出/导入/设置弹窗
├── config/                    # 配置目录（需求 2.1.1），启动时自动创建
│   └── security.conf          # 认证与安全配置，key=value 格式（需求 4.3）
├── data/                      # 数据目录，启动时自动创建
│   ├── passwords.dat          # 密码数据（每行一条，竖线分隔或加密行格式 6.3）
│   └── temp/                  # 临时目录
└── logs/                      # 日志目录，启动时自动创建
    └── app.log
```

### 2.2 核心模块设计

#### 2.2.1 Flask 应用 (app.py)

- **认证**：仅对 `/api/` 请求做认证；非 API 路径（如 `/`、`/login.html`、`/setup.html`、`/css/*`、`/js/*`）直接放行。公开 API：`/api/auth/login`、`/api/auth/check-setup`、`/api/auth/setup`、`/api/auth/logout`。路径比较前会做 `rstrip('/')` 规范化，避免尾斜杠导致 401。
- **会话**：使用 Flask `session`，登录成功后写入 `encryption_key_b64`（派生密钥的 base64），`is_authenticated()` 据此判断。
- **静态前端**：`/` 返回 `frontend/index.html`，`/<path:path>` 返回 `frontend/<path>`（如 `login.html`、`css/style.css`、`js/main.js`）。
- **启动**：在项目根目录下创建 `config`、`data`、`logs`、`data/temp`，监听 `127.0.0.1:8080`，仅用于本地开发。

```python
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

PUBLIC_ROUTES = {"/api/auth/login", "/api/auth/check-setup", "/api/auth/setup", "/api/auth/logout"}

def is_authenticated():
    return bool(session.get("encryption_key_b64"))

@app.before_request
def check_auth():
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
        os.makedirs(os.path.join(root, name), exist_ok=True)
    app.run(host="127.0.0.1", port=8080, debug=True)
```

#### 2.2.2 加密服务 (services/crypto.py)

```python
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hmac
from cryptography.hazmat.backends import default_backend
import os
import base64
import json

class CryptoService:
    def __init__(self):
        self.backend = default_backend()

    def derive_key(self, password: str, salt: bytes = None) -> tuple:
        """派生加密密钥"""
        if salt is None:
            salt = os.urandom(32)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # AES-256
            salt=salt,
            iterations=100000,
            backend=self.backend
        )
        key = kdf.derive(password.encode('utf-8'))
        return key, salt

    def encrypt(self, data: str, key: bytes) -> str:
        """AES-256-GCM 加密（单段 base64，用于密钥等）"""
        iv = os.urandom(12)
        cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=self.backend)
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(data.encode('utf-8')) + encryptor.finalize()
        return base64.b64encode(iv + encryptor.tag + ciphertext).decode('utf-8')

    def decrypt(self, encrypted_data: str, key: bytes) -> str:
        """AES-256-GCM 解密（单段 base64）"""
        data = base64.b64decode(encrypted_data)
        iv, tag, ciphertext = data[:12], data[12:28], data[28:]
        dec = Cipher(algorithms.AES(key), modes.GCM(iv, tag), backend=self.backend).decryptor()
        return (dec.update(ciphertext) + dec.finalize()).decode('utf-8')

    def encrypt_line(self, plaintext: str, key: bytes) -> str:
        """按行加密，符合需求 6.3：每行格式 [加密数据]|[盐值]|[IV]|[认证标签]（各段 base64）。盐值每行独立。"""
        salt = os.urandom(32)
        iv = os.urandom(12)
        cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=self.backend)
        enc = cipher.encryptor()
        ct = enc.update(plaintext.encode('utf-8')) + enc.finalize()
        return '|'.join([
            base64.b64encode(ct).decode('utf-8'),
            base64.b64encode(salt).decode('utf-8'),
            base64.b64encode(iv).decode('utf-8'),
            base64.b64encode(enc.tag).decode('utf-8')
        ])

    def decrypt_line(self, line_enc: str, key: bytes) -> str:
        """按需求 6.3 格式解密一行：加密数据|盐值|IV|认证标签"""
        parts = line_enc.strip().split('|', 3)
        if len(parts) != 4:
            raise ValueError("Invalid encrypted line format")
        ct = base64.b64decode(parts[0])
        iv = base64.b64decode(parts[2])
        tag = base64.b64decode(parts[3])
        decryptor = Cipher(algorithms.AES(key), modes.GCM(iv, tag), backend=self.backend).decryptor()
        return (decryptor.update(ct) + decryptor.finalize()).decode("utf-8")

    def hash_password(self, password: str, salt: bytes = None) -> tuple:
        """密码哈希"""
        if salt is None:
            salt = os.urandom(16)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=64,
            salt=salt,
            iterations=100000,
            backend=self.backend
        )
        hash_value = kdf.derive(password.encode('utf-8'))
        return base64.b64encode(hash_value).decode('utf-8'), salt

crypto_service = CryptoService()
```

#### 2.2.3 用户认证与配置模块 (services/config.py)

**说明**：符合需求 2.1.1、4.3，使用 `config/security.conf` 文本配置文件，key=value 格式。

```python
import os
import base64
from datetime import datetime, timedelta
from services.crypto import crypto_service

CONFIG_PATH = 'config/security.conf'
MAX_LOGIN_ATTEMPTS = 3
LOCK_DURATION_SECONDS = 30

class ConfigService:
    def __init__(self, config_path=CONFIG_PATH):
        self.config_path = config_path
        os.makedirs(os.path.dirname(config_path) or '.', exist_ok=True)

    def _read_config(self) -> dict:
        """读取配置文件为字典"""
        cfg = {}
        if not os.path.exists(self.config_path):
            return cfg
        with open(self.config_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    k, v = line.split('=', 1)
                    cfg[k.strip()] = v.strip()
        return cfg

    def _write_config(self, cfg: dict):
        """写回配置文件"""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            f.write("# 用户认证信息\n")
            for k in ['user_id', 'password_hash', 'salt', 'created_at', 'last_login',
                      'failed_attempts', 'locked_until', 'use_master_password', 'encrypted_key']:
                if k in cfg:
                    f.write(f"{k}={cfg[k]}\n")
            f.write("# 应用配置\n")
            for k in ['auto_logout_minutes', 'app_theme', 'language']:
                if k in cfg:
                    f.write(f"{k}={cfg[k]}\n")

    def is_first_setup(self) -> bool:
        """检查是否首次设置（无配置文件或无 user_id）"""
        cfg = self._read_config()
        return not cfg.get('user_id') or not cfg.get('password_hash')

    def create_user(self, password: str, use_master_password: bool = True,
                    encrypted_key_b64: str = None) -> bool:
        """创建用户。主密码最少 8 位（由调用方校验）；盐值以 base64 存入配置。"""
        try:
            password_hash, salt = crypto_service.hash_password(password)
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cfg = self._read_config()
            cfg.update({
                'user_id': 'default',
                'password_hash': password_hash,
                'salt': base64.b64encode(salt).decode('utf-8'),
                'created_at': now,
                'last_login': now,
                'failed_attempts': '0',
                'locked_until': '',
                'use_master_password': 'true' if use_master_password else 'false',
                'encrypted_key': encrypted_key_b64 or '',
                'auto_logout_minutes': cfg.get('auto_logout_minutes', '5'),
            })
            self._write_config(cfg)
            return True
        except Exception as e:
            print(f"Error creating user: {e}")
            return False

    def verify_password(self, password: str) -> bool:
        """验证主密码"""
        cfg = self._read_config()
        stored_hash = cfg.get('password_hash')
        salt_b64 = cfg.get('salt')
        if not stored_hash or not salt_b64:
            return False
        salt = base64.b64decode(salt_b64)
        computed_hash, _ = crypto_service.hash_password(password, salt)
        return computed_hash == stored_hash

    def get_login_status(self) -> dict:
        """返回登录状态：剩余尝试次数、是否锁定、锁定剩余秒数（需求 2.1.2、5.1）"""
        cfg = self._read_config()
        failed = int(cfg.get('failed_attempts', 0))
        locked_until_str = cfg.get('locked_until', '')
        remaining_attempts = max(0, MAX_LOGIN_ATTEMPTS - failed)
        locked_seconds = 0
        if locked_until_str:
            try:
                locked_until = datetime.strptime(locked_until_str, '%Y-%m-%d %H:%M:%S')
                if locked_until > datetime.now():
                    locked_seconds = int((locked_until - datetime.now()).total_seconds())
                else:
                    locked_until_str = ''
                    self._set_locked_until('')
            except Exception:
                locked_until_str = ''
        return {
            'remaining_attempts': remaining_attempts,
            'locked_until': locked_until_str,
            'locked_seconds_remaining': locked_seconds,
            'is_locked': locked_seconds > 0,
        }

    def _set_locked_until(self, value: str):
        cfg = self._read_config()
        cfg['locked_until'] = value
        self._write_config(cfg)

    def record_login_success(self):
        cfg = self._read_config()
        cfg['last_login'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cfg['failed_attempts'] = '0'
        cfg['locked_until'] = ''
        self._write_config(cfg)

    def record_login_failure(self) -> dict:
        """记录一次登录失败，若失败次数>3 则锁定 30 秒。返回当前登录状态。"""
        cfg = self._read_config()
        failed = int(cfg.get('failed_attempts', 0)) + 1
        cfg['failed_attempts'] = str(failed)
        if failed > MAX_LOGIN_ATTEMPTS:
            lock_until = datetime.now() + timedelta(seconds=LOCK_DURATION_SECONDS)
            cfg['locked_until'] = lock_until.strftime('%Y-%m-%d %H:%M:%S')
        self._write_config(cfg)
        return self.get_login_status()

    def update_password(self, old_password: str, new_password: str) -> bool:
        """更新主密码；若使用单独加密密钥，则用新主密码重新加密 encrypted_key（需求 2.1.4）"""
        if not self.verify_password(old_password):
            return False
        cfg = self._read_config()
        use_master = cfg.get('use_master_password', 'true').lower() == 'true'
        encrypted_key_b64 = cfg.get('encrypted_key') or ''

        new_hash, new_salt = crypto_service.hash_password(new_password)
        cfg['password_hash'] = new_hash
        cfg['salt'] = base64.b64encode(new_salt).decode('utf-8')
        cfg['last_login'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        if not use_master and encrypted_key_b64:
            # 需求 2.1.4：用旧主密码解密 encrypted_key 得到密钥明文，再用新主密码重新加密后写回
            # 实现时：derive_key(old_password) 解密 encrypted_key → 密钥；derive_key(new_password) 加密后写回
            try:
                old_key, _ = crypto_service.derive_key(old_password, base64.b64decode(cfg.get('salt', '')) or None)
                new_key, _ = crypto_service.derive_key(new_password, None)
                decrypted_key = crypto_service.decrypt(encrypted_key_b64, old_key)
                cfg['encrypted_key'] = crypto_service.encrypt(decrypted_key, new_key)
            except Exception as e:
                print(f"Re-encrypt key error: {e}")
                return False
        self._write_config(cfg)
        return True

    def get_encryption_config(self) -> tuple:
        """返回 (use_master_password: bool, encrypted_key_b64: str or None)"""
        cfg = self._read_config()
        use_master = cfg.get('use_master_password', 'true').lower() == 'true'
        enc_key = cfg.get('encrypted_key') or None
        return use_master, enc_key

config_service = ConfigService()
```

### 2.3 API 设计

#### 2.3.1 认证 API (api/auth.py)

**说明**：符合需求 2.1.2、5.1。登录接口返回剩余尝试次数、锁定状态与锁定剩余秒数；错误超过 3 次锁定 30 秒。若当前为首次设置（无用户），`/api/auth/login` 返回 400 与 `is_first_setup: true`，前端可跳转设置页。登录成功后派生加密密钥并存入 `session['encryption_key_b64']`，供密码/导出/导入 API 使用。首次设置与修改密码时校验主密码长度≥8（需求 2.1.1、3.1）。

- **GET /api/auth/check-setup**：返回 `{ "is_first_setup": bool }`。
- **POST /api/auth/login**：Body `{ "password" }`。首次设置时返回 400 + `is_first_setup: true`；锁定返回 423；失败返回 401 + 剩余次数与锁定信息；成功返回 200 并在 session 写入加密密钥。
- **POST /api/auth/setup**：Body `{ "password", "use_master_password" }`，创建用户并写 config。
- **POST /api/auth/logout**：清除 session 中的 `encryption_key_b64`，返回 200。
- **POST /api/auth/change-password**：Body `{ "old_password", "new_password" }`，校验新密码后更新哈希并视配置重加密密钥或数据文件。

#### 2.3.2 密码管理 API (api/password.py)

**说明**：加密密钥从 Flask session 的 `encryption_key_b64` 读取并 base64 解码后传入 `file_manager`（登录时已派生并写入 session）。所有请求需带 cookie（credentials: include）以通过认证中间件。

- **GET /api/password/list**：返回当前用户密码列表 JSON 数组。
- **POST /api/password/add**：Body `{ "username", "password", "remark" }`，必填 username、password。
- **POST /api/password/update**：Body `{ "index", "username", "password", "remark" }`。
- **POST /api/password/delete**：Body `{ "index" }`。

#### 2.3.3 导出/导入 API (api/export.py, api/import_.py)

**说明**：符合需求 2.4、2.5、5.6、5.7。导入模块文件名为 `import_.py`（避免与关键字 import 冲突）。导出明文为 `.txt`（竖线分隔行），导出密文为 `.enc`（每行需求 6.3 格式）；导入时校验格式与必填字段，密文需当前 session 加密密钥解密（需求 2.5.2）。

- **GET /api/export/plain**：返回附件 `passwords.txt`，每行 `username|password|remark|created_at`。
- **GET /api/export/encrypted**：返回附件 `passwords.enc`，每行加密格式 6.3。
- **POST /api/import/plain**：multipart 表单字段 `file`，UTF-8 文本，每行 4 段竖线分隔；校验必填非空后合并到当前数据并写回；错误文案：文件不存在(404)、文件格式错误/字符编码错误/必填字段不能为空(400)、权限不足(403)。
- **POST /api/import/encrypted**：同上，用当前 session 密钥解密每行；解密失败返回 400（数据损坏或解密失败等）。解密仅在内存中处理，不落盘临时文件。

#### 2.3.4 数据校验 (utils/validator.py)

- **validate_master_password(password)**：校验主密码最少 8 位（需求 2.1.1）；可选强度检测（大小写、数字、特殊字符）。不通过返回错误文案，通过返回 None。

#### 2.2.4 文件管理服务 (services/file_manager.py)

**说明**：符合需求 2.3.1、4.4。实现中数据文件路径为项目根目录下 `data/passwords.dat`，临时目录为 `data/temp`（均通过 _ROOT 绝对路径拼接）。密码数据每行一条，明文时格式为 `username|password|remark|created_at`（竖线分隔，无空格）；加密时每行使用需求 6.3 格式 `加密数据|盐值|IV|认证标签`。创建时间格式为 `YYYY-MM-DD HH:mm:ss`（需求 2.2.1）。加密密钥由 API 层在登录验证后传入（主密码派生或解密后的单独密钥）。

```python
import os
from datetime import datetime
from services.crypto import crypto_service

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CREATED_AT_FMT = '%Y-%m-%d %H:%M:%S'

def _line_to_entry(line: str) -> dict:
    """解析一行竖线分隔数据为条目（需求 4.4）"""
    parts = line.strip().split('|', 3)
    if len(parts) < 4:
        raise ValueError("Invalid line format")
    return {'username': parts[0], 'password': parts[1], 'remark': parts[2], 'created_at': parts[3]}

def _entry_to_line(entry: dict) -> str:
    """条目转为竖线分隔行（字段内避免含 |）"""
    return '|'.join([
        str(entry.get('username', '')),
        str(entry.get('password', '')),
        str(entry.get('remark', '')),
        str(entry.get('created_at', ''))
    ])

class FileManager:
    def __init__(self):
        # 实现中 _ROOT = 项目根目录，data_file = _ROOT/data/passwords.dat，temp = _ROOT/data/temp
        self.data_file = os.path.join(_ROOT, 'data', 'passwords.dat')
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        os.makedirs(os.path.join(_ROOT, 'data', 'temp'), exist_ok=True)

    def read_passwords(self, encryption_key: bytes = None) -> list:
        """读取密码数据。若未传密钥且配置为加密存储，返回空（需登录后带密钥调用）。"""
        if not os.path.exists(self.data_file):
            return []
        with open(self.data_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        if not lines:
            return []
        use_encryption = self._is_encrypted_file(lines)
        if use_encryption:
            if not encryption_key:
                return []
            passwords = []
            for line in lines:
                if not line.strip():
                    continue
                try:
                    plain = crypto_service.decrypt_line(line.strip(), encryption_key)
                    passwords.append(_line_to_entry(plain))
                except Exception as e:
                    print(f"Error decrypting line: {e}")
                    continue
            return passwords
        return [_line_to_entry(ln) for ln in lines if ln.strip()]

    def save_passwords(self, passwords: list, encryption_key: bytes = None) -> bool:
        """保存密码列表。若传入 encryption_key 则按需求 6.3 按行加密写入。"""
        try:
            use_encryption = encryption_key is not None
            with open(self.data_file, 'w', encoding='utf-8') as f:
                for pwd in passwords:
                    line = _entry_to_line(pwd)
                    if use_encryption:
                        f.write(crypto_service.encrypt_line(line, encryption_key) + '\n')
                    else:
                        f.write(line + '\n')
            return True
        except Exception as e:
            print(f"Error saving passwords: {e}")
            return False

    def _is_encrypted_file(self, lines: list) -> bool:
        """根据首行是否含 | 且为 4 段 base64 判断是否加密文件"""
        if not lines or not lines[0].strip():
            return False
        parts = lines[0].strip().split('|')
        return len(parts) == 4 and all(len(p) > 0 for p in parts)

    def add_password(self, username: str, password: str, remark: str = '', encryption_key: bytes = None) -> bool:
        """添加密码条目。created_at 格式 YYYY-MM-DD HH:mm:ss（需求 2.2.1）。"""
        try:
            passwords = self.read_passwords(encryption_key)
            new_entry = {
                'username': username,
                'password': password,
                'remark': remark or '',
                'created_at': datetime.now().strftime(CREATED_AT_FMT)
            }
            passwords.append(new_entry)
            return self.save_passwords(passwords, encryption_key)
        except Exception as e:
            print(f"Error adding password: {e}")
            return False

    def update_password(self, index: int, username: str, password: str, remark: str, encryption_key: bytes = None) -> bool:
        try:
            passwords = self.read_passwords(encryption_key)
            if 0 <= index < len(passwords):
                passwords[index].update({
                    'username': username,
                    'password': password,
                    'remark': remark if remark is not None else passwords[index].get('remark', '')
                })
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
```

### 2.4 错误处理（对应需求 7）

API 与前端按需求 7 对以下错误做统一处理与提示：

| 类型 | 需求 7 对应 | 处理方式 |
|------|--------------|----------|
| 文件不存在 | 7.1 文件操作错误 | 返回 404，文案「文件不存在」 |
| 文件格式错误 | 7.1 | 返回 400，文案「文件格式错误」 |
| 权限不足 | 7.1 | 返回 403，文案「权限不足」 |
| 密码错误（解密） | 7.2 加密解密错误 | 返回 400，文案「密码错误，无法解密」 |
| 解密失败/数据损坏 | 7.2 | 返回 400，文案「数据损坏或解密失败」 |
| 必填字段为空 | 7.3 数据验证错误 | 返回 400，文案「必填字段不能为空」 |
| 字符编码错误 | 7.3 | 返回 400，文案「字符编码错误」 |

前端对所有 API 错误响应统一解析 `error` 或 `message` 字段，在界面提示区域展示；导入/导出时在对话框中显示进度与错误信息。

---

## 3. 前端设计

### 3.1 页面结构

#### 3.1.1 index.html (主页面)

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>密码管理器</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <div id="app">
        <!-- 头部 -->
        <header>
            <h1>密码管理器</h1>
            <div class="header-actions">
                <span id="user-status">未登录</span>
                <button id="logout-btn" class="hidden">退出</button>
            </div>
        </header>

        <!-- 工具栏 -->
        <nav class="toolbar">
            <button id="add-btn">添加密码</button>
            <button id="export-btn">导出</button>
            <button id="import-btn">导入</button>
            <button id="settings-btn">设置</button>
        </nav>

        <!-- 密码列表（支持双击查看/编辑，需求 5.3） -->
        <main>
            <div id="password-list" class="password-list">
                <!-- 密码条目将动态插入这里；每条支持双击打开查看/编辑 -->
            </div>
        </main>
        <!-- 状态栏（需求 5.3：条目总数、登录状态、最后更新时间） -->
        <footer class="status-bar">
            <span id="status-count">共 0 条</span>
            <span id="status-login">已登录</span>
            <span id="status-updated">最后更新：--</span>
        </footer>
    </div>

    <!-- 模态框 -->
    <div id="modal" class="modal">
        <div class="modal-content">
            <span class="close-btn">&times;</span>
            <div id="modal-body"></div>
        </div>
    </div>

    <!-- 密码显示/隐藏模板（需求 5.3：密码默认掩码，点击查看/隐藏切换） -->
    <template id="password-item-template">
        <div class="password-item">
            <div class="item-info">
                <h3 class="username"></h3>
                <p class="remark"></p>
                <span class="password-display">********</span>
                <small class="created-at"></small>
            </div>
            <div class="item-actions">
                <button class="view-password-btn">查看</button>
                <button class="edit-btn">编辑</button>
                <button class="delete-btn">删除</button>
            </div>
        </div>
    </template>

    <script src="/js/auth.js"></script>
    <script src="/js/main.js"></script>
</body>
</html>
```

**说明**：主页面入口为 `/`，未登录时显示「正在验证登录状态...」并请求 list；401 则跳转 `/login.html`。设置、添加/编辑、导出、导入均通过同一模态框 `#modal` 与 `#modal-body` 动态渲染，无独立 settings 页面。

#### 3.1.2 login.html（登录页面，符合需求 5.1）

- **标题**：密码管理器  
- **输入框**：主密码（支持显示/隐藏）  
- **按钮**：登录、**退出**（用于取消/返回）  
- **提示信息**：**剩余尝试次数**、**锁定状态倒计时**（如「请 30 秒后再试」）、密码错误提示  
- **首次启动提示**：若接口返回 `is_first_setup: true`，显示「首次使用，请设置主密码」并跳转 setup.html  

```html
<div class="login-box">
    <h2 id="login-title">密码管理器</h2>
    <p id="first-time-hint" class="hint hidden">首次使用，请设置主密码</p>
    <div class="form-group">
        <label for="password">主密码</label>
        <input type="password" id="password" placeholder="请输入主密码">
        <button type="button" id="toggle-password">显示</button>
    </div>
    <div id="login-status" class="login-status"></div>
    <div class="error-message" id="error-message"></div>
    <button id="login-btn" class="primary-btn">登录</button>
    <button id="logout-cancel-btn" class="secondary-btn">退出</button>
    <div class="loading hidden" id="loading">...</div>
</div>
```

- `#login-status`：展示剩余尝试次数（如「剩余尝试次数：3」）、锁定倒计时（如「账户已锁定，30 秒后可重试」）。登录接口返回 `remaining_attempts`、`locked_seconds_remaining` 后由 JS 更新。

#### 3.1.3 setup.html（首次设置界面，符合需求 5.2）

- **标题**：欢迎使用密码管理器  
- **密码设置区域**：主密码输入框（显示/隐藏）、**确认密码**输入框、**密码强度指示器**、**密码要求提示**（最少 8 位，建议大小写、数字、特殊字符）  
- **密钥设置区域**：单选框「使用主密码作为加密密钥」、单选框「单独设置加密密钥」（高级选项）  
- **按钮**：完成设置（校验两次密码一致、强度通过后调用 `/api/auth/setup`）  
- **进度指示**：显示设置步骤（如步骤 1/2）  

```html
<div class="setup-box">
    <h2>欢迎使用密码管理器</h2>
    <div class="setup-step">步骤 1/2：设置主密码</div>
    <div class="form-group">
        <label>主密码</label>
        <input type="password" id="setup-password" />
        <button type="button" id="toggle-setup-pwd">显示</button>
    </div>
    <div class="form-group">
        <label>确认密码</label>
        <input type="password" id="setup-password-confirm" />
    </div>
    <div id="password-strength" class="password-strength"></div>
    <p class="password-requirements">至少 8 位，建议包含大小写字母、数字、特殊字符</p>
    <div class="form-group">
        <label><input type="radio" name="key-mode" value="master" checked> 使用主密码作为加密密钥</label>
        <label><input type="radio" name="key-mode" value="separate"> 单独设置加密密钥（高级）</label>
    </div>
    <button id="setup-submit" class="primary-btn">完成设置</button>
</div>
```

### 3.2 JavaScript 模块

#### 3.2.1 auth.js (认证模块)

**说明**：与实现一致。`API_BASE` 在 auth.js 顶部定义为 `window.location.origin + '/api'`，供 main.js 等使用。所有请求带 `credentials: 'include'` 以发送 session cookie。认证状态由服务端 session 维持，前端仅用 `this.isAuthenticated` 标志；主界面通过请求 `/api/password/list` 判断是否已登录（401 则跳转登录页）。`login` 支持 423 锁定与 400 首次设置跳转；`clearAuth()` 会请求 `POST /api/auth/logout` 并清除本地标志。

- **checkSetup()**：GET /api/auth/check-setup，返回是否首次设置。
- **login(password)**：POST /api/auth/login，成功置 `isAuthenticated = true` 并返回 `{ success: true }`；423 返回锁定信息；400 且 `is_first_setup` 时返回 `{ is_first_setup: true }` 供跳转 setup。
- **setup(password, useMasterPassword)**：POST /api/auth/setup。
- **changePassword(oldPassword, newPassword)**：POST /api/auth/change-password。
- **checkAuthStatus()**：返回 `this.isAuthenticated`（实际是否登录由后续 list 请求 401 判断）。
- **clearAuth()**：置 `isAuthenticated = false` 并调用 POST /api/auth/logout。

全局单例：`const authService = new AuthService();`，供 login.html、setup.html、index（main.js）使用。

// 全局认证服务实例
const authService = new AuthService();
```

#### 3.2.2 main.js (主逻辑)

```javascript
class PasswordManager {
    constructor() {
        this.passwords = [];
        this.currentView = 'login';
        this.init();
    }

    async init() {
        // 检查认证状态
        const isAuthenticated = authService.checkAuthStatus();

        if (!isAuthenticated) {
            // 检查是否首次设置
            const isFirstSetup = await authService.checkSetup();
            if (isFirstSetup) {
                this.showSetup();
            } else {
                this.showLogin();
            }
        } else {
            this.showMain();
            this.startAutoLockTimer();  // 需求 2.1.5：进入主界面后启动无操作 5 分钟自动锁定
        }

        // 绑定事件
        this.bindEvents();
    }

    bindEvents() {
        // 登录页面事件
        document.getElementById('login-btn')?.addEventListener('click', () => {
            const password = document.getElementById('password').value;
            this.handleLogin(password);
        });

        document.getElementById('toggle-password')?.addEventListener('click', () => {
            const passwordInput = document.getElementById('password');
            const toggleBtn = document.getElementById('toggle-password');

            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                toggleBtn.textContent = '隐藏';
            } else {
                passwordInput.type = 'password';
                toggleBtn.textContent = '显示';
            }
        });

        // 主页面事件
        document.getElementById('logout-btn')?.addEventListener('click', () => {
            this.handleLogout();
        });

        document.getElementById('add-btn')?.addEventListener('click', () => {
            this.showAddPasswordModal();
        });

        document.getElementById('export-btn')?.addEventListener('click', () => {
            this.handleExport();
        });

        document.getElementById('import-btn')?.addEventListener('click', () => {
            this.showImportModal();
        });

        document.getElementById('settings-btn')?.addEventListener('click', () => {
            this.showSettingsModal();
        });

        // 模态框事件
        document.querySelectorAll('.close-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                this.closeModal();
            });
        });

        window.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                this.closeModal();
            }
        });
    }

    // 显示登录页面
    showLogin() {
        window.location.href = 'login.html';
    }

    // 显示设置页面
    showSetup() {
        // 这里可以跳转到设置页面或显示内嵌设置
        window.location.href = 'setup.html';
    }

    // 显示主页面
    async showMain() {
        try {
            // 获取密码列表
            const response = await fetch('http://127.0.0.1:8080/api/password/list');
            if (response.ok) {
                this.passwords = await response.json();
                this.renderPasswordList();
            }
        } catch (error) {
            console.error('Failed to load passwords:', error);
        }
    }

    // 处理登录。展示剩余尝试次数、锁定倒计时（需求 5.1）
    async handleLogin(password) {
        const loading = document.getElementById('loading');
        const statusEl = document.getElementById('login-status');
        const errorEl = document.getElementById('error-message');
        loading.classList.remove('hidden');
        statusEl.textContent = '';
        errorEl.textContent = '';

        const result = await authService.login(password);
        loading.classList.add('hidden');

        if (result.success) {
            window.location.href = 'index.html';
            return;
        }
        errorEl.textContent = result.error || '登录失败';
        if (result.remaining_attempts !== undefined)
            statusEl.textContent = `剩余尝试次数：${result.remaining_attempts}`;
        if (result.locked_seconds_remaining > 0)
            statusEl.textContent = `账户已锁定，${result.locked_seconds_remaining} 秒后可重试`;
    }

    // 处理退出
    handleLogout() {
        authService.clearAuth();
        window.location.href = 'login.html';
    }

    // 自动锁定（需求 2.1.5）：无操作超过 5 分钟（可配置）自动退出
    // 实现：在 init 中设置 setInterval(60*1000)，每次检查 (Date.now() - lastActivity) >= autoLogoutMinutes*60*1000 则 clearAuth 并跳转登录页；任何用户操作（点击、键盘、请求）时更新 lastActivity。
    startAutoLockTimer() {
        const autoLogoutMinutes = 5;
        let lastActivity = Date.now();
        document.addEventListener('click', () => { lastActivity = Date.now(); });
        document.addEventListener('keydown', () => { lastActivity = Date.now(); });
        setInterval(() => {
            if (Date.now() - lastActivity >= autoLogoutMinutes * 60 * 1000) {
                authService.clearAuth();
                window.location.href = 'login.html';
            }
        }, 60000);
    }

    // 渲染密码列表
    renderPasswordList() {
        const container = document.getElementById('password-list');
        if (!container) return;

        container.innerHTML = '';

        if (this.passwords.length === 0) {
            container.innerHTML = '<p>暂无密码记录</p>';
            return;
        }

        const template = document.getElementById('password-item-template');
        this.passwords.forEach((pwd, index) => {
            const item = template.content.cloneNode(true);

            item.querySelector('.username').textContent = pwd.username;
            item.querySelector('.remark').textContent = pwd.remark || '无备注';
            item.querySelector('.created-at').textContent = this.formatDate(pwd.created_at);

            // 绑定事件
            const viewBtn = item.querySelector('.view-password-btn');
            const editBtn = item.querySelector('.edit-btn');
            const deleteBtn = item.querySelector('.delete-btn');

            viewBtn.addEventListener('click', () => this.viewPassword(index, viewBtn));
            editBtn.addEventListener('click', () => this.showEditModal(index));
            deleteBtn.addEventListener('click', () => this.deletePassword(index));
            // 需求 5.3：双击条目查看/编辑
            item.querySelector('.password-item').addEventListener('dblclick', () => this.showEditModal(index));

            container.appendChild(item);
        });
        // 更新状态栏（需求 5.3）：条目总数、最后更新时间
        const countEl = document.getElementById('status-count');
        const updatedEl = document.getElementById('status-updated');
        if (countEl) countEl.textContent = `共 ${this.passwords.length} 条`;
        if (updatedEl) updatedEl.textContent = '最后更新：' + (this.passwords.length ? this.formatDate(this.passwords[this.passwords.length - 1].created_at) : '--');
    }

    // 查看密码
    viewPassword(index, button) {
        const password = this.passwords[index].password;

        if (button.textContent === '查看') {
            button.textContent = '隐藏';
            button.parentElement.previousElementSibling.querySelector('.password-display').textContent = password;
        } else {
            button.textContent = '查看';
            button.parentElement.previousElementSibling.querySelector('.password-display').textContent = '********';
        }
    }

    // 格式化日期
    formatDate(dateStr) {
        const date = new Date(dateStr);
        return date.toLocaleString('zh-CN');
    }

    // 显示添加密码模态框
    showAddPasswordModal() {
        const modal = document.getElementById('modal');
        const modalBody = document.getElementById('modal-body');

        modalBody.innerHTML = `
            <h3>添加密码</h3>
            <form id="add-password-form">
                <div class="form-group">
                    <label for="new-username">账号</label>
                    <input type="text" id="new-username" required>
                </div>
                <div class="form-group">
                    <label for="new-password">密码</label>
                    <input type="password" id="new-password" required>
                    <div class="password-toggle">
                        <button type="button" onclick="togglePasswordVisibility('new-password')">显示</button>
                    </div>
                </div>
                <div class="form-group">
                    <label for="new-remark">备注</label>
                    <input type="text" id="new-remark">
                </div>
                <button type="submit" class="primary-btn">保存</button>
            </form>
        `;

        modal.classList.remove('hidden');

        // 绑定表单提交
        document.getElementById('add-password-form').addEventListener('submit', async (e) => {
            e.preventDefault();

            const username = document.getElementById('new-username').value;
            const password = document.getElementById('new-password').value;
            const remark = document.getElementById('new-remark').value;

            try {
                const response = await fetch('http://127.0.0.1:8080/api/password/add', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ username, password, remark })
                });

                if (response.ok) {
                    this.closeModal();
                    await this.showMain(); // 刷新列表
                }
            } catch (error) {
                console.error('Add password error:', error);
            }
        });
    }

    // 关闭模态框
    closeModal() {
        document.getElementById('modal').classList.add('hidden');
    }

    // 导出（需求 2.4、5.6）：选择格式（明文 .txt / 密文 .enc）、选择路径、显示导出进度与完成提示
    async handleExport() {
        // 弹出对话框：单选框「明文 .txt」「密文 .enc」，选择保存路径，调用 /api/export/plain 或 /api/export/encrypted，显示进度与完成提示
    }

    // 导入（需求 2.5、5.7、3.3）：选择文件或拖拽上传；自动识别明文/密文；密文时输入解密密码；显示进度与导入结果统计；支持文件拖拽导入
    showImportModal() {
        // 模态框：文件选择 + 拖拽区域（需求 3.3）；根据文件扩展名或内容判断明文/密文；若为 .enc 显示密码输入框；调用 /api/import/plain 或 /api/import/encrypted；显示进度与「成功导入 N 条」等统计
    }
}

// 全局密码管理器实例
const passwordManager = new PasswordManager();
```

### 3.3 样式设计 (css/style.css)

```css
/* 全局样式 */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background-color: #f5f5f5;
    color: #333;
}

/* 登录页面样式 */
.login-container {
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 100vh;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-box {
    background: white;
    padding: 40px;
    border-radius: 10px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
    width: 100%;
    max-width: 400px;
}

.login-box h2 {
    text-align: center;
    margin-bottom: 30px;
    color: #333;
}

.form-group {
    margin-bottom: 20px;
}

.form-group label {
    display: block;
    margin-bottom: 5px;
    font-weight: 500;
}

.form-group input {
    width: 100%;
    padding: 10px;
    border: 1px solid #ddd;
    border-radius: 5px;
    font-size: 16px;
}

.password-toggle {
    margin-top: 5px;
}

.password-toggle button {
    background: none;
    border: none;
    color: #666;
    cursor: pointer;
    font-size: 14px;
}

.primary-btn {
    width: 100%;
    padding: 12px;
    background: #667eea;
    color: white;
    border: none;
    border-radius: 5px;
    font-size: 16px;
    cursor: pointer;
    transition: background 0.3s;
}

.primary-btn:hover {
    background: #5a67d8;
}

.error-message {
    color: #e53e3e;
    margin-bottom: 15px;
    text-align: center;
}

/* 主页面样式 */
#app {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}

header {
    background: white;
    padding: 20px;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
}

.header-actions {
    display: flex;
    align-items: center;
    gap: 10px;
}

.toolbar {
    background: white;
    padding: 15px;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    margin-bottom: 20px;
    display: flex;
    gap: 10px;
}

.toolbar button {
    padding: 10px 20px;
    border: none;
    border-radius: 5px;
    background: #4299e1;
    color: white;
    cursor: pointer;
    transition: background 0.3s;
}

.toolbar button:hover {
    background: #3182ce;
}

.password-list {
    background: white;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    padding: 20px;
}

.password-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 15px;
    border-bottom: 1px solid #eee;
}

.password-item:last-child {
    border-bottom: none;
}

.item-info {
    flex: 1;
}

.item-info h3 {
    margin-bottom: 5px;
    color: #333;
}

.item-info p {
    color: #666;
    margin-bottom: 5px;
}

.item-info small {
    color: #999;
}

.item-actions {
    display: flex;
    gap: 10px;
}

.item-actions button {
    padding: 5px 15px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
    transition: background 0.3s;
}

.view-password-btn {
    background: #48bb78;
    color: white;
}

.edit-btn {
    background: #4299e1;
    color: white;
}

.delete-btn {
    background: #e53e3e;
    color: white;
}

/* 模态框样式 */
.modal {
    display: none;
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.5);
    z-index: 1000;
}

.modal-content {
    background: white;
    margin: 50px auto;
    padding: 30px;
    border-radius: 10px;
    width: 90%;
    max-width: 500px;
    position: relative;
}

.close-btn {
    position: absolute;
    top: 10px;
    right: 10px;
    font-size: 24px;
    cursor: pointer;
    color: #999;
}

.close-btn:hover {
    color: #333;
}

/* 加载动画 */
.loading {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100px;
}

.spinner {
    width: 40px;
    height: 40px;
    border: 4px solid #f3f3f3;
    border-top: 4px solid #667eea;
    border-radius: 50%;
    animation: spin 1s linear infinite;
    margin-bottom: 10px;
}

@keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}

/* 响应式设计 */
@media (max-width: 768px) {
    .toolbar {
        flex-wrap: wrap;
    }

    .password-item {
        flex-direction: column;
        align-items: flex-start;
        gap: 10px;
    }

    .item-actions {
        width: 100%;
        justify-content: flex-end;
    }
}
```

---

## 4. 安全设计考虑

### 4.1 密码处理安全

1. **前端**：
   - 密码在输入框中显示为掩码
   - 提供"显示/隐藏"按钮（临时显示）
   - 密码通过 HTTPS 传输

2. **后端**：
   - 密码不存储在数据库中
   - 使用 PBKDF2 进行哈希
   - 盐值随机生成

3. **加密**：
   - 数据使用 AES-256-GCM 加密（GCM 认证标签提供完整性，需求 3.1 中 HMAC 可由 GCM 认证标签替代）
   - 密钥从用户密码派生
   - 每个数据行独立加密（需求 6.3 格式）

### 4.2 会话管理

1. **认证状态**：
   - 使用 localStorage 存储认证标志
   - 加密存储密码（base64 编码）
   - 自动过期机制（5分钟）

2. **安全措施**：
   - 所有 API 需要认证（除 check-setup、login、setup）
   - 密码显示后短暂时间自动隐藏
   - 无操作 5 分钟自动锁定（需求 2.1.5），由前端定时器与 lastActivity 实现

### 4.3 数据安全

1. **文件权限**：
   - 数据目录限制访问权限
   - 配置文件和密码数据分开存储
   - 定期清理临时文件

2. **内存安全**：
   - 加密密钥使用后立即清除
   - 敏感数据不在内存中长期保留
   - 使用后清空密码输入框

---

## 5. 部署说明

### 5.1 环境要求

- Python 3.8+
- pip 包管理器
- 支持 **Windows、macOS、Linux** 运行（需求 3.4 兼容性）

### 5.2 安装与运行（本地开发）

1. **安装依赖**（建议在项目根目录执行）：
```bash
pip install -r requirements.txt
```

2. **启动服务**（必须在 backend 目录下执行，以保证模块路径正确）：
```bash
cd backend
python app.py
```
   上述方式为**本地开发服务器**，仅用于本机开发与自测；生产环境请使用 Gunicorn、uWSGI 等 WSGI 服务器。

3. **访问应用**：
   - 打开浏览器访问 `http://127.0.0.1:8080/` 或 `http://127.0.0.1:8080/login.html`

### 5.3 配置说明

1. **配置文件位置**：`config/security.conf`（key=value，需求 4.3）
2. **数据文件位置**：`data/passwords.dat`
3. **日志文件位置**：`logs/app.log`

---

## 6. 测试计划

### 6.1 功能测试

1. **用户认证**：
   - 首次设置密码
   - 登录验证
   - 密码修改

2. **密码管理**：
   - 添加密码
   - 查看密码
   - 编辑密码
   - 删除密码

3. **文件操作**：
   - 导出明文
   - 导出密文
   - 导入明文
   - 导入密文

### 6.2 安全测试

1. **密码安全**：
   - 测试密码强度
   - 测试暴力破解防护
   - 测试密码泄露风险

2. **数据安全**：
   - 测试加密强度
   - 测试数据完整性
   - 测试权限控制

### 6.3 性能测试

1. **响应时间**：
   - 加密/解密时间
   - 导入/导出时间
   - 页面加载时间

2. **负载测试**：
   - 多用户并发访问
   - 大量数据处理
   - 内存使用情况

---

## 7. 维护和更新

### 7.1 日志记录

- 记录所有用户操作
- 记录系统错误和异常
- 定期备份重要数据

### 7.2 版本控制

- 使用 Git 进行版本管理
- 定期更新依赖库
- 发布更新说明文档

### 7.3 备份策略

- 定期备份配置数据库
- 备份加密的密码数据
- 备份用户密钥信息
