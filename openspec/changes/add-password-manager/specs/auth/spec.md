## ADDED Requirements

### Requirement: 首次使用设置主密码

系统在首次启动（无 config/security.conf 或无有效用户数据）时 SHALL 引导用户设置主密码；主密码 SHALL 满足最少 8 位，建议包含大小写字母、数字、特殊字符；系统 SHALL 以 PBKDF2 或 Argon2 哈希存储，盐值随机并存入配置文件。

#### Scenario: 首次启动进入设置页

- **WHEN** 用户访问应用且 config/security.conf 不存在或无 password_hash
- **THEN** 展示首次设置界面并提示设置主密码

#### Scenario: 主密码校验不通过

- **WHEN** 用户输入的主密码长度少于 8 位或未通过强度校验
- **THEN** 拒绝创建并提示错误信息

---

### Requirement: 用户登录与锁定

系统 SHALL 在非首次使用时要求输入主密码登录；验证通过则进入主界面。错误次数不超过 3 次时 SHALL 提示密码错误并允许重试；超过 3 次 SHALL 锁定账户 30 秒后可重试。登录接口 SHALL 返回剩余尝试次数与锁定剩余秒数。

#### Scenario: 登录成功

- **WHEN** 用户提交正确主密码且未处于锁定状态
- **THEN** 记录登录成功、清零失败次数并返回成功，前端进入主界面

#### Scenario: 密码错误未达 3 次

- **WHEN** 用户提交错误主密码且当前失败次数小于 3
- **THEN** 失败次数加一，返回 401 及 remaining_attempts，前端展示错误与剩余次数

#### Scenario: 错误 3 次后锁定

- **WHEN** 用户再次提交错误密码使失败次数大于 3
- **THEN** 设置 locked_until 为当前时间+30 秒，返回 423 或 401 及 locked_seconds_remaining，前端展示锁定倒计时

---

### Requirement: 密钥配置与密码修改

用户 SHALL 可配置数据加密密钥为「使用主密码」或「单独加密密钥」；配置 SHALL 存于 config/security.conf（use_master_password、encrypted_key）。用户 SHALL 可修改主密码；修改时 SHALL 验证原密码并更新哈希与盐值；若使用单独加密密钥，SHALL 用新主密码重新加密 encrypted_key 后写回。

#### Scenario: 修改主密码且使用单独密钥

- **WHEN** 用户修改主密码且当前配置为单独加密密钥
- **THEN** 用旧主密码解密 encrypted_key，用新主密码加密后写回配置文件

---

### Requirement: 退出与自动锁定

用户 SHALL 可主动退出登录，退出后回到登录界面且功能锁定。无操作超过 5 分钟（可配置）时系统 SHALL 自动退出登录；实现可由前端定时器与 lastActivity 判定。

#### Scenario: 无操作 5 分钟后自动退出

- **WHEN** 用户已登录且距离最后一次操作超过 5 分钟
- **THEN** 清除认证状态并跳转至登录页
