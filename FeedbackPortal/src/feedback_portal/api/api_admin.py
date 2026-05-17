# -*- coding: utf-8 -*-
"""
后台统计 API：鉴权 + 调用统计服务。
"""

from __future__ import annotations

from typing import Any, Tuple

from flask import Blueprint, current_app, jsonify, request

from feedback_portal.repository.feedback_repository import FeedbackRepository
from feedback_portal.repository.profile_repository import ProfileRepository
from feedback_portal.service.stats_service import build_stats_payload

bp = Blueprint("api_admin", __name__, url_prefix="/api/admin")

_profile_repo = ProfileRepository()
_feedback_repo = FeedbackRepository()


def _check_bearer() -> bool:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return False
    token = auth[7:].strip()
    expected = (current_app.config.get("ADMIN_TOKEN") or "").strip()
    if not expected:
        return False
    return token == expected


@bp.route("/stats", methods=["GET"])
def stats() -> Tuple[Any, int]:
    if not _check_bearer():
        return jsonify({"ok": False, "error": "未授权"}), 401
    payload = build_stats_payload(_profile_repo, _feedback_repo)
    return jsonify({"ok": True, "data": payload}), 200
