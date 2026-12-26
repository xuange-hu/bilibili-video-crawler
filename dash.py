"""B站 DASH 视频下载与合并模块

DASH 流是 B 站高清视频的标准形态：视频轨与音频轨分离，
需要分别下载后用 ffmpeg 合并。本模块负责：
- 解析 playurl 返回的 DASH 结构
- 分轨下载（视频 + 音频）
- 调用 ffmpeg 合并为单个 mp4
- 无 ffmpeg 时给出明确降级提示，不静默产出半文件
"""

from __future__ import annotations

import os
import subprocess
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def parse_dash_streams(data: Dict[str, Any]) -> Tuple[Optional[Dict], Optional[Dict]]:
    """从 playurl 响应中提取 DASH 视频轨与音频轨。

    Returns:
        (video_stream, audio_stream) — 各含 url / bandwidth / codec 等字段；
        若响应不含 DASH 则返回 (None, None)。
    """
    dash = data.get("data", {}).get("dash", {})
    if not dash:
        return None, None

    videos = dash.get("video", [])
    audios = dash.get("audio", [])

    # 按带宽选最高质量（B 站带宽与清晰度正相关）
    video = max(videos, key=lambda v: v.get("bandwidth", 0)) if videos else None
    audio = max(audios, key=lambda a: a.get("bandwidth", 0)) if audios else None

    return video, audio


def _safe_filename(name: str) -> str:
    """清理文件名中的非法字符。"""
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "_")
    name = name.replace("\x00", "").strip().rstrip(".")
    if not name or name in (".", ".."):
        return "video"
    return name


def _content_length(resp) -> int:
    try:
        return max(0, int(resp.headers.get("content-length", 0)))
    except (TypeError, ValueError):
        return 0


def download_track(
    url: str,
    output_path: str,
    session,
    referer: str = "https://www.bilibili.com/",
    chunk_size: int = 1024 * 1024,
    logger=None,
) -> bool:
    """下载单条轨道到本地文件，带进度显示。"""
    headers = {
        "User-Agent": session.headers.get("User-Agent", ""),
        "Referer": referer,
        "Origin": "https://www.bilibili.com",
    }
    resp = session.get(url, headers=headers, stream=True, timeout=30)
    try:
        resp.raise_for_status()

        total = _content_length(resp)
        downloaded = 0
        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=chunk_size):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total and logger:
                        pct = downloaded / total * 100
                        logger.info(
                            f"  下载中 {pct:.1f}% "
                            f"({downloaded / 1024 / 1024:.1f}MB/{total / 1024 / 1024:.1f}MB)"
                        )
        return True
    finally:
        close = getattr(resp, "close", None)
        if callable(close):
            close()


def merge_tracks(video_path: str, audio_path: str, output_path: str, logger=None) -> bool:
    """用 ffmpeg 合并视频轨与音频轨为 mp4。"""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        if logger:
            logger.error("未找到 ffmpeg，无法合并 DASH 流。请安装 ffmpeg 后重试。")
        return False

    cmd = [
        ffmpeg,
        "-i", video_path,
        "-i", audio_path,
        "-c", "copy",
        "-y", output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if logger:
            logger.error(f"ffmpeg 合并失败: {result.stderr[:200]}")
        return False

    # 清理分轨临时文件
    for p in (video_path, audio_path):
        try:
            os.unlink(p)
        except OSError:
            pass
    return True


def download_dash(
    data: Dict[str, Any],
    title: str,
    output_dir: str,
    session,
    logger=None,
) -> Optional[str]:
    """完整 DASH 下载流程：解析 → 分轨下载 → 合并 → 返回最终路径。"""
    video, audio = parse_dash_streams(data)
    if not video or not audio:
        if logger:
            logger.warning("响应不含 DASH 流，回退到 durl 模式")
        return None

    name = _safe_filename(title)
    video_path = os.path.join(output_dir, f"{name}.video.m4s")
    audio_path = os.path.join(output_dir, f"{name}.audio.m4s")
    output_path = os.path.join(output_dir, f"{name}.mp4")

    if logger:
        logger.info(f"DASH 视频轨: {video.get('width')}x{video.get('height')} "
                     f"带宽 {video.get('bandwidth', 0) // 1000}kbps")
        logger.info(f"DASH 音频轨: 带宽 {audio.get('bandwidth', 0) // 1000}kbps")

    video_url = video.get("baseUrl") or video.get("base_url") or ""
    audio_url = audio.get("baseUrl") or audio.get("base_url") or ""
    if not video_url or not audio_url:
        if logger:
            logger.warning("DASH 流缺少 baseUrl，回退到 durl 模式")
        return None

    download_track(video_url, video_path, session, logger=logger)
    download_track(audio_url, audio_path, session, logger=logger)

    if merge_tracks(video_path, audio_path, output_path, logger=logger):
        if logger:
            logger.info(f"✅ 合并完成: {output_path}")
        return output_path
    return None
