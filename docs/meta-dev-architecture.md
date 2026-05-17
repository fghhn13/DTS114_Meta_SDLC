# FGHN_AI_Meta_Dev.ipynb — 架构说明与运行数据流

本文档围绕根目录 Notebook **`FGHN_AI_Meta_Dev.ipynb`**，说明其在仓库中的定位、依赖模块、一次完整运行的数据流，以及 **LLM 输出与最终站点内容** 的边界。

---

## 1. 文档与入口

| 项目 | 说明 |
|------|------|
| Notebook | `FGHN_AI_Meta_Dev.ipynb` |
| 工作目录约定 | 首格通过 `dev_toolbox.py` 定位仓库根 `Survey_Feedback_SDLC`，并 `os.chdir(ROOT)` |
| 设计角色 | 编排演示：不重写业务逻辑，只调用 `dev_toolbox`、`llm_builder`、子进程 `runner` |

---

## 2. 分层架构（逻辑视图）

```mermaid
flowchart TB
  subgraph nb["FGHN_AI_Meta_Dev.ipynb"]
    P1[Phase 1 环境重置与插槽检查]
    P2[Phase 2 Inception: ctx + LLM 草案 + compile]
    P3[Phase 3 Construction: runner 注入]
    P4[Phase 4 Operation: README / Docker 提示]
  end

  subgraph tools["仓库脚本 / 包"]
    DT[dev_toolbox.py]
    AH[llm_builder.api_hub]
    PL[llm_builder.planner]
    RN[llm_builder.runner]
  end

  subgraph artifacts["本轮产物 result/时间戳/"]
    CFG[config.json]
    SK[FeedbackPortal_Skeleton 副本]
    DRAFT[draft_llm.md 审计用]
  end

  P1 --> DT
  P2 --> AH
  P2 --> PL
  P2 --> CFG
  P2 --> SK
  P2 --> DRAFT
  P3 --> RN
  RN --> SK
  CFG --> RN
```

- **源脚手架**：仓库根下的 `FeedbackPortal_Skeleton/`（Phase 1 `reset` 清理的是这份）。
- **结果脚手架**：`result/<YYYYMMDD_HHMMSS>/FeedbackPortal_Skeleton/`（Phase 2 复制 + Phase 3 注入的对象）。

---

## 3. Notebook 阶段与模块对应关系

| Notebook 章节 | 主要动作 | 调用的仓库能力 |
|----------------|----------|----------------|
| 1. 环境自检 | `chdir` 到根；`reset`；`check` | `dev_toolbox.py` |
| LLM 配置探测 | 打印是否配置 Chat/Image | `llm_builder.api_hub`（读 `.env`） |
| 2. Inception | 构造 `RequirementContext`；可选 `planner_natural_language` / `call_llm_mock`；`compile_context_to_config`；复制脚手架；写 `config.json` | `planner` + `api_hub` |
| 3. Construction | `python -m llm_builder.runner --config ...` | `runner` → `html_modifier` / `python_modifier` / `js_modifier` / `image_generator` / `docker_generator` |
| 4. Operation | 展示副本内 README、Banner 路径 | 只读 `result/.../FeedbackPortal_Skeleton/` |

---

## 4. 运行数据流（推荐顺序）

### 4.1 顺序说明

1. **定位根目录**：执行含 `find_repo_root()` 的代码格，得到 `ROOT`。
2. **重置源树**：`python dev_toolbox.py reset` — 清理源 `FeedbackPortal_Skeleton` 相关产物、`llm_builder/config.json` 等（详见脚本）。
3. **插槽体检**：`python dev_toolbox.py check` — 确认 HTML / Python / JS 插槽边界存在。
4. **（可选）API 配置**：读取 `api_hub.get_api_config()`，用于后续是否走真实 Chat。
5. **Inception 一格**：生成时间戳目录 `ROOT/result/<RUN_TS>/` → 复制 `FeedbackPortal_Skeleton` → 调用 LLM 写 **`draft_llm.md`**（审计）→ **`compile_context_to_config`** 写 **`config.json`**（`target_root` 指向同目录下副本）。
6. **（可选）预览 JSON**：读取 `ARTIFACT_DIR/config.json`。
7. **Construction**：对 **`ARTIFACT_DIR/config.json`** 调用 `runner`；**仅修改副本**。
8. **展示与运维**：Banner、README 路径均指向 **`ARTIFACT_DIR/FeedbackPortal_Skeleton/`**。

### 4.2 数据流示意

```mermaid
sequenceDiagram
  participant NB as Notebook
  participant API as api_hub Chat
  participant CMP as compile_context_to_config
  participant CFG as config.json
  participant RN as runner
  participant SK as Skeleton副本

  NB->>API: planner_natural_language draft（可选）
  API-->>NB: draft_md（Markdown，仅展示/落盘 draft_llm.md）
  NB->>CMP: ctx → blueprint 字典
  CMP-->>CFG: steps: html/python/js/image/docker
  NB->>SK: shutil.copytree 源脚手架
  NB->>CFG: write ARTIFACT_DIR/config.json
  NB->>RN: subprocess runner --config ...
  RN->>SK: 按 slot 注入 + 生图 + docker 文件
```

---

## 5. 产物目录结构（每轮 `RUN_TS`）

```
result/<RUN_TS>/
├── config.json                 # runner 唯一「施工图」输入
├── draft_llm.md                # LLM 草案存档（不参与注入）
└── FeedbackPortal_Skeleton/    # 可部署副本（注入目标）
    ├── templates/...
    ├── app.py
    ├── static/...
    ├── Dockerfile
    └── docker-compose.yml
```

部署与调试应 **`cd` 到上述副本目录**，避免与仓库根下「已 reset 的源脚手架」混淆。

---

## 6. LLM 与「站点真实内容」的边界（重要）

| 数据 | 是否进入 `config.json` / 站点 |
|------|------------------------------|
| `RequirementContext` 各字段 | 是，经 `compile_context_to_config` 写入各 step |
| `planner_natural_language` 返回的 **Markdown 草案** | **否**；仅打印并写入 `draft_llm.md`，**不**参与 `compile` |
| **Images API** | 是，`runner` 的 image 步使用 config 中的 `image_prompt`（来自 `ctx.banner_image_prompt`） |

若希望 **Chat 生成的文案** 出现在页面上，需要在工程上增加一步：例如让模型输出结构化 JSON 并解析进 `ctx`，或生成各 slot 的 `content` 再并入 blueprint；当前 Notebook **未实现**该桥接。

---

## 7. 辅助脚本（根目录）

| 脚本 | 作用 |
|------|------|
| `test_llm_env.py` | 探测 `.env` 与 Chat API 是否连通 |
| `verify_result_injection.py` | 比对 `config.json` 与 `target_root` 下已注入文件是否一致；提示 `draft_llm.md` 与注入链路关系 |

示例：

```bash
python verify_result_injection.py
python verify_result_injection.py --dir result/20260515_093611
```

---

## 8. 小结

- Notebook 是 **编排层**：把 SDLC 演示串起来，**不**承载脚手架注入算法。
- **确定性编译**（`compile_context_to_config`）是站点文案与标签的「真源」；**LLM 草案**是并行的人类可读说明，默认 **不** 自动合并进 HTML。
- **物理隔离**：注入只发生在 `result/<时间戳>/FeedbackPortal_Skeleton/`，源脚手架保持可重复 `reset` 的基线状态。

如需扩展为「草案驱动站点」，建议在 `llm_builder` 内增加明确的解析/合并模块，并在本文档中追加一节「草案 → blueprint 映射规则」。
