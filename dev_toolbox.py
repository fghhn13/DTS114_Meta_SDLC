# -*- coding: utf-8 -*-
"""
开发者工具箱：重置 FeedbackPortal_Skeleton 调试污染、运行前健康检查。

仅使用 Python 标准库。在项目根目录执行：

    python dev_toolbox.py reset
    python dev_toolbox.py check
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, List, Tuple

# --- 终端颜色（现代 Windows 终端 / Unix 常见支持）---
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_RED = "\033[91m"
_DIM = "\033[2m"
_RESET = "\033[0m"


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def _skeleton_root() -> Path:
    return _repo_root() / "FeedbackPortal_Skeleton"


def _log_ok(msg: str) -> None:
    print(f"{_GREEN}[OK]{_RESET} {msg}")


def _log_warn(msg: str) -> None:
    print(f"{_YELLOW}[WARN]{_RESET} {msg}")


def _log_err(msg: str) -> None:
    print(f"{_RED}[ERR]{_RESET} {msg}")


def _log_info(msg: str) -> None:
    print(f"{_DIM}..{_RESET} {msg}")


def _is_git_repo(root: Path) -> bool:
    return (root / ".git").is_dir()


def _safe_unlink(path: Path, log: Callable[[str], None]) -> None:
    if path.is_file():
        path.unlink()
        log(f"已删除 {path.relative_to(_repo_root())}")
    elif path.exists():
        log(f"跳过（非文件）{path}")


def cmd_reset(_args: argparse.Namespace) -> int:
    """
    一键重置：删库、删 llm_builder 生成配置、git 还原模板与 app.py、清理生图目录。
    """
    root = _repo_root()
    sk = _skeleton_root()
    db = sk / "instance" / "feedback.db"
    cfg = root / "llm_builder" / "config.json"
    gen_dir = sk / "static" / "generated_images"

    _log_info("清理本地 SQLite（若存在）…")
    _safe_unlink(db, _log_ok)

    _log_info("清理 llm_builder 生成配置（若存在）…")
    _safe_unlink(cfg, _log_ok)

    _log_info("尝试用 git 还原注入过的源码插槽…")
    if _is_git_repo(root):
        for rel in (
            "FeedbackPortal_Skeleton/templates",
            "FeedbackPortal_Skeleton/app.py",
        ):
            r = subprocess.run(
                ["git", "checkout", "--", rel],
                cwd=root,
                capture_output=True,
                text=True,
            )
            if r.returncode == 0:
                _log_ok(f"git checkout -- {rel}")
            else:
                _log_warn(
                    f"git checkout -- {rel} 失败（code={r.returncode}）："
                    f"{(r.stderr or r.stdout or '').strip() or '无输出'}"
                )
    else:
        _log_warn("当前目录不是 git 仓库，已跳过 git checkout。")

    _log_info("清理 static/generated_images/（保留 placeholder.png）…")
    if gen_dir.is_dir():
        kept = 0
        removed = 0
        for child in gen_dir.iterdir():
            if child.name == "placeholder.png":
                kept += 1
                continue
            try:
                if child.is_file() or child.is_symlink():
                    child.unlink()
                    removed += 1
                elif child.is_dir():
                    shutil.rmtree(child)
                    removed += 1
            except OSError as e:
                _log_err(f"无法删除 {child}: {e}")
        if removed:
            _log_ok(
                f"已清理 {gen_dir.relative_to(root)} 中 {removed} 项（保留 placeholder.png ×{kept or 0}）"
            )
        else:
            _log_ok(
                f"{gen_dir.relative_to(root)} 下无可删项（保留 placeholder.png）"
            )
    else:
        _log_ok("无 generated_images 目录，跳过。")

    print()
    _log_ok("重置流程已执行完毕（请按需重新运行 planner / runner）。")
    return 0


def _read_text(path: Path) -> Tuple[bool, str]:
    if not path.is_file():
        return False, ""
    try:
        return True, path.read_text(encoding="utf-8")
    except OSError as e:
        return False, str(e)


def _slot_pair_ok(
    text: str,
    open_marker: str,
    close_marker: str,
) -> bool:
    i0 = text.find(open_marker)
    i1 = text.find(close_marker)
    return i0 != -1 and i1 != -1 and i0 < i1


def cmd_check(_args: argparse.Namespace) -> int:
    """
    插槽探针与运行前检查：关键 HTML / app.py / chart-kit 边界、常见污染文件提示。
    """
    root = _repo_root()
    sk = _skeleton_root()
    errors: List[str] = []
    warns: List[str] = []

    pairs: List[Tuple[str, Path, str, str]] = [
        (
            "反馈页头部插槽",
            sk / "templates" / "public_feedback.html",
            "<!-- LLM_SLOT:FEEDBACK_PAGE_HEADER -->",
            "<!-- /LLM_SLOT:FEEDBACK_PAGE_HEADER -->",
        ),
        (
            "门户首页插槽",
            sk / "templates" / "public_home.html",
            "<!-- LLM_SLOT:PORTAL_HOME_COPY -->",
            "<!-- /LLM_SLOT:PORTAL_HOME_COPY -->",
        ),
        (
            "Python 标签常量插槽",
            sk / "app.py",
            "# [LLM_SLOT:LABELS_BLOCK]",
            "# [/LLM_SLOT:LABELS_BLOCK]",
        ),
        (
            "图表 fallback 插槽",
            sk / "static" / "js" / "admin" / "charts" / "chart-kit.js",
            "/* LLM_SLOT:CHART_FALLBACK_STRINGS */",
            "/* /LLM_SLOT:CHART_FALLBACK_STRINGS */",
        ),
    ]

    print(f"{_DIM}仓库根：{root}{_RESET}\n")

    for name, path, o, c in pairs:
        ok, body = _read_text(path)
        if not ok:
            _log_err(f"{name}：无法读取 {path.relative_to(root)} — {body or '文件不存在'}")
            errors.append(name)
            continue
        if _slot_pair_ok(body, o, c):
            _log_ok(f"{name}：边界完整（{path.relative_to(root)}）")
        else:
            _log_err(f"{name}：缺少成对边界标记 — {path.relative_to(root)}")
            errors.append(name)

    db = sk / "instance" / "feedback.db"
    if db.is_file():
        _log_warn(f"存在本地库 {db.relative_to(root)}（调试数据未清空）")
        warns.append("feedback.db")

    cfg = root / "llm_builder" / "config.json"
    if cfg.is_file():
        _log_warn(f"存在 {cfg.relative_to(root)}（可能覆盖上次规划结果）")
        warns.append("config.json")

    req = sk / "requirements.txt"
    if not req.is_file():
        _log_warn("未找到 FeedbackPortal_Skeleton/requirements.txt")
        warns.append("requirements.txt")

    compose = sk / "docker-compose.yml"
    if not compose.is_file():
        _log_warn("未找到 FeedbackPortal_Skeleton/docker-compose.yml")
        warns.append("docker-compose.yml")

    print()
    if errors:
        _log_err(f"检查未通过：{len(errors)} 项失败。")
        return 1
    if warns:
        _log_warn(f"检查通过，但有 {len(warns)} 条提示（见上）。")
        return 0
    _log_ok("环境与插槽检查全部通过。")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Survey_Feedback_SDLC 开发者工具箱（标准库-only）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n  python dev_toolbox.py reset\n  python dev_toolbox.py check\n",
    )
    sub = p.add_subparsers(dest="command", required=True)

    sp_r = sub.add_parser("reset", help="重置脚手架：删库、删 config.json、git 还原模板与 app.py、清理生图")
    sp_r.set_defaults(func=cmd_reset)

    sp_c = sub.add_parser(
        "check",
        help="运行前检查：反馈页/门户页 HTML 插槽、app.py、chart-kit.js 边界；提示常见污染文件",
    )
    sp_c.set_defaults(func=cmd_check)

    return p


def main(argv: List[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
