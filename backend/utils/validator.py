"""主密码校验：最少 8 位，可选强度检测。不通过返回错误文案，通过返回 None。"""


def validate_master_password(password: str):
    if not password or len(password) < 8:
        return "密码至少需要 8 位"
    # 可选：强度检测（大小写、数字、特殊字符）
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(not c.isalnum() for c in password)
    if not (has_upper and has_lower and has_digit):
        # 仅建议，不强制
        pass
    return None
