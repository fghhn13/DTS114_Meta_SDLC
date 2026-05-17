# -*- coding: utf-8 -*-
"""反馈提交：校验与持久化。"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

from feedback_portal.repository.feedback_repository import FeedbackRepository


def submit_feedback(
    repo: FeedbackRepository,
    profile_id: Optional[int],
    payload: Dict[str, Any],
) -> Tuple[bool, str, int]:
    """
    校验 JSON 并写入一条反馈。

    返回 (成功, 消息或错误文案, HTTP 状态码建议值)。
    """
    if not profile_id:
        return False, "请先完成个人信息填写", 403

    try:
        radio_a = int(payload.get("radio_a"))
        radio_b = int(payload.get("radio_b"))
    except (TypeError, ValueError):
        return False, "单选字段格式不正确", 400

    if radio_a not in (0, 1):
        return False, "单选模块 A 取值无效", 400
    if radio_b not in (0, 1, 2, 3):
        return False, "单选模块 B 取值无效", 400

    raw_multi = payload.get("multiselect")
    if not isinstance(raw_multi, list):
        return False, "多选模块必须为数组", 400

    cleaned: list[int] = []
    for x in raw_multi:
        try:
            i = int(x)
        except (TypeError, ValueError):
            continue
        if 0 <= i <= 4:
            cleaned.append(i)
    cleaned = sorted(set(cleaned))

    text_body = (payload.get("text") or "").strip()
    if len(text_body) < 4:
        return False, "文本反馈请至少输入 4 个字符", 400

    repo.create(
        profile_id=int(profile_id),
        radio_a=radio_a,
        radio_b=radio_b,
        multiselect_json=json.dumps(cleaned, ensure_ascii=False),
        text_body=text_body,
    )
    return True, "感谢您的反馈，数据已保存。", 200
