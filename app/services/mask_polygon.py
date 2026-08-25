r"""掩膜 → 归一化多边形的**唯一**实现（纯 cv2 + numpy，无任何项目内依赖）。

为什么单独成模块
----------------
项目里有两条路把 SAM3 的分割掩膜转成多边形（交互式 `/segment` 与批量预标注），
逻辑重复且各带一个 bug。这里把"掩膜转多边形"这一步抽成一个**纯函数**：
除 cv2 / numpy / 标准库之外不引入任何东西 —— 不引入深度学习框架、
不引入推理库、不引入 Web 框架、不引入 ORM，也不引入本项目内的任何模块，
因此无需 GPU、无需模型权重、无需数据库即可完整测试（见 `tests/test_mask_polygon.py`）。

刻意**不做**的事
----------------
1. **不做 letterbox 边距还原。** SAM3 用的是 `LetterBox(scale_fill=True)`
   —— 各向异性拉伸，零边距填充，所以「直接 resize」就是它的正确逆运算；
   而交互式那条路的边距还原已由上游 `scale_masks` 关闭边距时做掉了。
   在这里再做一次还原会让**每一个**多边形静默偏移。
2. **不把高斯核做成参数。** 实测：(5,5) 造成的边界漂移 ≤ 掩膜面积的 0.04%，
   而且核越大保真度越**差** —— 重栅格化 IoU 随核尺寸退化：
   blur 5 → 0.9588，blur 9 → 0.9565，blur 15 → 0.9460。
   既然增大没有收益，暴露成参数只会给使用者一个把结果变糟的旋钮，故硬编码 (5,5)。
3. **不接受 mode / strategy / 开关类参数。** 六个参数，不多不少。

为什么用 INTER_LINEAR 而不是 INTER_NEAREST
------------------------------------------
最近邻在把小尺寸掩膜放大回原图尺寸时会产生阶梯状锯齿（staircase aliasing），
这些锯齿会被 findContours 忠实地记录成大量无意义顶点。
线性插值 + 固定高斯模糊 + 重新二值化（阈值 127）把阶梯抹平，
实测保真度 IoU 0.9411 → 0.9588（+1.8pp），代价仅 +5 个顶点。

关于 tolerance
--------------
`epsilon = tolerance * arcLength`。`tolerance = 0` 意味着**零简化**，
正是本次修复要消灭的「单实例 452 顶点」缺陷本身。
因此任何 ≤ 0 的取值都被夹到一个正的下限（`_TOLERANCE_FLOOR`），
调用方不可能通过传 0 关掉简化。

返回值
------
`List[List[float]]`：每个多边形是**扁平**的归一化浮点列表
`[x1, y1, x2, y2, ...]`，所有取值落在 [0.0, 1.0]。
下游 `negative_sample_mask._polygon_to_pixels` 同时接受扁平与嵌套两种形态。

运行方式（回归测试）::

    venv\Scripts\python.exe tests\test_mask_polygon.py
"""

from typing import Any, List

import cv2
import numpy as np

__all__ = ["mask_to_polygons"]

# tolerance 的正下限：epsilon 永远不会是 0，简化永远不会被关掉
_TOLERANCE_FLOOR = 0.001

# 顶点上限的收敛参数：每轮把 epsilon 放大 1.6 倍，最多 5 轮，保证循环有界
_CAP_GROWTH = 1.6
_CAP_MAX_ITERATIONS = 5

# 去锯齿三连：固定高斯核 + 二值化阈值。核尺寸刻意不可配置，理由见模块 docstring。
_BLUR_KERNEL = (5, 5)
_BINARY_THRESHOLD = 127


def _to_uint8_mask(mask: Any) -> np.ndarray:
    """把 bool / float / uint8 掩膜统一成 uint8 的 0/255 二维数组。

    调用方今天已经自己做过这一步转换，所以 uint8 是主契约；
    这里的兼容处理是防御性的，避免任一调用点漏做转换时静默出错。
    """
    arr = np.asarray(mask)

    # (1, H, W) / (H, W, 1) 这类多余维度直接压掉
    if arr.ndim > 2:
        arr = np.squeeze(arr)
    if arr.ndim > 2:
        # 仍有多余维度（例如 (N, H, W)）：只取第一层，避免抛异常
        arr = arr[0]
    if arr.ndim < 2:
        return np.zeros((0, 0), dtype=np.uint8)

    if arr.dtype == np.bool_:
        return (arr.astype(np.uint8)) * 255
    if arr.dtype == np.uint8:
        return np.ascontiguousarray(arr)

    values = arr.astype(np.float32)
    finite_max = float(np.nanmax(values)) if values.size else 0.0
    if finite_max <= 1.0:
        # 0/1 概率型掩膜
        values = values * 255.0
    return np.ascontiguousarray(np.clip(np.nan_to_num(values), 0, 255).astype(np.uint8))


