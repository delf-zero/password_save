# Change: 实现密码管理软件（基于 requirements.md 与 design.md）

## Why

根据既有需求文档（requirements.md）与设计文档（design.md），将密码管理软件从零实现为可交付产品，满足用户认证、密码条目管理、加密存储、导出导入及界面等全部约定。

## What Changes

- 新增用户认证能力：首次设置主密码、登录、错误次数与锁定、修改密码、退出、自动锁定（5 分钟无操作）
- 新增安全配置：`config/security.conf` key=value 格式存储认证与应用配置
- 新增密码条目管理：添加/编辑/删除、竖线分隔存储格式、创建时间 YYYY-MM-DD HH:mm:ss
- 新增数据加密：AES-256-GCM、PBKDF2 密钥派生、每行加密格式（需求 6.3）
- 新增导出与导入：明文 .txt / 密文 .enc、格式校验、错误提示
- 新增前端界面：登录页、首次设置页、主界面、设置页、添加/编辑/导出/导入对话框；状态栏；支持文件拖拽导入
- 统一错误处理：文件操作、加解密、数据校验错误与 API/前端提示（对应需求 7）

## Impact

- Affected specs: 无既有 spec；本变更新增 auth、passwords、export-import、ui 四个能力域
- Affected code: 全新项目，backend/（Flask、config、crypto、file_manager、api）、frontend/（HTML/JS/CSS）、config/、data/
