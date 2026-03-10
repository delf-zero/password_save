## ADDED Requirements

### Requirement: 密码条目数据格式与存储

每条密码条目 SHALL 包含：用户账号（username）、用户密码（password）、用户备注（remark，可选）、创建时间（created_at，自动生成）。明文存储时 SHALL 使用单文件、每行一条、字段以竖线分隔无空格，格式为 username|password|remark|created_at；created_at 格式为 YYYY-MM-DD HH:mm:ss。

#### Scenario: 添加条目后存储格式正确

- **WHEN** 用户添加一条密码条目
- **THEN** 文件中新增一行，且该行由 4 个竖线分隔字段组成，第 4 字段为 YYYY-MM-DD HH:mm:ss

#### Scenario: 加密存储时每行格式符合 6.3

- **WHEN** 数据以加密方式存储
- **THEN** 每行为 加密数据|盐值|IV|认证标签（各段 base64），可被同一密钥解密还原为竖线分隔明文行

---

### Requirement: 密码条目增删改查

系统 SHALL 支持添加、编辑、删除密码条目；列表 SHALL 返回所有条目（解密后）。必填字段为 username、password；remark 可选；created_at 由系统生成。读写数据时 SHALL 使用当前会话的加密密钥（由主密码或单独密钥派生）。

#### Scenario: 添加必填字段缺失时拒绝

- **WHEN** 添加条目时 username 或 password 为空
- **THEN** 返回 400 及必填字段错误提示

#### Scenario: 编辑后保存成功

- **WHEN** 用户编辑某条目的账号、密码或备注并确认
- **THEN** 该条更新并持久化，列表刷新后显示新内容

---

### Requirement: 加密算法与密钥派生

数据加密 SHALL 使用 AES-256-GCM；密钥 SHALL 由 PBKDF2 或 Argon2 从用户主密码或配置的单独密钥派生，迭代次数不少于 100000；每行加密时盐值/IV 独立。完整性 SHALL 由 GCM 认证标签或需求中的 HMAC 方案保障。

#### Scenario: 单条数据加解密一致

- **WHEN** 对一条竖线分隔明文行加密后再解密
- **THEN** 解密结果与原文一致
