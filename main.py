"""B站视频爬虫 CLI 入口

支持：
- 单视频信息 / 下载
- 批量下载（从文件读取 BV 号列表）
- 搜索视频
- DASH 高清下载与断点续传
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from crawler import BilibiliCrawler
from config import Config


def main() -> int:
    parser = argparse.ArgumentParser(
        description="B站视频爬虫 — 信息获取 / 下载 / 搜索 / 批量",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --bvid BV1oN411N7Jt              # 获取视频信息
  python main.py --bvid BV1oN411N7Jt --download    # 下载视频（DASH 优先）
  python main.py --batch list.txt --download       # 批量下载
  python main.py --search "Python教程"              # 搜索视频
  python main.py --bvid BV1oN411N7Jt --output ./v  # 指定输出目录
        """,
    )
    parser.add_argument("--bvid", type=str, help="视频 BV 号")
    parser.add_argument("--batch", type=str, help="BV 号列表文件（每行一个）")
    parser.add_argument("--download", action="store_true", help="下载视频")
    parser.add_argument("--search", type=str, help="搜索关键词")
    parser.add_argument("--page", type=int, default=1, help="搜索页码（默认 1）")
    parser.add_argument("--output", "-o", type=str, help="输出目录")
    parser.add_argument("--init-config", action="store_true", help="生成默认配置文件")
    args = parser.parse_args()

    if args.init_config:
        Config().save_default_config()
        print("✓ 已生成默认配置文件: config.json")
        return 0

    config = Config()
    crawler = BilibiliCrawler(config)

    # 搜索模式
    if args.search:
        results = crawler.search_videos(args.search, page=args.page)
        if not results:
            print("未找到结果")
            return 0
        print(f"\n搜索结果: {args.search}（第 {args.page} 页，共 {len(results)} 条）\n")
        for i, item in enumerate(results, 1):
            print(f"{i:2}. {item['title']}")
            print(f"    UP主: {item['author']}  播放: {item['play']}  弹幕: {item['danmaku']}")
            print(f"    BV号: {item['bvid']}  时长: {item['duration']}")
            print()
        return 0

    # 单视频
    if args.bvid:
        bvid = args.bvid.strip()
        output_dir = args.output or config.get("download_dir")
        info = crawler.get_video_info(bvid)
        if not info:
            print("✗ 获取视频信息失败")
            return 1
        print(f"\n📺 {info['title']}")
        print(f"  UP主: {info['up_name']}  播放: {info['views']}  点赞: {info['likes']}")
        print(f"  硬币: {info['coins']}  收藏: {info['favorites']}  分享: {info['shares']}")
        print(f"  时长: {info['duration']}秒  简介: {info['description'][:80]}...")
        if args.download:
            if crawler.download_video(bvid, output_dir):
                print("\n✓ 下载成功")
                return 0
            print("\n✗ 下载失败")
            return 1
        print("\n✓ 视频信息已保存到数据库")
        return 0

    # 批量
    if args.batch:
        if not Path(args.batch).exists():
            print(f"✗ 文件不存在: {args.batch}")
            return 1
        bv_list = Path(args.batch).read_text(encoding="utf-8").splitlines()
        output_dir = args.output or config.get("download_dir")
        print(f"\n批量处理 {len(bv_list)} 个视频\n")
        success, fail = crawler.batch_download(bv_list, output_dir)
        print(f"\n完成: 成功 {success}, 失败 {fail}")
        return 0 if fail == 0 else 1

    parser.print_help()
    print("\n错误: 必须指定 --bvid / --batch / --search")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n发生错误: {e}")
        sys.exit(1)
