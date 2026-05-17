# -*- coding: utf-8 -*-
"""
HTML 注入：与主工程一致，在注释边界内替换内容。

占位格式::

    <!-- LLM_SLOT:TAG -->
    ... 业务片段 ...
    <!-- /LLM_SLOT:TAG -->

``step_config['slot']``（或 ``slot_tag``）填写 **TAG 名**，例如 ``PORTAL_HOME_COPY``。
仅使用标准库。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Mapping, Union

_WARN = "\033[93m"
_RESET = "\033[0m"


def _warn(msg: str) -> None:
    if sys.stderr.isatty():
        print(f"{_WARN}[WARN]{_RESET} {msg}", file=sys.stderr)
    else:
        print(f"[WARN] {msg}", file=sys.stderr)


def inject_html(target_root: Union[str, Path], step_config: Mapping[str, Any]) -> bool:
    """
    读取 ``target_root / path``，在 ``<!-- LLM_SLOT:{slot} -->`` … ``<!-- /LLM_SLOT:{slot} -->``
    之间写入 ``content``（保留边界注释行）。

    :return: 成功为 True；文件不存在、未找到插槽等为 False（不抛异常）。
    """
    root = Path(target_root)
    rel = step_config.get("path") or step_config.get("relative_path")
    slot_tag = (step_config.get("slot") or step_config.get("slot_tag") or "").strip()
    content = step_config.get("content")
    if not rel or not slot_tag or content is None:
        _warn("html 步骤缺少 path / slot（TAG 名）/ content")
        return False
    fp = (root / str(rel)).resolve()
    try:
        text = fp.read_text(encoding="utf-8")
    except OSError as e:
        _warn(f"无法读取 HTML 文件 {fp}: {e}")
        return False

    tag = re.escape(slot_tag)
    pattern = re.compile(
        rf"<!--\s*LLM_SLOT:{tag}\s*-->.*?<!--\s*/LLM_SLOT:{tag}\s*-->",
        re.DOTALL,
    )
    if not pattern.search(text):
        _warn(f"未在 {fp} 中找到插槽 <!-- LLM_SLOT:{slot_tag} --> … <!-- /LLM_SLOT:{slot_tag} -->")
        return False
    replacement = (
        f"<!-- LLM_SLOT:{slot_tag} -->\n"
        f"{str(content).strip()}\n"
        f"<!-- /LLM_SLOT:{slot_tag} -->"
    )
    new_text, n = pattern.subn(replacement, text, count=1)
    if n != 1:
        _warn(f"HTML 替换次数异常 n={n}: {fp}")
        return False
    try:
        fp.write_text(new_text, encoding="utf-8")
    except OSError as e:
        _warn(f"无法写回 HTML 文件 {fp}: {e}")
        return False
    return True
