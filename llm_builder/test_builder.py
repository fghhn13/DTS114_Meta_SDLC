# -*- coding: utf-8 -*-
"""
独立测试脚本：使用内置 Mock JSON 调用各 modifier，并可选跑一遍 runner 配置。

在仓库根目录执行::

    python llm_builder/test_builder.py
    python llm_builder/test_builder.py --config llm_builder/config.example.json
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import warnings
from pathlib import Path

# 保证可 import llm_builder.*
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from llm_builder.html_modifier import inject_html  # noqa: E402
from llm_builder.js_modifier import inject_js  # noqa: E402
from llm_builder.python_modifier import inject_python_constants  # noqa: E402
from llm_builder.runner import run_from_config  # noqa: E402

# ---------------------------------------------------------------------------
# Mock：大学图书馆意见系统（与 config.example.json 语义相近，用于临时目录单测）
# ---------------------------------------------------------------------------
MOCK = {
    "project_name": "大学图书馆意见系统",
    "portal_home_html": (
        '<h1 class="h3 mb-4 text-center">大学图书馆意见系统（Mock）</h1>\n'
        '<p class="text-muted small text-center mb-4">'
        "Mock：步骤 1/2 说明占位。</p>"
    ),
    "feedback_header_html": (
        '<h1 class="h3 mb-2">馆内反馈（Mock）</h1>\n'
        '<p class="text-muted small mb-4">Mock 副标题。</p>'
    ),
    "labels": {
        "LABELS_RADIO_A": ["是", "否"],
        "LABELS_RADIO_B": ["非常满意", "比较满意", "一般", "差"],
        "LABELS_MULTI": ["Mock-A", "Mock-B", "Mock-C", "Mock-D", "Mock-E"],
    },
    "chart_fallback_js": (
        "    var a = safeBlock(s.radio_a, 'Mock 二选一');\n"
        "    var b = safeBlock(s.radio_b, 'Mock 四档');\n"
        "    var m = safeBlock(s.multiselect, 'Mock 多选');"
    ),
}


def _run_mock_on_temp_copy(skeleton_root: Path) -> None:
    """在临时目录复制一份 skeleton 子集文件，对副本注入 Mock，不污染仓库。"""
    tmp = Path(tempfile.mkdtemp(prefix="llm_builder_test_"))
    try:
        for rel in (
            "templates/public_home.html",
            "templates/public_feedback.html",
            "app.py",
            "static/js/admin/charts/chart-kit.js",
        ):
            src = skeleton_root / rel
            dst = tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())

        home = tmp / "templates/public_home.html"
        fb = tmp / "templates/public_feedback.html"
        app = tmp / "app.py"
        js = tmp / "static/js/admin/charts/chart-kit.js"

        print("[test_builder] --- Mock 注入临时副本 ---")
        inject_html(home, "PORTAL_HOME_COPY", MOCK["portal_home_html"])
        inject_html(fb, "FEEDBACK_PAGE_HEADER", MOCK["feedback_header_html"])
        inject_python_constants(app, "LABELS_BLOCK", MOCK["labels"])
        inject_js(js, "CHART_FALLBACK_STRINGS", MOCK["chart_fallback_js"])
        print(f"[test_builder] 临时副本目录: {tmp}")
    except OSError as e:
        warnings.warn(f"[test_builder] 临时副本失败: {e}", stacklevel=2)


def main() -> int:
    parser = argparse.ArgumentParser(description="llm_builder 测试")
    parser.add_argument(
        "--config",
        default=None,
        help="若指定则调用 runner 执行该 JSON（相对当前工作目录）；默认仅跑临时副本 Mock",
    )
    parser.add_argument(
        "--run-config-example",
        action="store_true",
        help="额外执行 llm_builder/config.example.json（会修改 FeedbackPortal_Skeleton）",
    )
    args = parser.parse_args()

    skeleton = _REPO_ROOT / "FeedbackPortal_Skeleton"
    if not skeleton.is_dir():
        print("[test_builder] 错误：未找到 FeedbackPortal_Skeleton 目录", file=sys.stderr)
        return 1

    _run_mock_on_temp_copy(skeleton)
    code = 0

    if args.config:
        print(f"[test_builder] --- runner 配置: {args.config} ---")
        code = run_from_config(args.config)

    if args.run_config_example:
        cfg = Path(__file__).resolve().parent / "config.example.json"
        print(f"[test_builder] --- runner 配置: {cfg} ---")
        code = run_from_config(cfg) or code

    print("[test_builder] 结束。未指定 --config / --run-config-example 时未修改仓库内 Skeleton。")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
