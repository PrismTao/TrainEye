"""
Label Studio -> YOLO 并发分页导出脚本（v6）
==========================================
功能：PAT 鉴权 -> 8 线程并发分页拉取 /tasks -> 解码图片 -> 生成 YOLO 标签
      -> 全部批次合并到单一 ZIP -> 清理中间目录
适用：Docker 部署 + PostgreSQL + PAT 认证

架构（v6 关键改进）：
  - 单遍拉取：每个 worker 拉一页就立即写图片 + 缓存标签行（带标签名占位符）
    全部完成后统一确定类号、替换占位符、写标签文件。网络请求量比"两遍扫描"减半。
  - 8 线程并发：ThreadPoolExecutor(max_workers=8)，57 页约 1-2 分钟完成。
  - 图片两种形态都支持：
      (a) data:image/jpeg;base64,...  -> base64 解码写盘
      (b) /data/upload/7/xxx.jpg      -> 从 MEDIA_ROOT 复制

输出布局：
  D:\\PythonProjects\\TrainEye\\export\\
    project_{PID}_yolo_with_images.zip    <- 最终交付物
    data.yaml                             <- 直接训练用的配置（ZIP 里也有一份）

修正记录：
v6 - 单遍拉取 + 8 线程并发，彻底解决大数据集导出慢
    - 删除"第一遍扫描 tag"流程，改为单遍：拉页 -> 写图 -> 缓存标签行
    - ThreadPoolExecutor(8) 并发拉取 57 页，速度提升约 6-8 倍
    - 标签行用 "|||标签名" 记录类别，全部拉完后统一替换为类号
v5 - 分页架构，解决快照超时（v6 在此基础上加速）
v3 - 修复 polygonlabels 多边形标注导出（-> YOLO segment 格式）
"""

import base64
import os
import re
import shutil
import sys
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

# ============================================================
#                    配置区（只需改这里）
# ============================================================
LS_URL = "http://192.168.8.76:8080"
PAT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6ODA5MzUzMTkwNywiaWF0IjoxNzg2MzMxOTA3LCJqdGkiOiJjZGY5NGIyODJjMzg0MDRhYTMzYzBjNTA2NzRmOWE4YSIsInVzZXJfaWQiOiIxIn0.s7jMbGN9E91-HTh4uhw5DPxWzyC2O4HjSKu8nW2lIyk"
PID = 6

PAGE_SIZE = 50        # 每批拉取 50 条 task
MAX_WORKERS = 8       # 并发线程数

# Docker 挂载到宿主机的 .lsdata 目录（仅在图片以 /data/upload/ 路径形式时才用到）
BASE_DIR = r"D:\PythonProjects\label_studio_ml\examples\yolo\.lsdata"
MEDIA_ROOT = os.path.join(BASE_DIR, "media")

# 输出目录：所有产物落在这里
EXPORT_DIR = r"D:\PythonProjects\TrainEye\export"

OUT_ZIP = f"project_{PID}_yolo_with_images.zip"
OUT_YAML = "data.yaml"
# ============================================================


_access_token = None
_token_lock = threading.Lock()

# 标签类型 -> 取标签名的字段
LABEL_FIELDS = (
    "rectanglelabels", "polygonlabels", "keypointlabels",
    "brushlabels", "labels",
)


def log(msg):
    """打印日志。Windows GBK 控制台无法编码 emoji，失败时回退到 ASCII。"""
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        safe = (str(msg)
                .replace("✅", "[OK]").replace("⚠️", "[!]").replace("⚠", "[!]")
                .replace("❌", "[X]").replace("🎉", ">>").replace("🖼️", "[img]")
                .replace("🖼", "[img]").replace("🏷️", "[tag]").replace("🏷", "[tag]")
                .replace("📋", "[list]").replace("💡", "[i]"))
        print(safe, flush=True)


def get_headers():
    """用 PAT 换 Bearer access token（自动刷新，线程安全）"""
    global _access_token
    with _token_lock:
        if _access_token is None:
            try:
                r = requests.post(
                    f"{LS_URL}/api/token/refresh",
                    headers={"Content-Type": "application/json"},
                    json={"refresh": PAT},
                    timeout=15,
                )
                r.raise_for_status()
                _access_token = r.json()["access"]
                log("      ✅ PAT -> Bearer 刷新成功")
            except Exception as e:
                raise RuntimeError(f"PAT 刷新失败: {e}")
        return {
            "Authorization": f"Bearer {_access_token}",
            "Content-Type": "application/json",
        }


