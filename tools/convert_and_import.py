"""
=============================================================
 安全帽/安全带标注 → Label Studio 一键转换并导入工具
 流程：扫描JSON → 转Base64 → 登录获取Token → 导入LS → 清理临时文件 → 输出结果
=============================================================
"""

import json
import os
import base64
import mimetypes
import time
import requests
from datetime import datetime

# ==========================================================
# ⚙️ 配置区（只改这里）
# ==========================================================
CONFIG = {
    # ---- 数据目录 ----
    "data_dir": r"D:\PythonProjects\安全帽20260805\安全帽测试集",

    # ---- Label Studio ----
    "host": "http://192.168.8.76:8080",   # LS 地址
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6ODA5MzI3MDA1NiwiaWF0IjoxNzg2MDcwMDU2LCJqdGkiOiJkZTgzNmY4YTg3MDY0OGM0YTc3ODU1MTI3ZmQyNzNmZiIsInVzZXJfaWQiOiIyIn0.FT_K-UxlI8IhQ8mBUlRYYtrsfLVuViCgidrMKnE1j1Q",     # Legacy Token 或 Personal Access Token
    "token_type": "pat",             # "legacy" 或 "pat"
    "project_id": 7,                    # 0=自动新建项目；填数字=导入到指定项目

    # ---- 新建项目时的标签配置（project_id=0 时生效）----
    "project_title": "安全帽安全带标注",
    "label_config": """<View>
  <Image name="image" value="$image"/>
  <PolygonLabels name="label" toName="image" strokeWidth="3" pointSize="small" opacity="0.9">
    <Label value="person"/>
    <Label value="helmet"/>
    <Label value="safety_belt"/>
  </PolygonLabels>
</View>""",

    # ---- 导入参数 ----
    "batch_size": 20,        # 每批导入数量（防止单次请求过大）
    "sleep_sec": 0.3,        # 每批之间间隔秒数（避免请求过快）
    "max_retries": 3,        # 失败重试次数
    "retry_delay": 2,        # 重试间隔秒数

    # ---- 清理策略 ----
    "cleanup_after_success": True,   # 导入成功后删除临时 _convert.json
    "cleanup_dir": "convert",        # 临时文件存放子目录名
}

# ==========================================================
# 🔧 工具函数
# ==========================================================

def log(msg, level="INFO"):
    """带时间戳的日志输出"""
    ts = datetime.now().strftime("%H:%M:%S")
    icons = {"INFO": "ℹ️", "OK": "✅", "FAIL": "❌", "WARN": "⚠️", "STEP": "🔄", "TITLE": "🚀"}
    print(f"  [{ts}] {icons.get(level,'')} {msg}")

# ==========================================================
# 🔐 第1步：登录获取 Token
# ==========================================================

def login(host, token, token_type):
    """
    根据 token 类型返回可用的 Authorization header
    - legacy: 直接使用，返回 {"Authorization": "Token xxx"}
    - pat:    先换短期 access token，返回 {"Authorization": "Bearer xxx"}
    """
    print("\n" + "=" * 60)
    print("🔐 第1步：登录 Label Studio，获取认证 Token")
    print("=" * 60)

    if token_type == "legacy":
        log(f"使用 Legacy Token 模式")
        log(f"Host: {host}")
        headers = {"Authorization": f"Token {token}"}
        # 验证 token 是否有效
        resp = requests.get(f"{host}/api/projects", headers=headers, timeout=10)
        if resp.status_code != 200:
            raise RuntimeError(f"Token 验证失败！状态码: {resp.status_code}，请检查 Token 是否正确")
        log("Legacy Token 验证通过 ✔", "OK")
        return headers

    elif token_type == "pat":
        log(f"使用 Personal Access Token 模式，正在换取短期 Access Token...")
        # PAT → access token
        resp = requests.post(
            f"{host}/api/token/refresh",
            headers={"Content-Type": "application/json"},
            json={"refresh": token},
            timeout=10
        )
        if resp.status_code != 200:
            raise RuntimeError(f"PAT 换 Token 失败！状态码: {resp.status_code}，请检查 PAT 是否正确")
        access_token = resp.json().get("access")
        if not access_token:
            raise RuntimeError("响应中没有 access 字段，PAT 可能已过期")
        log("Access Token 获取成功 ✔", "OK")
        headers = {"Authorization": f"Bearer {access_token}"}
        # 验证
        resp = requests.get(f"{host}/api/projects", headers=headers, timeout=10)
        if resp.status_code != 200:
            raise RuntimeError(f"Access Token 验证失败！状态码: {resp.status_code}")
        log("Access Token 验证通过 ✔", "OK")
        return headers

    else:
        raise ValueError(f"不支持的 token_type: {token_type}，请填 'legacy' 或 'pat'")

