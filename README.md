# 密码管理器

轻量级密码管理工具，基于 requirements.md 与 design.md 实现。

## 环境

- Python 3.8+
- Windows / macOS / Linux

## 安装与运行

**以下为本地开发启动方式**（仅用于本机开发与自测，请勿直接用于生产环境；生产部署请使用 Gunicorn、uWSGI 等 WSGI 服务器）。

```bash
# 安装依赖（在项目根目录）
pip install -r requirements.txt

# 启动服务（必须在 backend 目录下运行，以便模块路径正确）
cd backend
python app.py
```

启动后浏览器访问：http://127.0.0.1:8080/

- 首次使用会跳转至「首次设置」页，设置主密码后即可使用。
- 登录后可在主界面添加/编辑/删除密码、导出（明文 .txt / 密文 .enc）、导入（支持拖拽）。
- 无操作 5 分钟后自动退出登录。

## 配置与数据

- 配置文件：`config/security.conf`（key=value）
- 密码数据：`data/passwords.dat`
- 日志：`logs/`（可选）

以上路径均相对于**项目根目录**（即 `password_save/`）。