def api_get(url, timeout=30):
    """带自动刷新 token 的 GET 请求（线程安全）"""
    global _access_token
    r = None
    try:
        r = requests.get(url, headers=get_headers(), timeout=timeout)
        if r.status_code == 401:
            with _token_lock:
                _access_token = None  # 强制重新刷新
            r = requests.get(url, headers=get_headers(), timeout=timeout)
        r.raise_for_status()
        return r
    except Exception as e:
        err = r.text[:300] if r is not None else "No response"
        raise RuntimeError(f"GET 失败 {url}: {e}\n响应: {err}")


def get_project_info():
    """获取项目信息：task 总数"""
    log(f"[1/4] 查询项目 {PID} 信息...")
    r = api_get(f"{LS_URL}/api/projects/{PID}", timeout=30)
    info = r.json()
    total = info.get("task_number", 0)
    annotated = info.get("num_tasks_with_annotations", 0)
    log(f"      ✅ 总 task: {total}，有标注: {annotated}")
    if total == 0:
        raise RuntimeError(f"项目 {PID} 没有 task")
    return total, annotated


def fetch_tasks_page(page):
    """拉取一页 task（含 annotations）"""
    r = api_get(
        f"{LS_URL}/api/projects/{PID}/tasks?page={page}&page_size={PAGE_SIZE}",
        timeout=120,
    )
    data = r.json()
    if not isinstance(data, list):
        raise RuntimeError(f"意外的 /tasks 返回格式: {type(data)}")
    return data


def extract_image(task, images_dir, tid):
    """从 task 中提取图片到 images_dir/{tid}{ext}

    支持两种形态：
      (a) data:image/jpeg;base64,...  -> base64 解码
      (b) /data/upload/7/xxx.jpg      -> 从 MEDIA_ROOT 复制
    返回保存的文件名，失败返回 None。
    """
    img_field = task.get("data", {}).get("image", "")
    if not img_field:
        return None

    # 形态 (a): data URI base64
    m = re.match(r"data:image/(\w+);base64,(.+)", img_field, re.DOTALL)
    if m:
        ext_map = {"jpeg": ".jpg", "jpg": ".jpg", "png": ".png",
                   "gif": ".gif", "bmp": ".bmp", "webp": ".webp"}
        ext = ext_map.get(m.group(1).lower(), ".jpg")
        fname = f"{tid}{ext}"
        try:
            img_bytes = base64.b64decode(m.group(2))
            with open(os.path.join(images_dir, fname), "wb") as f:
                f.write(img_bytes)
            return fname
        except Exception:
            return None

    # 形态 (b): /data/upload/7/xxx.jpg
    if img_field.startswith("/data/"):
        rel = img_field[len("/data/"):]
    else:
        rel = img_field.lstrip("/")
    phys = os.path.join(MEDIA_ROOT, rel)
    if os.path.exists(phys):
        ext = os.path.splitext(phys)[1] or ".jpg"
        fname = f"{tid}{ext}"
        shutil.copyfile(phys, os.path.join(images_dir, fname))
        return fname

    return None


def extract_label_lines(task):
    """从一个 task 的 annotations 中提取 YOLO 标签行（带标签名占位符）

    返回 list[str]，每行格式: "coords|||标签名"
    例如: "0.5 0.5 0.2 0.3|||person" 或 "0.1 0.1 0.2 0.2 0.3 0.3|||person"
    类号在全部拉完后统一替换。
    """
    lines = []

    for ann in task.get("annotations", []):
        for res in ann.get("result", []):
            v = res.get("value", {})
            rtype = res.get("type", "")

            # 取标签名
            lab = ""
            for lf in LABEL_FIELDS:
                if v.get(lf):
                    lab = v[lf][0]
                    break
            if not lab:
                continue

            if rtype == "rectanglelabels" or (rtype == "" and v.get("width")):
                # 矩形 -> YOLO detect: cls cx cy w h
                x = float(v.get("x", 0))
                y = float(v.get("y", 0))
                bw = float(v.get("width", 0))
                bh = float(v.get("height", 0))
                if bw <= 0 or bh <= 0:
                    continue
                x, y, bw, bh = x / 100.0, y / 100.0, bw / 100.0, bh / 100.0
                cx = max(0.0, min(1.0, x + bw / 2))
                cy = max(0.0, min(1.0, y + bh / 2))
                bw = max(0.0, min(1.0, bw))
                bh = max(0.0, min(1.0, bh))
                lines.append(f"{cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}|||{lab}")

            elif rtype == "polygonlabels":
                # 多边形 -> YOLO segment: cls x1 y1 x2 y2 ...
                pts = v.get("points", [])
                if not pts or len(pts) < 3:
                    continue
                coord_parts = []
                for p in pts:
                    px = max(0.0, min(1.0, float(p[0]) / 100.0))
                    py = max(0.0, min(1.0, float(p[1]) / 100.0))
                    coord_parts.append(f"{px:.6f}")
                    coord_parts.append(f"{py:.6f}")
                lines.append(" ".join(coord_parts) + f"|||{lab}")

    return lines


