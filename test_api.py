# -*- coding: utf-8 -*-
"""API 功能测试：check-setup -> setup -> login -> 密码 CRUD -> 导出/导入 -> 修改密码 -> logout"""
import urllib.request
import urllib.error
import json
import http.cookiejar

BASE = "http://127.0.0.1:8080"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
urllib.request.install_opener(opener)

def req(method, path, data=None, content_type="application/json"):
    url = BASE + path
    if data is not None and content_type == "application/json":
        data = json.dumps(data).encode("utf-8")
    req_obj = urllib.request.Request(url, data=data, method=method)
    req_obj.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req_obj, timeout=10) as r:
            body = r.read().decode("utf-8")
            try:
                return r.status, json.loads(body)
            except json.JSONDecodeError:
                return r.status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, body

def main():
    ok = 0
    fail = 0

    # 1. 首次检查
    status, data = req("GET", "/api/auth/check-setup")
    if status == 200 and data.get("is_first_setup") is True:
        print("[OK] check-setup 返回 is_first_setup: true")
        ok += 1
    else:
        print("[FAIL] check-setup:", status, data)
        fail += 1

    # 2. 首次设置（主密码至少 8 位）
    status, data = req("POST", "/api/auth/setup", {"password": "TestPass123", "use_master_password": True})
    if status == 200 and data.get("success"):
        print("[OK] setup 成功")
        ok += 1
    else:
        print("[FAIL] setup:", status, data)
        fail += 1

    # 3. 再次 check-setup 应为 false
    status, data = req("GET", "/api/auth/check-setup")
    if status == 200 and data.get("is_first_setup") is False:
        print("[OK] check-setup 返回 is_first_setup: false")
        ok += 1
    else:
        print("[FAIL] check-setup:", status, data)
        fail += 1

    # 4. 错误密码登录 -> 401，剩余次数
    status, data = req("POST", "/api/auth/login", {"password": "wrong"})
    if status == 401 and "remaining_attempts" in data:
        print("[OK] 错误密码返回 401，含 remaining_attempts")
        ok += 1
    else:
        print("[FAIL] login wrong:", status, data)
        fail += 1

    # 5. 正确密码登录
    status, data = req("POST", "/api/auth/login", {"password": "TestPass123"})
    if status == 200 and data.get("success"):
        print("[OK] 正确密码登录成功")
        ok += 1
    else:
        print("[FAIL] login:", status, data)
        fail += 1

    # 6. 获取列表（应为空或已有数据）
    status, data = req("GET", "/api/password/list")
    if status == 200 and isinstance(data, list):
        print("[OK] password/list 返回列表，当前条数:", len(data))
        ok += 1
    else:
        print("[FAIL] list:", status, data)
        fail += 1

    # 7. 添加密码
    status, data = req("POST", "/api/password/add", {"username": "user1@test.com", "password": "pwd123", "remark": "测试"})
    if status == 200 and data.get("success"):
        print("[OK] add 成功")
        ok += 1
    else:
        print("[FAIL] add:", status, data)
        fail += 1

    # 8. 列表有一条
    status, data = req("GET", "/api/password/list")
    if status == 200 and len(data) >= 1 and data[0].get("username") == "user1@test.com":
        print("[OK] 列表含新增条目")
        ok += 1
    else:
        print("[FAIL] list after add:", status, data)
        fail += 1

    # 9. 更新密码条目
    status, data = req("POST", "/api/password/update", {"index": 0, "username": "user1@test.com", "password": "newpwd", "remark": "已更新"})
    if status == 200 and data.get("success"):
        print("[OK] update 成功")
        ok += 1
    else:
        print("[FAIL] update:", status, data)
        fail += 1

    # 10. 导出明文（需带 cookie）
    url = BASE + "/api/export/plain"
    req_obj = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req_obj, timeout=10) as r:
            body = r.read().decode("utf-8")
            if "user1@test.com" in body and "newpwd" in body:
                print("[OK] 导出明文内容正确")
                ok += 1
            else:
                print("[FAIL] export plain 内容异常:", body[:200])
                fail += 1
    except urllib.error.HTTPError as e:
        print("[FAIL] export plain:", e.code, e.read().decode()[:200])
        fail += 1

    # 11. 修改主密码
    status, data = req("POST", "/api/auth/change-password", {"old_password": "TestPass123", "new_password": "NewMaster456"})
    if status == 200 and data.get("success"):
        print("[OK] change-password 成功")
        ok += 1
    else:
        print("[FAIL] change-password:", status, data)
        fail += 1

    # 12. 用新密码登录并拉列表（旧 session 可能失效，先 logout 再 login）
    status, _ = req("POST", "/api/auth/logout")
    status, data = req("POST", "/api/auth/login", {"password": "NewMaster456"})
    if status == 200 and data.get("success"):
        print("[OK] 新主密码登录成功")
        ok += 1
    else:
        print("[FAIL] login with new password:", status, data)
        fail += 1

    status, data = req("GET", "/api/password/list")
    if status == 200 and len(data) >= 1:
        print("[OK] 修改主密码后仍能正确列出条目")
        ok += 1
    else:
        print("[FAIL] list after password change:", status, data)
        fail += 1

    # 13. 删除一条
    status, data = req("POST", "/api/password/delete", {"index": 0})
    if status == 200 and data.get("success"):
        print("[OK] delete 成功")
        ok += 1
    else:
        print("[FAIL] delete:", status, data)
        fail += 1

    status, data = req("GET", "/api/password/list")
    if status == 200 and len(data) == 0:
        print("[OK] 删除后列表为空")
        ok += 1
    else:
        print("[FAIL] list after delete:", status, data)
        fail += 1

    # 14. 导入明文：构造竖线分隔文件上传
    import io
    plain_content = "imp_user|imp_pwd|导入测试|2026-03-10 12:00:00"
    bio = io.BytesIO(plain_content.encode("utf-8"))
    bio.name = "import.txt"
    # 使用 multipart 上传
    import urllib.request as u2
    boundary = "----WebKitFormBoundary"
    body = (
        ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"import.txt\"\r\n\r\n" % boundary).encode()
        + plain_content.encode("utf-8")
        + ("\r\n--%s--\r\n" % boundary).encode()
    )
    req_import = urllib.request.Request(BASE + "/api/import/plain", data=body, method="POST")
    req_import.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    try:
        with opener.open(req_import, timeout=10) as r:
            data_import = json.loads(r.read().decode("utf-8"))
            if data_import.get("success") and data_import.get("imported") == 1:
                print("[OK] 导入明文成功，导入 1 条")
                ok += 1
            else:
                print("[FAIL] import plain:", data_import)
                fail += 1
    except urllib.error.HTTPError as e:
        print("[FAIL] import plain:", e.code, e.read().decode()[:150])
        fail += 1

    # 15. 验证导入后列表有一条
    status, data = req("GET", "/api/password/list")
    if status == 200 and len(data) == 1 and data[0].get("username") == "imp_user":
        print("[OK] 导入后列表含 imp_user")
        ok += 1
    else:
        print("[FAIL] list after import:", status, data)
        fail += 1

    print("\n--- 结果: 通过 %d, 失败 %d ---" % (ok, fail))
    return 0 if fail == 0 else 1

if __name__ == "__main__":
    exit(main())
