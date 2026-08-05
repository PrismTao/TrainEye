"""
计数算法模块 - 提供越线计数与区域计数功能

越线计数：通过线段方向判断检测框中心是否越线，维护 count_in/count_out。
区域计数：用射线法判断框中心是否落在多边形内，返回当前帧区域内数量。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from app.services.algorithm_registry import AlgorithmBase, algorithm_registry


class CountingAlgorithm(AlgorithmBase):
    """
    计数算法 - 越线计数与区域计数

    调用方通过 kwargs 传入:
        counting_line: [[x1, y1], [x2, y2]] 越线两点
        counting_zone: [[x1, y1], ..., [xn, yn]] 多边形顶点
        track_id: 可选，传入稳定 ID 时按 ID 跨帧累计，否则按帧计数
    """

    name: str = "counting"

    def __init__(self) -> None:
        # 越线计数累计
        self.count_in: int = 0
        self.count_out: int = 0
        # 已记录越线 ID -> 上一次所在侧 (1 / -1)，用于方向判定
        self._side_history: Dict[Any, int] = {}
        # 线段定义缓存
        self._counting_line: Optional[List[List[float]]] = None
        # 多边形定义缓存
        self._counting_zone: Optional[List[List[float]]] = None

    # ------------------------------------------------------------------
    # 辅助几何
    # ------------------------------------------------------------------
    @staticmethod
    def _bbox_center(bbox: List[float]) -> Tuple[float, float]:
        """xyxy 检测框中心"""
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

    @staticmethod
    def _sign_point_to_line(
        px: float, py: float, line: List[List[float]]
    ) -> int:
        """
        返回点相对有向线段 p1->p2 的符号:
            >0  点在线段左侧
            <0  点在线段右侧
            0   点在直线之上
        """
        (x1, y1), (x2, y2) = line
        cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
        if cross > 0:
            return 1
        if cross < 0:
            return -1
        return 0

    @staticmethod
    def _point_in_polygon(
        px: float, py: float, polygon: List[List[float]]
    ) -> bool:
        """射线法判断点是否在多边形内部"""
        n = len(polygon)
        if n < 3:
            return False
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            # 判断射线是否穿越边
            intersects = ((yi > py) != (yj > py)) and (
                px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi
            )
            if intersects:
                inside = not inside
            j = i
        return inside

    # ------------------------------------------------------------------
    # 主流程
    # ------------------------------------------------------------------
    def process(
        self,
        frame: np.ndarray,
        detections: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        处理单帧 - 根据传入的 counting_line 或 counting_zone 执行计数

        返回: 每个检测框对应的计数结果列表，附 count_in/count_out 累计或当前区域数量
        """
        counting_line = kwargs.get("counting_line")
        counting_zone = kwargs.get("counting_zone")

        # 同步线段/区域定义（便于后续 reset 时仍保留参数）
        if counting_line is not None:
            self._counting_line = counting_line
        if counting_zone is not None:
            self._counting_zone = counting_zone

        results: List[Dict[str, Any]] = []

        if counting_line is not None and len(counting_line) >= 2:
            results = self._process_line(detections, counting_line)
        elif counting_zone is not None and len(counting_zone) >= 3:
            results = self._process_zone(detections, counting_zone)
        else:
            # 既无线也无区域，仅返回基本结果
            for det in detections:
                results.append(
                    {
                        "bbox": det.get("bbox"),
                        "class_id": det.get("class_id"),
                        "class_name": det.get("class_name"),
                        "confidence": det.get("confidence"),
                    }
                )

        return results

    def _process_line(
        self,
        detections: List[Dict[str, Any]],
        line: List[List[float]],
    ) -> List[Dict[str, Any]]:
        """越线计数 - 维护 count_in/count_out"""
        results: List[Dict[str, Any]] = []
        p1, p2 = line[0], line[1]

        for det in detections:
            bbox = det.get("bbox")
            if not bbox or len(bbox) < 4:
                continue
            cx, cy = self._bbox_center(bbox)
            current_side = self._sign_point_to_line(cx, cy, [p1, p2])

            track_id = det.get("track_id")
            key: Any = track_id if track_id is not None else id(det)

            prev_side = self._side_history.get(key)
            crossed_direction: Optional[str] = None
            if prev_side is not None and current_side != 0 and prev_side != 0:
                if current_side != prev_side:
                    # 由 right(-1) -> left(+1) 视为 in，反向视为 out
                    if current_side > prev_side:
                        self.count_in += 1
                        crossed_direction = "in"
                    else:
                        self.count_out += 1
                        crossed_direction = "out"

            if current_side != 0:
                self._side_history[key] = current_side

            results.append(
                {
                    "bbox": bbox,
                    "class_id": det.get("class_id"),
                    "class_name": det.get("class_name"),
                    "confidence": det.get("confidence"),
                    "center": [round(cx, 2), round(cy, 2)],
                    "track_id": track_id,
                    "crossed_direction": crossed_direction,
                    "count_in": self.count_in,
                    "count_out": self.count_out,
                }
            )

        return results

    def _process_zone(
        self,
        detections: List[Dict[str, Any]],
        zone: List[List[float]],
    ) -> List[Dict[str, Any]]:
        """区域计数 - 返回当前帧区域内数量"""
        results: List[Dict[str, Any]] = []
        in_zone = 0

        for det in detections:
            bbox = det.get("bbox")
            if not bbox or len(bbox) < 4:
                continue
            cx, cy = self._bbox_center(bbox)
            inside = self._point_in_polygon(cx, cy, zone)
            if inside:
                in_zone += 1
            results.append(
                {
                    "bbox": bbox,
                    "class_id": det.get("class_id"),
                    "class_name": det.get("class_name"),
                    "confidence": det.get("confidence"),
                    "center": [round(cx, 2), round(cy, 2)],
                    "in_zone": inside,
                }
            )

        # 将当前帧区域内数量附加到每条结果上，便于调用方读取
        for r in results:
            r["current_in_zone"] = in_zone

        return results

    def reset(self) -> None:
        """重置计数状态"""
        self.count_in = 0
        self.count_out = 0
        self._side_history.clear()


# 注册算法
algorithm_registry.register("counting", CountingAlgorithm)
