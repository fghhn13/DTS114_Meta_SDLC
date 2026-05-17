# -*- coding: utf-8 -*-
"""
FeedbackPortal_Lite — 单文件后端入口。

本文件合并自旧版 FeedbackPortal 中以下位置（已废弃蓝图 / Service / Repository / Factory）：
- 应用初始化与 CORS：原 src/feedback_portal/factory.py
- 门户页面路由：原 src/feedback_portal/api/public_pages.py（/、/feedback 门禁、/internal/admin）
- 前台 JSON API：原 src/feedback_portal/api/api_public.py
- 后台统计 API：原 src/feedback_portal/api/api_admin.py
- 个人信息校验与建档：原 src/feedback_portal/service/profile_service.py +
  repository/profile_repository.py（此处直接用 db.session）
- 反馈提交校验与写入：原 src/feedback_portal/service/feedback_service.py +
  repository/feedback_repository.py
- 统计聚合 JSON：原 src/feedback_portal/service/stats_service.py +
  pkg/constants.py（标签常量内联于本文件下方）
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from flask import Flask, current_app, jsonify, redirect, render_template, request, session, url_for
from flask_cors import CORS

import config as app_config
from models import Feedback, Profile, db

# ---------------------------------------------------------------------------
# 合并自 FeedbackPortal/pkg/constants.py（统计图表坐标轴与后台 JSON 约定）
# LLM 注入区：由 llm_builder 按 slot「LABELS_BLOCK」替换下列三行赋值，勿改边界注释行。
# ---------------------------------------------------------------------------
# [LLM_SLOT:LABELS_BLOCK]
LABELS_RADIO_A = ['是', '否']
LABELS_RADIO_B = ['非常满意', '比较满意', '一般', '不满意']
LABELS_MULTI = ['口味', '价格', '卫生', '排队', '环境']
# [/LLM_SLOT:LABELS_BLOCK]

app = Flask(
    __name__,
    template_folder=str(app_config.PROJECT_ROOT / "templates"),
    static_folder=str(app_config.PROJECT_ROOT / "static"),
)
app.config.from_object("config")

Path(app_config.PROJECT_ROOT / "instance").mkdir(parents=True, exist_ok=True)
db.init_app(app)


def _json_error(message: str, code: int = 400) -> Tuple[Any, int]:
    """合并自原 api_public._json_error。"""
    return jsonify({"ok": False, "error": message}), code


def _build_stats_payload() -> Dict[str, Any]:
    """合并自原 service/stats_service.build_stats_payload（原经 Repository 查询，此处内联）。"""
    profile_count = db.session.query(Profile).count()
    feedback_count = db.session.query(Feedback).count()

    radio_a_counts = [0, 0]
    radio_b_counts = [0, 0, 0, 0]
    multi_counts = [0] * len(LABELS_MULTI)

    rows: List[Feedback] = (
        db.session.query(Feedback).order_by(Feedback.created_at.desc()).all()
    )

    for fb in rows:
        if fb.radio_a in (0, 1):
            radio_a_counts[fb.radio_a] += 1
        if 0 <= fb.radio_b <= 3:
            radio_b_counts[fb.radio_b] += 1
        try:
            arr = json.loads(fb.multiselect_json)
            if isinstance(arr, list):
                for idx in arr:
                    if isinstance(idx, int) and 0 <= idx < len(multi_counts):
                        multi_counts[idx] += 1
        except json.JSONDecodeError:
            continue

    recent_texts: List[str] = []
    for fb in rows[:5]:
        t = (fb.text_body or "").strip()
        if t and t != "（本场次未展示文本题）":
            recent_texts.append(t[:200] + ("…" if len(t) > 200 else ""))

    return {
        "profile_count": profile_count,
        "feedback_count": feedback_count,
        "radio_a": {
            "title": "单选模块 A（是/否）",
            "labels": LABELS_RADIO_A,
            "values": radio_a_counts,
        },
        "radio_b": {
            "title": "单选模块 B（四档满意度）",
            "labels": LABELS_RADIO_B,
            "values": radio_b_counts,
        },
        "multiselect": {
            "title": "多选模块（各选项被勾选次数）",
            "labels": LABELS_MULTI,
            "values": multi_counts,
        },
        "text": {
            "title": "文本反馈模块",
            "count": feedback_count,
            "recent": recent_texts,
        },
    }


def _check_admin_bearer() -> bool:
    """合并自原 api_admin._check_bearer。"""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return False
    token = auth[7:].strip()
    expected = (current_app.config.get("ADMIN_TOKEN") or "").strip()
    if not expected:
        return False
    return token == expected


# ---------------------------------------------------------------------------
# 门户页面（合并自 public_pages.py；原 Blueprint「portal」已改为函数名即端点）
# ---------------------------------------------------------------------------


@app.route("/")
def home() -> str:
    """原 portal.home：首页个人信息表单。"""
    return render_template("public_home.html")


@app.route("/feedback")
def feedback_page() -> str:
    """原 portal.feedback_page：Session 门禁，未填 profile 则重定向首页。"""
    if "profile_id" not in session:
        return redirect(url_for("home"))
    return render_template("public_feedback.html")


@app.route("/internal/admin")
def admin_dashboard() -> str:
    """原 portal.admin_dashboard：管理看板 HTML（模板内 url_for('admin_dashboard')）。"""
    return render_template("admin_dashboard.html")


# ---------------------------------------------------------------------------
# 前台 API（合并自 api_public.py，前缀 /api）
# ---------------------------------------------------------------------------


@app.route("/api/profile", methods=["POST"])
def submit_profile() -> Tuple[Any, int]:
    """
    原 api_public.submit_profile + profile_service.create_profile。
    校验与写库逻辑内联于此。
    """
    data = request.get_json(silent=True) or {}
    name = (str(data.get("full_name") or "")).strip()
    phone = (str(data.get("phone") or "")).strip()
    email = (str(data.get("email") or "")).strip()

    if not name:
        return _json_error("请填写姓名")
    if not phone and not email:
        return _json_error("请至少填写手机号或邮箱中的一项")

    prof = Profile(
        full_name=name,
        phone=phone or None,
        email=email or None,
    )
    db.session.add(prof)
    db.session.commit()
    session["profile_id"] = prof.id
    session.permanent = True
    return jsonify({"ok": True, "redirect": "/feedback"}), 200


@app.route("/api/feedback", methods=["POST"])
def submit_feedback() -> Tuple[Any, int]:
    """
    原 api_public.submit_feedback + feedback_service.submit_feedback。
    成功后会话清除 profile_id（与原行为一致）。
    """
    pid = session.get("profile_id")
    if not pid:
        return _json_error("请先完成个人信息填写", 403)

    data = request.get_json(silent=True) or {}
    _valid_blocks = frozenset({"radio_a", "radio_b", "multiselect", "text"})
    _skip_text = "（本场次未展示文本题）"

    raw_active = data.get("active_blocks")
    if isinstance(raw_active, list):
        active = [str(x).strip() for x in raw_active if str(x).strip() in _valid_blocks]
    else:
        active = list(_valid_blocks)
    if not active:
        active = list(_valid_blocks)

    if "radio_a" in active:
        try:
            radio_a = int(data.get("radio_a"))
        except (TypeError, ValueError):
            return _json_error("单选模块 A 格式不正确")
        if radio_a not in (0, 1):
            return _json_error("单选模块 A 取值无效")
    else:
        radio_a = -1

    if "radio_b" in active:
        try:
            radio_b = int(data.get("radio_b"))
        except (TypeError, ValueError):
            return _json_error("单选模块 B 格式不正确")
        if radio_b not in (0, 1, 2, 3):
            return _json_error("单选模块 B 取值无效")
    else:
        radio_b = -1

    cleaned: list[int] = []
    if "multiselect" in active:
        raw_multi = data.get("multiselect")
        if not isinstance(raw_multi, list):
            return _json_error("多选模块必须为数组")
        for x in raw_multi:
            try:
                i = int(x)
            except (TypeError, ValueError):
                continue
            if 0 <= i <= 4:
                cleaned.append(i)
        cleaned = sorted(set(cleaned))

    if "text" in active:
        text_body = (data.get("text") or "").strip()
        if len(text_body) < 4:
            return _json_error("文本反馈请至少输入 4 个字符")
    else:
        text_body = _skip_text

    fb = Feedback(
        profile_id=int(pid),
        radio_a=radio_a,
        radio_b=radio_b,
        multiselect_json=json.dumps(cleaned, ensure_ascii=False),
        text_body=text_body,
    )
    db.session.add(fb)
    db.session.commit()
    session.pop("profile_id", None)
    return jsonify({"ok": True, "message": "感谢您的反馈，数据已保存。"}), 200


# ---------------------------------------------------------------------------
# 后台 API（合并自 api_admin.py）
# ---------------------------------------------------------------------------


@app.route("/api/admin/stats", methods=["GET"])
def admin_stats() -> Tuple[Any, int]:
    """原 api_admin.stats：Bearer 鉴权 + 聚合 JSON。"""
    if not _check_admin_bearer():
        return jsonify({"ok": False, "error": "未授权"}), 401
    payload = _build_stats_payload()
    return jsonify({"ok": True, "data": payload}), 200


# ---------------------------------------------------------------------------
# 启动时建表 + CORS（合并自 factory.py）
# ---------------------------------------------------------------------------
with app.app_context():
    db.create_all()

CORS(app, resources={r"/api/*": {"origins": "*"}})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5010, debug=True)
