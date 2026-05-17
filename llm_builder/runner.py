# -*- coding: utf-8 -*-
"""
根据 JSON 配置文件批量调用 html / python / js / image / docker 等步骤。

用法（在仓库根目录 Survey_Feedback_SDLC）::

    python -m llm_builder.runner --config llm_builder/config.example.json
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .docker_generator import generate_docker_env
from .html_modifier import inject_html
from .image_generator import generate_and_replace_image
from .js_modifier import inject_js
from .python_modifier import inject_python_constants


def _resolve_config_path(raw: str | Path) -> Path:
    p = Path(raw)
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    return p


def _load_step_content(
    step: Dict[str, Any],
    config_dir: Path,
) -> Tuple[str | None, Dict[str, Any] | None]:
    """
    从 step 中解析 content 字符串；若有 content_file 则优先读文件（UTF-8）。
    返回 (content_str_or_none, constants_dict_or_none)。
    """
    cf = step.get("content_file")
    if cf:
        fp = Path(cf)
        if not fp.is_absolute():
            fp = (config_dir / fp).resolve()
        if not fp.is_file():
            warnings.warn(f"[runner] content_file 不存在: {fp}", stacklevel=2)
            return None, None
        return fp.read_text(encoding="utf-8"), None
    if "constants" in step:
        return None, step.get("constants") or {}
    txt = step.get("content")
    if txt is None:
        return None, None
    return str(txt), None


def run_from_config(config_path: str | Path) -> int:
    """
    执行配置文件中的全部 steps。

    :param config_path: JSON 配置文件路径。
    :return: 若任一步失败（返回 False）则为 1，否则 0（仍可能仅有 warn）。
    """
    cfg_path = _resolve_config_path(config_path)
    if not cfg_path.is_file():
        print(f"[runner] 错误：找不到配置文件 {cfg_path}", file=sys.stderr)
        return 1

    config_dir = cfg_path.parent
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    target_root = Path(data.get("target_root", "."))
    if not target_root.is_absolute():
        target_root = (config_dir / target_root).resolve()

    steps: List[Dict[str, Any]] = data.get("steps") or []
    if not steps:
        warnings.warn("[runner] steps 为空", stacklevel=2)

    all_ok = True
    for i, step in enumerate(steps):
        mod = (step.get("modifier") or "").strip().lower()

        if mod == "image":
            save_rel = step.get("save_path") or step.get("path")
            if not save_rel:
                warnings.warn(
                    f"[runner] 步骤 {i} image 缺少 save_path（或 path）",
                    stacklevel=2,
                )
                all_ok = False
                continue
            out = (target_root / save_rel).resolve()
            prompt = str(step.get("image_prompt") or "")
            ok = generate_and_replace_image(prompt, out)
            if not ok:
                all_ok = False
            continue

        if mod == "docker":
            pname = (
                step.get("project_name")
                or data.get("project_name")
                or "feedback_app"
            )
            port_raw = step.get("port", data.get("default_port", 5010))
            ok = generate_docker_env(target_root, str(pname), port_raw)
            if not ok:
                all_ok = False
            continue

        rel = step.get("path") or step.get("relative_path")
        slot = step.get("slot") or step.get("slot_tag")
        if not rel or not slot:
            warnings.warn(
                f"[runner] 步骤 {i}（{mod}）缺少 path 或 slot，已跳过",
                stacklevel=2,
            )
            all_ok = False
            continue
        target = (target_root / rel).resolve()
        content, consts = _load_step_content(step, config_dir)

        ok = False
        if mod == "html":
            if content is None:
                warnings.warn(
                    f"[runner] 步骤 {i} html 缺少 content/content_file",
                    stacklevel=2,
                )
            else:
                ok = inject_html(target, slot, content)
        elif mod == "python":
            if not consts:
                warnings.warn(
                    f"[runner] 步骤 {i} python 缺少 constants",
                    stacklevel=2,
                )
            else:
                ok = inject_python_constants(target, slot, consts)
        elif mod == "js":
            if content is None:
                warnings.warn(
                    f"[runner] 步骤 {i} js 缺少 content/content_file",
                    stacklevel=2,
                )
            else:
                ok = inject_js(target, slot, content)
        else:
            warnings.warn(f"[runner] 步骤 {i} 未知 modifier={mod!r}", stacklevel=2)
            ok = False

        if not ok:
            all_ok = False

    print(f"[runner] 完成 config={cfg_path} target_root={target_root} ok={all_ok}")
    return 0 if all_ok else 1


def main(argv: List[str] | None = None) -> int:
    """CLI 入口。"""
    parser = argparse.ArgumentParser(description="LLM 脚手架注入（JSON 配置）")
    parser.add_argument(
        "-c",
        "--config",
        default="llm_builder/config.example.json",
        help="配置文件路径（默认相对当前工作目录）",
    )
    args = parser.parse_args(argv)
    return run_from_config(args.config)


if __name__ == "__main__":
    raise SystemExit(main())
