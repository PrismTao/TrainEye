"""app/services/upload_service.py 单元测试"""
import os

import pytest

from app.services.upload_service import (
    UploadManager,
    UploadStatus,
    process_dataset_files,
    upload_manager,
)


@pytest.fixture
def status():
    return UploadStatus("file-1", "dataset.zip", 1000)


def test_initial_state(status):
    assert status.status == "uploading"
    assert status.progress == 0
    assert status.uploaded_size == 0
    assert status.error is None
    assert status.result_path is None


def test_update_progress(status):
    status.update_progress(500)

    assert status.uploaded_size == 500
    assert status.progress == 50


def test_progress_caps_at_99_until_completed(status):
    status.update_progress(1000)

    assert status.progress == 99


def test_progress_near_completion_stays_at_99(status):
    status.update_progress(996)  # 99.6%

    assert status.progress == 99


def test_update_progress_with_unknown_total_size():
    status = UploadStatus("file-2", "unknown.zip", 0)

    status.update_progress(100)

    assert status.uploaded_size == 100
    assert status.progress == 0


def test_upload_speed_updates_after_interval(status, monkeypatch):
    import app.services.upload_service as upload_service

    monkeypatch.setattr(upload_service.time, "time", lambda: status.last_update_time + 1.0)

    status.update_progress(200)

    assert status.upload_speed == pytest.approx(200.0)


def test_upload_speed_not_updated_within_interval(status):
    status.update_progress(200)

    assert status.upload_speed == 0


def test_state_transitions(status):
    status.set_extracting()
    assert (status.status, status.progress) == ("extracting", 99)

    status.set_validating()
    assert (status.status, status.progress) == ("validating", 99)

    status.set_completed("/data/out")
    assert (status.status, status.progress, status.result_path) == ("completed", 100, "/data/out")


def test_set_failed(status):
    status.set_failed("zip corrupted")

    assert status.status == "failed"
    assert status.error == "zip corrupted"
    assert status.message == "处理失败"


def test_to_dict_contains_all_fields(status):
    payload = status.to_dict()

    assert set(payload) == {
        "file_id",
        "filename",
        "total_size",
        "uploaded_size",
        "upload_speed",
        "status",
        "progress",
        "message",
        "error",
        "elapsed_time",
        "estimated_time",
        "result_path",
    }
    assert payload["elapsed_time"] >= 0
    assert payload["estimated_time"] == 0


def test_to_dict_estimates_remaining_time(status):
    status.uploaded_size = 400
    status.upload_speed = 100

    assert status.to_dict()["estimated_time"] == pytest.approx(6.0)


def test_to_dict_no_estimate_when_not_uploading(status):
    status.uploaded_size = 400
    status.upload_speed = 100
    status.set_completed("/data/out")

    assert status.to_dict()["estimated_time"] == 0


def test_manager_create_and_get_status():
    manager = UploadManager()

    file_id = manager.create_upload("a.zip", 10)

    assert manager.get_status(file_id)["filename"] == "a.zip"


def test_manager_unknown_id_returns_none():
    assert UploadManager().get_status("missing") is None


def test_manager_updates_are_noop_for_unknown_id():
    manager = UploadManager()

    manager.update_progress("missing", 10)
    manager.set_extracting("missing")
    manager.set_validating("missing")
    manager.set_completed("missing", "/tmp/x")
    manager.set_failed("missing", "boom")

    assert manager.uploads == {}


def test_manager_delegates_state_changes():
    manager = UploadManager()
    file_id = manager.create_upload("a.zip", 100)

    manager.update_progress(file_id, 50)
    assert manager.get_status(file_id)["progress"] == 50

    manager.set_extracting(file_id)
    assert manager.get_status(file_id)["status"] == "extracting"

    manager.set_validating(file_id)
    assert manager.get_status(file_id)["status"] == "validating"

    manager.set_completed(file_id, "/data/out")
    assert manager.get_status(file_id)["result_path"] == "/data/out"

    manager.set_failed(file_id, "boom")
    assert manager.get_status(file_id)["error"] == "boom"


def test_manager_create_upload_returns_unique_ids():
    manager = UploadManager()

    assert manager.create_upload("a.zip", 1) != manager.create_upload("a.zip", 1)


def test_clean_old_uploads_removes_expired_only():
    manager = UploadManager()
    stale = manager.create_upload("old.zip", 1)
    fresh = manager.create_upload("new.zip", 1)
    manager.uploads[stale].start_time -= 7200

    manager.clean_old_uploads(max_age=3600)

    assert stale not in manager.uploads
    assert fresh in manager.uploads


def test_module_level_manager_instance():
    assert isinstance(upload_manager, UploadManager)


def test_process_dataset_files_renames_long_names(tmp_path):
    long_name = "x" * 210 + ".jpg"
    (tmp_path / long_name).write_bytes(b"img")

    renamed = process_dataset_files(tmp_path)

    assert len(renamed) == 1
    assert long_name in renamed[0]
    remaining = os.listdir(tmp_path)
    assert remaining != [long_name]
    assert remaining[0].endswith(".jpg")
    assert len(remaining[0]) < len(long_name)


def test_process_dataset_files_renames_special_characters(tmp_path):
    """含特殊字符的文件名会被重命名（追加 uuid 后缀）"""
    bad_name = "bad?name.jpg"
    (tmp_path / bad_name).write_bytes(b"img")

    renamed = process_dataset_files(tmp_path)

    assert len(renamed) == 1
    new_name = os.listdir(tmp_path)[0]
    assert new_name != bad_name
    assert new_name.endswith(".jpg")


def test_process_dataset_files_keeps_valid_names(tmp_path):
    nested = tmp_path / "images" / "train"
    nested.mkdir(parents=True)
    (nested / "000001.jpg").write_bytes(b"img")

    assert process_dataset_files(tmp_path) == []
    assert (nested / "000001.jpg").exists()


def test_process_dataset_files_walks_subdirectories(tmp_path):
    nested = tmp_path / "labels"
    nested.mkdir()
    (nested / 'weird"name.txt').write_text("0 0.5 0.5 0.1 0.1")

    renamed = process_dataset_files(tmp_path)

    assert len(renamed) == 1
    assert os.listdir(nested)[0].endswith(".txt")
