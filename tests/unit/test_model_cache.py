"""app/services/model_cache.py 单元测试

ModelCacheManager.get_model 内部通过 `from ultralytics import YOLO` 延迟导入，
测试用假的 YOLO 替换该属性，避免真实加载权重。
"""
import sys
import threading
import types

import pytest

from app.services.model_cache import ModelCacheManager, model_cache


class FakeYOLO:
    """记录加载次数的假模型"""

    load_count = 0

    def __init__(self, model_path):
        self.model_path = model_path
        FakeYOLO.load_count += 1


@pytest.fixture
def fake_yolo(monkeypatch):
    FakeYOLO.load_count = 0
    ultralytics = sys.modules.get("ultralytics")
    if ultralytics is None:
        ultralytics = types.ModuleType("ultralytics")
        monkeypatch.setitem(sys.modules, "ultralytics", ultralytics)
    monkeypatch.setattr(ultralytics, "YOLO", FakeYOLO, raising=False)
    return FakeYOLO


def test_get_model_loads_once_per_path(fake_yolo):
    cache = ModelCacheManager(max_cache_size=3)

    first = cache.get_model("a.pt")
    second = cache.get_model("a.pt")

    assert first is second
    assert fake_yolo.load_count == 1
    assert cache.cached_paths == ["a.pt"]


def test_different_paths_are_cached_separately(fake_yolo):
    cache = ModelCacheManager(max_cache_size=3)

    cache.get_model("a.pt")
    cache.get_model("b.pt")

    assert fake_yolo.load_count == 2
    assert cache.cached_paths == ["a.pt", "b.pt"]


def test_cache_hit_marks_path_as_recently_used(fake_yolo):
    cache = ModelCacheManager(max_cache_size=2)

    cache.get_model("a.pt")
    cache.get_model("b.pt")
    cache.get_model("a.pt")  # a 变为最近使用
    cache.get_model("c.pt")  # 淘汰最久未用的 b

    assert cache.cached_paths == ["a.pt", "c.pt"]


def test_lru_eviction_when_cache_is_full(fake_yolo):
    cache = ModelCacheManager(max_cache_size=2)

    cache.get_model("a.pt")
    cache.get_model("b.pt")
    cache.get_model("c.pt")

    assert cache.cached_paths == ["b.pt", "c.pt"]
    assert fake_yolo.load_count == 3

    # 被淘汰的模型再次获取会重新加载
    cache.get_model("a.pt")
    assert fake_yolo.load_count == 4


def test_release_model_removes_only_target(fake_yolo):
    cache = ModelCacheManager(max_cache_size=3)
    cache.get_model("a.pt")
    cache.get_model("b.pt")

    cache.release_model("a.pt")

    assert cache.cached_paths == ["b.pt"]


def test_release_unknown_path_is_noop(fake_yolo):
    cache = ModelCacheManager(max_cache_size=3)
    cache.get_model("a.pt")

    cache.release_model("missing.pt")

    assert cache.cached_paths == ["a.pt"]


def test_clear_all_empties_cache(fake_yolo):
    cache = ModelCacheManager(max_cache_size=3)
    cache.get_model("a.pt")
    cache.get_model("b.pt")

    cache.clear_all()

    assert cache.cached_paths == []


def test_release_model_swallows_gpu_cleanup_errors(monkeypatch):
    """torch 不可用或清理失败时不应抛出异常"""
    broken_torch = types.ModuleType("torch")

    class BrokenCuda:
        @staticmethod
        def is_available():
            raise RuntimeError("no driver")

    broken_torch.cuda = BrokenCuda
    monkeypatch.setitem(sys.modules, "torch", broken_torch)

    ModelCacheManager._release_model("a.pt", object())


def test_concurrent_get_model_is_thread_safe(fake_yolo):
    cache = ModelCacheManager(max_cache_size=5)
    results = []

    def worker():
        results.append(cache.get_model("shared.pt"))

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(results) == 8
    assert all(model is results[0] for model in results)
    assert fake_yolo.load_count == 1


def test_module_level_singleton_defaults():
    assert isinstance(model_cache, ModelCacheManager)
    assert model_cache._max_cache_size == 3
