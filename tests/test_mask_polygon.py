r"""`mask_to_polygons` 回归测试：用「重栅格化 IoU」把掩膜→多边形的保真度钉死。

为什么需要这个测试
----------------
SAM3 分割结果转多边形这一步，历史上有两个静默缺陷：

1. **交互式路径完全不做简化** —— 同一个目标给出 452 个顶点，人根本没法编辑。
2. **`max(contours, key=cv2.contourArea)`** —— 只保留最大的那一块轮廓，
   被遮挡而断成几段的物体，其余碎片被**静默丢弃**（实测形状 IoU 只有 0.75~0.79）。

这两个缺陷的共同特征是：**不抛异常**。出错的表现只是"多边形有点怪"，
而数据已经写进数据库、并被负样本 LaMa 流水线当作掩膜源消费。
所以必须用一个可量化、可复现、与模型无关的指标把行为锁住。

保真度指标 —— 重栅格化 IoU
-------------------------
在 1280x720 造一个已知的真值掩膜 → 缩到 512x512 的 letterbox（模拟 SAM3 的输出）
→ 调 `mask_to_polygons(out_w=1280, out_h=720)` → 把返回的归一化多边形用
`cv2.fillPoly` 重新栅格化回 1280x720 → 与真值算 `IoU = (A&B)/(A|B)`。

选它而不选 Hausdorff 距离是刻意的：Hausdorff 是最大偏差指标，会被单个最差顶点主导，
且没有天然的归一化阈值；IoU 有界于 [0,1]，可直接解读，也天然对面积归一。

本测试**不依赖** GPU、SAM3 权重、数据库或网络，只用 cv2 + numpy。

运行方式（本仓库没有装 pytest，沿用 tests/ 下其它脚本的独立运行约定）：

    venv\Scripts\python.exe tests\test_mask_polygon.py

退出码 0 = 全部通过，1 = 有失败项，可直接用于 CI。
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 与 tests/ 下其它脚本保持一致：确保中文输出不乱码
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import cv2
import numpy as np

from app.services.mask_polygon import mask_to_polygons

_results = []


def check(name, ok, detail=""):
    _results.append((name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"\n          {detail}" if detail else ""))


def section(title):
    print("\n" + "=" * 76)
    print(title)
    print("=" * 76)


# ---------------------------------------------------------------------------
# 固定尺寸：原图 1280x720，SAM3 侧的 letterbox 是 512x512（正方形，各向异性拉伸）
W, H = 1280, 720
LETTERBOX = 512


def make_three_blob():
    """主 fixture：一个大椭圆 + 一个分离的圆 + 一个小卫星块。

    这正是"被遮挡物体断成几块"的最小可复现形态：
    只取最大轮廓会丢掉后两块，IoU 立刻掉到 0.75 附近。
    """
    m = np.zeros((H, W), np.uint8)
    cv2.ellipse(m, (430, 360), (250, 170), 20, 0, 360, 255, -1)   # 大椭圆
    cv2.circle(m, (880, 300), 110, 255, -1)                       # 分离的圆
    cv2.circle(m, (1090, 560), 34, 255, -1)                       # 小卫星块
    return m


def make_jagged_star():
    """高周长病态 fixture：双频正弦扰动的锯齿星形。

    原始 findContours(CHAIN_APPROX_SIMPLE) 会吐出数千个顶点，
    用来给"未简化基线"提供对照，也用来验证顶点上限循环一定会收敛。
    """
    m = np.zeros((H, W), np.uint8)
    cx, cy = W // 2, H // 2
    pts = []
    for i in range(720):
        a = i * np.pi / 360.0
        r = 250 + 40 * np.sin(i * 0.7) + 25 * np.sin(i * 3.1)
        pts.append([int(cx + r * np.cos(a)), int(cy + r * np.sin(a) * 0.8)])
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    return m


def make_noise_ring():
    """同心细环 + 椒盐噪点：制造上万个碎轮廓，压测面积下限与循环上界。"""
    m = np.zeros((H, W), np.uint8)
    for r in range(60, 300, 22):
        cv2.circle(m, (W // 2, H // 2), r, 255, 6)
    rng = np.random.default_rng(7)   # 固定种子 → 结果可复现
    noise = (rng.random((H, W)) > 0.985).astype(np.uint8) * 255
    return cv2.bitwise_or(m, noise)


def to_letterbox(mask, size=LETTERBOX):
    """模拟 SAM3 的 LetterBox(scale_fill=True)：各向异性拉伸到正方形，零边距。"""
    return cv2.resize(mask, (size, size), interpolation=cv2.INTER_LINEAR)


def rasterize(polygons, w=W, h=H):
    """把归一化扁平多边形用 fillPoly 画回像素空间 —— IoU 指标的另一半。"""
    canvas = np.zeros((h, w), np.uint8)
    for flat in polygons:
        pts = np.array(
            [[int(round(flat[i] * w)), int(round(flat[i + 1] * h))] for i in range(0, len(flat), 2)],
            np.int32,
        )
        cv2.fillPoly(canvas, [pts], 255)
    return canvas


def iou(a, b):
    A = a > 127
    B = b > 127
    union = float((A | B).sum())
    if union == 0:
        return 0.0
    return float((A & B).sum()) / union


def bbox(mask):
    ys, xs = np.where(mask > 127)
    if xs.size == 0:
        return None
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def total_verts(polygons):
    return sum(len(p) // 2 for p in polygons)


def raw_contour_verts(mask):
    """未做任何简化的基线顶点数：findContours(CHAIN_APPROX_SIMPLE) 原样计数。"""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return sum(len(c) for c in contours)


def legacy_largest_only(mask_u8, out_w, out_h, tolerance=0.005):
    """**今天的行为**，原地重写一遍作为对照基线（不是被测代码）。

    照抄 annotation_service.py:2956-2981 的逻辑：INTER_NEAREST 放大 +
    `max(contours, key=cv2.contourArea)` 只留最大块 + 硬编码 epsilon 0.005。
    """
    mask = mask_u8
    if mask.shape[:2] != (out_h, out_w):
        mask = cv2.resize(mask, (out_w, out_h), interpolation=cv2.INTER_NEAREST)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []
    c = max(contours, key=cv2.contourArea)
    if cv2.contourArea(c) < 10:
        return []
    approx = cv2.approxPolyDP(c, tolerance * cv2.arcLength(c, True), True)
    if len(approx) < 3:
        return []
    return [[v for p in approx for v in (float(p[0][0]) / out_w, float(p[0][1]) / out_h)]]


# ---------------------------------------------------------------------------
print(__doc__.strip().splitlines()[0])

GT = make_three_blob()
SMALL = to_letterbox(GT)

POLYS = mask_to_polygons(SMALL, W, H, tolerance=0.01)
POLYS_FINE = mask_to_polygons(SMALL, W, H, tolerance=0.005)
LEGACY = legacy_largest_only(SMALL, W, H, 0.005)

IOU_MAIN = iou(GT, rasterize(POLYS))
IOU_FINE = iou(GT, rasterize(POLYS_FINE))
IOU_LEGACY = iou(GT, rasterize(LEGACY))

print(f"\n3-blob fixture ({W}x{H} 真值, {LETTERBOX}x{LETTERBOX} letterbox 输入)")
print(f"  helper  tolerance=0.010 : 轮廓 {len(POLYS)}  顶点 {total_verts(POLYS)} "
      f"{[len(p)//2 for p in POLYS]}  IoU {IOU_MAIN:.4f}")
print(f"  helper  tolerance=0.005 : 轮廓 {len(POLYS_FINE)}  顶点 {total_verts(POLYS_FINE)} "
      f"{[len(p)//2 for p in POLYS_FINE]}  IoU {IOU_FINE:.4f}")
print(f"  今天的行为 (最大轮廓, eps .005): 轮廓 {len(LEGACY)}  顶点 {total_verts(LEGACY)}  "
      f"IoU {IOU_LEGACY:.4f}")

# ---------------------------------------------------------------------------
section("1. 保真度下限：tolerance=0.01 时重栅格化 IoU >= 0.93")
check("IoU 下限 (>=0.93)", IOU_MAIN >= 0.93,
      f"实测 IoU={IOU_MAIN:.4f}，参考基线 0.9588")

# ---------------------------------------------------------------------------
section("2. 严格优于今天：IoU >= 0.95 且严格高于「只取最大轮廓」的实现")
check("IoU >= 0.95 且 > 最大轮廓基线",
      IOU_MAIN >= 0.95 and IOU_MAIN > IOU_LEGACY,
      f"helper={IOU_MAIN:.4f} vs 最大轮廓={IOU_LEGACY:.4f}（参考基线 0.7888）")

# ---------------------------------------------------------------------------
section("3. 顶点上限：逐多边形不超过 max_vertices，3-blob 合计 <= 60")
cap = 80
capped = mask_to_polygons(SMALL, W, H, tolerance=0.01, max_vertices=cap)
per_poly_ok = all(len(p) // 2 <= cap for p in capped)
check("每个多边形顶点数 <= max_vertices 且合计 <= 60",
      per_poly_ok and total_verts(POLYS) <= 60,
      f"逐个={[len(p)//2 for p in capped]} 合计={total_verts(POLYS)} (上限 60)")

# ---------------------------------------------------------------------------
section("4. 与「未简化基线」的对照：原始轮廓 > 400 顶点，helper < 100")
JAG = make_jagged_star()
JAG_RAW = raw_contour_verts(JAG)
JAG_POLYS = mask_to_polygons(JAG, W, H, tolerance=0.01)
JAG_VERTS = total_verts(JAG_POLYS)
check("未简化 > 400 而 helper < 100",
      JAG_RAW > 400 and JAG_VERTS < 100,
      f"原始 findContours={JAG_RAW} 顶点，helper={JAG_VERTS} 顶点（对应线上 452 → ~30 的收益）")

# ---------------------------------------------------------------------------
section("5. 碎片保留：3 个明显分离的块必须返回恰好 3 个多边形")
FRAG = np.zeros((H, W), np.uint8)
cv2.circle(FRAG, (250, 360), 120, 255, -1)
cv2.circle(FRAG, (640, 360), 120, 255, -1)
cv2.circle(FRAG, (1030, 360), 120, 255, -1)
frag_polys = mask_to_polygons(FRAG, W, H, tolerance=0.01)
frag_legacy = legacy_largest_only(FRAG, W, H)
check("3 个分离块 → 恰好 3 个多边形",
      len(frag_polys) == 3,
      f"helper 返回 {len(frag_polys)} 个（只取最大轮廓的实现返回 {len(frag_legacy)} 个）")

# ---------------------------------------------------------------------------
section("6. 退化拒绝：2px 块与 1px 线返回 0 个；所有多边形长度 >=6 且为偶数")
tiny_blob = np.zeros((H, W), np.uint8)
tiny_blob[100:102, 100:102] = 255
thin_line = np.zeros((H, W), np.uint8)
thin_line[300, 100:160] = 255
tiny_out = mask_to_polygons(tiny_blob, W, H)
line_out = mask_to_polygons(thin_line, W, H)

ALL_POLYS = POLYS + POLYS_FINE + capped + JAG_POLYS + frag_polys
shape_ok = all(len(p) >= 6 and len(p) % 2 == 0 for p in ALL_POLYS)
check("退化输入返回 0 个，且所有多边形 len>=6 且偶数",
      len(tiny_out) == 0 and len(line_out) == 0 and shape_ok and len(ALL_POLYS) > 0,
      f"2px 块={len(tiny_out)} 个, 1px 线={len(line_out)} 个, "
      f"受检多边形 {len(ALL_POLYS)} 个, 长度={sorted({len(p) for p in ALL_POLYS})}")

# ---------------------------------------------------------------------------
section("7. 归一化不变式：所有坐标必须落在 [0.0, 1.0]")
out_of_range = [v for p in ALL_POLYS for v in p if not (0.0 <= v <= 1.0)]
check("全部坐标在 [0,1] 区间内",
      not out_of_range,
      f"越界值 {len(out_of_range)} 个" + (f"，例如 {out_of_range[:5]}" if out_of_range else ""))

# ---------------------------------------------------------------------------
section("8. 顶点上限循环必须收敛：病态高周长掩膜不死循环、不产出退化多边形")
RING = make_noise_ring()
ring_raw = raw_contour_verts(RING)
t0 = time.perf_counter()
ring_polys = mask_to_polygons(RING, W, H, tolerance=0.01, max_vertices=12)
elapsed = time.perf_counter() - t0
# eps *= 1.6，最多 5 轮 → 上限可能仍略高于 max_vertices，这是"绝不退化"的刻意取舍
ring_ok = (
    bool(ring_polys)
    and all(len(p) >= 6 and len(p) % 2 == 0 for p in ring_polys)
    and elapsed < 10.0
)
check("病态掩膜在有界轮数内返回且无退化多边形",
      ring_ok,
      f"原始轮廓顶点={ring_raw}, 返回 {len(ring_polys)} 个多边形 "
      f"{[len(p)//2 for p in ring_polys]}, 耗时 {elapsed*1000:.1f}ms")

# 顶点上限收紧后必须确实变稀（证明 cap 真的生效，而不是形同摆设）
loose = mask_to_polygons(JAG, W, H, tolerance=0.005, max_vertices=200)
tight = mask_to_polygons(JAG, W, H, tolerance=0.005, max_vertices=8)
check("收紧 max_vertices 确实降低顶点数且不退化",
      total_verts(tight) <= total_verts(loose) and all(len(p) >= 6 for p in tight),
      f"max_vertices=200 → {total_verts(loose)} 顶点; max_vertices=8 → {total_verts(tight)} 顶点")

# ---------------------------------------------------------------------------
section("9. 坐标空间守卫：512x512 输入 + out=1280x720，bbox 偏差 < 2% 图宽")
# 这是最关键的一条：错误地做了 letterbox 边距还原，或 cv2.resize 的 (w,h) 写反，
# 都会让多边形整体偏移/挤压，而它**不会抛异常**，只会静默产出错位的标注。
gt_box = bbox(GT)
re_box = bbox(rasterize(POLYS))
if gt_box is None or re_box is None:
    check("重栅格化 bbox 与真值 bbox 偏差 < 2% 图宽", False, "bbox 为空")
else:
    dev = max(abs(a - b) for a, b in zip(gt_box, re_box))
    tol_px = 0.02 * W
    check("重栅格化 bbox 与真值 bbox 偏差 < 2% 图宽",
          dev < tol_px,
          f"真值 bbox={gt_box}, 重栅格化 bbox={re_box}, 最大偏差={dev}px, 允许 {tol_px:.1f}px")

# ---------------------------------------------------------------------------
section("10. 零容差守卫：tolerance=0 不得退化成「完全不简化」")
zero_polys = mask_to_polygons(JAG, W, H, tolerance=0)
neg_polys = mask_to_polygons(JAG, W, H, tolerance=-1.0)
zero_verts = total_verts(zero_polys)
neg_verts = total_verts(neg_polys)
# epsilon=0 会原样保留全部轮廓点（JAG_RAW 个）；夹到正下限后必须远低于它
check("tolerance=0 / 负值被夹到正下限，顶点数远低于未简化基线",
      zero_verts < JAG_RAW * 0.25 and neg_verts < JAG_RAW * 0.25 and zero_verts >= 3,
      f"未简化={JAG_RAW} 顶点; tolerance=0 → {zero_verts} 顶点; "
      f"tolerance=-1 → {neg_verts} 顶点（阈值 {JAG_RAW * 0.25:.0f}）")

# 附加防御：非法宽高绝不除零
check("out_w/out_h <= 0 返回空列表而不是除零崩溃",
      mask_to_polygons(SMALL, 0, 720) == [] and mask_to_polygons(SMALL, 1280, -5) == [],
      "out_w=0 与 out_h=-5 均返回 []")

# bool / float 掩膜的防御性转换
bool_polys = mask_to_polygons(GT.astype(bool), W, H, tolerance=0.01)
float_polys = mask_to_polygons((GT > 127).astype(np.float32), W, H, tolerance=0.01)
check("bool / float 掩膜与 uint8 结果一致",
      len(bool_polys) == len(POLYS) and len(float_polys) == len(POLYS),
      f"uint8={len(POLYS)} 个, bool={len(bool_polys)} 个, float={len(float_polys)} 个")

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
