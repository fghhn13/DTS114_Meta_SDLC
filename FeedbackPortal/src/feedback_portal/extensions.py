# -*- coding: utf-8 -*-
"""
扩展对象集中声明，避免 models 与工厂之间循环引用。

db 在应用工厂中 init_app；各层通过 import extensions.db 使用。
"""

from __future__ import annotations

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
