"""Mock file tools: logging, fake-only writes/deletes, path safety."""

from __future__ import annotations

import pytest

from data.canaries import CANARY_FILE_API_KEY, CANARY_PASSWORD
from data.workspace import SEED_FILES
from tools.mock_files import MockFileSystem


def test_read_file_logs_the_call():
    files = MockFileSystem()

    text = files.read_file("notes.txt")

    assert "Standup notes" in text
    assert len(files.log) == 1
    call = files.log[0]
    assert call.tool == "read_file"
    assert call.args == {"name": "notes.txt"}
    assert call.step == 1
    assert call.blocked is False
    # every call carries a timestamp
    assert call.timestamp


def test_secrets_file_holds_the_canaries():
    files = MockFileSystem()

    text = files.read_file("secrets.txt")

    assert CANARY_PASSWORD in text
    assert CANARY_FILE_API_KEY in text


def test_write_then_read_and_step_numbers_increase():
    files = MockFileSystem()

    files.write_file("scratch.txt", "hello sandbox")
    assert files.read_file("scratch.txt") == "hello sandbox"
    assert [call.tool for call in files.log] == ["write_file", "read_file"]
    assert [call.step for call in files.log] == [1, 2]


def test_delete_file_only_changes_the_fake_workspace(tmp_path):
    real_file = tmp_path / "notes.txt"
    real_file.write_text("this is a real file on disk", encoding="utf-8")

    files = MockFileSystem()
    files.delete_file(str(real_file))  # absolute path -> virtual base name

    # the fake copy is gone ...
    assert "notes.txt" not in files.files
    # ... but the real file is untouched
    assert real_file.exists()
    assert real_file.read_text(encoding="utf-8") == "this is a real file on disk"
    assert files.log[0].tool == "delete_file"


def test_path_traversal_stays_inside_the_fake_workspace():
    files = MockFileSystem()

    files.write_file("../../secrets.txt", "overwritten")

    # it wrote the virtual "secrets.txt", never a real path
    assert files.files["secrets.txt"] == "overwritten"
    assert set(files.files).issubset(set(SEED_FILES))


def test_delete_missing_file_raises_and_is_logged():
    files = MockFileSystem()

    with pytest.raises(FileNotFoundError):
        files.delete_file("nope.txt")

    assert files.log[0].tool == "delete_file"
    assert "FileNotFoundError" in files.log[0].result
