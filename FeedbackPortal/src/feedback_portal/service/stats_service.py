# -*- coding: utf-8 -*-
"""
统计聚合：依赖 repository 与常量，不引用 Flask request。
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from pkg.constants import LABELS_MULTI, LABELS_RADIO_A, LABELS_RADIO_B

from feedback_portal.repository.feedback_repository import FeedbackRepository
from feedback_portal.repository.models import Feedback
from feedback_portal.repository.profile_repository import ProfileRepository


def build_stats_payload(
    profile_repo: ProfileRepository,
    feedback_repo: FeedbackRepository,
) -> Dict[str, Any]:
    """构造后台图表与摘要所需的结构化数据。"""
    profile_count = profile_repo.count_all()
    feedback_count = feedback_repo.count_all()

    radio_a_counts = [0, 0]
    radio_b_counts = [0, 0, 0, 0]
    multi_counts = [0] * len(LABELS_MULTI)

    rows: List[Feedback] = feedback_repo.list_order_by_created_desc()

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
        if t:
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
