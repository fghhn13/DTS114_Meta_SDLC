# -*- coding: utf-8 -*-
"""
FeedbackPortal 本地冒烟测试（不依赖浏览器）。

用法（在 FeedbackPortal 目录下）：
  python scripts/smoke_test.py
  python scripts/smoke_test.py --admin-token mytoken

环境变量（可选）：
  ADMIN_TOKEN — 与 config 校验一致；默认 smoke-admin-ascii
  DATABASE_URL — 默认使用临时 SQLite 文件，测试结束自动删除

退出码：0 通过，1 失败
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="FeedbackPortal API 冒烟测试")
    parser.add_argument(
        "--admin-token",
        default=os.environ.get("ADMIN_TOKEN", "smoke-admin-ascii"),
        help="用于 /api/admin/stats 的 Bearer 令牌（须 ASCII）",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    os.chdir(root)
    for p in (str(root), str(root / "src")):
        if p not in sys.path:
            sys.path.insert(0, p)

    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_uri = "sqlite:///" + Path(db_path).as_posix()

    os.environ["DATABASE_URL"] = db_uri
    os.environ["SECRET_KEY"] = os.environ.get("SECRET_KEY", "smoke-secret-key")
    os.environ["ADMIN_TOKEN"] = args.admin_token

    # 必须在导入 app 之前写入环境变量
    from app.main import app  # noqa: E402

    try:
        c = app.test_client()

        r = c.get("/feedback", follow_redirects=False)
        assert r.status_code == 302, "未登录应重定向首页"

        r = c.post(
            "/api/profile",
            json={"full_name": "Smoke", "phone": "13900000000"},
        )
        assert r.status_code == 200 and r.get_json().get("ok"), r.get_data(
            as_text=True
        )

        r = c.get("/feedback")
        assert r.status_code == 200, "有 session 应可访问反馈页"

        r = c.post(
            "/api/feedback",
            json={
                "radio_a": 1,
                "radio_b": 2,
                "multiselect": [0, 2],
                "text": "smoke test feedback text",
            },
        )
        assert r.status_code == 200 and r.get_json().get("ok"), r.get_data(
            as_text=True
        )

        r = c.get("/feedback", follow_redirects=False)
        assert r.status_code == 302, "提交反馈后 session 应清除"

        r = c.get("/api/admin/stats")
        assert r.status_code == 401

        r = c.get(
            "/api/admin/stats",
            headers={"Authorization": "Bearer wrong"},
        )
        assert r.status_code == 401

        r = c.get(
            "/api/admin/stats",
            headers={"Authorization": "Bearer " + args.admin_token},
        )
        assert r.status_code == 200, r.get_data(as_text=True)
        body = r.get_json()
        assert body.get("ok") and "data" in body
        assert body["data"].get("feedback_count", 0) >= 1

        r = c.get("/internal/admin")
        assert r.status_code == 200

        print("smoke_test: OK")
        return 0
    finally:
        try:
            Path(db_path).unlink(missing_ok=True)
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
