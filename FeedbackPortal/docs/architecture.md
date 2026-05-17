# FeedbackPortal 目录与分层

本目录采用「入口 / 核心 / 配置 / 部署」分离，便于课程演示与后续扩展。

## 顶层布局

| 路径 | 说明 |
|------|------|
| `app/` | 程序入口：`main` 与 Flask `app` 实例导出，不含业务逻辑。 |
| `src/feedback_portal/` | 核心：`api`（HTTP）、`service`（业务）、`repository`（DAL + ORM 模型）。 |
| `configs/` | Flask 配置类与环境相关默认值（如 SQLite 路径基于项目根）。 |
| `pkg/` | 与框架无关的常量等，可被其他子项目引用。 |
| `templates/`、`static/` | 模板与静态资源（路径在工厂中按项目根解析）。 |
| `scripts/` | 本地运行、Docker、冒烟、lint 等脚本。 |
| `tests/` | 集成 / E2E（pytest）。 |
| `docs/` | 设计说明（本文件）。 |
| `deploy/` | `Dockerfile`、`docker-compose.yml` 等容器化文件。 |

## 请求流（简图）

```mermaid
flowchart LR
  Client[Browser_or_fetch]
  subgraph api [api_Blueprints]
    Pages[public_pages]
    PubAPI[api_public]
    AdmAPI[api_admin]
  end
  subgraph svc [service]
    ProfSvc[profile_service]
    FbSvc[feedback_service]
    StSvc[stats_service]
  end
  subgraph repo [repository]
    PR[ProfileRepository]
    FR[FeedbackRepository]
  end
  Client --> Pages
  Client --> PubAPI
  Client --> AdmAPI
  PubAPI --> ProfSvc
  PubAPI --> FbSvc
  AdmAPI --> StSvc
  ProfSvc --> PR
  FbSvc --> FR
  StSvc --> PR
  StSvc --> FR
```

## 运行与测试

- 本地：在项目根执行 `pip install -e .`，再 `python -m app` 或 `flask --app app.main:app run --host 127.0.0.1 --port 5010`。
- Docker：自 `FeedbackPortal` 根执行 `docker compose -f deploy/docker-compose.yml up --build`。
- 详细命令见根目录 [README.md](../README.md)。
