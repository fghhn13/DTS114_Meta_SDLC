# FeedbackPortal_Lite

双门户业务反馈收集系统的**极简脚手架**版本：与完整版 [`FeedbackPortal`](../FeedbackPortal/) 业务行为一致，但去掉蓝图、Service、Repository、工厂与可编辑包结构，便于阅读、教学或由 LLM 在小上下文中改写。

技术栈：Flask 3、Flask-SQLAlchemy（SQLite）、Flask-CORS、Bootstrap 5 与 Chart.js（管理页脚本在 `static/js/admin/`）。

## 目录结构

| 路径 | 说明 |
|------|------|
| `app.py` | 应用入口：路由、API、校验、统计聚合（含与旧版对应的中文注释） |
| `models.py` | SQLAlchemy `db` 与 `Profile`、`Feedback` 模型 |
| `config.py` | 环境变量与默认数据库路径（模块级大写变量，`app.config.from_object('config')`） |
| `templates/` | 门户首页、反馈页、管理看板 HTML |
| `static/js/admin/` | 管理端图表脚本（`charts/` 与 `admin-dashboard.js`） |
| `static/img/banners/` | 反馈页顶部横幅（默认 `feedback-banner.svg`；可换同名或改模板引用） |
| `requirements.txt` | 运行时依赖 |
| `Dockerfile` / `docker-compose.yml` | 容器构建与编排 |

数据库文件默认位于项目根下 **`instance/feedback.db`**（首次运行自动创建目录）。

## 一键启动（Docker）

在**本目录**执行：

```powershell
cd F:\learning\TC_2026\DTS114\lab\blueeprint_web\FeedbackPortal_Lite
copy .env.example .env
# 编辑 .env：至少修改 SECRET_KEY、ADMIN_TOKEN（务必仅使用 ASCII，勿在令牌中使用中文）
docker compose up --build
```

后台常驻可改用：`docker compose up -d --build`。

浏览器：

- 前台：<http://127.0.0.1:5010/>（若修改了 `FEEDBACK_HOST_PORT` 则替换端口）
- 反馈页：<http://127.0.0.1:5010/feedback>（横幅图见下）
- 管理看板：<http://127.0.0.1:5010/internal/admin>

**Compose 挂载说明**（见 `docker-compose.yml`）：

| 宿主路径 | 容器路径 | 作用 |
|----------|----------|------|
| `./instance` | `/app/instance` | SQLite 持久化，与 `config.py` 默认库路径一致 |
| `./static/img/banners` | `/app/static/img/banners` | 反馈页横幅目录；**仅更换横幅**时把新图放到该目录即可，一般**不必**再执行 `docker compose up --build`，重启容器或刷新页面即可（若浏览器强缓存可 Ctrl+F5） |

修改 `templates/`、`app.py`、`models.py` 等仍须 **`docker compose up --build`** 重新构建镜像。

## 本地开发（无 Docker）

```powershell
cd F:\learning\TC_2026\DTS114\lab\blueeprint_web\FeedbackPortal_Lite
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:ADMIN_TOKEN="change-me-admin"
python app.py
```

默认 **debug**、监听 `0.0.0.0:5010`。生产环境请改用 `flask`/`gunicorn` 等并关闭 debug。

也可使用：

```powershell
flask --app app run --host 127.0.0.1 --port 5010 --debug
```

## 环境变量

| 变量 | 说明 |
|------|------|
| `SECRET_KEY` | Flask 会话密钥 |
| `DATABASE_URL` | 可选；未设置时使用 `instance/feedback.db` |
| `ADMIN_TOKEN` | 管理接口 `GET /api/admin/stats` 的 Bearer 令牌（须 ASCII） |

## 主要 HTTP 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 个人信息表单 |
| GET | `/feedback` | 反馈问卷（需先 `POST /api/profile` 写入 session） |
| GET | `/internal/admin` | 管理看板页面 |
| POST | `/api/profile` | JSON：`full_name`，`phone` / `email` 至少一项 |
| POST | `/api/feedback` | JSON：`radio_a`、`radio_b`、`multiselect`、`text` |
| GET | `/api/admin/stats` | Header：`Authorization: Bearer <ADMIN_TOKEN>` |

未携带正确 Token 访问 `/api/admin/stats` 返回 **401**。

## 与 `FeedbackPortal` 的关系

`FeedbackPortal_Lite` 为平行目录，不依赖 `FeedbackPortal` 的包名或 `pip install -e .`。功能对齐、代码形态更扁；若需要分层架构、脚本与 pytest，请使用完整版 `FeedbackPortal`。
