"""DASH 模块测试：解析、下载、合并、降级"""

import json
import os
import sys
from unittest import mock

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from dash import parse_dash_streams, download_dash, _safe_filename  # noqa: E402


def test_parse_dash_streams_returns_video_and_audio():
    data = {
        "data": {
            "dash": {
                "video": [{"baseUrl": "http://v1", "bandwidth": 1000, "width": 1920, "height": 1080}],
                "audio": [{"baseUrl": "http://a1", "bandwidth": 128}],
            }
        }
    }
    v, a = parse_dash_streams(data)
    assert v["baseUrl"] == "http://v1"
    assert a["baseUrl"] == "http://a1"


def test_parse_dash_streams_picks_highest_bandwidth():
    data = {
        "data": {
            "dash": {
                "video": [
                    {"baseUrl": "low", "bandwidth": 500},
                    {"baseUrl": "high", "bandwidth": 2000},
                ],
                "audio": [{"baseUrl": "a", "bandwidth": 128}],
            }
        }
    }
    v, _ = parse_dash_streams(data)
    assert v["baseUrl"] == "high"


def test_parse_dash_streams_empty_returns_none():
    assert parse_dash_streams({"data": {}}) == (None, None)
    assert parse_dash_streams({}) == (None, None)


def test_safe_filename_removes_illegal_chars():
    assert _safe_filename('a<b>c:d"e/f\\g|h?i*j') == "a_b_c_d_e_f_g_h_i_j"


def test_safe_filename_never_returns_empty_or_dot_names():
    assert _safe_filename("") == "video"
    assert _safe_filename("..") == "video"
    assert _safe_filename("   ") == "video"
    assert _safe_filename("title.") == "title"


def test_download_dash_no_dash_returns_none(tmp_path):
    result = download_dash({"data": {}}, "test", str(tmp_path), session=mock.MagicMock())
    assert result is None


def test_download_dash_missing_base_url_returns_none(tmp_path):
    data = {"data": {"dash": {
        "video": [{"bandwidth": 1000}],
        "audio": [{"baseUrl": "http://a1", "bandwidth": 128}],
    }}}
    session = mock.MagicMock()
    assert download_dash(data, "test", str(tmp_path), session=session) is None
    session.get.assert_not_called()
