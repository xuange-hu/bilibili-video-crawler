# Changelog

本仓库遵循 [Keep a Changelog](https://keepachangelog.com/) 约定，版本号参考 [SemVer](https://semver.org/lang/zh-CN/)。

## [1.0.1] - 2026-12-26

### Security
- `requirements.txt` 升级到当前稳定版并移除未使用的依赖：
  `requests==2.31.0` → `2.34.2`（含 CVE-2024-35195、CVE-2024-47081 修复）、
  `httpx==0.25.2` → `0.29.0`；删除代码中从未引用的 `BeautifulSoup4`、`click`、`python-dotenv`。

### Fixed
- DASH 下载：响应在 `finally` 中关闭，避免连接泄漏；`content-length` 非法时不再崩溃；
  缺少 `baseUrl` 时回退 durl 模式而不是抛 KeyError；文件名清洗对空标题/`..`/结尾点号回退为 `video`。
- 断点续传：服务端返回 416（Range 不可满足）时删除过期 `.part` 从头重下，而不是抛错卡死；
  同样关闭响应并容错非法 `content-length`。
- 批量下载：空行不再让 `[i/total]` 编号错位；durl 路径复用安全文件名并校验 `cid` 缺失。

### Tests
- 新增 4 例：`_safe_filename` 边界、DASH 缺少 `baseUrl`、416 重下、非法 `content-length`。
- 测试总数 96 → **100 passed, 1 skipped**。

## [1.0.0] - 2026-12-05

### Added
- **DASH 高清下载**：`dash.py` 解析 playurl 的 DASH 结构，分轨下载视频/音频，ffmpeg 自动合并为 mp4。
- **断点续传**：`resume.py` 支持 HTTP Range 请求、.part/.meta 进度持久化、原子重命名。
- **搜索视频**：`search.py` 支持关键词搜索与分页，返回标题/UP主/播放量/弹幕。
- **CLI 完善**：`main.py` 支持 `--search`、`--batch`、`--download`、`--output`、`--init-config`。

### Changed
- 版本号从 0.3.0 升至 1.0.0（功能完整度达到可用水平）。
- README 重写：功能清单表格、快速开始、96 测试徽章。

### Tests
- 新增 `test_dash.py`（5 例）、`test_resume.py`（4 例）、`test_search.py`（4 例）。
- 测试总数 83 → **96 passed, 1 skipped**。

## [0.3.0] - 2026-10-15

### Quality
- 新增静态类型门禁：`mypy.ini` + CI `typecheck` 作业（增量式接入，覆盖
  config / logger / database / wbi_sign，随 crawler.py 拆分推进再扩大）。
- `config.py`、`logger.py`、`database.py`、`wbi_sign.py` 补全类型注解。
- 修复 `wbi_sign.fetch_keys` 中 list/str 变量复用导致的类型冲突（改用独立匹配变量）。

### Fixed
- **配置文件损坏不再崩溃**：非法 JSON、或顶层不是 JSON 对象时回退默认配置
  （此前 `self.config.get` 会因非 dict 而崩溃）。
- **Logger 健壮性**：`log_dir` 缺失时回退 `./logs`（此前 `os.makedirs(None)` 崩溃）；
  `log_level` 非法回退 INFO；日志目录不可写时退化为仅控制台输出而不抛异常。

- **重试策略修正**：403 / 404 / Cookie 过期 / 无权限等**确定性**客户端错误，此前会落进通用
  `except Exception` 分支被重试满 `max_retries` 次（每次还 sleep 2~5 秒），既白白等待又会在
  已被封禁的状态下继续施压。现引入 `NonRetryableHTTPError`（立即失败）与
  `RetryableHTTPError`（429 / API -412 退避重试），两类错误得到区分对待。

### Tests
- 新增 `tests/test_config_robustness.py`（10 例）与 `tests/test_retry_policy.py`（9 例），
  后者通过统计 `max_retries=3` 下的实际请求次数锁定重试语义。测试总数 30 → 49。

## [0.2.0] - 2026-10-11

### Security
- 移除 `verify=False` 的 TLS 校验绕过，强制服务端证书校验。
- 新增 `SECURITY.md` 安全披露政策与 `NOTICE.md` 合规/版权声明。

### Quality
- 将裸 `except:` 收紧为具体异常类型，异常细节降级为调试日志。
- 新增网络层集成测试（`tests/test_network.py`，mock `requests.Session`）：
  覆盖 403 / 404 / 429 / API 限流(-412) / Cookie 过期(-401) / 非 JSON 响应 / 超时 / 断连等分支。
- CI 加入 `pytest` 冒烟 + 网络测试。

### Docs
- `README.md` 改写为中英双语，明确"仅供学习研究"的使用边界与法律责任。

## [0.1.0] - 早期版本
- 基础 B 站视频爬取能力：WBI 签名、配置加载、SQLite 记录、本地下载。
