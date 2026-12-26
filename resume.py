"""断点续传下载器：HTTP Range + 本地进度持久化

支持：
- 从上次中断位置继续下载（HTTP Range 请求）
- 本地进度文件（.part 后缀 + .meta 元数据）
- 下载完成后原子重命名为最终文件
- 进度显示与速度估算
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional


def _content_length(resp) -> int:
    try:
        return max(0, int(resp.headers.get("content-length", 0)))
    except (TypeError, ValueError):
        return 0


def _close(resp) -> None:
    close = getattr(resp, "close", None)
    if callable(close):
        close()


class ResumeDownloader:
    """带断点续传的文件下载器"""

    def __init__(self, session, logger=None):
        self.session = session
        self.logger = logger

    def download(
        self,
        url: str,
        output_path: str,
        referer: str = "https://www.bilibili.com/",
        chunk_size: int = 1024 * 1024,
    ) -> bool:
        """下载文件，支持断点续传。

        若 output_path 已存在且完整（有 .meta 记录大小匹配），直接跳过。
        若存在 .part 临时文件，从上次位置继续。
        """
        final = Path(output_path)
        part = final.with_suffix(final.suffix + ".part")
        meta = final.with_suffix(final.suffix + ".meta")

        # 已完成
        if final.exists() and meta.exists():
            try:
                m = json.loads(meta.read_text(encoding="utf-8"))
                if m.get("size") == final.stat().st_size:
                    if self.logger:
                        self.logger.info(f"文件已存在且完整，跳过: {final}")
                    return True
            except (json.JSONDecodeError, OSError):
                pass

        # 读取已有进度
        downloaded = part.stat().st_size if part.exists() else 0
        headers = {
            "User-Agent": self.session.headers.get("User-Agent", ""),
            "Referer": referer,
            "Origin": "https://www.bilibili.com",
        }
        if downloaded:
            headers["Range"] = f"bytes={downloaded}-"
            if self.logger:
                self.logger.info(f"断点续传: 从 {downloaded / 1024 / 1024:.1f}MB 处继续")

        resp = self.session.get(url, headers=headers, stream=True, timeout=30)
        if downloaded and resp.status_code == 416:
            # .part 已不小于远端文件（或 Range 失效）：丢掉重下，而不是抛错卡死
            _close(resp)
            try:
                part.unlink()
            except OSError:
                pass
            downloaded = 0
            headers.pop("Range", None)
            if self.logger:
                self.logger.warning("断点文件与远端不一致(416)，从头重新下载")
            resp = self.session.get(url, headers=headers, stream=True, timeout=30)

        try:
            resp.raise_for_status()

            # 服务器不支持 Range 时从头下载
            if downloaded and resp.status_code != 206:
                downloaded = 0
                if self.logger:
                    self.logger.warning("服务器不支持断点续传，重新下载")

            total = _content_length(resp) + downloaded
            mode = "ab" if downloaded else "wb"
            start = time.monotonic()

            with open(part, mode) as f:
                for chunk in resp.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if self.logger and total:
                            pct = downloaded / total * 100
                            elapsed = time.monotonic() - start
                            speed = downloaded / elapsed / 1024 if elapsed > 0 else 0
                            self.logger.info(
                                f"  {pct:.1f}% "
                                f"({downloaded / 1024 / 1024:.1f}MB/{total / 1024 / 1024:.1f}MB) "
                                f"{speed:.0f}KB/s"
                            )
        finally:
            _close(resp)

        # 写入元数据并原子重命名
        meta.write_text(
            json.dumps({"size": downloaded, "url": url}, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(part, final)
        if self.logger:
            self.logger.info(f"✅ 下载完成: {final}")
        return True
