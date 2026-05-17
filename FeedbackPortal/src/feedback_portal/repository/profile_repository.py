# -*- coding: utf-8 -*-
"""用户档案持久化。"""

from __future__ import annotations

from feedback_portal.extensions import db
from feedback_portal.repository.models import Profile


class ProfileRepository:
    def create(
        self,
        full_name: str,
        phone: str | None,
        email: str | None,
    ) -> Profile:
        prof = Profile(
            full_name=full_name,
            phone=phone or None,
            email=email or None,
        )
        db.session.add(prof)
        db.session.commit()
        return prof

    def count_all(self) -> int:
        return db.session.query(Profile).count()
