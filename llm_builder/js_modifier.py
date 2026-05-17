# -*- coding: utf-8 -*-
"""
JavaScript 插槽注入：在 /* LLM_SLOT:TAG */ 与 /* /LLM_SLOT:TAG */ 之间写入片段。
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path


def inject_js(target_file_path: str | Path, slot_tag: str, new_content: str) -> bool:
    """
    读取目标 JS，在 `` ... `` 之间替换为 new_content。

    :param target_file_path: 目标 .js 路径。
    :param slot_tag: 插槽名。
    :param new_content: 注入的 JS 源码片段（不含边界注释）。
    :return: 成功 True；未找到占位 False。
    """
    path = Path(target_file_path)
    if not path.is_file():
        warnings.warn(f"[inject_js] 文件不存在: {path}", stacklevel=2)
        return False

    tag = re.escape(slot_tag)
    pattern = re.compile(
        rf"/\*\s*LLM_SLOT:{tag}\s*\*/.*?/\*\s*/LLM_SLOT:{tag}\s*\*/",
        re.DOTALL,
    )
    text = path.read_text(encoding="utf-8")
    replacement = (
        f"/* LLM_SLOT:{slot_tag} */\n"
        f"{new_content.strip()}\n"
        f"/* /LLM_SLOT:{slot_tag} */"
    )
    if not pattern.search(text):
        warnings.warn(
            f"[inject_js] 未找到插槽 LLM_SLOT:{slot_tag} 于 {path}", stacklevel=2
        )
        return False
    new_text, n = pattern.subn(replacement, text, count=1)
    if n != 1:
        warnings.warn(f"[inject_js] 替换次数异常 n={n}: {path}", stacklevel=2)
        return False
    path.write_text(new_text, encoding="utf-8")
    print(f"[inject_js] OK slot={slot_tag} -> {path}")
    return True
