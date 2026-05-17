# FeedbackPortal 项目结构说明

本文档描述仓库内 **`FeedbackPortal/`** 子项目的目录布局与职责划分。该子项目为双门户业务反馈收集系统（Flask + SQLite + 管理端统计图表），与 [`FeedbackPortal_Skeleton/`](../FeedbackPortal_Skeleton/)（LLM 注入脚手架）及 [`FeedbackPortal_Lite/`](../FeedbackPortal_Lite/)（扁平原型）相互独立。

更细的分层与请求流见子项目内 [`FeedbackPortal/docs/architecture.md`](../FeedbackPortal/docs/architecture.md)；运行方式见 [`FeedbackPortal/README.md`](../FeedbackPortal/README.md)。

## 目录树（概要）

```
FeedbackPortal/
├── app/                          # 应用入口（仅启动与导出 Flask app）
│   ├── __init__.py
│   ├── __main__.py               # python -m app
│   └── main.py                   # create_app()、app 实例、本地 run
├── src/
│   └── feedback_portal/          # 可编辑安装的主 Python 包
│       ├── __init__.py
│       ├── extensions.py         # Flask-SQLAlchemy db 单例
│       ├── factory.py            # create_app：配置、蓝图、CORS、建表
│       ├── api/                  # HTTP 层（Blueprint）
│       │   ├── public_pages.py   # 门户页面与 /feedback 门禁
│       │   ├── api_public.py     # POST /api/profile、/api/feedback
│       │   └── api_admin.py      # GET /api/admin/stats（Bearer）
│       ├── service/              # 业务逻辑
│       │   ├── profile_service.py
│       │   ├── feedback_service.py
│       │   └── stats_service.py
│       └── repository/           # 数据访问与 ORM 模型
│           ├── models.py
│           ├── profile_repository.py
│           └── feedback_repository.py
├── configs/                      # 配置（环境变量、默认 SQLite 路径等）
│   ├── __init__.py
│   └── settings.py
├── pkg/                          # 与框架无关的公共常量
│   ├── __init__.py
│   └── constants.py
├── templates/                    # Jinja2 模板（门户页、管理页）
├── static/                       # 静态资源（含 admin Chart.js 脚本）
│   └── js/admin/...
├── scripts/                      # 本地运行、Docker、冒烟、lint
├── tests/                        # pytest 集成 / E2E
├── deploy/                       # 容器化（Dockerfile、compose）
├── docs/                         # 子项目内架构说明
│   └── architecture.md
├── instance/                     # 运行时 SQLite（通常不入库或仅空目录）
├── pyproject.toml                # 包元数据与可编辑安装（pip install -e .）
├── requirements.txt              # Docker / 最小运行时依赖
├── .env.example                  # 环境变量示例
├── .dockerignore
└── README.md
```

说明：`feedback_portal.egg-info/`、`.pytest_cache/`、`.venv/` 等为本地或构建生成物，一般不必手工维护；若使用 Git，建议在 `.gitignore` 中忽略。

## 各顶层目录职责

| 路径 | 职责 |
|------|------|
| `app/` | 程序入口：组装好的 `app` 对象与 `python -m app` 启动逻辑，不包含业务规则。 |
| `src/feedback_portal/` | 核心实现：工厂、API 蓝图、业务服务、仓储与模型。 |
| `configs/` | `Config` 类与 `PROJECT_ROOT`；数据库 URI、密钥、管理令牌等。 |
| `pkg/` | 可被其他代码复用的常量（如统计图表标签），不依赖 Flask 请求对象。 |
| `templates/`、`static/` | 前端页面与资源；工厂中按项目根解析绝对路径。 |
| `scripts/` | 开发辅助：`run-dev`、`docker-up`、`smoke_test`、`lint` 等。 |
| `tests/` | `pytest` 用例（例如 API 全链路冒烟）。 |
| `deploy/` | 镜像构建与 `docker compose`（构建上下文为 `FeedbackPortal` 根目录）。 |

## 依赖与运行关系

- 在 **`FeedbackPortal`** 根目录执行 **`pip install -e .`**（开发可 **`pip install -e ".[dev]"`**），以便解析包名 `feedback_portal`、`configs`、`pkg`。
- 本地启动常用：**`python -m app`**，或 **`flask --app app.main:app run`**。
- Docker：在子项目根执行 **`docker compose -f deploy/docker-compose.yml up --build`**；镜像内工作目录为 `/srv`，与源码目录名 `app/` 区分。

## 与仓库其他部分的关系

| 路径 | 说明 |
|------|------|
| `App/`（已移除） | 迁移前历史示例脚手架；现由 Skeleton + `FeedbackPortal` 承担对应角色。 |
| 本文件 `docs/feedback-portal-structure.md` | 站在**仓库根**视角说明 `FeedbackPortal` 结构，便于课程或协作时快速定位。 |

## 同仓库内的 Lite / Skeleton / llm_builder

| 路径 | 说明 |
|------|------|
| [`FeedbackPortal_Lite/`](../FeedbackPortal_Lite/) | 单文件版极简脚手架（无分层包）。 |
| [`FeedbackPortal_Skeleton/`](../FeedbackPortal_Skeleton/) | 由 Lite 复制并加入 **LLM 插槽** 的模板仓库，供自动化注入业务文案与常量。 |
| [`llm_builder/`](../llm_builder/) | 按 JSON 配置调用注入器；见 [`llm_builder/README.md`](../llm_builder/README.md)。 |
