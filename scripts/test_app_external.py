# -*- coding: utf-8 -*-
"""
App 脚手架外部快速检验脚本（不修改项目内代码）。

默认检查仓库内 App 目录的文件完整性；可选对运行中的服务发 HTTP 请求、可选运行 flake8。
仅使用 Python 标准库，无需 pip 安装额外包。

用法示例：
  python scripts/test_app_external.py
  python scripts/test_app_external.py --app-dir "F:\\path\\to\\App"
  python scripts/test_app_external.py --base-url http://127.0.0.1:5005
  python scripts/test_app_external.py --base-url http://127.0.0.1:5006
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


def _default_app_dir() -> Path:
    """本文件位于 scripts/，默认 App 为仓库根下的 App。"""
    return Path(__file__).resolve().parent.parent / "App"


def _check_files(app_dir: Path) -> List[str]:
    """返回缺失或不是文件的相对路径列表（空表示通过）。"""
    required = [
        "app.py",
        "requirements.txt",
        "Dockerfile",
        "docker-compose.yml",
        ".env.example",
        "templates/index.html",
        "static/generated_images/placeholder.png",
    ]
    missing: List[str] = []
    for rel in required:
        p = app_dir / rel
        if not p.is_file():
            missing.append(rel)
    return missing


def _http_json(
    url: str,
    method: str,
    body: bytes | None,
    timeout: float,
) -> Tuple[int, dict]:
    req = Request(url, data=body, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        code = resp.getcode() or 0
        try:
            return code, json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"响应非 JSON: {raw[:200]}…") from e


def _http_get_text(url: str, timeout: float) -> Tuple[int, str]:
    req = Request(url, method="GET")
    with urlopen(req, timeout=timeout) as resp:
        text = resp.read().decode("utf-8", errors="replace")
        return resp.getcode() or 0, text


def run_flake8(app_dir: Path) -> Tuple[bool, str]:
    app_py = app_dir / "app.py"
    try:
        cp = subprocess.run(
            [sys.executable, "-m", "flake8", str(app_py)],
            cwd=str(app_dir),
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
    parser = argparse.ArgumentParser(description="外部快速检验 App 脚手架项目")
    parser.add_argument(
        "--app-dir",
        type=Path,
        default=None,
        help="App 项目根目录（含 app.py、docker-compose.yml）。默认：本仓库 App 目录",
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:5005",
        help=(
            "已启动服务时的根 URL（默认 http://127.0.0.1:5005，与 python app.py 一致；"
            "Docker 默认映射多为 5006）"
        ),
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

    app_dir = (args.app_dir or _default_app_dir()).resolve()
    base = args.base_url.rstrip("/")

    print(f"[1/3] 目录与文件: {app_dir}")
    if not app_dir.is_dir():
        print("  FAIL: 目录不存在")
        return 1
    missing = _check_files(app_dir)
    if missing:
        print(f"  FAIL: 缺少文件或不是普通文件: {', '.join(missing)}")
        return 1
    print("  OK: 关键文件齐全")

    if not args.skip_flake8:
        print("[2/3] flake8 app.py")
        ok, msg = run_flake8(app_dir)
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
            if "通用反馈收集系统" not in html:
                print("  FAIL: GET / 正文中未找到预期标题片段")
                return 1
            print("  OK: GET / 200，页面包含预期标题")

            payload = json.dumps({"prompt": "外部测试脚本探针"}).encode("utf-8")
            code, data = _http_json(
                f"{base}/api/generate",
                "POST",
                payload,
                args.timeout,
            )
            if code != 200:
                print(f"  FAIL: POST /api/generate 状态码 {code}")
                return 1
            for key in ("status", "doc", "image_url"):
                if key not in data:
                    print(f"  FAIL: JSON 缺少字段 {key!r}，得到: {data!r}")
                    return 1
            doc = data.get("doc")
            if not isinstance(doc, str) or "外部测试脚本探针" not in doc:
                print(f"  FAIL: doc 未包含预期 prompt 片段: {doc!r}")
                return 1
            if data.get("status") != "success":
                print(f"  FAIL: status 非 success: {data.get('status')!r}")
                return 1
            img_path = data.get("image_url")
            if not isinstance(img_path, str) or not img_path.startswith("/"):
                print(f"  FAIL: image_url 非预期相对路径: {img_path!r}")
                return 1
            static_url = f"{base}{img_path}"
            sc, _bin = _http_get_text(static_url, args.timeout)
            if sc != 200:
                print(f"  FAIL: GET 占位图 {static_url} 状态码 {sc}")
                return 1
            print("  OK: POST /api/generate 与占位图 URL 可访问")
        except URLError as e:
            print(
                "  FAIL: 无法连接服务（请先启动 python app.py 或 docker compose up）\n"
                f"  {e}"
            )
            return 1
        except HTTPError as e:
            print(f"  FAIL: HTTP 错误 {e.code} {e.reason}")
            return 1
        except ValueError as e:
            print(f"  FAIL: {e}")
            return 1
    else:
        print("[3/3] HTTP（已跳过）")

    print("\n全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
