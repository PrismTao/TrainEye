"""app/utils/encoding_utils.py 单元测试"""
import sys

import pytest

from app.utils.encoding_utils import (
    EncodingHandler,
    decode_log_bytes,
    get_encoding_handler,
    get_system_encoding_info,
    read_log_with_auto_encoding,
)


@pytest.fixture
def handler():
    return EncodingHandler()


def test_global_handler_is_singleton():
    assert get_encoding_handler() is get_encoding_handler()


def test_get_encoding_info_fields(handler):
    info = handler.get_encoding_info()

    assert set(info) == {
        "system",
        "python_version",
        "system_encoding",
        "recommended_encoding",
        "fallback_encodings",
    }
    assert info["recommended_encoding"] == "utf-8"
    assert info["python_version"].startswith(f"{sys.version_info.major}.")


def test_get_system_encoding_info_matches_handler():
    assert get_system_encoding_info() == get_encoding_handler().get_encoding_info()


@pytest.mark.parametrize(
    "system,expected_fallbacks",
    [
        ("Windows", ["gbk", "cp936", "utf-8-sig"]),
        ("Linux", ["utf-8-sig", "latin-1"]),
        ("Darwin", ["utf-8-sig", "latin-1"]),
        ("FreeBSD", ["utf-8-sig", "latin-1"]),
    ],
)
def test_fallback_encodings_per_platform(monkeypatch, system, expected_fallbacks):
    monkeypatch.setattr("platform.system", lambda: system)

    handler = EncodingHandler()

    assert handler.system == system
    assert handler.recommended_encoding == "utf-8"
    assert handler.fallback_encodings == expected_fallbacks


def test_decode_bytes_utf8(handler):
    assert handler.decode_bytes("中文 mixed text".encode("utf-8")) == "中文 mixed text"


def test_decode_bytes_falls_back_for_gbk_data(monkeypatch):
    """严格模式下 utf-8 解码失败时应回退到 gbk"""
    monkeypatch.setattr("platform.system", lambda: "Windows")
    handler = EncodingHandler()

    assert handler.decode_bytes("中文".encode("gbk"), errors="strict") == "中文"


def test_decode_bytes_with_replace_never_falls_back(monkeypatch):
    """默认 errors='replace' 下 utf-8 不会抛错，因此不会尝试备选编码"""
    monkeypatch.setattr("platform.system", lambda: "Windows")
    handler = EncodingHandler()

    assert handler.decode_bytes("中文".encode("gbk")) != "中文"


def test_decode_bytes_replaces_undecodable_bytes(handler):
    decoded = handler.decode_bytes(b"ok\xff\xfe\xfd tail")

    assert decoded.startswith("ok")
    assert decoded.endswith("tail")


def test_decode_bytes_with_strict_errors_still_returns_string(handler):
    """严格模式下无法解码时最终回退到 replace 策略"""
    assert isinstance(handler.decode_bytes(b"\xc3\x28\xa0", errors="strict"), str)


def test_open_log_file_text_mode_defaults(handler, tmp_path):
    path = tmp_path / "log.txt"

    with handler.open_log_file(str(path), "w") as f:
        f.write("中文日志\n")

    with handler.open_log_file(str(path)) as f:
        assert f.encoding.lower().replace("_", "-") == "utf-8"
        assert f.read() == "中文日志\n"


def test_open_log_file_binary_mode(handler, tmp_path):
    path = tmp_path / "log.bin"
    path.write_bytes(b"\x00\x01")

    with handler.open_log_file(str(path), "rb") as f:
        assert f.read() == b"\x00\x01"


def test_read_log_file_utf8(handler, tmp_path):
    path = tmp_path / "log.txt"
    path.write_text("训练开始\n", encoding="utf-8")

    assert handler.read_log_file(str(path)) == "训练开始\n"


def test_read_log_file_with_non_utf8_bytes(handler, tmp_path):
    path = tmp_path / "log.txt"
    path.write_bytes("训练开始".encode("gbk"))

    # utf-8 + errors=replace 不会抛异常，仍应返回字符串
    assert isinstance(handler.read_log_file(str(path)), str)


def test_read_log_file_missing_file_raises(handler, tmp_path):
    with pytest.raises(FileNotFoundError):
        handler.read_log_file(str(tmp_path / "absent.txt"))


def test_read_log_file_decode_error_falls_back_to_binary(handler, tmp_path, monkeypatch):
    path = tmp_path / "log.txt"
    path.write_bytes("中文".encode("gbk"))

    def strict_open(file_path, mode="r", **kwargs):
        return open(file_path, mode, encoding="utf-8", errors="strict")

    monkeypatch.setattr(handler, "open_log_file", strict_open)

    assert isinstance(handler.read_log_file(str(path)), str)


def test_read_log_file_returns_error_message_when_binary_read_fails(
    handler, tmp_path, monkeypatch
):
    path = tmp_path / "log.txt"
    path.write_bytes(b"\xff\xfe\x00")

    def strict_open(file_path, mode="r", **kwargs):
        raise UnicodeDecodeError("utf-8", b"", 0, 1, "boom")

    monkeypatch.setattr(handler, "open_log_file", strict_open)
    monkeypatch.setattr(
        "builtins.open", lambda *args, **kwargs: (_ for _ in ()).throw(OSError("disk"))
    )

    assert "读取日志文件时出错" in handler.read_log_file(str(path))


@pytest.mark.parametrize(
    "data,expected",
    [
        (b"\xef\xbb\xbfhello", "utf-8-sig"),
        (b"\xff\xfeh\x00", "utf-16-le"),
        (b"\xfe\xff\x00h", "utf-16-be"),
    ],
)
def test_detect_encoding_by_bom(handler, data, expected):
    encoding, confidence = handler.detect_encoding(data)

    assert encoding == expected
    assert confidence == pytest.approx(0.99)


def test_detect_encoding_plain_utf8(handler):
    encoding, confidence = handler.detect_encoding("普通日志内容".encode("utf-8"))

    assert encoding == "utf-8"
    assert confidence > 0.8


def test_detect_encoding_samples_first_10kb(handler):
    data = b"a" * 20480

    encoding, confidence = handler.detect_encoding(data)

    assert encoding == "utf-8"
    assert confidence == pytest.approx(1.0)


def test_detect_encoding_high_threshold_returns_best_score(handler):
    encoding, confidence = handler.detect_encoding(b"plain ascii", confidence=1.5)

    assert encoding in [handler.recommended_encoding] + handler.fallback_encodings
    assert confidence == pytest.approx(1.0)


def test_get_subprocess_encoding_args_modern_python(handler):
    args = handler.get_subprocess_encoding_args()

    assert args == {"text": True, "encoding": "utf-8", "errors": "replace"}


def test_get_subprocess_encoding_args_legacy_python(handler):
    handler.python_version = (3, 6, 0)

    assert handler.get_subprocess_encoding_args() == {"universal_newlines": True}


def test_convenience_functions(tmp_path):
    path = tmp_path / "log.txt"
    path.write_text("日志\n", encoding="utf-8")

    assert decode_log_bytes("日志".encode("utf-8")) == "日志"
    assert read_log_with_auto_encoding(str(path)) == "日志\n"
