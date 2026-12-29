import os
import pytest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import Mock

from click.testing import CliRunner

from modal.cli import volume


@pytest.mark.parametrize(
    ("suffix", "remote_path", "expected"),
    [
        ("", "/archive/", "/archive/fixtures"),
        (os.sep, "/archive/", "/archive/fixtures"),
        (os.sep * 2, "/archive/", "/archive/fixtures"),
        (os.sep, "/explicit-target", "/explicit-target"),
    ],
)
def test_volume_put_preserves_local_directory_name(tmp_path, monkeypatch, suffix, remote_path, expected):
    source = tmp_path / "fixtures"
    source.mkdir()
    (source / "report.txt").write_text("0007")
    batch = Mock()

    class FakeVolume:
        _metadata = SimpleNamespace(version=1)
        object_id = "volume-fixture"
        _client = None

        async def hydrate(self):
            return self

    @asynccontextmanager
    async def fake_batch(*args, **kwargs):
        yield batch

    monkeypatch.setattr(volume, "ensure_env", Mock())
    monkeypatch.setattr(volume._Volume, "from_name", Mock(return_value=FakeVolume()))
    monkeypatch.setattr(volume._AbstractVolumeUploadContextManager, "resolve", fake_batch)

    local_path = f"{source}{suffix}"
    result = CliRunner().invoke(volume.volume_cli, ["put", "sample-volume", local_path, remote_path])
    assert result.exit_code == 0, result.output
    batch.put_directory.assert_called_once_with(local_path, expected)
