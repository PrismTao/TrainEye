"""app/utils/file_utils.py 单元测试"""
import io
import os
import time

import pytest
from fastapi import UploadFile

from app.utils.file_utils import (
    cleanup_temp_files,
    get_temp_file_path,
    save_upload_file_temp,
)


def make_upload(content: bytes, filename):
    return UploadFile(file=io.BytesIO(content), filename=filename)


async def test_save_upload_file_temp_writes_content(tmp_path):
    target_dir = tmp_path / "temp"
    upload = make_upload(b"hello world", "sample.zip")

    saved = await save_upload_file_temp(upload, target_dir)

    assert saved.parent == target_dir
    assert saved.suffix == ".zip"
    assert saved.read_bytes() == b"hello world"


async def test_save_upload_file_temp_handles_large_content(tmp_path):
    content = os.urandom(3 * 1024 * 1024 + 17)  # 超过 1MB 分块大小
    upload = make_upload(content, "big.bin")

    saved = await save_upload_file_temp(upload, tmp_path)

    assert saved.read_bytes() == content


async def test_save_upload_file_temp_without_extension(tmp_path):
    saved = await save_upload_file_temp(make_upload(b"x", "noext"), tmp_path)

    assert saved.suffix == ""


async def test_save_upload_file_temp_generates_unique_names(tmp_path):
    first = await save_upload_file_temp(make_upload(b"a", "same.txt"), tmp_path)
    second = await save_upload_file_temp(make_upload(b"b", "same.txt"), tmp_path)

    assert first != second


@pytest.mark.parametrize(
    "filename,prefix,expected_suffix",
    [
        ("a.png", None, ".png"),
        ("a.png", "thumb", ".png"),
        ("noext", None, ""),
        ("noext", "thumb", ""),
    ],
)
def test_get_temp_file_path_naming(tmp_path, filename, prefix, expected_suffix):
    path = get_temp_file_path(filename, tmp_path / "temp", prefix=prefix)

    assert path.parent.exists()
    assert path.suffix == expected_suffix
    if prefix:
        assert path.name.startswith(f"{prefix}_")


def test_get_temp_file_path_is_unique(tmp_path):
    assert get_temp_file_path("a.png", tmp_path) != get_temp_file_path("a.png", tmp_path)


def test_cleanup_temp_files_removes_only_old_files(tmp_path):
    old_file = tmp_path / "old.txt"
    new_file = tmp_path / "new.txt"
    old_file.write_text("old")
    new_file.write_text("new")
    old_mtime = time.time() - 48 * 3600
    os.utime(old_file, (old_mtime, old_mtime))

    removed = cleanup_temp_files(tmp_path, max_age_hours=24)

    assert removed == 1
    assert not old_file.exists()
    assert new_file.exists()


def test_cleanup_temp_files_ignores_directories(tmp_path):
    stale_dir = tmp_path / "stale"
    stale_dir.mkdir()
    old_mtime = time.time() - 48 * 3600
    os.utime(stale_dir, (old_mtime, old_mtime))

    assert cleanup_temp_files(tmp_path, max_age_hours=1) == 0
    assert stale_dir.exists()


def test_cleanup_temp_files_missing_dir_returns_zero(tmp_path):
    assert cleanup_temp_files(tmp_path / "absent") == 0


def test_cleanup_temp_files_swallows_removal_errors(tmp_path, monkeypatch):
    stale = tmp_path / "locked.txt"
    stale.write_text("x")
    old_mtime = time.time() - 48 * 3600
    os.utime(stale, (old_mtime, old_mtime))

    def boom(_path):
        raise PermissionError("in use")

    monkeypatch.setattr(os, "remove", boom)

    assert cleanup_temp_files(tmp_path, max_age_hours=1) == 0
    assert stale.exists()
