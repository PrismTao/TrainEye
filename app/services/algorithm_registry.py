"""
算法注册表模块 - 提供算法抽象基类与注册表单例

所有检测/追踪算法通过 AlgorithmBase 统一接口暴露，由 AlgorithmRegistry
集中注册与查询。注册的是算法类（非实例），调用方在视频开始或每帧时创建实例。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type

import numpy as np


class AlgorithmBase(ABC):
    """
    算法抽象基类 - 所有检测/追踪算法的统一接口

    子类必须覆写 name 类属性与 process/reset 方法。
    """

    name: str = ""

    @abstractmethod
    def process(
        self,
        frame: np.ndarray,
        detections: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        处理单帧 - 接收帧与检测结果，返回算法输出

        参数:
            frame: 输入帧
            detections: 检测结果列表
            **kwargs: 算法特定参数（如 target_class_id/enable_tracking/counting_line）

        返回:
            List[Dict]: 算法输出结果列表
        """

    @abstractmethod
    def reset(self) -> None:
        """重置算法状态（用于视频开始时重置跨帧状态）"""


class AlgorithmRegistry:
    """
    算法注册表单例 - 注册并管理算法类

    注册的是算法类（非实例），由调用方在视频开始或每帧时创建实例。
    """

    _instance: Optional["AlgorithmRegistry"] = None
    _algorithms: Dict[str, Type[AlgorithmBase]]

    def __new__(cls) -> "AlgorithmRegistry":
        if cls._instance is None:
            instance = super().__new__(cls)
            instance._algorithms = {}
            cls._instance = instance
        return cls._instance

    def register(self, name: str, algorithm_class: Type[AlgorithmBase]) -> None:
        """注册算法类"""
        self._algorithms[name] = algorithm_class

    def get(self, name: str) -> Optional[Type[AlgorithmBase]]:
        """获取算法类，未注册时返回 None"""
        return self._algorithms.get(name)

    def list(self) -> List[str]:
        """列出已注册算法名"""
        return list(self._algorithms.keys())


# 模块级单例，供端点与注册代码直接使用
algorithm_registry = AlgorithmRegistry()