def process_page(page, images_dir):
    """处理单页：拉取 -> 写图片 -> 收集标签行

    返回 (page, img_count, label_records, tags_in_page)
    label_records: list of (filename_stem, [label_line, ...])
    tags_in_page: set of label names appeared in this page
    """
    tasks = fetch_tasks_page(page)
    img_count = 0
    label_records = []
    tags_in_page = set()

    for t in tasks:
        tid = t.get("id")
        if tid is None:
            continue

        fname = extract_image(t, images_dir, tid)
        if not fname:
            continue
        img_count += 1

        lines = extract_label_lines(t)
        if lines:
            for line in lines:
                _, lab = line.rsplit("|||", 1)
                tags_in_page.add(lab)
            label_records.append((os.path.splitext(fname)[0], lines))

    return page, img_count, label_records, tags_in_page


def export_all_pages_concurrent(total_tasks):
    """并发分页拉取全部 task，逐页写图片 + 缓存标签行

    流程：
      1. 8 线程并发拉取 57 页，每个 worker 边拉边写图片 + 缓存标签行
      2. 全部完成后合并所有标签名 -> 排序得 tag_list
      3. 遍历所有缓存的标签行，替换 |||标签名 为 类号 -> 写标签文件
    """
    log(f"[2/4] 并发拉取 task（{MAX_WORKERS} 线程，每页 {PAGE_SIZE} 条）...")

    images_dir = os.path.join(EXPORT_DIR, "images")
    labels_dir = os.path.join(EXPORT_DIR, "labels")
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(labels_dir, exist_ok=True)

    total_pages = (total_tasks + PAGE_SIZE - 1) // PAGE_SIZE
    all_label_records = []  # list of (filename_stem, [label_line, ...])
    all_tags = set()
    total_img = 0
    completed_pages = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_page = {
            executor.submit(process_page, page, images_dir): page
            for page in range(1, total_pages + 1)
        }

        for future in as_completed(future_to_page):
            page = future_to_page[future]
            try:
                pg, img_count, label_records, tags = future.result()
                all_label_records.extend(label_records)
                all_tags.update(tags)
                total_img += img_count
                completed_pages += 1
                log(f"      第 {pg}/{total_pages} 页完成（图 {img_count}，标签 {len(label_records)}）"
                    f" - 进度 {completed_pages}/{total_pages}，累计图 {total_img}")
            except Exception as e:
                log(f"      ⚠️ 第 {page} 页失败: {e}")

    tag_list = sorted(all_tags)
    log(f"      ✅ 全部页面拉取完成，图片 {total_img}，类别 {len(tag_list)}: {tag_list}")

    if not tag_list:
        raise RuntimeError("没有发现任何标注类别，请检查项目是否有标注")

    # 写标签文件：替换 |||标签名 为 类号
    log(f"      写入 {len(all_label_records)} 个标签文件...")
    label_count = 0
    for fname_stem, lines in all_label_records:
        final_lines = []
        for line in lines:
            coord_part, lab = line.rsplit("|||", 1)
            if lab not in tag_list:
                continue
            cls = tag_list.index(lab)
            final_lines.append(f"{cls} {coord_part}")
        if final_lines:
            label_path = os.path.join(labels_dir, fname_stem + ".txt")
            with open(label_path, "w", encoding="utf-8") as f:
                f.write("\n".join(final_lines))
            label_count += 1

    log(f"      ✅ 标签文件写入完成：{label_count} 个")
    return tag_list, total_img, label_count, images_dir, labels_dir


