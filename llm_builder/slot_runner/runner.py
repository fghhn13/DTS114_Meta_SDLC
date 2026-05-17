# -*- coding: utf-8 -*-
"""
按 ``config.json`` 调度 ``html`` / ``python`` 注入；``image`` / ``docker`` 预留 TODO。
可作为脚本运行：将 ``slot_runner`` 目录加入 ``sys.path`` 后导入同目录模块。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

_PKG = Path(__file__).resolve().parent
if str(_PKG) not in sys.path:
    sys.path.insert(0, str(_PKG))

import html_modifier  # noqa: E402
import python_modifier  # noqa: E402


def _resolve_config_path(raw: str) -> Path:
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    return p


def _resolve_target_root(cfg: Dict[str, Any], config_path: Path) -> Path:
    rel = (cfg.get("target_root") or ".").strip() or "."
    tr = Path(rel)
    if not tr.is_absolute():
        tr = (config_path.parent / tr).resolve()
    return tr


def _log_ok(msg: str) -> None:
    print(f"✅ {msg}")


def _log_fail(msg: str) -> None:
    print(f"❌ {msg}", file=sys.stderr)


def _log_info(msg: str) -> None:
    print(f"ℹ️  {msg}")


def _log_todo(msg: str) -> None:
    print(f"📝 TODO: {msg}")


def run_steps(config_path: Path) -> int:
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as e:
        _log_fail(f"无法读取配置 {config_path}: {e}")
        return 1
    except json.JSONDecodeError as e:
        _log_fail(f"JSON 解析失败: {e}")
        return 1

    try:
        target_root = _resolve_target_root(data, config_path)
    except Exception as e:
        _log_fail(f"解析 target_root 失败: {e}")
        return 1

    if not target_root.is_dir():
        _log_fail(f"target_root 不是有效目录: {target_root}")
        return 1

    _log_info(f"配置: {config_path}")
    _log_info(f"注入根目录: {target_root}")

    steps: List[Dict[str, Any]] = data.get("steps") or []
    if not steps:
        _log_fail("steps 为空")
        return 1

    all_ok = True
    for i, step in enumerate(steps):
        mod = (step.get("modifier") or "").strip().lower()
        _log_info(f"── 步骤 {i + 1}/{len(steps)} modifier={mod!r} ──")
        try:
            if mod == "html":
                ok = html_modifier.inject_html(target_root, step)
                rel = step.get("path", "?")
                slot = step.get("slot", "?")
                if ok:
                    _log_ok(f"[HTML 注入] 成功更新 {rel} 中的 slot={slot!r}")
                else:
                    _log_fail(f"[HTML 注入] 未完成: {rel}")
                    all_ok = False
            elif mod == "python":
                ok = python_modifier.inject_python(target_root, step)
                rel = step.get("path", "?")
                slot = step.get("slot", "?")
                if ok:
                    _log_ok(f"[Python 注入] 成功更新 {rel} 锚点 {slot!r}")
                else:
                    _log_fail(f"[Python 注入] 未完成: {rel}")
                    all_ok = False
            elif mod == "image":
                _log_todo("image 步骤尚未在本 runner 中实现（请使用仓库主线路 llm_builder.runner）")
            elif mod == "docker":
                _log_todo("docker 步骤尚未在本 runner 中实现（请使用仓库主线路 llm_builder.runner）")
            else:
                _log_info(f"跳过未知 modifier: {mod!r}")
        except Exception as e:
            _log_fail(f"步骤 {i} 异常: {e}")
            all_ok = False

    if all_ok:
        _log_ok("全部已处理步骤执行完毕（不含 TODO 项）。")
        return 0
    _log_fail("存在失败步骤，请查看上方日志。")
    return 1


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="slot_runner：按 config.json 注入 HTML/Python")
    parser.add_argument(
        "-c",
        "--config",
        required=True,
        help="config.json 路径（相对当前工作目录或绝对路径）",
    )
    args = parser.parse_args(argv)
    cfg_path = _resolve_config_path(args.config)
    if not cfg_path.is_file():
        _log_fail(f"找不到配置文件: {cfg_path}")
        return 1
    return run_steps(cfg_path)


if __name__ == "__main__":
    raise SystemExit(main())
