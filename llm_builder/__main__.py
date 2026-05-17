# -*- coding: utf-8 -*-
"""
包入口 ``python -m llm_builder``：

- **默认**：调用 ``runner``（与原先一致，适合执行已生成的 ``config.json``）。
- **子命令** ``plan`` / ``planner``：转发到 ``planner`` 交互式施工图（参数见 ``python -m llm_builder.planner --help``）。

亦可直接运行子模块（推荐，语义最清晰）::

    python -m llm_builder.planner --output-dir result/my_run
"""

from __future__ import annotations

import sys


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] in ("planner", "plan"):
        from .planner import main as planner_main

        return planner_main(argv[1:])
    from .runner import main as runner_main

    return runner_main()


if __name__ == "__main__":
    raise SystemExit(main())
