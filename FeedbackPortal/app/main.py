# -*- coding: utf-8 -*-
"""
应用入口：仅组装 Flask app 与开发服务器启动参数。

业务逻辑、蓝图注册均在 feedback_portal.factory.create_app。
"""

from __future__ import annotations

from feedback_portal.factory import create_app

app = create_app()


def main() -> None:
    app.run(host="0.0.0.0", port=5010, debug=True)


if __name__ == "__main__":
    main()
