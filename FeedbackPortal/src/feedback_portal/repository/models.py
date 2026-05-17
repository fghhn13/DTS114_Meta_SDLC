# -*- coding: utf-8 -*-
"""
领域模型：用户档案与反馈答卷。

关系：一个 Profile 可对应多条 Feedback（演示统计；业务上可改为唯一约束）。
"""

from __future__ import annotations

from datetime import datetime

from feedback_portal.extensions import db


class Profile(db.Model):
    """前台用户提交的个人信息（进入反馈页面前置条件）。"""

    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(32), nullable=True)
    email = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    feedbacks = db.relationship(
        "Feedback",
        backref="profile",
        lazy="dynamic",
    )


class Feedback(db.Model):
    """标准题型答卷：两档单选、四档单选、多选(JSON 数组)、文本。"""

    __tablename__ = "feedbacks"

    id = db.Column(db.Integer, primary_key=True)
    profile_id = db.Column(
        db.Integer,
        db.ForeignKey("profiles.id"),
        nullable=False,
        index=True,
    )
    radio_a = db.Column(db.SmallInteger, nullable=False)
    radio_b = db.Column(db.SmallInteger, nullable=False)
    multiselect_json = db.Column(db.Text, nullable=False)
    text_body = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
