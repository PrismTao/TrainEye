r"""导出接缝回归测试：锁定「一条 polygon 记录 = 一行 YOLO 标签」这个契约。

为什么需要这个测试
----------------
`_sam3_text_predict` 现在把掩膜交给 `app/services/mask_polygon.mask_to_polygons`，
后者遍历**全部**轮廓 —— 因此**一张 mask 可以产出多个多边形**
（修掉了 `max(contours, key=cv2.contourArea)` 静默丢弃碎片的老 bug）。

这就把风险从"多边形形状不对"转移到了**下游数量**上：
`batch_pre_annotate` 每个 polygon 追加一条 `ann_list` 记录，
而 `_format_annotation_labels` 每条记录输出一行 YOLO 标签。
如果这条链上任何一环把多个多边形合并/截断，
表现同样是**不抛异常**，只是导出的标签少了几行 —— 数据静默变质。

所以这里把接缝钉死：N 个多边形必须导出 N 行，一行不多一行不少。

顺带钉死失败侧
--------------
`len(poly) < 6`（至少 3 个点 × 2）是**唯一**一道防线：
实测 `_format_annotation_labels` 在 `points` 存在时**不校验点数**，
2 个点的退化多边形照样会被写成一行合法格式的标签。
因此这道 guard 一旦被删，脏数据会直接落库并进入导出。
本测试从真实源码里把 guard 的阈值读出来做断言，删掉/改松即失败。

本测试**不依赖** 数据库、SAM3 权重、GPU、网络。

运行方式（本仓库没有装 pytest，沿用 tests/ 下其它脚本的独立运行约定）：

    venv\Scripts\python.exe tests\test_batch_polygon_seam.py

退出码 0 = 全部通过，1 = 有失败项，可直接用于 CI。
"""

import inspect
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 与 tests/ 下其它脚本保持一致：确保中文输出不乱码（GBK 控制台 + 中文字符串）
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from app.services.annotation_service import AnnotationService

_results = []


def check(name, ok, detail=""):
    _results.append((name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"\n          {detail}" if detail else ""))


def section(title):
    print("\n" + "=" * 76)
    print(title)
    print("=" * 76)


# ---------------------------------------------------------------------------
# 取到 _format_annotation_labels。它只用 annotations / project_class_keypoints，
# 不碰 self，所以拿不到实例时用 None 作 self 也能跑（优先用真实实例）。
try:
    _service = AnnotationService()
    _svc_detail = "使用真实 AnnotationService 实例"
except Exception as _e:  # 建目录失败等
    _service = None
    _svc_detail = f"实例化失败（{type(_e).__name__}），退化为 unbound 调用: {_e}"


def format_labels(ann_list):
    return AnnotationService._format_annotation_labels(_service, ann_list)


# YOLO 分割标签行：类别索引 + 至少 6 个数值（3 个点）
YOLO_SEG_LINE = re.compile(r"^\d+( -?\d*\.?\d+){6,}$")


def make_record(class_id, flat):
    """完全复刻 annotation_service.batch_pre_annotate 第 2737-2744 行构造的记录形态。"""
    xs = flat[0::2]
    ys = flat[1::2]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    return {
        "class_id": int(class_id),
        "x_center": float((x_min + x_max) / 2),
        "y_center": float((y_min + y_max) / 2),
        "width": float(x_max - x_min),
        "height": float(y_max - y_min),
        "points": flat,
    }


# 两个已知的扁平归一化多边形 —— 模拟「同一张 mask 断成两块」后 mask_to_polygons 的返回
POLY_A = [0.10, 0.10, 0.30, 0.12, 0.28, 0.40, 0.09, 0.38]           # 4 个点
POLY_B = [0.60, 0.55, 0.85, 0.57, 0.90, 0.80, 0.70, 0.88, 0.58, 0.72]  # 5 个点
POLY_DEGENERATE = [0.20, 0.20, 0.50, 0.50]                          # 2 个点 → 必须被拒

# ---------------------------------------------------------------------------
section("0. 取到导出接缝函数")
check("_format_annotation_labels 可直接调用（无 DB / 无模型）",
      callable(format_labels), _svc_detail)

# ---------------------------------------------------------------------------
section("1. 接缝契约：N 个多边形 → 恰好 N 行 YOLO 标签")

ann_list = [make_record(0, POLY_A), make_record(1, POLY_B)]
lines = format_labels(ann_list)

check("2 条 polygon 记录导出 2 行标签（不合并、不截断）",
      isinstance(lines, list) and len(lines) == len(ann_list),
      f"输入 {len(ann_list)} 条记录 → 输出 {len(lines) if isinstance(lines, list) else type(lines)} 行")

bad = [ln for ln in (lines or []) if not YOLO_SEG_LINE.match(ln)]
check("每一行都匹配 YOLO 分割格式 ^\\d+( -?\\d*\\.?\\d+){6,}$",
      bool(lines) and not bad,
      ("全部合法：\n          " + "\n          ".join(lines)) if not bad
      else f"不合法的行：{bad}")

# 顶点数必须原样透传：多边形有几个点，标签行就有几对坐标
if lines and len(lines) == 2:
    coords_a = len(lines[0].split()) - 1
    coords_b = len(lines[1].split()) - 1
    check("顶点数原样透传（未被重采样 / 截断）",
          coords_a == len(POLY_A) and coords_b == len(POLY_B),
          f"POLY_A {len(POLY_A)} 个值 → {coords_a}；POLY_B {len(POLY_B)} 个值 → {coords_b}")
    check("class_id 未被串位",
          lines[0].split()[0] == "0" and lines[1].split()[0] == "1",
          f"行首类别: {lines[0].split()[0]}, {lines[1].split()[0]}")
