# -*- coding: utf-8 -*-
"""
应用配置：从环境变量读取密钥与数据库 URI。

SQLite 默认放在项目根下 instance/feedback.db，与 Flask instance_path 约定一致。
"""

from __future__ import annotations

import os
from pathlib import Path

# FeedbackPortal 项目根（configs/ 的上一级）
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _default_sqlite_uri() -> str:
    inst = PROJECT_ROOT / "instance"
    inst.mkdir(parents=True, exist_ok=True)
    db_path = inst / "feedback.db"
    return "sqlite:///" + db_path.as_posix()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        _default_sqlite_uri(),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "change-me-admin-token-ascii-only")
