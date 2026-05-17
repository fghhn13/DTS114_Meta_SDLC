# Survey Feedback SDLC — AI 元软件开发引擎

以 **`FGHN_AI_Meta_Dev.ipynb`** 为主入口，演示从自然语言需求到可部署双门户反馈系统的 SDLC 流水线：环境自检 → 需求与施工图（Inception）→ 脚手架注入（Construction）→ Docker 运维（Operation）。

## 快速开始

```powershell
cd F:\learning\TC_2026\DTS114\lab\Survey_Feedback_SDLC

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# 编辑 .env：填入 APIFREE_API_KEY 或 OPENAI_API_KEY 等（见 llm_builder/README.md）
```

在 Cursor / Jupyter 中打开 **`FGHN_AI_Meta_Dev.ipynb`**，从第一格起**顺序执行**（含 `ensure_repo_llm_builder()` 的格子，避免内核缓存旧版 `llm_builder`）。

## 推荐运行顺序

1. **环境**：`python dev_toolbox.py reset` → `python dev_toolbox.py check`
2. **API**：Notebook 中检测 `llm_builder.api_hub` 是否已配置
3. **Inception**：生成 `result/<时间戳>/config.json`、复制 `FeedbackPortal_Skeleton` 副本、写入 `draft_llm.md`
4. **Construction**：`python -m llm_builder.runner --config result/<时间戳>/config.json`
5. **运行站点**（必须在副本目录内）：

```powershell
cd result\<时间戳>\FeedbackPortal_Skeleton
docker compose build
docker compose up
```

若在 `result/<时间戳>/` 根目录执行 `docker compose` 会报错：`no configuration file provided: not found`。

更完整的数据流见根目录 [FGHN_AI_Meta_Dev_架构与数据流.md](FGHN_AI_Meta_Dev_架构与数据流.md) 与 [docs/meta-dev-architecture.md](docs/meta-dev-architecture.md)。

## 子项目索引

| 目录 | 角色 | Notebook 是否直接依赖 |
|------|------|------------------------|
| `FGHN_AI_Meta_Dev.ipynb` | SDLC 演示编排 | 入口 |
| `llm_builder/` | 需求上下文 → `config.json` → HTML/Python/JS/Docker/图像注入 | 是 |
| `FeedbackPortal_Skeleton/` | 带 LLM 插槽的 Flask 脚手架（源树；Phase 1 reset 对象） | 是 |
| `FeedbackPortal_Lite/` | 单文件扁平原型（Skeleton 文档对照） | 否（文档引用） |
| `FeedbackPortal/` | 分层完整版 + pytest | 否（扩展/对照） |
| `docs/` | 课程说明、插槽契约、架构副本 | 人工阅读 |
| `scripts/` | Docker 回滚、Skeleton 外部冒烟（`test_app_external.py`，默认端口 5010） | 可选 |
| `fixtures/ci_smoke/` | CI 所用 `config.example.json` + runner 说明 | CI 参考 |
| `result/` | 每轮构建产物（`config.json` + 已注入脚手架副本） | 运行时生成，不提交 |

## 校验命令

```powershell
python test_llm_env.py
python dev_toolbox.py check
python verify_result_injection.py
python verify_result_injection.py --dir result/<时间戳>
python scripts/test_app_external.py --skip-http
```

## 各子目录依赖安装

| 目录 | 安装命令 |
|------|----------|
| 仓库根（Notebook / llm_builder） | `pip install -r requirements.txt` |
| `FeedbackPortal/` | `pip install -e ".[dev]"` |
| `FeedbackPortal_Skeleton/` / `FeedbackPortal_Lite/` | `pip install -r requirements.txt` |

CI（`.github/workflows/main.yml`）仅覆盖元开发链路：`flake8 llm_builder`、`dev_toolbox check`、`test_builder`、示例 config 注入与 `verify_result_injection`。

## 命令行等价入口

```powershell
python -m llm_builder.planner --output-dir result/my_run
python -m llm_builder.runner --config result/my_run/config.json
```

## 注意事项

- 勿将 `.env`、`result/` 下历史运行、`llm_builder/config.json` 提交到 git。
- 修改 `llm_builder` 源码后，在 Notebook 中调用 `ensure_repo_llm_builder()` 或重启内核。
- 站点文案与 Banner 来自 **`config.json` 各 step** 与 `RequirementContext` 编译结果；`draft_llm.md` 仅供人工对照，不会自动写入 HTML。
