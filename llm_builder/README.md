# llm_builder

按 **JSON 配置文件** 将 LLM 产出的片段注入 [`FeedbackPortal_Skeleton`](../FeedbackPortal_Skeleton/) 等目录中的插槽（HTML / Python / JS），并支持 **Mock 生图** 与 **Docker/.env 生成**。

- **标准库为主**；图像 Mock 下载推荐安装 `requests`（见 [`requirements.txt`](requirements.txt)），未安装时自动降级 `urllib.request`。

## API 配置（仓库根 `.env`）

集中封装见 **[`api_hub.py`](api_hub.py)**：读取仓库根目录 `.env`（与进程环境变量合并，**环境变量优先**），提供 OpenAI **兼容**的 Chat 与生图 HTTP 调用。

- 复制根目录 [`.env.example`](../.env.example) 为 `.env`，填写密钥与中转 `OPENAI_BASE_URL`（若使用 APIFree 等网关，**必须**按其文档填写 Base URL，仅填官方 `https://api.openai.com/v1` 时第三方 Key 通常无效）。
- 常用变量：`APIFREE_API_KEY` 或 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`LLM_MODEL`；生图可设 `IMAGE_API_KEY` / `IMAGE_BASE_URL` / `IMAGE_MODEL`，未设则与 Chat 共用。
- 强制规划器走 Mock：``LLM_USE_MOCK_ONLY=1``。

`python -m llm_builder.planner` 在检测到 LLM 配置后，澄清与草案会优先调用真实 Chat；`runner` 的 `image` 步骤在检测到生图 Key 时会优先调用 ``/images/generations``，失败则回退占位图。

## 用法

### 1. 交互规划（推荐先做）

在仓库根目录 `Survey_Feedback_SDLC` 下启动 **BlueprintPlanner**，按 Mock 追问补全需求；草案阶段输入「确认」或 `ok` 后，会写出 `llm_builder/config.json`（与下方 runner 的 `--config` 对齐）。Windows 下若中文输入异常，可在 PowerShell 先执行 `chcp 65001` 或使用 UTF-8 终端。

```powershell
python -m llm_builder.planner
```

### 2. 按施工图注入脚手架

在仓库根目录 `Survey_Feedback_SDLC` 下（建议先 `pip install -r llm_builder/requirements.txt`）：

```powershell
python -m llm_builder.runner --config llm_builder/config.json
```

或使用示例配置（不经规划器）：

```powershell
python -m llm_builder.runner --config llm_builder/config.example.json
```

或：

```powershell
python -m llm_builder
```

（默认配置路径为 `llm_builder/config.example.json`，相对于**当前工作目录**。）

## 配置文件

- 示例：[`config.example.json`](config.example.json)
- 字段说明：
  - `target_root`：相对**配置文件所在目录**的路径，指向脚手架根（如 `../FeedbackPortal_Skeleton`）。
  - `project_name` / `default_port`：可选顶层默认值；`docker` 步骤可覆盖。
  - `steps`：数组；`modifier` 取值：
    - `html` / `python` / `js`：需 `path`、`slot`，及 `content` / `content_file` / `constants`（python）。
    - `image`：需 `save_path`（或 `path`），可选 `image_prompt`；写入二进制图片。
    - `docker`：需 `project_name`、`port`（可用顶层默认值）；在 `target_root` 写 `.env` 并改 `docker-compose.yml` 服务名与默认端口占位。

## 测试

```powershell
python llm_builder/test_builder.py
python llm_builder/test_builder.py --run-config-example
```

默认在**临时目录**复制 Skeleton 子集并注入 Mock；`--run-config-example` 会再对仓库内 `FeedbackPortal_Skeleton` 执行示例配置（与直接 runner 重复，仅供演示）。

### 与 `slot_runner` 的区别

- **Notebook / 生产注入**：使用 **`python -m llm_builder.runner`**（本目录 `runner.py`），支持 `html` / `python` / `js` / `image` / `docker` 全步骤。
- **`llm_builder/slot_runner/`**：仅 html/python 的教学/实验子集；`image` / `docker` 步骤尚未实现，勿与 full runner 混用。

### 无 API Key 验证规划器 + runner

1. 运行 `python -m llm_builder.planner`，按提示补全字段后在草案界面输入「确认」。
2. 确认已生成 `llm_builder/config.json` 后执行：`python -m llm_builder.runner --config llm_builder/config.json`（将直接修改仓库内 `FeedbackPortal_Skeleton`，慎用版本管理）。