# ==========================================================
# 📁 第2步：确保项目存在（或创建）
# ==========================================================

def ensure_project(host, headers, config):
    """返回 project_id"""
    print("\n" + "=" * 60)
    print("📁 第2步：确认/创建 Label Studio 项目")
    print("=" * 60)

    if config["project_id"] > 0:
        pid = config["project_id"]
        log(f"使用已有项目 ID: {pid}")
        # 验证项目是否存在
        resp = requests.get(f"{host}/api/projects/{pid}", headers=headers, timeout=10)
        if resp.status_code != 200:
            raise RuntimeError(f"项目 {pid} 不存在或无权访问，状态码: {resp.status_code}")
        log(f"项目验证通过 ✔", "OK")
        return pid

    # 自动创建项目
    log("未指定 project_id，正在自动创建新项目...")
    resp = requests.post(
        f"{host}/api/projects",
        headers={**headers, "Content-Type": "application/json"},
        json={
            "title": config["project_title"],
            "label_config": config["label_config"]
        },
        timeout=15
    )
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"创建项目失败！状态码: {resp.status_code}，响应: {resp.text[:200]}")
    pid = resp.json().get("id")
    if not pid:
        raise RuntimeError("创建项目响应中没有 id 字段")
    log(f"项目创建成功！ID = {pid}", "OK")
    return pid

# ==========================================================
# 🔄 第3步：转换 JSON + 嵌入 Base64 图片
# ==========================================================

def convert_all(data_dir, cleanup_dir_name):
    """
    扫描 data_dir 下所有 json（排除 _convert），配对 png，
    转为 Label Studio 格式（Base64 内嵌图片），存到 data_dir/cleanup_dir_name/ 下
    返回: list of (out_path, ls_task_dict)
    """
    print("\n" + "=" * 60)
    print("🔄 第3步：转换标注文件（JSON + PNG → Base64 内嵌）")
    print("=" * 60)

    output_dir = os.path.join(data_dir, cleanup_dir_name)
    os.makedirs(output_dir, exist_ok=True)

    json_files = sorted([
        f for f in os.listdir(data_dir)
        if f.endswith(".json") and "_convert" not in f
    ])
    log(f"扫描目录: {data_dir}")
    log(f"发现 {len(json_files)} 个 JSON 文件")
    log(f"输出目录: {output_dir}\n")

    converted = []       # 成功转换的 (path, task_dict)
    skipped_no_png = []  # 跳过（无PNG）
    failed = []          # 转换失败

    for jf in json_files:
        json_path = os.path.join(data_dir, jf)
        base_name = os.path.splitext(jf)[0]
        png_name = base_name + ".jpg"
        png_path = os.path.join(data_dir, png_name)
        out_name = base_name + "_convert.json"
        out_path = os.path.join(output_dir, out_name)

        # 无 PNG → 跳过
        if not os.path.exists(png_path):
            log(f"⏭️  {jf} 跳过：找不到 {png_name}", "WARN")
            skipped_no_png.append(jf)
            continue

        try:
            # 读 JSON
            with open(json_path, "r", encoding="utf-8") as f:
                text = f.read().strip()
                if not text:
                    raise ValueError("JSON 文件为空")
                data = json.loads(text)

            # PNG → Base64
            mime_type, _ = mimetypes.guess_type(png_path)
            if not mime_type:
                mime_type = "image/png"
            with open(png_path, "rb") as img_f:
                b64_str = base64.b64encode(img_f.read()).decode("utf-8")
            image_data_uri = f"data:{mime_type};base64,{b64_str}"

            # 坐标转换
            img_w = data["info"]["width"]
            img_h = data["info"]["height"]
            results = []
            for feat in data["markResult"]["features"]:
                geom = feat["geometry"]
                if geom["type"] != "Polygon":
                    continue
                points_raw = geom["coordinates"][0]
                label_key = feat["properties"]["content"].get("label", "")
                label = label_key.split("/")[-1]
                points = [
                    [round(x / img_w * 100, 2), round(y / img_h * 100, 2)]
                    for x, y in points_raw
                ]
                results.append({
                    "type": "polygonlabels",
                    "from_name": "label",
                    "to_name": "image",
                    "value": {"points": points, "polygonlabels": [label]},
                    "origin": "manual"
                })

            # 构造 LS task
            ls_task = {
                "data": {"image": image_data_uri},
                "annotations": [{"result": results}]
            }

            # 写出文件
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(ls_task, f, ensure_ascii=False, indent=2)

            size_kb = os.path.getsize(out_path) / 1024
            log(f"✅ {jf} → {cleanup_dir_name}/{out_name} ({size_kb:.0f} KB)", "OK")
            converted.append((out_path, ls_task))

        except Exception as e:
            log(f"❌ {jf} 转换失败：{e}", "FAIL")
            failed.append((jf, str(e)))

    print(f"\n  📊 转换统计：成功 {len(converted)} | 跳过(无PNG) {len(skipped_no_png)} | 失败 {len(failed)}")
    return converted, skipped_no_png, failed

