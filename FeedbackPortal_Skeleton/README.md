# FeedbackPortal_Skeleton

由 [`FeedbackPortal_Lite`](../FeedbackPortal_Lite/) 复制并改造为 **带 LLM 注入插槽** 的极简脚手架：路由与 API 形态不变，业务文案与常量通过 [`llm_builder`](../llm_builder/) 按 JSON 配置写入插槽。

## 与 Lite 的差异

- 模板与 `app.py`、`static/js/admin/charts/chart-kit.js` 内含 `<!-- LLM_SLOT:... -->`、`# [LLM_SLOT:...]`、`/* LLM_SLOT:... */` 等占位边界，**勿手动删除边界行**，否则注入器无法定位。
- 已删除仅说明性的 `static/img/banners/README.txt`（横幅仍使用 `static/img/banners/feedback-banner.svg`）。

## 插槽一览

| Slot | 文件 | 说明 |
|------|------|------|
| `PORTAL_HOME_COPY` | `templates/public_home.html` | 首页标题与引导语（HTML 片段） |
| `FEEDBACK_PAGE_HEADER` | `templates/public_feedback.html` | 反馈页标题与说明 |
| `LABELS_BLOCK` | `app.py` | `LABELS_RADIO_A` / `LABELS_RADIO_B` / `LABELS_MULTI` 三行赋值 |
| `CHART_FALLBACK_STRINGS` | `static/js/admin/charts/chart-kit.js` | `safeBlock` 三行 fallback 字面量 |

## 使用 llm_builder 注入

在仓库根目录：

```powershell
python llm_builder/runner.py --config llm_builder/config.example.json
```

或复制 `config.example.json` 为自有配置后修改 `target_root` 与 `steps`。

## 启动应用

与 Lite 相同：见同目录 `docker-compose.yml`、`.env.example`，或 `pip install -r requirements.txt` 后 `python app.py`。
