# -*- coding: utf-8 -*-
"""
前台 JSON API：个人信息与反馈提交（薄控制器，调用 service）。
"""

from __future__ import annotations

from typing import Any, Tuple

from flask import Blueprint, jsonify, request, session

from feedback_portal.repository.feedback_repository import FeedbackRepository
from feedback_portal.repository.profile_repository import ProfileRepository
from feedback_portal.service import feedback_service, profile_service

bp = Blueprint("api_public", __name__, url_prefix="/api")

_profile_repo = ProfileRepository()
_feedback_repo = FeedbackRepository()


def _json_error(message: str, code: int = 400) -> Tuple[Any, int]:
    return jsonify({"ok": False, "error": message}), code


@bp.route("/profile", methods=["POST"])
def submit_profile() -> Tuple[Any, int]:
    """JSON：full_name（必填）, phone, email（至少一项）。"""
    data = request.get_json(silent=True) or {}
    ok, err, pid = profile_service.create_profile(
        _profile_repo,
        str(data.get("full_name") or ""),
        str(data.get("phone") or ""),
        str(data.get("email") or ""),
    )
    if not ok or pid is None:
        return _json_error(err or "未知错误")

    session["profile_id"] = pid
    session.permanent = True
    return jsonify({"ok": True, "redirect": "/feedback"}), 200


@bp.route("/feedback", methods=["POST"])
def submit_feedback() -> Tuple[Any, int]:
    """提交标准题型反馈；须携带有效 session['profile_id']。"""
    pid = session.get("profile_id")
    data = request.get_json(silent=True) or {}
    ok, msg, code = feedback_service.submit_feedback(
        _feedback_repo,
        int(pid) if pid is not None else None,
        data,
    )
    if not ok:
        return _json_error(msg, code)

    session.pop("profile_id", None)
    return jsonify({"ok": True, "message": msg}), 200
