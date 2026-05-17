# -*- coding: utf-8 -*-
"""
Flask 应用工厂：配置、扩展、蓝图、CORS、建表。
"""

from __future__ import annotations

from pathlib import Path

from flask import Flask
from flask_cors import CORS

from configs.settings import Config, PROJECT_ROOT
from feedback_portal.api.api_admin import bp as admin_api_bp
from feedback_portal.api.api_public import bp as api_public_bp
from feedback_portal.api.public_pages import bp as portal_bp
from feedback_portal.extensions import db


def create_app(config_object: type | None = None) -> Flask:
    """
    :param config_object: 可选配置类（测试传入）；默认使用 configs.settings.Config。
    """
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
    )
    app.config.from_object(config_object or Config)

    Path(PROJECT_ROOT / "instance").mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    app.register_blueprint(portal_bp)
    app.register_blueprint(api_public_bp)
    app.register_blueprint(admin_api_bp)

    with app.app_context():
        db.create_all()

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    return app
