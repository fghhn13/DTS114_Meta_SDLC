# -*- coding: utf-8 -*-
"""
前台页面路由：渲染模板与 Session 门禁。

未写入 session['profile_id'] 的用户禁止访问反馈页。
"""

from __future__ import annotations

from flask import Blueprint, redirect, render_template, session, url_for

bp = Blueprint("portal", __name__)


@bp.route("/")
def home() -> str:
    """公开首页：个人信息表单。"""
    return render_template("public_home.html")


@bp.route("/feedback")
def feedback_page() -> str:
    """反馈表单页：必须先完成个人信息。"""
    if "profile_id" not in session:
        return redirect(url_for("portal.home"))
    return render_template("public_feedback.html")


@bp.route("/internal/admin")
def admin_dashboard() -> str:
    """后台管理门户入口（弱隐藏路径）。"""
    return render_template("admin_dashboard.html")
