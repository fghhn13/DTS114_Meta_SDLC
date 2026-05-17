# -*- coding: utf-8 -*-
"""
FeedbackPortal_Skeleton 外部快速检验脚本（不修改项目内代码）。

默认检查仓库内 FeedbackPortal_Skeleton 目录的文件完整性；
可选对运行中的服务发 HTTP 请求、可选运行 flake8。
仅使用 Python 标准库，无需 pip 安装额外包。

用法示例：
  python scripts/test_app_external.py
  python scripts/test_app_external.py --skeleton-dir FeedbackPortal_Skeleton
  python scripts/test_app_external.py --base-url http://127.0.0.1:5010
  python scripts/test_app_external.py --skip-http --skip-flake8
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _default_skeleton_dir() -> Path:
    """本文件位于 scripts/，默认脚手架为仓库根下的 FeedbackPortal_Skeleton。"""
    return Path(__file__).resolve().parent.parent / "FeedbackPortal_Skeleton"


def _check_files(skeleton_dir: Path) -> List[str]:
    """返回缺失或不是文件的相对路径列表（空表示通过）。"""
    required = [
        "app.py",
        "requirements.txt",
        "Dockerfile",
        "docker-compose.yml",
        ".env.example",
        "templates/public_home.html",
        "templates/public_feedback.html",
        "templates/admin_dashboard.html",
        "static/img/banners/feedback-banner.svg",
    ]
    missing: List[str] = []
    for rel in required:
        p = skeleton_dir / rel
        if not p.is_file():
            missing.append(rel)
    return missing


def _http_get_text(url: str, timeout: float) -> Tuple[int, str]:
    req = Request(url, method="GET")
    with urlopen(req, timeout=timeout) as resp:
        text = resp.read().decode("utf-8", errors="replace")
        return resp.getcode() or 0, text


def run_flake8(skeleton_dir: Path) -> Tuple[bool, str]:
    app_py = skeleton_dir / "app.py"
    try:
        cp = subprocess.run(
            [sys.executable, "-m", "flake8", str(app_py)],
            cwd=str(skeleton_dir),
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError:
        return False, "flake8 未安装（跳过请使用 --skip-flake8）"
    out = (cp.stdout or "") + (cp.stderr or "")
    if cp.returncode != 0:
        return False, out.strip() or f"flake8 退出码 {cp.returncode}"
    return True, "flake8: OK"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="外部快速检验 FeedbackPortal_Skeleton 脚手架"
    )
    parser.add_argument(
        "--skeleton-dir",
        "--app-dir",
        type=Path,
        default=None,
        dest="skeleton_dir",
        help="脚手架根目录（含 app.py、docker-compose.yml）。默认：FeedbackPortal_Skeleton",
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:5010",
        help="已启动服务时的根 URL（默认 http://127.0.0.1:5010，与 docker-compose 一致）",
    )
    parser.add_argument(
        "--skip-http",
        action="store_true",
        help="不发起 HTTP 请求",
    )
    parser.add_argument(
        "--skip-flake8",
        action="store_true",
        help="不运行 flake8",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP 超时（秒）",
    )
    args = parser.parse_args()

    skeleton_dir = (args.skeleton_dir or _default_skeleton_dir()).resolve()
    base = args.base_url.rstrip("/")

    print(f"[1/3] 目录与文件: {skeleton_dir}")
    if not skeleton_dir.is_dir():
        print("  FAIL: 目录不存在")
        return 1
    missing = _check_files(skeleton_dir)
    if missing:
        print(f"  FAIL: 缺少文件或不是普通文件: {', '.join(missing)}")
        return 1
    print("  OK: 关键文件齐全")

    if not args.skip_flake8:
        print("[2/3] flake8 app.py")
        ok, msg = run_flake8(skeleton_dir)
        if not ok:
            print(f"  FAIL:\n{msg}")
            return 1
        print(f"  OK: {msg}")
    else:
        print("[2/3] flake8（已跳过）")

    if not args.skip_http:
        print(f"[3/3] HTTP: {base}")
        try:
            code, html = _http_get_text(f"{base}/", args.timeout)
            if code != 200:
                print(f"  FAIL: GET / 状态码 {code}")
                return 1
            if "profileForm" not in html and "个人信息" not in html:
                print("  FAIL: GET / 正文中未找到门户首页预期片段（profileForm 或「个人信息」）")
                return 1
            print("  OK: GET / 200，门户首页可访问")

            code, admin_html = _http_get_text(f"{base}/internal/admin", args.timeout)
            if code != 200:
                print(f"  FAIL: GET /internal/admin 状态码 {code}")
                return 1
            if "ADMIN_TOKEN" not in admin_html and "adminToken" not in admin_html:
                print("  FAIL: 管理页未包含 Token 输入相关 UI")
                return 1
            print("  OK: GET /internal/admin 200")

            payload = json.dumps(
                {"full_name": "外部测试", "phone": "13800000000", "email": ""}
            ).encode("utf-8")
            req = Request(
                f"{base}/api/profile",
                data=payload,
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urlopen(req, timeout=args.timeout) as resp:
                if resp.getcode() != 200:
                    print(f"  FAIL: POST /api/profile 状态码 {resp.getcode()}")
                    return 1
            print("  OK: POST /api/profile 200")
        except URLError as e:
            print(
                "  FAIL: 无法连接服务（请先 docker compose up 或 python app.py）\n"
                f"  {e}"
            )
            return 1
        except HTTPError as e:
            print(f"  FAIL: HTTP 错误 {e.code} {e.reason}")
            return 1
    else:
        print("[3/3] HTTP（已跳过）")

    print("\n全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
