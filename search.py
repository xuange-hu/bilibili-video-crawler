"""B站搜索模块：关键词搜索视频、UP主、番剧"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def search_videos(
    keyword: str,
    session,
    page: int = 1,
    page_size: int = 20,
    logger=None,
) -> List[Dict[str, Any]]:
    """按关键词搜索视频。

    Returns:
        视频列表，每项含 bvid / title / author / play / danmaku 等字段。
    """
    url = "https://api.bilibili.com/x/web-interface/search/type"
    params = {
        "search_type": "video",
        "keyword": keyword,
        "page": page,
        "pagesize": page_size,
    }
    resp = session.get(url, params=params, timeout=15)
    data = resp.json()

    if data.get("code") != 0:
        if logger:
            logger.error(f"搜索失败: {data.get('message', '未知错误')}")
        return []

    results = data.get("data", {}).get("result", [])
    if not results:
        return []

    out = []
    for item in results:
        out.append({
            "bvid": item.get("bvid", ""),
            "title": _clean_html(item.get("title", "")),
            "author": item.get("author", ""),
            "play": item.get("play", 0),
            "danmaku": item.get("video_review", 0),
            "duration": item.get("duration", ""),
            "description": _clean_html(item.get("description", "")),
            "pubdate": item.get("pubdate", 0),
        })
    return out


def _clean_html(text: str) -> str:
    """去掉搜索高亮 HTML 标签。"""
    import re
    return re.sub(r"<[^>]+>", "", text)
