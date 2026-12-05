"""搜索模块测试：结果解析、HTML 清洗、空结果"""

import os
import sys
from unittest import mock

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from search import search_videos, _clean_html  # noqa: E402


def test_clean_html_removes_tags():
    assert _clean_html("<em>Python</em>教程") == "Python教程"


def test_search_videos_returns_results():
    session = mock.MagicMock()
    session.get.return_value.json.return_value = {
        "code": 0,
        "data": {
            "result": [
                {"bvid": "BV1", "title": "<em>Python</em>入门", "author": "UP主",
                 "play": 1000, "video_review": 50, "duration": "10:00",
                 "description": "简介", "pubdate": 1700000000}
            ]
        },
    }
    results = search_videos("Python", session)
    assert len(results) == 1
    assert results[0]["title"] == "Python入门"
    assert results[0]["bvid"] == "BV1"


def test_search_videos_empty_results():
    session = mock.MagicMock()
    session.get.return_value.json.return_value = {"code": 0, "data": {"result": []}}
    assert search_videos("nonexistent", session) == []


def test_search_videos_api_error():
    session = mock.MagicMock()
    session.get.return_value.json.return_value = {"code": -412, "message": "rate"}
    assert search_videos("x", session) == []
