"""断点续传测试：Range 请求、进度持久化、原子重命名"""

import json
import os
import sys
from pathlib import Path
from unittest import mock

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from resume import ResumeDownloader  # noqa: E402


class FakeResponse:
    def __init__(self, content=b"hello", status=200, headers=None):
        self.content = content
        self.status_code = status
        self.headers = headers or {"content-length": str(len(content))}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size=1024):
        yield self.content


def _make_session(content=b"hello", status=200):
    session = mock.MagicMock()
    session.headers = {"User-Agent": "test"}
    session.get.return_value = FakeResponse(content, status)
    return session


def test_fresh_download(tmp_path):
    out = tmp_path / "file.mp4"
    session = _make_session(b"hello world")
    dl = ResumeDownloader(session)
    assert dl.download("http://x", str(out)) is True
    assert out.read_bytes() == b"hello world"
    assert not (tmp_path / "file.mp4.part").exists()


def test_resume_from_part(tmp_path):
    out = tmp_path / "file.mp4"
    part = tmp_path / "file.mp4.part"
    part.write_bytes(b"hello")
    session = _make_session(b" world", status=206)
    dl = ResumeDownloader(session)
    assert dl.download("http://x", str(out)) is True
    assert out.read_bytes() == b"hello world"
    # 验证发送了 Range 头
    call_kwargs = session.get.call_args
    assert "Range" in call_kwargs.kwargs.get("headers", {})


def test_skip_when_complete(tmp_path):
    out = tmp_path / "file.mp4"
    out.write_bytes(b"done")
    meta = tmp_path / "file.mp4.meta"
    meta.write_text(json.dumps({"size": 4}), encoding="utf-8")
    session = _make_session()
    dl = ResumeDownloader(session)
    assert dl.download("http://x", str(out)) is True
    session.get.assert_not_called()


def test_server_without_range_support_restarts(tmp_path):
    out = tmp_path / "file.mp4"
    part = tmp_path / "file.mp4.part"
    part.write_bytes(b"old")
    session = _make_session(b"new", status=200)  # 200 而非 206
    dl = ResumeDownloader(session)
    assert dl.download("http://x", str(out)) is True
    assert out.read_bytes() == b"new"


def test_range_not_satisfiable_restarts_from_scratch(tmp_path):
    out = tmp_path / "file.mp4"
    part = tmp_path / "file.mp4.part"
    part.write_bytes(b"stale-bytes")
    session = mock.MagicMock()
    session.headers = {"User-Agent": "test"}
    session.get.side_effect = [
        FakeResponse(b"", status=416),
        FakeResponse(b"fresh-copy", status=200),
    ]
    dl = ResumeDownloader(session)
    assert dl.download("http://x", str(out)) is True
    assert out.read_bytes() == b"fresh-copy"
    assert not part.exists()
    second_headers = session.get.call_args_list[1].kwargs.get("headers", {})
    assert "Range" not in second_headers


def test_bad_content_length_header_is_ignored(tmp_path):
    out = tmp_path / "file.mp4"
    session = mock.MagicMock()
    session.headers = {"User-Agent": "test"}
    session.get.return_value = FakeResponse(b"data", headers={"content-length": "not-a-number"})
    dl = ResumeDownloader(session)
    assert dl.download("http://x", str(out)) is True
    assert out.read_bytes() == b"data"
