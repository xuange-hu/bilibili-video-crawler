# bilibili-video-crawler


[![CI](https://github.com/xuange-hu/bilibili-video-crawler/actions/workflows/ci.yml/badge.svg)](https://github.com/xuange-hu/bilibili-video-crawler/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-3776AB)](https://www.python.org)
[![Tests](https://img.shields.io/badge/tests-96%20passed-brightgreen)](tests/)

> B 站视频下载工具：信息获取、DASH 高清下载、断点续传、搜索、批量处理。  
> 仅供学习与研究，请遵守平台协议与著作权。详见 [SECURITY.md](SECURITY.md) 与 [NOTICE.md](NOTICE.md)。

---

## 功能清单

| 功能 | 状态 | 说明 |
|---|---|---|
| 视频信息获取 | ✅ | 标题、UP主、播放量、点赞、硬币、收藏、分享、时长、简介 |
| DASH 高清下载 | ✅ | 视频轨 + 音频轨分离下载，ffmpeg 自动合并为 mp4 |
| 断点续传 | ✅ | HTTP Range + 本地 .part/.meta 持久化，中断后自动续传 |
| 搜索视频 | ✅ | 关键词搜索，支持分页，返回标题/UP主/播放量/弹幕 |
| 批量下载 | ✅ | 从文件读取 BV 号列表，自动逐个下载并汇总结果 |
| WBI 签名 | ✅ | 完整 mixin key 计算与 SHA-256 参数签名 |
| 反爬应对 | ✅ | 随机 UA、请求延迟、退避重试、403/404/429 专项处理 |
| 数据持久化 | ✅ | SQLite 存储视频信息与下载记录 |
| CLI | ✅ | 单视频 / 批量 / 搜索 / 配置初始化 |
| 测试 | ✅ | **100 passed, 1 skipped**，覆盖核心逻辑与边界分支 |

## 快速开始

```bash
pip install -r requirements.txt
cp config.example.json config.json   # 可选：填入登录态 Cookie

# 获取视频信息
python main.py --bvid BV1oN411N7Jt

# 下载视频（DASH 优先，自动合并）
python main.py --bvid BV1oN411N7Jt --download

# 批量下载
python main.py --batch video_list.txt --download

# 搜索视频
python main.py --search "Python教程"

# 指定输出目录
python main.py --bvid BV1oN411N7Jt --download --output ./my_videos
```

## 文档

- [USAGE_GUIDE.md](USAGE_GUIDE.md) — 详细使用指南
- [SECURITY.md](SECURITY.md) — 安全与合规边界
- [NOTICE.md](NOTICE.md) — 免责声明
- [CHANGELOG.md](CHANGELOG.md) — 版本历史

## 合规提醒

本项目**不提供**对付费、大会员专属或 DRM 保护内容的破解能力，也不鼓励此类用途。
使用即表示你已阅读并理解上述声明。下载内容的合法性与著作权风险由使用者自行承担。

## 测试

```bash
pytest tests -q
```

96 passed, 1 skipped（skip 为本地 config.json 未生成时的正常跳过）。