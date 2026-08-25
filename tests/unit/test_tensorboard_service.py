"""app/services/tensorboard_service.py 单元测试

进程启动与端口探测均被替换为假实现，测试不会真正拉起 TensorBoard。
"""
import subprocess

import pytest

import app.services.tensorboard_service as tb
from app.services.tensorboard_service import TensorBoardManager, tensorboard_manager


class FakeProcess:
    """可控退出状态的 Popen 替身"""

    def __init__(self, returncode=None, wait_raises=False):
        self._returncode = returncode
        self._wait_raises = wait_raises
        self.pid = 4242
        self.terminated = False
        self.killed = False
        self.communicated = False

    def poll(self):
        return self._returncode

    def communicate(self):
        self.communicated = True
        return ("", "boom")

    def terminate(self):
        self.terminated = True

    def kill(self):
        self.killed = True
        self._returncode = -9

    def wait(self, timeout=None):
        if self._wait_raises:
            raise subprocess.TimeoutExpired(cmd="tensorboard", timeout=timeout)
        self._returncode = 0
        return 0


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr(tb.time, "sleep", lambda _seconds: None)
    mgr = TensorBoardManager()
    mgr.log_dir = tmp_path / "logs"
    mgr.models_dir = tmp_path / "models"
    mgr.port = 6006
    return mgr


def spawn(monkeypatch, process, calls=None):
    def fake_popen(cmd, **kwargs):
        if calls is not None:
            calls.append((cmd, kwargs))
        return process

    monkeypatch.setattr(tb.subprocess, "Popen", fake_popen)
    return process


def test_get_url_uses_current_port(manager):
    manager.port = 6010

    assert manager.get_url() == "http://localhost:6010"


def test_is_port_available_detects_bound_port(manager):
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("localhost", 0))
        taken = sock.getsockname()[1]

        assert manager._is_port_available(taken) is False

    assert manager._is_port_available(taken) is True


def test_find_available_port_returns_first_free(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: port == 6008)

    assert manager._find_available_port() == 6008


def test_find_available_port_honors_start_port(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: port >= 7005)

    assert manager._find_available_port(start_port=7000) == 7005


def test_find_available_port_falls_back_to_start_port(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: False)

    assert manager._find_available_port(start_port=6006, max_attempts=3) == 6006


def test_start_launches_process_and_creates_log_dir(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    calls = []
    spawn(monkeypatch, FakeProcess(returncode=None), calls)

    assert manager.start() is True
    assert manager.is_running is True
    assert manager.log_dir.exists()

    cmd, kwargs = calls[0]
    assert "tensorboard.main" in cmd
    assert cmd[cmd.index("--logdir") + 1] == str(manager.models_dir)
    assert cmd[cmd.index("--port") + 1] == "6006"
    assert kwargs["text"] is True


def test_start_switches_to_available_port(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: port == 6009)
    spawn(monkeypatch, FakeProcess(returncode=None))

    assert manager.start() is True
    assert manager.port == 6009
    assert manager.get_url() == "http://localhost:6009"


def test_start_is_idempotent_while_running(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    calls = []
    spawn(monkeypatch, FakeProcess(returncode=None), calls)
    manager.start()

    assert manager.start() is True
    assert len(calls) == 1  # 未重复拉起进程


def test_start_returns_false_when_process_exits_immediately(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    process = spawn(monkeypatch, FakeProcess(returncode=1))

    assert manager.start() is False
    assert manager.is_running is False
    assert process.communicated is True


def test_start_returns_false_on_spawn_error(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)

    def boom(*_args, **_kwargs):
        raise OSError("no tensorboard")

    monkeypatch.setattr(tb.subprocess, "Popen", boom)

    assert manager.start() is False
    assert manager.is_running is False


def test_stop_without_running_process(manager):
    assert manager.stop() is True


def test_stop_terminates_process(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    process = spawn(monkeypatch, FakeProcess(returncode=None))
    manager.start()

    assert manager.stop() is True
    assert process.terminated is True
    assert process.killed is False
    assert manager.is_running is False


def test_stop_kills_process_on_timeout(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    process = spawn(monkeypatch, FakeProcess(returncode=None, wait_raises=True))
    manager.start()

    assert manager.stop() is True
    assert process.killed is True


def test_stop_returns_false_on_error(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    process = spawn(monkeypatch, FakeProcess(returncode=None))
    manager.start()

    def boom():
        raise OSError("permission denied")

    monkeypatch.setattr(process, "terminate", boom)

    assert manager.stop() is False
    assert manager.is_running is True


def test_restart_stops_then_starts(manager, monkeypatch):
    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    spawned = []

    def fake_popen(_cmd, **_kwargs):
        process = FakeProcess(returncode=None)
        spawned.append(process)
        return process

    monkeypatch.setattr(tb.subprocess, "Popen", fake_popen)
    manager.start()

    assert manager.restart() is True
    assert len(spawned) == 2
    assert spawned[0].terminated is True
    assert manager.tensorboard_process is spawned[1]


def test_is_available_states(manager, monkeypatch):
    assert manager.is_available() is False

    monkeypatch.setattr(manager, "_is_port_available", lambda port: True)
    process = spawn(monkeypatch, FakeProcess(returncode=None))
    manager.start()
    assert manager.is_available() is True

    process._returncode = 0
    assert manager.is_available() is False


def test_module_level_manager_uses_settings():
    from app.core.config import settings

    assert isinstance(tensorboard_manager, TensorBoardManager)
    assert tensorboard_manager.port == settings.TENSORBOARD_PORT
    assert tensorboard_manager.models_dir == settings.MODELS_DIR