# ==========================================================
# 📤 第4步：通过 API 批量导入
# ==========================================================

def import_batch(host, headers, project_id, tasks, batch_size, sleep_sec, max_retries, retry_delay):
    """分批 POST 到 /api/projects/{id}/import，返回 (success_count, fail_list)"""
    print("\n" + "=" * 60)
    print(f"📤 第4步：通过 API 批量导入到项目 {project_id}")
    print("=" * 60)

    url = f"{host}/api/projects/{project_id}/import"
    headers_json = {**headers, "Content-Type": "application/json"}

    total = len(tasks)
    log(f"待导入任务数: {total}")
    log(f"分批大小: {batch_size}")
    log(f"目标: {url}\n")

    success_count = 0
    fail_list = []

    for i in range(0, total, batch_size):
        batch = tasks[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (total + batch_size - 1) // batch_size

        for attempt in range(1, max_retries + 1):
            try:
                resp = requests.post(
                    url,
                    headers=headers_json,
                    json=batch,
                    timeout=120
                )
                if resp.status_code in (200, 201):
                    try:
                        resp_data = resp.json()
                        task_count = resp_data.get("task_count", len(batch))
                    except:
                        task_count = len(batch)
                    success_count += len(batch)
                    log(f"[批次 {batch_num}/{total_batches}] ✅ 导入成功 {len(batch)} 条 (累计 {success_count})", "OK")
                    break
                else:
                    log(f"[批次 {batch_num}] 第{attempt}次失败: HTTP {resp.status_code} | {resp.text[:150]}", "WARN")
                    if attempt < max_retries:
                        time.sleep(retry_delay)
            except Exception as e:
                log(f"[批次 {batch_num}] 第{attempt}次异常: {e}", "WARN")
                if attempt < max_retries:
                    time.sleep(retry_delay)
        else:
            # 重试耗尽
            fail_list.append({
                "batch": batch_num,
                "count": len(batch),
                "reason": f"重试 {max_retries} 次后仍失败"
            })
            log(f"[批次 {batch_num}] ❌ 最终失败，跳过该批次", "FAIL")

        if sleep_sec > 0 and i + batch_size < total:
            time.sleep(sleep_sec)

    # 计算精确失败条数
    fail_count = total - success_count
    return success_count, fail_list, fail_count

# ==========================================================
# 🧹 第5步：清理临时文件
# ==========================================================

def cleanup(output_dir, converted_list, cleanup_enabled):
    """导入完成后清理临时 _convert.json 文件"""
    print("\n" + "=" * 60)
    print("🧹 第5步：清理临时文件")
    print("=" * 60)

    if not cleanup_enabled:
        log("清理已禁用，保留所有临时文件", "WARN")
        return 0, 0

    if not os.path.isdir(output_dir):
        log(f"目录不存在，无需清理: {output_dir}", "WARN")
        return 0, 0

    deleted = 0
    failed_del = 0
    for fpath, _ in converted_list:
        try:
            if os.path.exists(fpath):
                os.remove(fpath)
                deleted += 1
        except Exception as e:
            failed_del += 1
            log(f"删除失败: {os.path.basename(fpath)} → {e}", "FAIL")

    # 如果目录空了，连目录一起删
    try:
        if os.path.isdir(output_dir) and not os.listdir(output_dir):
            os.rmdir(output_dir)
            log(f"目录已清空，删除: {output_dir}", "OK")
    except:
        pass

    log(f"已删除 {deleted} 个临时文件" + (f"，失败 {failed_del} 个" if failed_del else ""), "OK")
    return deleted, failed_del

# ==========================================================
# 📊 第6步：输出最终报告
# ==========================================================

def print_report(stats):
    print("\n" + "=" * 60)
    print("📊 最终报告")
    print("=" * 60)
    print(f"  🔄 转换成功：{stats['convert_ok']}")
    print(f"  ⏭️  跳过(无PNG)：{stats['convert_skip']}")
    print(f"  ❌ 转换失败：{stats['convert_fail']}")
    print(f"  📤 导入成功：{stats['import_ok']}")
    print(f"  ❌ 导入失败：{stats['import_fail']}")
    print(f"  🧹 清理删除：{stats['clean_ok']}")
    print("-" * 60)
    if stats['import_fail'] == 0 and stats['convert_fail'] == 0:
        print("  🎉 全部成功，没有任何错误！")
    else:
        print("  ⚠️  存在失败项，请检查上方日志")
        if stats['convert_fail_list']:
            print(f"     转换失败详情: {stats['convert_fail_list']}")
        if stats['import_fail_list']:
            print(f"     导入失败详情: {stats['import_fail_list']}")
    print("=" * 60 + "\n")

# ==========================================================
# ▶️ 主流程
# ==========================================================

def main():
    print("=" * 60)
    print("🚀 安全帽/安全带标注 → Label Studio 一键导入工具")
    print("=" * 60)
    print(f"  📂 数据目录: {CONFIG['data_dir']}")
    print(f"  🌐 LS 地址:  {CONFIG['host']}")
    print(f"  🔑 Token 类型: {CONFIG['token_type']}")
    print(f"  📁 项目 ID:   {CONFIG['project_id']} ({'自动创建' if CONFIG['project_id']==0 else '指定项目'})")

    stats = {
        "convert_ok": 0, "convert_skip": 0, "convert_fail": 0,
        "convert_fail_list": [], "import_ok": 0, "import_fail": 0,
        "import_fail_list": [], "clean_ok": 0,
    }

    try:
        # ── 第1步：登录 ──
        headers = login(CONFIG["host"], CONFIG["token"], CONFIG["token_type"])

        # ── 第2步：项目 ──
        project_id = ensure_project(CONFIG["host"], headers, CONFIG)

        # ── 第3步：转换 ──
        converted, skipped_no_png, failed_conv = convert_all(
            CONFIG["data_dir"], CONFIG["cleanup_dir"]
        )
        stats["convert_ok"] = len(converted)
        stats["convert_skip"] = len(skipped_no_png)
        stats["convert_fail"] = len(failed_conv)
        stats["convert_fail_list"] = [f[0] for f in failed_conv]

        if not converted:
            log("没有可导入的数据，流程结束", "WARN")
            print_report(stats)
            return

        # ── 第4步：导入 ──
        # 提取 task dict 列表
        tasks = [t for _, t in converted]
        import_ok, import_fails, import_fail_count = import_batch(
            CONFIG["host"], headers, project_id, tasks,
            CONFIG["batch_size"], CONFIG["sleep_sec"],
            CONFIG["max_retries"], CONFIG["retry_delay"]
        )
        stats["import_ok"] = import_ok
        stats["import_fail"] = import_fail_count  # 精确值
        stats["import_fail_list"] = import_fails

        # ── 第5步：清理（仅删除成功导入的）──
        # 用绝对路径，和 convert_all 里的 output_dir 保持一致
        output_dir_abs = os.path.join(CONFIG["data_dir"], CONFIG["cleanup_dir"])
        if stats["import_fail"] == 0:
            clean_ok, _ = cleanup(output_dir_abs, converted, CONFIG["cleanup_after_success"])
            stats["clean_ok"] = clean_ok
        else:
            log("存在导入失败，保留所有临时文件以便排查", "WARN")
            stats["clean_ok"] = 0

    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断（Ctrl+C），流程终止")
    except Exception as e:
        print(f"\n\n❌ 流程异常终止：{e}")
        raise

    # ── 第6步：报告 ──
    print_report(stats)

    # 浏览器快捷链接
    if stats["import_ok"] > 0:
        print(f"👉 打开浏览器查看：{CONFIG['host']}/projects/{project_id}/data\n")


if __name__ == "__main__":
    main()
