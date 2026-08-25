r"""polygon_tolerance 服务端夹紧回归测试：确保「零简化」缺陷无法被客户端恢复。

为什么需要这个测试
----------------
多边形简化的强度是 `epsilon = tolerance × 轮廓周长`。
`tolerance = 0` 让 epsilon 变成 0，也就是 `approxPolyDP` **一个顶点都不删** ——
正是本轮修复要消灭的「单实例 452 顶点」缺陷本身。

现在这个参数被暴露到了 HTTP Body 和前端输入框上，也就是说它变成了
**外部可控输入**。所以必须有一道服务端夹紧，且必须有测试钉住它：
否则某天有人把夹紧改成 `if tolerance is None`，0 就会一路穿到
`mask_to_polygons`，452 顶点的多边形静默回归，而且**不会有任何报错** ——
标注数据会照常写进数据库，只是没人能编辑它们。

运行方式（本仓库没有装 pytest，沿用 tests/ 下其它脚本的独立运行约定）：

    venv\Scripts\python.exe tests\test_tolerance_clamp.py

退出码 0 = 全部通过，1 = 有失败项，可直接用于 CI。

本测试**不依赖数据库、不依赖 GPU、不依赖 SAM3 权重**：
DB session 与推理服务都被替换成桩对象，因此 CI 里可以裸跑。

哪些是真跑、哪些是结构断言
------------------------
- 「夹紧行为」「零容差护栏」「端到端取值传递」：**真实执行**
  （直接调用 `_clamp_polygon_tolerance`；真实调用 `_run_batch_pre_annotate`，
  用桩替换 DB 与 AnnotationService 后捕获实参；真实调用 `mask_to_polygons`
  比较顶点数）。
- 「服务层把 tolerance 透传给 helper」：**结构断言**（`inspect.getsource`），
  因为真跑需要 SAM3 权重 + GPU。已在输出中逐条标明。
"""

import inspect
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))

# 与 tests/ 下其它脚本保持一致：确保中文输出不乱码（本仓库 shell 默认 GBK）
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import numpy as np

from app.api.endpoints import annotation as annotation_endpoint
from app.api.endpoints.annotation import (
    POLYGON_TOLERANCE_DEFAULT,
    POLYGON_TOLERANCE_MAX,
    POLYGON_TOLERANCE_MIN,
    _clamp_polygon_tolerance,
    _run_batch_pre_annotate,
)
from app.services.mask_polygon import mask_to_polygons

_results = []


def check(name, ok, detail=""):
    _results.append((name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"\n          {detail}" if detail else ""))


def section(title):
    print("\n" + "=" * 76)
    print(title)
    print("=" * 76)


def in_range(value):
    """是否落在合法区间 (0, POLYGON_TOLERANCE_MAX] 内。"""
    return isinstance(value, float) and value > 0 and value <= POLYGON_TOLERANCE_MAX


# ===========================================================================
section("1. 夹紧行为【真实执行 _clamp_polygon_tolerance】")
# ===========================================================================

check("上下限常量本身合法：0 < MIN <= DEFAULT <= MAX",
      0 < POLYGON_TOLERANCE_MIN <= POLYGON_TOLERANCE_DEFAULT <= POLYGON_TOLERANCE_MAX,
      f"MIN={POLYGON_TOLERANCE_MIN} DEFAULT={POLYGON_TOLERANCE_DEFAULT} MAX={POLYGON_TOLERANCE_MAX}")

_zero = _clamp_polygon_tolerance(0)
check("tolerance=0 被夹到正下限（不是 0）",
      _zero > 0 and in_range(_zero),
      f"得到={_zero!r}")

_zero_float = _clamp_polygon_tolerance(0.0)
check("tolerance=0.0 被夹到正下限",
      _zero_float > 0 and in_range(_zero_float),
      f"得到={_zero_float!r}")

_neg = _clamp_polygon_tolerance(-1)
check("tolerance=-1 被夹到正下限",
      _neg > 0 and in_range(_neg),
      f"得到={_neg!r}")

_neg_small = _clamp_polygon_tolerance(-0.0001)
check("tolerance=-0.0001（贴近 0 的负数）被夹到正下限",
      _neg_small > 0 and in_range(_neg_small),
      f"得到={_neg_small!r}")

