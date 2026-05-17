# -*- coding: utf-8 -*-
"""API 端到端测试（Flask test_client）。"""

from __future__ import annotations

from pathlib import Path

from feedback_portal.factory import create_app


def test_api_smoke_flow(tmp_path: Path) -> None:
    db_path = tmp_path / "e2e.db"

    class TestConfig:
        SECRET_KEY = "smoke-secret-key"
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + db_path.as_posix()
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        ADMIN_TOKEN = "smoke-admin-ascii"

    app = create_app(TestConfig)
    c = app.test_client()

    r = c.get("/feedback", follow_redirects=False)
    assert r.status_code == 302

    r = c.post(
        "/api/profile",
        json={"full_name": "Smoke", "phone": "13900000000"},
    )
    assert r.status_code == 200 and r.get_json().get("ok"), r.get_data(
        as_text=True
    )

    r = c.get("/feedback")
    assert r.status_code == 200

    r = c.post(
        "/api/feedback",
        json={
            "radio_a": 1,
            "radio_b": 2,
            "multiselect": [0, 2],
            "text": "smoke test feedback text",
        },
    )
    assert r.status_code == 200 and r.get_json().get("ok"), r.get_data(
        as_text=True
    )

    r = c.get("/feedback", follow_redirects=False)
    assert r.status_code == 302

    r = c.get("/api/admin/stats")
    assert r.status_code == 401

    r = c.get(
        "/api/admin/stats",
        headers={"Authorization": "Bearer wrong"},
    )
    assert r.status_code == 401

    token = TestConfig.ADMIN_TOKEN
    r = c.get(
        "/api/admin/stats",
        headers={"Authorization": "Bearer " + token},
    )
    assert r.status_code == 200, r.get_data(as_text=True)
    body = r.get_json()
    assert body.get("ok") and "data" in body
    assert body["data"].get("feedback_count", 0) >= 1

    r = c.get("/internal/admin")
    assert r.status_code == 200
