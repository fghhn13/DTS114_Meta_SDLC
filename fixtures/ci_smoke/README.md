# CI smoke fixture

GitHub Actions（[`.github/workflows/main.yml`](../.github/workflows/main.yml)）使用：

1. `llm_builder/config.example.json` — 施工图示例（`target_root` 指向 `FeedbackPortal_Skeleton`）
2. `python -m llm_builder.runner --config llm_builder/config.example.json` — 将示例内容注入源脚手架
3. `python verify_result_injection.py --config llm_builder/config.example.json` — 离线校验 config 与磁盘一致

无需在本目录提交额外副本；CI 在临时 checkout 上执行 runner 即可。
