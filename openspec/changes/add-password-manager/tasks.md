# Tasks: add-password-manager

实现顺序与 requirements.md 第 8 节开发优先级及 design.md 一致；每项可单独验证。

## 1. 项目骨架与配置

- [x] 1.1 创建项目目录结构（backend/, frontend/, config/, data/, logs/）
- [x] 1.2 配置 Flask 应用、CORS、路由占位与公开路由（check-setup, login, setup）
- [x] 1.3 添加依赖与启动说明（requirements.txt、design.md 5.2 安装步骤）

## 2. 用户认证与安全配置（Phase 1）

- [x] 2.1 实现 config/security.conf 读写（key=value），ConfigService 基础方法
- [x] 2.2 实现 PBKDF2 主密码哈希与盐值存储；首次设置写入 user_id, password_hash, salt, created_at, last_login, failed_attempts, locked_until, use_master_password, encrypted_key, auto_logout_minutes
- [x] 2.3 实现 is_first_setup、create_user、verify_password；主密码长度≥8 与强度校验（utils/validator）
- [x] 2.4 实现登录 API：成功时 record_login_success；失败时 record_login_failure，失败>3 次锁定 30 秒；返回 remaining_attempts、locked_seconds_remaining、is_locked
- [x] 2.5 实现 setup API（校验密码后 create_user）、change-password API（含单独密钥时重加密 encrypted_key）
- [x] 2.6 认证中间件：除 check-setup/login/setup 外需认证；会话中保存加密密钥供后续读写密码

## 3. 密码条目与明文存储（Phase 1）

- [x] 3.1 实现密码条目竖线分隔格式：username|password|remark|created_at；created_at 格式 YYYY-MM-DD HH:mm:ss
- [x] 3.2 FileManager：read_passwords(encryption_key)、save_passwords(encryption_key)；明文时按行解析/写入 data/passwords.dat
- [x] 3.3 实现 add_password、update_password、delete_password（接收 encryption_key）
- [x] 3.4 密码 API：list/add/update/delete，从 session 取密钥调用 FileManager；必填字段校验

## 4. 导出与导入（明文）（Phase 1）

- [x] 4.1 导出明文 API：生成 .txt，每行竖线分隔，Content-Disposition 附件
- [x] 4.2 导入明文 API：接收文件，校验每行 4 段与必填，合并写入 data/passwords.dat
- [x] 4.3 错误处理：文件不存在/格式错误/权限不足返回约定状态码与文案（需求 7.1）

## 5. 加密与密文存储（Phase 2）

- [x] 5.1 CryptoService：encrypt_line/decrypt_line，格式 加密数据|盐值|IV|认证标签（base64），符合需求 6.3
- [x] 5.2 FileManager：支持加密存储；_is_encrypted_file 判断；读写时使用 encrypt_line/decrypt_line
- [x] 5.3 登录成功后派生加密密钥并写入 session；密码 API 使用该密钥读写

## 6. 密文导出与导入（Phase 2）

- [x] 6.1 导出密文 API：.enc 文件，每行 6.3 格式
- [x] 6.2 导入密文 API：解密、校验；密码错误/数据损坏返回明确提示（需求 7.2）；内存处理不落盘

## 7. 前端：登录与首次设置（Phase 1 对应）

- [x] 7.1 登录页：主密码输入、显示/隐藏、登录与退出按钮；调用 check-setup，若首次则跳转 setup
- [x] 7.2 登录页：展示剩余尝试次数、锁定倒计时、密码错误提示；首次使用提示「首次使用，请设置主密码」
- [x] 7.3 首次设置页 setup.html：主密码、确认密码、密码强度指示、密码要求提示、密钥选项（主密码/单独）、完成设置
- [x] 7.4 auth.js：login 处理 200/401/423，返回 remaining_attempts、locked_seconds_remaining；setup、changePassword 调用对应 API

## 8. 前端：主界面与条目操作（Phase 1/3）

- [x] 8.1 主界面：标题栏、工具栏（添加/导出/导入/设置）、密码列表（账号、备注、创建时间、密码掩码）、状态栏（条目总数、登录状态、最后更新）
- [x] 8.2 列表项：查看/编辑/删除按钮；双击条目打开编辑（需求 5.3）
- [x] 8.3 添加/编辑对话框：账号、密码、备注、创建时间（仅编辑）；确定/取消
- [x] 8.4 无操作 5 分钟自动锁定：lastActivity + 定时检查，超时清除认证并跳转登录

## 9. 前端：导出与导入（Phase 1/2 对应）

- [x] 9.1 导出对话框：选择格式（明文/密文）、选择路径、进度与完成提示
- [x] 9.2 导入对话框：选择文件或拖拽上传（需求 3.3）；自动识别明文/密文；密文时解密密钥由当前会话提供或输入
- [x] 9.3 导入结果：进度、成功条数、错误提示

## 10. 前端：设置与错误展示

- [x] 10.1 设置页/对话框：修改密码（原密码、新密码、确认）、密码强度；密钥设置展示与切换
- [x] 10.2 全局错误处理：API 返回 4xx/5xx 时解析 error/message 在界面提示；导入/导出错误在对话框内展示

## 11. 验收与文档

- [x] 11.1 按 requirements.md 第 9 节验收标准执行用例并记录
- [x] 11.2 部署说明更新：config/security.conf、data/passwords.dat、Windows/macOS/Linux（需求 3.4）
