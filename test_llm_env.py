# -*- coding: utf-8 -*-
"""
快速检测仓库根目录 ``.env`` + 环境变量中的 LLM 配置能否连通（OpenAI 兼容 Chat）。

用法（在 ``Survey_Feedback_SDLC`` 仓库根目录下）::

    python test_llm_env.py

可选::

    python test_llm_env.py --timeout 30
"""
from __future__ import annotations

import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Test LLM API from .env / environment.")
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        metavar="SEC",
        help="HTTP timeout for chat request (default: 60)",
    )
    args = parser.parse_args()

    from llm_builder.api_hub import chat_completion, get_api_config, is_llm_configured, repo_root

    cfg = get_api_config()
    print(f"repo_root: {repo_root()}")
    print(f"base_url:  {cfg.llm_base_url}")
    print(f"model:     {cfg.llm_model}")
    print(f"key_tail:  {cfg.llm_key_tail()!r}")
    print(f"mock_only: {cfg.mock_llm_only}")

    if not is_llm_configured(cfg):
        print("\n[FAIL] LLM 未配置或 LLM_USE_MOCK_ONLY 已开启。", file=sys.stderr)
        return 2

    try:
        text = chat_completion(
            [{"role": "user", "content": "只回复一个词：pong"}],
            temperature=0,
            cfg=cfg,
            timeout_sec=args.timeout,
        )
    except RuntimeError as e:
        print(f"\n[FAIL] {e}", file=sys.stderr)
        return 1

    preview = text.replace("\n", " ")[:200]
    print(f"\n[OK] assistant: {preview!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
