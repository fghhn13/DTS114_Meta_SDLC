# -*- coding: utf-8 -*-
"""
HTML 插槽注入：在 HTML 注释边界 <!-- LLM_SLOT:TAG --> 与 <!-- /LLM_SLOT:TAG --> 之间写入业务片段。
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path


def inject_html(target_file_path: str | Path, slot_tag: str, new_content: str) -> bool:
    """
    读取目标 HTML，在指定 slot 的占位边界内替换为 new_content，并写回文件。

    占位格式（边界行保留，便于重复注入）::

        <!-- LLM_SLOT:YOUR_TAG -->
        ... 此处可被替换 ...
        <!-- /LLM_SLOT:YOUR_TAG -->

    :param target_file_path: 目标 HTML 文件路径。
    :param slot_tag: 插槽名，与注释中 YOUR_TAG 一致（不含空格）。
    :param new_content: 注入的 HTML 片段（**不要**再包含边界注释行）。
    :return: 找到并成功替换为 True；未找到占位打印告警并返回 False。
    """
    path = Path(target_file_path)
    if not path.is_file():
        warnings.warn(f"[inject_html] 文件不存在: {path}", stacklevel=2)
        return False

    tag = re.escape(slot_tag)
    pattern = re.compile(
        rf"<!--\s*LLM_SLOT:{tag}\s*-->.*?<!--\s*/LLM_SLOT:{tag}\s*-->",
        re.DOTALL,
    )
    text = path.read_text(encoding="utf-8")
    replacement = (
        f"<!-- LLM_SLOT:{slot_tag} -->\n"
        f"{new_content.strip()}\n"
        f"<!-- /LLM_SLOT:{slot_tag} -->"
    )
    if not pattern.search(text):
        warnings.warn(
            f"[inject_html] 未找到插槽 LLM_SLOT:{slot_tag} 于 {path}", stacklevel=2
        )
        return False
    new_text, n = pattern.subn(replacement, text, count=1)
    if n != 1:
        warnings.warn(f"[inject_html] 替换次数异常 n={n}: {path}", stacklevel=2)
        return False
    path.write_text(new_text, encoding="utf-8")
    print(f"[inject_html] OK slot={slot_tag} -> {path}")
    return True
