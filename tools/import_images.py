#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Label Studio 图片批量导入工具（最终稳定版）
==========================================
适用版本：Label Studio v1.23.0
核心思路：Cookie 登录 + multipart/form-data 逐张上传（不走 Base64，不触发 500）
日志增强：每一步都有详细日志，登录失败原因一目了然
"""

import os
import sys
import time
import json
import logging
from datetime import datetime
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ============================================================
# 配置区（你只需要改这里）
# ============================================================
CONFIG = {
    # ---- 必改：图片目录 ----
    "image_dir": r"D:\PythonProjects\安全帽20260805\安全帽安全带（标注）\安全帽4\_安全帽_0909\V13\ds",

    # ---- 必改：Label Studio 地址 ----
    "host": "http://192.168.8.76:8080",

    # ---- 必改：登录账号 ----
    "username": "yfzd@admin.com",
    "password": "Sgitg@2025",          # ← 改成真实密码

    # ---- 项目 ID（0 = 自动创建新项目）----
    "project_id": 7,                 # 0 表示自动创建

    # ---- 自动创建项目时的名称 ----
    "new_project_title": "安全帽安全带标注",

    # ---- 上传参数 ----
    "sleep_sec": 0.3,               # 每张图片之间间隔（秒），防触发限流
    "max_retries": 3,               # 单张失败重试次数
    "request_timeout": 30,          # 单次请求超时（秒）

    # ---- 支持的图片格式 ----
    "image_extensions": [".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"],

    # ---- 日志级别 ----
    "log_level": "INFO",            # DEBUG / INFO / WARNING
}

# ============================================================
# 日志配置
# ============================================================
LOG_FORMAT = "[%(asctime)s] %(levelname)-7s %(message)s"
DATE_FORMAT = "%H:%M:%S"

logging.basicConfig(
    level=getattr(logging, CONFIG["log_level"], logging.INFO),
    format=LOG_FORMAT,
    datefmt=DATE_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
log = logging.getLogger("import_images")


# ============================================================
# 工具函数
# ============================================================
def banner(title: str):
    """打印分隔横幅"""
    line = "=" * 60
    log.info(line)
    log.info(f" {title}")
    log.info(line)


def make_session() -> requests.Session:
    """创建一个带重试策略的 Session"""
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=[502, 503, 504],
        allowed_methods=["GET", "POST", "DELETE"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


# ============================================================
# 核心：自动登录（严格校验，不再误判）
# ============================================================
def auto_login(session: requests.Session, host: str, username: str, password: str):
    """
    模拟浏览器登录 Label Studio。
    返回 (session, csrf_token) 或抛出异常。
    """
    login_url = f"{host}/user/login/"
    login_api_url = f"{host}/api/auth/login"  # JWT 登录接口

    # ---------- 第 1 步：访问登录页，拿 csrftoken ----------
    log.info(f"正在访问登录页: {login_url}")
    resp = session.get(login_url, timeout=CONFIG["request_timeout"])
    if resp.status_code != 200:
        raise RuntimeError(f"无法访问登录页，状态码: {resp.status_code}")

    csrf_token = session.cookies.get("csrftoken", "")
    if not csrf_token:
        # 尝试从 HTML 里抠 csrfmiddlewaretoken
        import re
        m = re.search(r'name="csrfmiddlewaretoken"\s+value="(.+?)"', resp.text)
        if m:
            csrf_token = m.group(1)
    if not csrf_token:
        raise RuntimeError("无法获取 CSRF Token（登录页里没找到）")
    log.info(f"✅ CSRF Token 获取成功: {csrf_token[:16]}...")

    # ---------- 第 2 步：尝试 JWT 登录接口（优先）----------
    log.info(f"尝试 JWT 登录接口: {login_api_url}")
    jwt_payload = {
        "email": username,
        "password": password
    }
    headers = {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf_token,
        "Referer": login_url,
    }

    jwt_access_token = None
    try:
        r = session.post(
            login_api_url,
            json=jwt_payload,
            headers=headers,
            timeout=CONFIG["request_timeout"],
            allow_redirects=False
        )
        log.info(f"  JWT 登录响应: {r.status_code}")

        if r.status_code == 200:
            try:
                data = r.json()
                jwt_access_token = data.get("access") or data.get("token")
                if jwt_access_token:
                    log.info(f"✅ JWT 登录成功！Access Token: {jwt_access_token[:24]}...")
            except Exception:
                pass
    except Exception as e:
        log.warning(f"  JWT 登录异常: {e}")

    # ---------- 第 3 步：传统 Django 表单登录 ----------
    log.info(f"尝试 Django 表单登录: {login_url}")
    form_data = {
        "email": username,
        "password": password,
        "csrfmiddlewaretoken": csrf_token,
    }
    headers_form = {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-CSRFToken": csrf_token,
        "Referer": login_url,
    }

    resp = session.post(
        login_url,
        data=form_data,
        headers=headers_form,
        timeout=CONFIG["request_timeout"],
        allow_redirects=False   # 关键：禁止自动跳转，才能判断登录结果
    )

    log.info(f"  表单登录响应: {resp.status_code}")
    log.info(f"  Location: {resp.headers.get('Location', '无')}")

    # ---------- 第 4 步：严格判断登录结果 ----------
    # 302 + Location 不含 login = 登录成功
    # 200 + 还在 login 页 = 登录失败
    # 302 + Location 含 login = 登录失败

    location = resp.headers.get("Location", "")

    if resp.status_code == 302 and "/user/login" not in location:
        log.info(f"✅ 表单登录成功！跳转到: {location}")
    elif resp.status_code == 200 and "/user/login" in (resp.url or ""):
        # 登录失败，尝试从页面提取错误信息
        import re
        err_msg = ""
        m = re.search(r'class="error[^"]*"[^>]*>(.+?)</', resp.text)
        if m:
            err_msg = m.group(1).strip()
        if not err_msg:
            m = re.search(r'alert[^>]*>(.+?)<', resp.text)
            if m:
                err_msg = m.group(1).strip()
        raise RuntimeError(
            f"登录失败！账号或密码错误。"
            f"{' 错误信息: ' + err_msg if err_msg else ''}"
        )
    elif resp.status_code == 302 and "/user/login" in location:
        raise RuntimeError(
            f"登录失败！被重定向回登录页（账号/密码错误，或账号被禁用）"
        )
    else:
        raise RuntimeError(
            f"登录响应异常！状态码={resp.status_code}, "
            f"Location={location}, URL={resp.url}"
        )

    # ---------- 第 5 步：验证 Session 是否有效 ----------
    verify_url = f"{host}/api/projects"
    verify_headers = {"X-CSRFToken": csrf_token}
    if jwt_access_token:
        verify_headers["Authorization"] = f"Bearer {jwt_access_token}"

    resp = session.get(
        verify_url,
        headers=verify_headers,
        timeout=CONFIG["request_timeout"],
        allow_redirects=False
    )
    log.info(f"  Cookie 验证 /api/projects → {resp.status_code}")

    if resp.status_code == 200:
        log.info("✅ 登录验证通过！Session 有效")
        # 返回两种认证方式，让调用方选可用的
        return session, csrf_token, jwt_access_token
    elif resp.status_code == 401:
        raise RuntimeError(
            "登录验证失败（401）！\n"
            "可能原因：\n"
            "  1. 账号 yfzd@admin.com 不是 Staff/Superuser，没有 API 权限\n"
            "  2. Label Studio 后端资源解析服务异常\n"
            "  3. 账号被禁用\n"
            "解决方案：\n"
            "  → 在服务器上执行 label-studio shell，把账号提权为 superuser\n"
            "  → 或换一个管理员账号登录"
        )
    elif resp.status_code == 302:
        raise RuntimeError(
            f"登录验证失败！被重定向到: {resp.headers.get('Location','')}"
        )
    else:
        raise RuntimeError(f"登录验证未知状态: {resp.status_code} | {resp.text[:200]}")


# ============================================================
# 项目确认 / 创建
# ============================================================
def ensure_project(session, host, csrf_token, jwt_token, project_id, new_title):
    """确认项目存在，或自动创建"""
    headers = {}
    if jwt_token:
        headers["Authorization"] = f"Bearer {jwt_token}"
    else:
        headers["X-CSRFToken"] = csrf_token

    if project_id and project_id > 0:
        # 验证已有项目
        url = f"{host}/api/projects/{project_id}"
        resp = session.get(url, headers=headers, timeout=CONFIG["request_timeout"])
        if resp.status_code == 200:
            try:
                data = resp.json()
                title = data.get("title", "未知")
                log.info(f"✅ 项目 {project_id} 存在，名称: {title}")
                return project_id
            except Exception:
                log.info(f"✅ 项目 {project_id} 存在")
                return project_id
        else:
            log.warning(f"⚠️ 项目 {project_id} 不存在（{resp.status_code}），将自动创建新项目")
            project_id = 0  # 走创建逻辑

    # 创建新项目
    url = f"{host}/api/projects"
    payload = {
        "title": new_title,
        "description": "自动创建",
    }
    create_headers = dict(headers)
    create_headers["Content-Type"] = "application/json"

    resp = session.post(
        url, json=payload, headers=create_headers,
        timeout=CONFIG["request_timeout"]
    )
    if resp.status_code in (200, 201):
        data = resp.json()
        new_id = data.get("id")
        log.info(f"✅ 新项目创建成功！ID={new_id}, 名称={data.get('title')}")
        return new_id
    else:
        raise RuntimeError(f"创建项目失败: {resp.status_code} | {resp.text[:300]}")


# ============================================================
# 扫描图片
# ============================================================
def scan_images(image_dir: str):
    """扫描目录下所有图片文件"""
    exts = set(CONFIG["image_extensions"])
    files = []
    root = Path(image_dir)

    if not root.exists():
        raise FileNotFoundError(f"图片目录不存在: {image_dir}")

    for f in sorted(root.rglob("*")):
        if f.is_file() and f.suffix.lower() in exts:
            files.append(f)

    return files


# ============================================================
# 上传单张图片（带重试）
# ============================================================
def upload_image(session, host, csrf_token, jwt_token, project_id, image_path: Path, index: int, total: int):
    """上传一张图片，返回 (success: bool, message: str)"""

    url = f"{host}/api/projects/{project_id}/import"

    # 准备认证头
    headers = {}
    if jwt_token:
        headers["Authorization"] = f"Bearer {jwt_token}"
    else:
        headers["X-CSRFToken"] = csrf_token

    # 方式 1：multipart/form-data（推荐）
    for attempt in range(1, CONFIG["max_retries"] + 1):
        try:
            with open(image_path, "rb") as f:
                files = {"file": (image_path.name, f, "application/octet-stream")}
                resp = session.post(
                    url,
                    headers=headers,
                    files=files,
                    timeout=CONFIG["request_timeout"]
                )

            if resp.status_code in (200, 201):
                try:
                    data = resp.json()
                    task_count = data.get("task_count", "?")
                except Exception:
                    task_count = "?"
                return True, f"task_count={task_count}"

            elif resp.status_code == 500:
                # 500 可能是 Base64 路径的遗留问题，尝试方式 2
                log.warning(f"  ⚠️ multipart 返回 500，尝试 JSON 方式...")
                break
            else:
                msg = f"HTTP {resp.status_code}: {resp.text[:120]}"
                if attempt < CONFIG["max_retries"]:
                    log.warning(f"  ⚠️ 第 {attempt} 次失败: {msg}，重试...")
                    time.sleep(1)
                else:
                    return False, msg

        except Exception as e:
            if attempt < CONFIG["max_retries"]:
                log.warning(f"  ⚠️ 第 {attempt} 次异常: {e}，重试...")
                time.sleep(1)
            else:
                return False, str(e)

    # 方式 2：JSON 方式（小图片兜底）
    try:
        import base64
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")

        payload = {
            "image": f"data:image/{image_path.suffix.lstrip('.').replace('jpg','jpeg')};base64,{b64}"
        }
        json_headers = dict(headers)
        json_headers["Content-Type"] = "application/json"

        resp = session.post(
            url,
            json=payload,
            headers=json_headers,
            timeout=CONFIG["request_timeout"]
        )
        if resp.status_code in (200, 201):
            return True, "JSON方式成功"
        else:
            return False, f"JSON方式也失败: HTTP {resp.status_code}: {resp.text[:120]}"
    except Exception as e:
        return False, f"JSON方式异常: {e}"


# ============================================================
# 主流程
# ============================================================
def main():
    banner("Label Studio 图片批量导入工具（最终稳定版）")

    # 打印配置摘要
    log.info(f"  📂 图片目录: {CONFIG['image_dir']}")
    log.info(f"  🌐 LS 地址:  {CONFIG['host']}")
    log.info(f"  👤 登录用户: {CONFIG['username']}")
    pid = CONFIG['project_id']
    log.info(f"  📁 项目 ID:   {'自动创建' if pid == 0 else pid}")
    log.info(f"  📦 上传方式:  multipart/form-data（不走 Base64）")
    log.info("")

    # 检查密码
    if CONFIG["password"] == "你的密码" or not CONFIG["password"]:
        log.error("❌ 请先在脚本里修改 CONFIG['password'] 为你的真实密码！")
        sys.exit(1)

    session = make_session()

    # ---- 第 1 步：登录 ----
    banner("第1步：自动登录 Label Studio")
    try:
        session, csrf_token, jwt_access_token = auto_login(
            session,
            CONFIG["host"],
            CONFIG["username"],
            CONFIG["password"]
        )
        if jwt_access_token:
            log.info(f"🔑 认证方式: JWT Bearer Token")
        else:
            log.info(f"🔑 认证方式: Cookie + CSRF")
    except RuntimeError as e:
        log.error(f"❌ 登录失败: {e}")
        sys.exit(1)

    # ---- 第 2 步：确认项目 ----
    banner("第2步：确认/创建 Label Studio 项目")
    try:
        project_id = ensure_project(
            session, CONFIG["host"], csrf_token, jwt_access_token,
            CONFIG["project_id"], CONFIG["new_project_title"]
        )
        log.info(f"✅ 目标项目 ID: {project_id}")
    except RuntimeError as e:
        log.error(f"❌ 项目确认失败: {e}")
        sys.exit(1)

    # ---- 第 3 步：扫描图片 ----
    banner("第3步：扫描图片文件")
    try:
        images = scan_images(CONFIG["image_dir"])
        log.info(f"✅ 扫描目录: {CONFIG['image_dir']}")
        log.info(f"✅ 发现 {len(images)} 张图片")
        if not images:
            log.warning("⚠️ 没有找到图片文件，请检查目录路径")
            sys.exit(0)
    except Exception as e:
        log.error(f"❌ 扫描失败: {e}")
        sys.exit(1)

    # ---- 第 4 步：逐张上传 ----
    banner(f"第4步：开始上传图片到项目 {project_id}")
    success_count = 0
    fail_count = 0
    failed_files = []

    for i, img_path in enumerate(images, 1):
        try:
            size_kb = img_path.stat().st_size / 1024
        except Exception:
            size_kb = 0

        ok, msg = upload_image(
            session, CONFIG["host"], csrf_token, jwt_access_token,
            project_id, img_path, i, len(images)
        )

        if ok:
            success_count += 1
            log.info(f"  ✅ [{i}/{len(images)}] {img_path.name} ({size_kb:.0f} KB) {msg}")
        else:
            fail_count += 1
            failed_files.append((img_path.name, msg))
            log.error(f"  ❌ [{i}/{len(images)}] {img_path.name} → {msg}")

        # 间隔防限流
        if CONFIG["sleep_sec"] > 0 and i < len(images):
            time.sleep(CONFIG["sleep_sec"])

    # ---- 最终报告 ----
    banner("最终报告")
    log.info(f"  📂 图片目录:  {CONFIG['image_dir']}")
    log.info(f"  📁 目标项目:  ID={project_id}")
    log.info(f"  🔍 扫描到图片: {len(images)}")
    log.info(f"  📤 上传成功:  {success_count}")
    log.info(f"  ❌ 上传失败:  {fail_count}")

    if failed_files:
        log.info("")
        log.info("  失败文件列表（前 10 条）:")
        for name, reason in failed_files[:10]:
            log.info(f"    • {name}: {reason}")

    log.info("-" * 60)
    if fail_count == 0:
        log.info("  🎉 全部成功，没有任何错误！")
    else:
        log.info(f"  ⚠️ 有 {fail_count} 张图片上传失败，请检查日志")

    log.info("")
    log.info(f"  👉 打开浏览器查看: {CONFIG['host']}/projects/{project_id}/data")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.warning("\n⚠️ 用户中断（Ctrl+C），已停止")
        sys.exit(1)
    except Exception as e:
        log.error(f"❌ 未捕获的异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
