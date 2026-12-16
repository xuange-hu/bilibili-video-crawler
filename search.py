"""B站搜索模块：关键词搜索视频、UP主、番剧"""

from __future__ import annotations

import random
import time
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

    # 搜索 API 与 view/playurl 一样需要 WBI 签名；缺失会返回 -412/-352，
    # 表现为「永远搜不到结果」。此前 search_videos 直接 session.get 绕过了
    # crawler._make_request 的签名与重试逻辑，这里补齐。
    try:
        from wbi_sign import sign as _wbi_sign

        params = _wbi_sign(dict(params))
    except Exception:
        pass

    max_retries = 5
    for attempt in range(max_retries):
        resp = session.get(url, params=params, timeout=15)
        try:
            data = resp.json()
        except ValueError:
            if logger:
                logger.error("搜索响应不是合法 JSON")
            return []
        if resp.status_code == 429 or data.get("code") == -412:
            if attempt < max_retries - 1:
                delay = random.uniform(2, 5) * (attempt + 0.5)
                if logger:
                    logger.info(f"搜索被限流，{delay:.1f}s 后重试...")
                time.sleep(delay)
                continue
        if data.get("code") != 0:
            if logger:
                logger.error(f"搜索失败: {data.get('message', '未知错误')}")
            return []
        break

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