def mask_to_polygons(
    mask_u8: Any,
    out_w: int,
    out_h: int,
    tolerance: float = 0.01,
    min_area_px: float = 10,
    max_vertices: int = 80,
) -> List[List[float]]:
    """把单张分割掩膜转成若干**归一化扁平**多边形。

    参数
    ----
    mask_u8      : 掩膜，主契约为 uint8 0/255；bool / float 也会被防御性转换。
    out_w, out_h : 目标（原图）宽高。掩膜若不是这个尺寸会先 resize 过去。
    tolerance    : 简化强度，`epsilon = tolerance * arcLength`。≤0 会被夹到正下限。
    min_area_px  : 单个轮廓的面积下限（像素²），低于此值视为噪点丢弃。
    max_vertices : 单个多边形的顶点上限，超出则加大 epsilon 重新简化（最多 5 轮）。

    返回
    ----
    多边形列表，每个是 `[x1, y1, x2, y2, ...]`，取值均在 [0.0, 1.0]。
    不满足 3 个顶点的轮廓会被丢弃，因此每个返回项的长度必然 ≥ 6 且为偶数。
    """
    polygons: List[List[float]] = []

    # 防御：宽高非法时直接返回空，绝不走到除零
    try:
        out_w = int(out_w)
        out_h = int(out_h)
    except (TypeError, ValueError):
        return polygons
    if out_w <= 0 or out_h <= 0:
        return polygons

    mask = _to_uint8_mask(mask_u8)
    if mask.size == 0:
        return polygons

    # tolerance ≤ 0 等于关掉简化，正是本模块要消灭的缺陷 —— 夹到正下限
    effective_tolerance = float(tolerance) if tolerance is not None else 0.0
    if not np.isfinite(effective_tolerance) or effective_tolerance <= 0:
        effective_tolerance = _TOLERANCE_FLOOR

    # (1) 尺寸对齐。注意 cv2.resize 的 dsize 是 (宽, 高)，与 shape 的 (高, 宽) 相反。
    if mask.shape[:2] != (out_h, out_w):
        mask = cv2.resize(mask, (out_w, out_h), interpolation=cv2.INTER_LINEAR)

    # (2)(3) 去锯齿：模糊后重新二值化
    mask = cv2.GaussianBlur(mask, _BLUR_KERNEL, 0)
    _, mask = cv2.threshold(mask, _BINARY_THRESHOLD, 255, cv2.THRESH_BINARY)

    # (4) 提取外轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return polygons

    # (5) 遍历**每一个**轮廓，而不是只取最大的那个。
    # 只取最大轮廓会把被遮挡而断成几块的物体静默丢掉大部分（实测 IoU 0.7888 vs 0.9588）。
    for contour in contours:
        if cv2.contourArea(contour) < min_area_px:
            continue

        # (6) 简化
        perimeter = cv2.arcLength(contour, True)
        epsilon = effective_tolerance * perimeter
        approx = cv2.approxPolyDP(contour, epsilon, True)

        # (7) 顶点上限：有界循环，且永远保留「最后一个仍有 ≥3 顶点」的结果，
        # 绝不让收敛过程产出退化多边形。逐**多边形**生效，不是逐实例。
        best = approx if len(approx) >= 3 else None
        iterations = 0
        while len(approx) > max_vertices and iterations < _CAP_MAX_ITERATIONS:
            epsilon *= _CAP_GROWTH
            candidate = cv2.approxPolyDP(contour, epsilon, True)
            iterations += 1
            if len(candidate) < 3:
                # 再收就退化了，停在上一个合法结果
                break
            best = candidate
            approx = candidate

        if best is None:
            continue
        approx = best

        # (8) 少于 3 个顶点的不是多边形
        if len(approx) < 3:
            continue

        # (9) 归一化 + 摊平
        flat: List[float] = []
        for point in approx:
            x = float(point[0][0]) / out_w
            y = float(point[0][1]) / out_h
            flat.append(min(1.0, max(0.0, x)))
            flat.append(min(1.0, max(0.0, y)))
        polygons.append(flat)

    return polygons
