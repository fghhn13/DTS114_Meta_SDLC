# -*- coding: utf-8 -*-
"""个人信息提交：校验与建档。"""

from __future__ import annotations

from typing import Optional, Tuple

from feedback_portal.repository.profile_repository import ProfileRepository


def create_profile(
    repo: ProfileRepository,
    full_name: str,
    phone: str,
    email: str,
) -> Tuple[bool, str, Optional[int]]:
    """
    校验并创建档案。

    返回 (成功, 错误信息, profile_id)。成功时错误信息为空字符串。
    """
    name = (full_name or "").strip()
    phone = (phone or "").strip()
    email = (email or "").strip()

    if not name:
        return False, "请填写姓名", None
    if not phone and not email:
        return False, "请至少填写手机号或邮箱中的一项", None

    prof = repo.create(
        full_name=name,
        phone=phone or None,
        email=email or None,
    )
    return True, "", prof.id
