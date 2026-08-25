r"""交互式 `/api/sam3/segment` 多边形后处理回归测试：把「452 顶点」这个缺陷钉死。

为什么需要这个测试
----------------
这条交互式路径以前直接返回 ultralytics 自己算出来的归一化多边形，
那个结果**完全没有做任何简化** —— 实测单个实例 452 个顶点，
而批量预标注那条路走的是共享 helper，同一个目标只有 ~16 个顶点。
452 个顶点的多边形在标注界面里人根本没法拖动修正。

同一段代码里还留着一个"降级方案"分支，因为上游对象上那个属性恒定存在，
它在运行期**永远不会被执行**，属于死代码，同时也是第二份重复实现。

这两个问题的共同特征是：**不抛异常**。表现只是"多边形顶点多得离谱"，
而数据会被写进数据库、并被负样本 LaMa 流水线当作掩膜源继续消费。

这个测试怎么做到"改坏就红"
------------------------
它不复制一份端点逻辑（复制品跟真源码会各自漂移）。
它**从 `app/api/endpoints/sam3.py` 里把那段后处理源码抠出来直接 exec**，
喂一个假的 result 对象（只暴露 `.masks.data` 与 `.orig_shape`）。
所以只要有人把端点改回"不简化"，本测试的第 1 项立刻失败。

本测试**不依赖** SAM3 权重、GPU、数据库、网络、HTTP 服务，
也不 import ultralytics / torch / FastAPI —— 只用 cv2 + numpy
加上被测源码的文本，因此在任何机器上都能跑。

运行方式（本仓库没有装 pytest，沿用 tests/ 下其它脚本的独立运行约定）：

    venv\Scripts\python.exe tests\test_sam3_endpoint_polygon.py

退出码 0 = 全部通过，1 = 有失败项，可直接用于 CI。
"""

import re
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

# 与 tests/ 下其它脚本保持一致：确保中文输出不乱码（GBK 控制台 + 中文字符串）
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
# 被测源码：把端点里的后处理块抠出来
# ---------------------------------------------------------------------------
SAM3_PATH = REPO_ROOT / "app" / "api" / "endpoints" / "sam3.py"
SAM3_SRC = SAM3_PATH.read_text(encoding="utf-8")

_BLOCK_START = re.compile(r"^\s*if result\.masks is not None:")
_BLOCK_END = re.compile(r"^\s*return \{")


def extract_postprocess_block(source):
    """从 sam3.py 源码中截出 `if result.masks is not None:` 到 `return {` 之间的块。

    刻意用源码而不是复制一份逻辑：复制品无法证明真端点的行为，
    而本测试的核心价值恰恰是"端点被改回不简化时必须变红"。
    """
    lines = source.splitlines()
    start = end = None
    for i, line in enumerate(lines):
        if start is None and _BLOCK_START.match(line):
            start = i
        elif start is not None and _BLOCK_END.match(line):
            end = i
            break
    if start is None or end is None:
        raise RuntimeError(
            f"无法在 {SAM3_PATH} 中定位后处理块（start={start}, end={end}）——"
            "端点结构被改动过，请同步更新本测试的抽取规则。"
        )
    return textwrap.dedent("\n".join(lines[start:end])), start + 1, end


BLOCK_SRC, BLOCK_FIRST_LINE, BLOCK_LAST_LINE = extract_postprocess_block(SAM3_SRC)
BLOCK_CODE = compile(BLOCK_SRC, str(SAM3_PATH), "exec")


class _FakeMasks:
    """只暴露端点真正会读的那一个属性：`.data`（形如 (N, H, W)）。"""

    def __init__(self, data):
        self.data = data


class _FakeResult:
    """假的 ultralytics Result：`.masks.data` + `.orig_shape`，别的一概不提供。

    如果端点哪天又去读别的属性（例如某个上游预先算好的多边形属性），
    这里会直接 AttributeError —— 那正是我们希望立刻暴露的回归。
    """

    def __init__(self, data, orig_shape):
        self.masks = _FakeMasks(data)
        self.orig_shape = orig_shape


