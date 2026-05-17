# 双门户业务反馈收集系统（Blueprint）

纯数据收集与统计展示，**不接入任何 LLM**。技术栈：Flask 3 + Flask-SQLAlchemy（SQLite）+ Bootstrap 5 + Chart.js（CDN）；后台图表逻辑拆分为 `static/js/admin/charts/` 下独立 ES 模块。

目录分层说明见 [docs/architecture.md](docs/architecture.md)。

## 一键启动（Docker）

```powershell
cd FeedbackPortal
copy .env.example .env
# 编辑 .env，至少修改 ADMIN_TOKEN 与 SECRET_KEY（**务必仅使用 ASCII 字符**，
# 勿在令牌里写中文；否则管理页 fetch 会因请求头编码限制失败）
docker compose -f deploy/docker-compose.yml up --build
```

浏览器：

- 前台门户：<http://127.0.0.1:5010/>（若修改了 `FEEDBACK_HOST_PORT` 则替换端口）
- 后台管理门户：<http://127.0.0.1:5010/internal/admin>

## 跑通完整链路（演示步骤）

1. 打开首页，填写姓名 +（手机或邮箱至少一项）→ 提交 → 自动进入 `/feedback`。
2. 完成四类题型后点击「提交反馈」→ 页面中部显示感谢提示，约 4 秒后自动返回首页填写信息；若需再次反馈，请重新填写个人信息。
3. 打开后台管理：<http://127.0.0.1:5010/internal/admin>，输入与 `.env` / compose 中一致的 **ADMIN_TOKEN**（若未自定义，默认与 `.env.example` 一致：`change-me-admin-token-ascii-only`；**须为纯 ASCII**，勿含中文，否则浏览器无法在请求头里发送），点击「加载统计数据」。
4. 应看到：单选 A 饼图、单选 B 柱状图、多选横向条形图、文本摘要列表。

未携带正确 Token 请求 `GET /api/admin/stats` 将返回 **401**。

**若管理页空白或按钮无反应**：请 **Ctrl+F5 强制刷新**；并确认浏览器能访问本站的 `/static/js/admin/...` 与 Chart.js CDN。当前实现已改为**按顺序加载经典脚本**（不依赖 `importmap` / ES Module），兼容性更好。

## 本地开发（无 Docker）

```powershell
cd FeedbackPortal
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
$env:ADMIN_TOKEN="local-test-token"
python -m app
```

也可使用 `flask --app app.main:app run --host 127.0.0.1 --port 5010`（需已 `pip install -e .`）。

默认监听 **<http://127.0.0.1:5010/>**（`python -m app` 为 debug 模式）。数据库文件：`instance/feedback.db`。

## 常用脚本（`scripts/`）

在 **`FeedbackPortal`** 根目录下执行（路径以本机为准）。**请先在该目录执行 `pip install -e .`**，以便解析 `feedback_portal`、`configs`、`pkg` 等包。

| 脚本 | 说明 |
|------|------|
| `scripts/run-dev.ps1` / `scripts/run-dev.sh` | 设置默认 `ADMIN_TOKEN`、`SECRET_KEY`（若未设置）后运行 `python -m app`。 |
| `scripts/docker-up.ps1` / `scripts/docker-up.sh` | 执行 `docker compose -f deploy/docker-compose.yml up --build`；PowerShell 可加 `-Detach` 后台运行。 |
| `scripts/smoke_test.py` | Flask `test_client` 冒烟（临时 SQLite）。可选 `--admin-token`；默认读环境变量 `ADMIN_TOKEN`。 |
| `scripts/lint.ps1` | 对 `app`、`configs`、`pkg`、`src/feedback_portal`、`tests` 等运行 `flake8`（需已 `pip install flake8`）。 |

**集成测试**：`pytest tests/`（需已 `pip install -e ".[dev]"` 或单独安装 `pytest`）。

示例：

```powershell
cd FeedbackPortal
pip install -e .
.\scripts\run-dev.ps1
# 另开终端
python scripts\smoke_test.py
```

## 主要 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/profile` | JSON：`full_name`, `phone`, `email`（后两者至少一项） |
| POST | `/api/feedback` | JSON：`radio_a`(0/1), `radio_b`(0–3), `multiselect`([]), `text` |
| GET | `/api/admin/stats` | Header：`Authorization: Bearer <ADMIN_TOKEN>` |

## 与仓库内 Skeleton / Lite 的关系

| 目录 | 说明 |
|------|------|
| [`FeedbackPortal_Skeleton/`](../FeedbackPortal_Skeleton/) | Notebook / `llm_builder` 注入用的带插槽脚手架 |
| [`FeedbackPortal_Lite/`](../FeedbackPortal_Lite/) | 单文件扁平原型，便于对照阅读 |
| **`FeedbackPortal/`**（本目录） | 分层完整版 + pytest，与 Skeleton 业务对齐、结构不同 |

历史仓库曾含根目录 **`App/`** 示例脚手架；迁移后已由 Skeleton + 本目录取代，不再维护 `App/`。
