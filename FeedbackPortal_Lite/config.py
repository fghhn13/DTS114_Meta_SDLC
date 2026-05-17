# -*- coding: utf-8 -*-
"""
配置文件：环境变量与数据库 URI。

合并自 FeedbackPortal/configs/settings.py（原 Config 类改为模块级大写变量，
以便 app.config.from_object('config') 加载）。
"""

from __future__ import annotations

import os
from pathlib import Path

# FeedbackPortal_Lite 项目根（本文件所在目录）
PROJECT_ROOT = Path(__file__).resolve().parent


def _default_sqlite_uri() -> str:
    inst = PROJECT_ROOT / "instance"
    inst.mkdir(parents=True, exist_ok=True)
    db_path = inst / "feedback.db"
    return "sqlite:///" + db_path.as_posix()


SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-in-production")
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL",
    _default_sqlite_uri(),
)
SQLALCHEMY_TRACK_MODIFICATIONS = False
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "change-me-admin")
