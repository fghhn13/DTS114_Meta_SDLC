# -*- coding: utf-8 -*-
"""
Python 常量注入：与主工程一致，在 ``# [LLM_SLOT:TAG]`` … ``# [/LLM_SLOT:TAG]`` 之间重写赋值。

``step_config['slot']``（或 ``slot_tag``）填写 **TAG 名**，例如 ``LABELS_BLOCK``。
仅使用标准库。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, List, Mapping, Union

_WARN = "\033[93m"
_RESET = "\033[0m"


def _warn(msg: str) -> None:
    if sys.stderr.isatty():
        print(f"{_WARN}[WARN]{_RESET} {msg}", file=sys.stderr)
    else:
        print(f"[WARN] {msg}", file=sys.stderr)


def _build_inner_lines(constants: Mapping[str, Any]) -> List[str]:
    lines: List[str] = []
    for name, val in constants.items():
        if isinstance(val, (list, tuple)):
            lines.append(f"{name} = {repr(list(val))}")
        else:
            _warn(f"跳过非 list/tuple 键 {name!r}")
    return lines


def inject_python(target_root: Union[str, Path], step_config: Mapping[str, Any]) -> bool:
    """
    在 ``# [LLM_SLOT:{slot}]`` 与 ``# [/LLM_SLOT:{slot}]`` 之间写入 ``constants`` 生成的赋值行。

    :return: 成功为 True；否则 False（不抛异常）。
    """
    root = Path(target_root)
    rel = step_config.get("path") or step_config.get("relative_path")
    slot_tag = (step_config.get("slot") or step_config.get("slot_tag") or "").strip()
    consts = step_config.get("constants") or {}
    if not rel or not slot_tag:
        _warn("python 步骤缺少 path 或 slot（TAG 名）")
        return False
    if not consts:
        _warn("python 步骤 constants 为空")
        return False
    fp = (root / str(rel)).resolve()
    try:
        text = fp.read_text(encoding="utf-8")
    except OSError as e:
        _warn(f"无法读取 Python 文件 {fp}: {e}")
        return False

    inner_lines = _build_inner_lines(consts)
    if not inner_lines:
        _warn("constants 中无有效 list/tuple，无法生成赋值行")
        return False
    inner = "\n".join(inner_lines)
    tag = re.escape(slot_tag)
    pattern = re.compile(
        rf"# \[LLM_SLOT:{tag}\]\s*.*?\s*# \[/LLM_SLOT:{tag}\]",
        re.DOTALL,
    )
    if not pattern.search(text):
        _warn(f"未在 {fp} 中找到插槽 # [LLM_SLOT:{slot_tag}] … # [/LLM_SLOT:{slot_tag}]")
        return False
    replacement = f"# [LLM_SLOT:{slot_tag}]\n{inner}\n# [/LLM_SLOT:{slot_tag}]"
    new_text, n = pattern.subn(replacement, text, count=1)
    if n != 1:
        _warn(f"Python 替换次数异常 n={n}: {fp}")
        return False
    try:
        fp.write_text(new_text, encoding="utf-8")
    except OSError as e:
        _warn(f"无法写回 Python 文件 {fp}: {e}")
        return False
    return True