_big = _clamp_polygon_tolerance(5.0)
check("tolerance=5.0 被夹到上限（<= 0.2）",
      _big <= POLYGON_TOLERANCE_MAX and in_range(_big),
      f"得到={_big!r}，上限={POLYGON_TOLERANCE_MAX}")

_nan = _clamp_polygon_tolerance(float("nan"))
check("tolerance=NaN 回落为安全默认值",
      in_range(_nan) and _nan == POLYGON_TOLERANCE_DEFAULT,
      f"得到={_nan!r}，期望={POLYGON_TOLERANCE_DEFAULT}")

_inf = _clamp_polygon_tolerance(float("inf"))
check("tolerance=inf 被夹到安全值（<= 0.2）",
      _inf <= POLYGON_TOLERANCE_MAX and in_range(_inf),
      f"得到={_inf!r}")

_ninf = _clamp_polygon_tolerance(float("-inf"))
check("tolerance=-inf 被夹到安全值（> 0 且 <= 0.2）",
      in_range(_ninf),
      f"得到={_ninf!r}")

_pass = _clamp_polygon_tolerance(0.01)
check("tolerance=0.01 原样穿过，一个比特都不改",
      isinstance(_pass, float) and _pass == 0.01,
      f"得到={_pass!r}")

_pass_edge = _clamp_polygon_tolerance(0.2)
check("tolerance=0.2（上限本身，闭区间）原样穿过",
      _pass_edge == 0.2,
      f"得到={_pass_edge!r}")

_pass_low = _clamp_polygon_tolerance(0.005)
check("tolerance=0.005（区间内的小值）原样穿过",
      _pass_low == 0.005,
      f"得到={_pass_low!r}")

_garbage = _clamp_polygon_tolerance("not-a-number")
check("非数值字符串回落为安全默认值而非抛异常",
      in_range(_garbage) and _garbage == POLYGON_TOLERANCE_DEFAULT,
      f"得到={_garbage!r}")

_none = _clamp_polygon_tolerance(None)
check("None 回落为安全默认值而非抛异常",
      in_range(_none) and _none == POLYGON_TOLERANCE_DEFAULT,
      f"得到={_none!r}")


# ===========================================================================
section("2. 零容差护栏 —— 452 顶点缺陷的回归防线【真实执行】")
# ===========================================================================

# 这一节是整个文件存在的理由：证明 0 无论从哪个入口进来，
# 到达 mask_to_polygons 时都不可能仍是 0。

_effective_zero = _clamp_polygon_tolerance(0)
check("【关键】端点夹紧后的 0 严格大于 0，不可能作为 epsilon=0 抵达 helper",
      _effective_zero > 0.0,
      f"0 的有效值={_effective_zero!r}（必须 > 0，否则 epsilon=0 即零简化）")

# helper 自身还有第二道防线（mask_polygon._TOLERANCE_FLOOR）。
# 两道防线各自独立生效，这里同时验证：即便夹紧被绕过，helper 也不会零简化。
# 造一个高度锯齿化的掩膜：原始 findContours 会给出大量顶点。
_H, _W = 240, 320
_mask = np.zeros((_H, _W), dtype=np.uint8)
_yy, _xx = np.mgrid[0:_H, 0:_W]
_radius = 70 + 6 * np.sin(np.arctan2(_yy - _H / 2, _xx - _W / 2) * 30)
_mask[((_yy - _H / 2) ** 2 + (_xx - _W / 2) ** 2) <= _radius ** 2] = 255

