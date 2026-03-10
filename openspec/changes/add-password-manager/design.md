# Design: add-password-manager

本变更的架构与技术决策以项目根目录 `design.md` 为准，此处仅摘要与索引。

## Context

- 轻量级密码管理工具：安全存储与管理账号密码；目标用户为个人或小型团队。
- 约束：配置文件为 `config/security.conf`（key=value）；密码数据为单文件、竖线分隔或加密行格式；支持 Windows/macOS/Linux。

## Goals / Non-Goals

- Goals：实现 requirements.md 全部功能与 design.md 约定；认证、存储、加解密、导出导入、UI 与错误处理一致。
- Non-Goals：不引入 design.md 未规定的数据库或第三方认证；不做多用户/多设备同步。

## Decisions

- **配置存储**：使用 `config/security.conf` 文本 key=value，不使用 SQLite；格式见 requirements.md 4.3。
- **数据存储**：明文为 `username|password|remark|created_at` 每行一条；加密为需求 6.3 每行 `加密数据|盐值|IV|认证标签`。
- **加密**：AES-256-GCM；PBKDF2 迭代≥100000；密钥由主密码或用户配置的单独密钥派生；会话中保存派生密钥供 API 使用。
- **前端**：HTML/CSS/JS，无框架；认证状态与自动锁定（5 分钟）由前端维护；导出/导入支持拖拽。

## Reference

- 完整设计见项目根目录：`design.md`
- 需求与验收见：`requirements.md`
