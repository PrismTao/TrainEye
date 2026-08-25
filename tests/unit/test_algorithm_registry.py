"""app/services/algorithm_registry.py 单元测试"""
import numpy as np
import pytest

from app.services.algorithm_registry import (
    AlgorithmBase,
    AlgorithmRegistry,
    algorithm_registry,
)


class DummyAlgorithm(AlgorithmBase):
    name = "dummy"

    def __init__(self):
        self.reset_called = 0

    def process(self, frame, detections, **kwargs):
        return [{"echo": len(detections)}]

    def reset(self):
        self.reset_called += 1


@pytest.fixture
def registry():
    """使用单例注册表，测试结束后移除本测试注册的算法名"""
    reg = AlgorithmRegistry()
    original = dict(reg._algorithms)
    yield reg
    reg._algorithms.clear()
    reg._algorithms.update(original)


def test_registry_is_singleton():
    assert AlgorithmRegistry() is AlgorithmRegistry()
    assert AlgorithmRegistry() is algorithm_registry


def test_register_and_get(registry):
    registry.register("dummy", DummyAlgorithm)

    assert registry.get("dummy") is DummyAlgorithm
    assert "dummy" in registry.list()


def test_get_unregistered_returns_none(registry):
    assert registry.get("does-not-exist") is None


def test_register_overwrites_same_name(registry):
    class OtherAlgorithm(DummyAlgorithm):
        name = "dummy"

    registry.register("dummy", DummyAlgorithm)
    registry.register("dummy", OtherAlgorithm)

    assert registry.get("dummy") is OtherAlgorithm
    assert registry.list().count("dummy") == 1


def test_registered_class_is_not_instantiated(registry):
    """注册的是类而非实例，由调用方自行实例化"""
    registry.register("dummy", DummyAlgorithm)

    algorithm_class = registry.get("dummy")
    instance = algorithm_class()

    assert isinstance(instance, AlgorithmBase)
    assert instance.process(np.zeros((2, 2, 3), dtype=np.uint8), [{"bbox": [0, 0, 1, 1]}]) == [
        {"echo": 1}
    ]


def test_abstract_base_cannot_be_instantiated():
    with pytest.raises(TypeError):
        AlgorithmBase()


def test_subclass_missing_methods_cannot_be_instantiated():
    class Incomplete(AlgorithmBase):
        name = "incomplete"

        def process(self, frame, detections, **kwargs):
            return []

    with pytest.raises(TypeError):
        Incomplete()
