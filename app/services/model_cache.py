"""
YOLO 模型缓存管理器

按 model_path 缓存 YOLO 模型实例，LRU 淘汰策略，线程安全。
解决视频实时检测中每帧重复加载模型导致性能退化的问题。

典型用法:
    from app.services.model_cache import model_cache
    yolo_model = model_cache.get_model(model_path)
    # 使用 yolo_model 推理...
    # 无需 del，缓存自动管理生命周期
"""
import threading
import logging
from collections import OrderedDict
from typing import Optional

logger = logging.getLogger(__name__)


class ModelCacheManager:
    """YOLO 模型缓存管理器，按 model_path 缓存，LRU 淘汰。"""

    def __init__(self, max_cache_size: int = 3):
        self._cache: OrderedDict[str, object] = OrderedDict()
        self._lock = threading.Lock()
        self._max_cache_size = max_cache_size

    def get_model(self, model_path: str):
        """
        获取或加载 YOLO 模型。线程安全，LRU 淘汰。

        缓存命中时移到末尾（最近使用）；缓存满时淘汰最久未用的模型并释放 GPU 内存。
        """
        with self._lock:
            if model_path in self._cache:
                self._cache.move_to_end(model_path)
                logger.debug(f"模型缓存命中: {model_path}")
                return self._cache[model_path]

            logger.info(f"加载模型到缓存: {model_path}")
            from ultralytics import YOLO
            model = YOLO(model_path)

            while len(self._cache) >= self._max_cache_size:
                oldest_path, oldest_model = self._cache.popitem(last=False)
                self._release_model(oldest_path, oldest_model)

            self._cache[model_path] = model
            return model

    def release_model(self, model_path: str):
        """主动释放指定模型的缓存。"""
        with self._lock:
            if model_path in self._cache:
                model = self._cache.pop(model_path)
                self._release_model(model_path, model)

    def clear_all(self):
        """清空所有缓存模型，释放全部 GPU 内存。"""
        with self._lock:
            paths = list(self._cache.keys())
            for path in paths:
                model = self._cache.pop(path)
                self._release_model(path, model)
            logger.info("所有模型缓存已清空")

    @property
    def cached_paths(self):
        """返回当前缓存的模型路径列表。"""
        with self._lock:
            return list(self._cache.keys())

    @staticmethod
    def _release_model(path: str, model):
        """释放单个模型资源：删除引用 + 清理 GPU 缓存。"""
        del model
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info(f"GPU 缓存已清理 (释放模型: {path})")
        except ImportError:
            logger.debug("未安装 torch，跳过 GPU 缓存清理")
        except Exception:
            # 清理失败会导致显存无法回收，必须记录以便排查 OOM
            logger.warning(f"清理 GPU 缓存失败 (释放模型: {path})", exc_info=True)


# 全局单例
model_cache = ModelCacheManager(max_cache_size=3)