else:
    check("顶点数原样透传（未被重采样 / 截断）", False, "上一项已失败，跳过")
    check("class_id 未被串位", False, "上一项已失败，跳过")

# 单个多边形也必须是 1 行（防止「至少两行」这种反向退化）
single = format_labels([make_record(0, POLY_A)])
check("1 条 polygon 记录导出 1 行标签",
      isinstance(single, list) and len(single) == 1,
      f"输出 {len(single) if isinstance(single, list) else type(single)} 行")

# ---------------------------------------------------------------------------
section("2. 失败侧：len(poly) < 6 的 guard 必须仍然存在且未被放松")

# 从真实源码里把 guard 读出来 —— 删掉或改松阈值，这里立刻失败
src = inspect.getsource(AnnotationService.batch_pre_annotate)
guard_match = re.search(r"len\(poly\)\s*<\s*(\d+)", src)
check("batch_pre_annotate 源码中仍存在 len(poly) < N 的 guard",
      guard_match is not None,
      f"匹配到: {guard_match.group(0) if guard_match else '未找到（guard 被删除？）'}")

guard_threshold = int(guard_match.group(1)) if guard_match else -1
check("guard 阈值仍为 6（至少 3 个点 × 2），未被放松",
      guard_threshold == 6,
      f"源码阈值 = {guard_threshold}，期望 6")


def apply_guard(polys, threshold):
    """复刻 batch_pre_annotate 第 2729-2731 行的过滤，阈值取自真实源码。"""
    return [p for p in polys if p and len(p) >= threshold]


kept = apply_guard([POLY_A, POLY_DEGENERATE, POLY_B], guard_threshold if guard_threshold > 0 else 6)
check("2 点退化多边形（len==4）被 guard 挡在 ann_list 之外",
      POLY_DEGENERATE not in kept and len(kept) == 2,
      f"3 个输入多边形，guard 后保留 {len(kept)} 个；退化多边形被保留 = "
      f"{POLY_DEGENERATE in kept}")

# 端到端：guard + 导出，退化多边形不得贡献任何一行
guarded_lines = format_labels([make_record(0, p) for p in kept])
check("guard + 导出：退化多边形产出 0 行，合法多边形各产出 1 行",
      len(guarded_lines) == 2 and all(YOLO_SEG_LINE.match(ln) for ln in guarded_lines),
      f"输出 {len(guarded_lines)} 行（期望 2）")

degenerate_coords = " ".join(f"{v}" for v in POLY_DEGENERATE)
check("导出结果中不含退化多边形的坐标",
      all(degenerate_coords not in ln for ln in guarded_lines),
      f"检索串: '{degenerate_coords}'")

# ---------------------------------------------------------------------------
section("3. 现状记录：guard 是唯一防线（_format_annotation_labels 本身不校验点数）")

# 这不是「期望行为」，而是把现状钉住：一旦上游 guard 被删，脏数据会直接落库。
# 如果哪天 _format_annotation_labels 自己也加了点数校验，这一项会失败，
# 提醒维护者「防线变成两道了，可以更新本注释」——而不是静默改变契约。
raw_degenerate = format_labels([make_record(0, POLY_DEGENERATE)])
check("_format_annotation_labels 对 2 点多边形不设防（故上游 guard 不可删）",
      len(raw_degenerate) == 1,
      f"直接喂退化记录 → {len(raw_degenerate)} 行: {raw_degenerate}。"
      f"若此项失败说明该函数新增了点数校验，请更新本测试注释")

# ---------------------------------------------------------------------------
section("4. 共享 helper 已就位：一张 mask 可以产出多个多边形")

# 只做静态接缝校验：_sam3_text_predict 必须走共享 helper 且透传 tolerance，
# 不得再有自己的 approxPolyDP / max(contours ...)。
pred_src = inspect.getsource(AnnotationService._sam3_text_predict)
check("_sam3_text_predict 调用共享 helper mask_to_polygons",
      "mask_to_polygons(" in pred_src,
      "已找到 mask_to_polygons( 调用")
check("_sam3_text_predict 用 extend 收集（一张 mask 可产多个多边形）",
      "polygons.extend(" in pred_src,
      "已找到 polygons.extend(")
check("_sam3_text_predict 不再内联 approxPolyDP / arcLength / max(contours",
      ("approxPolyDP" not in pred_src
       and "arcLength" not in pred_src
       and "max(contours" not in pred_src),
      "内联实现已全部移除")
check("polygon_tolerance 被透传给 helper",
      "tolerance=polygon_tolerance" in pred_src,
      "已找到 tolerance=polygon_tolerance")

# ---------------------------------------------------------------------------
print("\n" + "=" * 76)
passed = sum(1 for _, ok, _ in _results if ok)
failed = len(_results) - passed
print(f"结果: {passed}/{len(_results)} 通过" + (f"，{failed} 项失败" if failed else "，全部通过"))
print("=" * 76)

if failed:
    print("\n失败明细：")
    for name, ok, detail in _results:
        if not ok:
            print(f"  - {name}\n      {detail}")

sys.exit(1 if failed else 0)