_verts_zero = sum(len(p) // 2 for p in mask_to_polygons(_mask, _W, _H, tolerance=0))
_verts_default = sum(len(p) // 2 for p in mask_to_polygons(_mask, _W, _H, tolerance=0.01))

import cv2  # noqa: E402  (仅为求"未简化基线"顶点数，放在此处避免污染上文导入)

_raw_contours, _ = cv2.findContours(_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
_verts_raw = sum(len(c) for c in _raw_contours)

check("helper 第二道防线：tolerance=0 仍然做了简化（顶点数远低于原始基线）",
      _verts_zero > 0 and _verts_zero < _verts_raw / 2,
      f"tolerance=0 顶点={_verts_zero}，原始 findContours 基线={_verts_raw}")

check("走端点夹紧值（0 → 正下限）不产生未简化多边形",
      0 < sum(len(p) // 2 for p in mask_to_polygons(_mask, _W, _H, tolerance=_effective_zero)) < _verts_raw / 2,
      f"夹紧值={_effective_zero}，顶点="
      f"{sum(len(p) // 2 for p in mask_to_polygons(_mask, _W, _H, tolerance=_effective_zero))}"
      f"，原始基线={_verts_raw}")

check("容差越大顶点越少（简化确实随参数生效，不是空转）",
      _verts_default <= _verts_zero,
      f"tolerance=0.01 顶点={_verts_default} <= tolerance=0(夹到{POLYGON_TOLERANCE_MIN}) 顶点={_verts_zero}")


# ===========================================================================
section("3. 端到端取值传递【真实执行后台任务包装器 + 结构断言服务层】")
# ===========================================================================

_PROJECT_ID = "00000000-0000-0000-0000-000000000001"


class _StubSession:
    """桩 DB session：只需要能被 close()。"""

    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class _StubService:
    """桩服务：捕获 batch_pre_annotate 收到的实参，不做任何推理。"""

    captured = []

    def batch_pre_annotate(self, **kwargs):
        _StubService.captured.append(kwargs)
        return {"success": True}


def _invoke_wrapper(tolerance_value):
    """真实调用 `_run_batch_pre_annotate`，返回它实际传给服务层的 tolerance。"""
    _StubService.captured.clear()

    import app.db.session as db_session_module

    orig_session_local = db_session_module.SessionLocal
    orig_service = annotation_endpoint.AnnotationService
    db_session_module.SessionLocal = _StubSession
    annotation_endpoint.AnnotationService = _StubService
    try:
        _run_batch_pre_annotate(
            project_id=_PROJECT_ID,
            mode="sam3",
            sam3_text_mapping=[{"texts": ["helmet"], "class_id": 0}],
            sam3_imgsz=512,
            sam3_half_precision=False,
            device="cpu",
            polygon_tolerance=tolerance_value,
        )
    finally:
        db_session_module.SessionLocal = orig_session_local
        annotation_endpoint.AnnotationService = orig_service

    if not _StubService.captured:
        return None
    return _StubService.captured[-1].get("polygon_tolerance")


_flow_zero = _invoke_wrapper(0)
check("【关键】后台任务包装器收到 0，传给服务层的是正下限而非 0",
      _flow_zero is not None and _flow_zero > 0 and in_range(_flow_zero),
      f"传入=0，服务层实收={_flow_zero!r}")

_flow_neg = _invoke_wrapper(-42.0)
check("包装器收到 -42.0，传给服务层的仍是正下限",
      _flow_neg is not None and _flow_neg > 0 and in_range(_flow_neg),
      f"传入=-42.0，服务层实收={_flow_neg!r}")

_flow_big = _invoke_wrapper(999.0)
check("包装器收到 999.0（恶意大值），传给服务层的 <= 上限",
      _flow_big is not None and in_range(_flow_big),
      f"传入=999.0，服务层实收={_flow_big!r}")

_flow_nan = _invoke_wrapper(float("nan"))
check("包装器收到 NaN，传给服务层的是安全默认值",
      _flow_nan == POLYGON_TOLERANCE_DEFAULT,
      f"传入=NaN，服务层实收={_flow_nan!r}")

_flow_ok = _invoke_wrapper(0.03)
check("包装器收到区间内的 0.03，原样传给服务层",
      _flow_ok == 0.03,
      f"传入=0.03，服务层实收={_flow_ok!r}")

# 服务层 → helper 这一跳需要 SAM3 权重与 GPU 才能真跑，这里用结构断言覆盖。
from app.services import annotation_service as _svc_module  # noqa: E402

_svc_src = inspect.getsource(_svc_module)
_svc_wired = re.search(r"mask_to_polygons\([^)]*tolerance\s*=\s*polygon_tolerance", _svc_src)
check("[结构断言] 服务层把 tolerance=polygon_tolerance 传给 mask_to_polygons",
      _svc_wired is not None,
      f"匹配到={_svc_wired.group(0)!r}" if _svc_wired
      else "在 annotation_service.py 中未找到 mask_to_polygons(..., tolerance=polygon_tolerance)")

check("[结构断言] batch_pre_annotate 签名带 polygon_tolerance 形参",
      "polygon_tolerance" in inspect.signature(
          _svc_module.AnnotationService.batch_pre_annotate).parameters,
      f"实际形参={list(inspect.signature(_svc_module.AnnotationService.batch_pre_annotate).parameters)}")


# ===========================================================================
section("4. 源码护栏【结构断言】")
# ===========================================================================

_api_path = _REPO_ROOT / "app" / "api" / "endpoints" / "annotation.py"
_html_path = _REPO_ROOT / "app" / "static" / "index.html"
_js_path = _REPO_ROOT / "app" / "static" / "js" / "online-annotation.js"

_api_src = _api_path.read_text(encoding="utf-8")
_html_src = _html_path.read_text(encoding="utf-8")
_js_src = _js_path.read_text(encoding="utf-8")

_api_hits = _api_src.count("polygon_tolerance")
check("[结构断言] annotation.py 出现 polygon_tolerance（>= 2 处）",
      _api_hits >= 2,
      f"出现 {_api_hits} 次")

_body_decl = re.search(r"polygon_tolerance\s*:\s*float\s*=\s*Body\([^)]*\)", _api_src)
check("[结构断言] annotation.py 的 Body 参数已声明 polygon_tolerance",
      _body_decl is not None,
      f"匹配到={_body_decl.group(0)!r}" if _body_decl
      else "未找到 polygon_tolerance: float = Body(...)")

_html_hits = _html_src.count("batch-pre-annotate-tolerance")
check("[结构断言] index.html 中 id=batch-pre-annotate-tolerance 恰好 1 处",
      _html_hits == 1,
      f"出现 {_html_hits} 次")

_js_id_hits = _js_src.count("batch-pre-annotate-tolerance")
check("[结构断言] online-annotation.js 中 batch-pre-annotate-tolerance 恰好 1 处",
      _js_id_hits == 1,
      f"出现 {_js_id_hits} 次")

_js_key_hits = _js_src.count("polygon_tolerance")
check("[结构断言] online-annotation.js 中 polygon_tolerance 恰好 1 处",
      _js_key_hits == 1,
      f"出现 {_js_key_hits} 次")

# 读取容差那两行必须用 parseFloat，绝不能用 parseInt（会把 0.01 截成 0）
_tolerance_read_lines = [
    line for line in _js_src.splitlines()
    if "batch-pre-annotate-tolerance" in line or "toleranceEl" in line
]
_tolerance_block = "\n".join(_tolerance_read_lines)
check("[结构断言] 容差读取使用 parseFloat",
      "parseFloat" in _tolerance_block,
      f"相关行=\n{_tolerance_block}")

check("[结构断言] 容差读取**不**使用 parseInt（parseInt 会把 0.01 截成 0）",
      "parseInt" not in _tolerance_block,
      f"相关行=\n{_tolerance_block}")

_isfinite_guard = "Number.isFinite(toleranceRaw)" in _js_src
check("[结构断言] 容差读取用 Number.isFinite 而非 `|| 默认值`（0 必须送到服务端夹紧）",
      _isfinite_guard,
      "已找到 Number.isFinite(toleranceRaw)" if _isfinite_guard
      else "未找到 Number.isFinite(toleranceRaw) 守卫")

# 栅格护栏：SAM3 参数卡的那一行不能出现 4 个 col-md-4（3+1 会难看地折行）。
# 取整张卡：从 "SAM3 推理参数" 标题到 batch-pre-annotate-tolerance 之后的行尾。
_card_match = re.search(
    r'SAM3 推理参数.*?batch-pre-annotate-tolerance[^\n]*\n.*?</div>\s*</div>\s*</div>',
    _html_src, re.S)
_card_region = _card_match.group(0) if _card_match else ""
_col4 = _card_region.count("col-md-4")
_col3 = _card_region.count("col-md-3")
check("[结构断言] SAM3 参数卡内 col-md-4 数量不是 4（避免 3+1 折行）",
      _card_region != "" and _col4 != 4,
      f"卡片区域已定位={bool(_card_region)}，col-md-4={_col4}，col-md-3={_col3}")

check("[结构断言] SAM3 参数卡采用 4 × col-md-3（合计 12 栅格）",
      _col3 == 4 and _col4 == 0,
      f"col-md-3={_col3}，col-md-4={_col4}")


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