def run_endpoint_conversion(mask_stack, orig_shape, polygon_tolerance=0.01):
    """按端点**真实源码**跑一遍掩膜→多边形转换，返回 polygons 列表。"""
    namespace = {
        "np": np,
        "cv2": cv2,
        "mask_to_polygons": mask_to_polygons,
        "result": _FakeResult(mask_stack, orig_shape),
        "polygons": [],
        "polygon_tolerance": polygon_tolerance,
    }
    exec(BLOCK_CODE, namespace)
    return namespace["polygons"]


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------
W, H = 1280, 720
ORIG_SHAPE = (H, W)


def make_jagged_star():
    """高周长病态掩膜：双频正弦扰动的锯齿星形。

    未简化的 findContours 会忠实记录数千个锯齿顶点 —— 正是线上「452 顶点」的成因。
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


def make_realistic_blob():
    """贴近真实 SAM 输出的掩膜：平滑椭圆 + 轻微边界抖动。

    锯齿星形是刻意的病态输入（周长极大 → epsilon 极大 → 会被压到四边形），
    用它证明"简化确实发生了"够用，但它的数字不能代表线上收益。
    这个 fixture 用来给出**可解读**的真实量级。
    """
    m = np.zeros((H, W), np.uint8)
    cx, cy = 520, 360
    pts = []
    for i in range(360):
        a = i * np.pi / 180.0
        r = 210 + 6 * np.sin(i * 0.35)
        pts.append([int(cx + r * np.cos(a)), int(cy + r * 0.68 * np.sin(a))])
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    return m


def raw_contour_verts(mask_u8):
    """未做任何简化的基线顶点数：findContours(CHAIN_APPROX_SIMPLE) 原样计数。"""
    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return sum(len(c) for c in contours)


def total_verts(polygons):
    return sum(len(p) // 2 for p in polygons)


def centroid(flat):
    xs = flat[0::2]
    ys = flat[1::2]
    return (sum(xs) / len(xs) * W, sum(ys) / len(ys) * H)


# ---------------------------------------------------------------------------
print(__doc__.strip().splitlines()[0])
print(f"\n被测源码块: {SAM3_PATH.name} 第 {BLOCK_FIRST_LINE}-{BLOCK_LAST_LINE} 行 "
      f"（{len(BLOCK_SRC.splitlines())} 行，来自真实文件，非复制品）")

JAG = make_jagged_star()
JAG_RAW = raw_contour_verts(JAG)
JAG_STACK = (JAG > 127)[None, :, :]          # (1, H, W) 的 bool 数组
JAG_POLYS = run_endpoint_conversion(JAG_STACK, ORIG_SHAPE)
JAG_VERTS = total_verts(JAG_POLYS)
RATIO = (JAG_RAW / JAG_VERTS) if JAG_VERTS else float("inf")

print(f"\n锯齿星形 fixture（{W}x{H}，单实例 bool 掩膜）")
print(f"  未简化 findContours(CHAIN_APPROX_SIMPLE): {JAG_RAW} 顶点")
print(f"  端点当前实现:                             {JAG_VERTS} 顶点 "
      f"（{len(JAG_POLYS)} 个多边形 {[len(p)//2 for p in JAG_POLYS]}）")
print(f"  压缩比:                                   {RATIO:.1f}x")

BLOB = make_realistic_blob()
BLOB_RAW = raw_contour_verts(BLOB)
BLOB_POLYS = run_endpoint_conversion((BLOB > 127)[None, :, :], ORIG_SHAPE)
BLOB_VERTS = total_verts(BLOB_POLYS)
BLOB_RATIO = (BLOB_RAW / BLOB_VERTS) if BLOB_VERTS else float("inf")
print(f"\n平滑椭圆 fixture（更接近真实 SAM 输出，用于给出可解读的量级）")
print(f"  未简化: {BLOB_RAW} 顶点   端点: {BLOB_VERTS} 顶点   压缩 {BLOB_RATIO:.1f}x")

# ---------------------------------------------------------------------------
section("1. 简化确实发生了：未简化 > 400 顶点，而端点返回 < 100 顶点")
check("未简化 > 400 而端点 < 100",
      JAG_RAW > 400 and JAG_VERTS < 100,
      f"未简化={JAG_RAW} 顶点, 端点={JAG_VERTS} 顶点, 压缩 {RATIO:.1f}x"
      f"（对应线上单实例 452 → ~16 的收益；"
      f"平滑椭圆对照 {BLOB_RAW} → {BLOB_VERTS} 顶点, {BLOB_RATIO:.1f}x）")

# ---------------------------------------------------------------------------
section("2. 全零掩膜：返回空多边形列表且不抛异常，响应体仍然合法")
zero_stack = np.zeros((1, H, W), dtype=bool)
zero_raised = None
try:
    zero_polys = run_endpoint_conversion(zero_stack, ORIG_SHAPE)
except Exception as e:                                     # noqa: BLE001
    zero_polys = None
    zero_raised = f"{type(e).__name__}: {e}"
response = {"masks": zero_polys, "success": True} if zero_polys is not None else None
check("全零掩膜 → [] 且响应体为 {'masks': [], 'success': True}",
      zero_raised is None and zero_polys == [] and response == {"masks": [], "success": True},
      f"抛出={zero_raised}, polygons={zero_polys}, response={response}")

# ---------------------------------------------------------------------------
section("3. 多实例：(3, H, W) 三个分离实例必须全部产出多边形，一个都不能丢")
CENTERS = [(250, 360), (640, 360), (1030, 360)]
multi = np.zeros((3, H, W), dtype=np.uint8)
for idx, c in enumerate(CENTERS):
    cv2.circle(multi[idx], c, 120, 255, -1)
multi_stack = multi > 127
multi_polys = run_endpoint_conversion(multi_stack, ORIG_SHAPE)

# 每个实例单独跑一遍，确认逐实例都非空（而不是靠总数凑够）
per_instance = [len(run_endpoint_conversion(multi_stack[i:i + 1], ORIG_SHAPE)) for i in range(3)]
matched = set()
for flat in multi_polys:
    cx, cy = centroid(flat)
    best = min(range(3), key=lambda i: (CENTERS[i][0] - cx) ** 2 + (CENTERS[i][1] - cy) ** 2)
    if abs(CENTERS[best][0] - cx) < 60 and abs(CENTERS[best][1] - cy) < 60:
        matched.add(best)
check("3 个实例 → 3 个多边形且分别落在 3 个实例位置上",
      len(multi_polys) == 3 and len(matched) == 3 and all(n >= 1 for n in per_instance),
      f"合计 {len(multi_polys)} 个多边形, 逐实例={per_instance}, 命中实例索引={sorted(matched)}")

# ---------------------------------------------------------------------------
section("4. 归一化不变式：所有返回坐标必须落在 [0.0, 1.0]")
ALL_POLYS = JAG_POLYS + BLOB_POLYS + multi_polys
out_of_range = [v for p in ALL_POLYS for v in p if not (0.0 <= v <= 1.0)]
check("全部坐标在 [0,1] 区间内",
      not out_of_range and len(ALL_POLYS) > 0,
      f"受检多边形 {len(ALL_POLYS)} 个 / 坐标 {sum(len(p) for p in ALL_POLYS)} 个, "
      f"越界 {len(out_of_range)} 个"
      + (f"，例如 {out_of_range[:5]}" if out_of_range else ""))

# ---------------------------------------------------------------------------
section("5. 源码守卫：锁死这次重构，防止旧实现或死代码分支被改回来")
BANNED = ["approxPolyDP", "arcLength", "max(contours", "xyn"]
banned_hits = {tok: SAM3_SRC.count(tok) for tok in BANNED}
check("端点内不得残留任何一份自建简化实现（4 个禁用记号均为 0 次）",
      all(n == 0 for n in banned_hits.values()),
      f"命中次数={banned_hits}")

check("端点确实调用共享 helper mask_to_polygons",
      SAM3_SRC.count("mask_to_polygons") >= 1,
      f"出现 {SAM3_SRC.count('mask_to_polygons')} 次")

known_issue_count = SAM3_SRC.count("# KNOWN ISSUE:")
check("恰好保留 2 条 '# KNOWN ISSUE:' 注释（half 与 text 各一条，仅记录不修复）",
      known_issue_count == 2,
      f"实际 {known_issue_count} 条")

masks_key_count = SAM3_SRC.count('"masks": polygons')
check("响应体形状未变：'masks': polygons 恰好 1 处（前端契约）",
      masks_key_count == 1,
      f"实际 {masks_key_count} 处")

check("新增 polygon_tolerance 表单参数且默认 0.01",
      "polygon_tolerance: Optional[float] = Form(0.01)" in SAM3_SRC,
      "签名中存在 polygon_tolerance: Optional[float] = Form(0.01)")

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