def package_and_cleanup(tag_list, img_count, label_count, images_dir, labels_dir):
    """打包单一 ZIP，生成 data.yaml，清理中间目录"""
    log("[3/4] 打包 ZIP + 生成 data.yaml...")

    zip_path = os.path.join(EXPORT_DIR, OUT_ZIP)
    if os.path.exists(zip_path):
        os.remove(zip_path)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        # classes.txt
        z.writestr("classes.txt", "\n".join(tag_list))

        # images/
        for fname in os.listdir(images_dir):
            z.write(os.path.join(images_dir, fname), os.path.join("images", fname))

        # labels/
        for fname in os.listdir(labels_dir):
            z.write(os.path.join(labels_dir, fname), os.path.join("labels", fname))

        # data.yaml（放进 ZIP）
        abs_path = os.path.abspath(os.path.join(EXPORT_DIR, f"project_{PID}_yolo"))
        yaml_lines = [f"path: {abs_path}", "train: images", "val: images", "names:"]
        for i, name in enumerate(tag_list):
            yaml_lines.append(f"  {i}: {name}")
        z.writestr("data.yaml", "\n".join(yaml_lines) + "\n")

    # 在 export/ 目录也写一份 data.yaml（方便直接训练）
    yaml_path = os.path.join(EXPORT_DIR, OUT_YAML)
    abs_path = os.path.abspath(os.path.join(EXPORT_DIR, f"project_{PID}_yolo"))
    yaml_lines = [f"path: {abs_path}", "train: images", "val: images", "names:"]
    for i, name in enumerate(tag_list):
        yaml_lines.append(f"  {i}: {name}")
    with open(yaml_path, "w", encoding="utf-8") as f:
        f.write("\n".join(yaml_lines) + "\n")

    log(f"      ✅ ZIP: {zip_path}")
    log(f"      ✅ YAML: {yaml_path}")

    # 清理中间目录
    log("[4/4] 清理中间目录...")

    def rmtree_retry(path, retries=5, delay=1.0):
        """删除目录，处理 Windows 文件句柄延迟释放（并发写盘后常见）"""
        import time as _time
        for i in range(retries):
            try:
                shutil.rmtree(path)
                log(f"      ✅ 已删除 {path}")
                return True
            except Exception as e:
                if i < retries - 1:
                    _time.sleep(delay)
                else:
                    log(f"      ⚠️ 删除 {path} 失败（重试 {retries} 次）: {e}")
                    return False
        return False

    rmtree_retry(images_dir)
    rmtree_retry(labels_dir)

    return zip_path, yaml_path


def print_banner(total_tasks):
    bar = "=" * 60
    log(bar)
    log(f"  Label Studio -> YOLO 并发分页导出工具 v6")
    log(f"  LS: {LS_URL}  项目: {PID}  总 task: {total_tasks}")
    log(f"  每页: {PAGE_SIZE}  并发: {MAX_WORKERS}  输出: {EXPORT_DIR}")
    log(bar)


def print_summary(zip_path, tag_list, img_count, label_count):
    bar = "=" * 60
    log("")
    log(bar)
    log(f"  🎉 导出完成！")
    log(f"  📦 压缩包 : {zip_path}")
    log(f"  🖼️  图片数 : {img_count}")
    log(f"  🏷️  类别数 : {len(tag_list)}")
    log(f"  📋 类别    : {tag_list}")
    log(f"  📋 标签文件: {label_count}")
    log(bar)
    log("")
    log("💡 使用 data.yaml 可直接训练：")
    yaml_abs = os.path.join(EXPORT_DIR, OUT_YAML)
    log(f"   yolo detect train data={yaml_abs} model=yolov8n.pt epochs=50 imgsz=640")
    log(bar)


def main():
    try:
        total, annotated = get_project_info()
        print_banner(total)
        tag_list, img_count, label_count, images_dir, labels_dir = (
            export_all_pages_concurrent(total)
        )

        if img_count == 0:
            raise RuntimeError(
                "没有导出任何图片！\n"
                f"请检查项目 {PID} 的图片存储形态"
            )

        zip_path, _ = package_and_cleanup(
            tag_list, img_count, label_count, images_dir, labels_dir
        )
        print_summary(zip_path, tag_list, img_count, label_count)

    except RuntimeError as e:
        log(f"\n❌ 错误: {e}")
        sys.exit(1)
    except Exception as e:
        log(f"\n❌ 未预期错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
