# -*- coding: utf-8 -*-
"""
Python 常量区注入：在 # [LLM_SLOT:TAG] 与 # [/LLM_SLOT:TAG] 之间重写多行赋值。
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Any, List, Mapping


def inject_python_constants(
    target_file_path: str | Path,
    slot_tag: str,
    new_data_dict: Mapping[str, Any],
) -> bool:
    """
    在 # [LLM_SLOT:TAG] 与 # [/LLM_SLOT:TAG] 之间，将内容替换为根据 new_data_dict 生成的若干行 Name = [...]。

    :param target_file_path: 通常为 app.py。
    :param slot_tag: 与占位注释中一致，例如 LABELS_BLOCK。
    :param new_data_dict: 键为变量名，值为 list/tuple（使用 repr 序列化为 Python 列表字面量）。
    :return: 成功为 True；未找到插槽或生成空内容为 False。
    """
    path = Path(target_file_path)
    if not path.is_file():
        warnings.warn(f"[inject_python_constants] 文件不存在: {path}", stacklevel=2)
        return False

    lines: List[str] = []
    for name, val in new_data_dict.items():
        if isinstance(val, (list, tuple)):
            lines.append(f"{name} = {repr(list(val))}")
        else:
            warnings.warn(
                f"[inject_python_constants] 跳过非 list/tuple 键 {name!r}",
                stacklevel=2,
            )
    if not lines:
        warnings.warn(
            "[inject_python_constants] new_data_dict 无有效列表项", stacklevel=2
        )
        return False

    inner = "\n".join(lines)
    tag = re.escape(slot_tag)
    pattern = re.compile(
        rf"# \[LLM_SLOT:{tag}\]\s*.*?\s*# \[/LLM_SLOT:{tag}\]",
        re.DOTALL,
    )
    text = path.read_text(encoding="utf-8")
    replacement = f"# [LLM_SLOT:{slot_tag}]\n{inner}\n# [/LLM_SLOT:{slot_tag}]"
    if not pattern.search(text):
        warnings.warn(
            f"[inject_python_constants] 未找到插槽 LLM_SLOT:{slot_tag} 于 {path}",
            stacklevel=2,
        )
        return False
    new_text, n = pattern.subn(replacement, text, count=1)
    if n != 1:
        warnings.warn(
            f"[inject_python_constants] 替换次数异常 n={n}: {path}",
            stacklevel=2,
        )
        return False
    path.write_text(new_text, encoding="utf-8")
    print(f"[inject_python_constants] OK slot={slot_tag} -> {path}")
    return True
