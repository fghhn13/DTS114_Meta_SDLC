# -*- coding: utf-8 -*-
"""反馈答卷持久化与查询。"""

from __future__ import annotations

from typing import List

from feedback_portal.extensions import db
from feedback_portal.repository.models import Feedback


class FeedbackRepository:
    def create(
        self,
        profile_id: int,
        radio_a: int,
        radio_b: int,
        multiselect_json: str,
        text_body: str,
    ) -> Feedback:
        fb = Feedback(
            profile_id=profile_id,
            radio_a=radio_a,
            radio_b=radio_b,
            multiselect_json=multiselect_json,
            text_body=text_body,
        )
        db.session.add(fb)
        db.session.commit()
        return fb

    def list_order_by_created_desc(self) -> List[Feedback]:
        return (
            db.session.query(Feedback)
            .order_by(Feedback.created_at.desc())
            .all()
        )

    def count_all(self) -> int:
        return db.session.query(Feedback).count()
