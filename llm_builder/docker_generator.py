# -*- coding: utf-8 -*-
"""
Docker 相关文件生成：在脚手架根目录写入 .env，并按项目名/端口调整 docker-compose.yml。

- .env：随机 SECRET_KEY、仅 ASCII 的 ADMIN_TOKEN，以及 FEEDBACK_HOST_PORT。
- docker-compose.yml：将默认宿主端口占位改为传入端口，并将服务名 web 改为基于 project_name 的合法服务名，降低多项目同机冲突概率。

若 docker-compose.yml 不存在则跳过 YAML 修改并告警；.env 始终尝试写入。
"""

from __future__ import annotations

import re
import secrets
import string
import warnings
from pathlib import Path


def _random_secret_key() -> str:
    return secrets.token_urlsafe(48)


def _random_admin_token() -> str:
    """仅可打印 ASCII，适配浏览器 Authorization 头约束。"""
    alphabet = string.ascii_letters + string.digits + "-_"
    return "".join(secrets.choice(alphabet) for _ in range(28))


def _service_slug(project_name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", project_name.strip()).strip("-").lower()
    if not s:
        s = "web"
    if s[0].isdigit():
        s = "p" + s
    return s[:48]


def generate_docker_env(target_root: str | Path, project_name: str, port: int) -> bool:
    """
    在 target_root 下生成/覆盖 .env，并尽量更新 docker-compose.yml 中的端口与服务名。

    :param target_root: 脚手架根目录（如 FeedbackPortal_Skeleton）。
    :param project_name: 项目显示名，用于派生 compose 服务名。
    :param port: 宿主机映射端口（容器内仍为 5010 时，映射写为 ``{port}:5010``）。
    :return: .env 写入成功为 True；YAML 更新失败仅告警，不强制返回 False（除非根目录不可写）。
    """
    root = Path(target_root).resolve()
    if not root.is_dir():
        warnings.warn(f"[docker_generator] target_root 不是目录: {root}", stacklevel=2)
        return False

    try:
        port_int = int(port)
    except (TypeError, ValueError):
        warnings.warn(f"[docker_generator] 非法 port={port!r}，使用 5010", stacklevel=2)
        port_int = 5010

    env_path = root / ".env"
    env_text = (
        f"# 由 llm_builder.docker_generator 自动生成（含随机密钥，勿提交到公开仓库）\n"
        f"SECRET_KEY={_random_secret_key()}\n"
        f"ADMIN_TOKEN={_random_admin_token()}\n"
        f"FEEDBACK_HOST_PORT={port_int}\n"
        f"# 可选：便于人工识别\n"
        f"PROJECT_NAME={project_name}\n"
    )
    try:
        env_path.write_text(env_text, encoding="utf-8")
        print(f"[docker_generator] 已写入 {env_path}")
    except OSError as e:
        warnings.warn(f"[docker_generator] 写入 .env 失败: {e}", stacklevel=2)
        return False

    compose_path = root / "docker-compose.yml"
    if not compose_path.is_file():
        warnings.warn(
            f"[docker_generator] 未找到 {compose_path}，跳过 YAML 修改", stacklevel=2
        )
        return True

    try:
        text = compose_path.read_text(encoding="utf-8")
    except OSError as e:
        warnings.warn(f"[docker_generator] 读取 compose 失败: {e}", stacklevel=2)
        return True

    svc = _service_slug(project_name)
    # 替换 services: 下第一个服务名（无论当前是 web 还是上次生成的名称）
    new_text, n_svc = re.subn(
        r"(services:\s*\n)(\s*)([a-zA-Z0-9_-]+)(\s*:)",
        rf"\1\2{svc}\4",
        text,
        count=1,
    )
    if n_svc != 1:
        warnings.warn(
            "[docker_generator] 未匹配到 services: 下的服务名行，YAML 服务名未改",
            stacklevel=2,
        )
        new_text = text

    # 端口：匹配 compose 中带引号、带缩进的端口行
    m_port = re.search(
        r'^(\s*)-\s*"\$\{FEEDBACK_HOST_PORT:-\d+\}:5010"\s*$',
        new_text,
        flags=re.MULTILINE,
    )
    if m_port:
        indent = m_port.group(1)
        line = f'{indent}- "${{FEEDBACK_HOST_PORT:-{port_int}}}:5010"'
        new_text2 = new_text[: m_port.start()] + line + new_text[m_port.end() :]
    else:
        new_text2, n_port = re.subn(
            r"\$\{FEEDBACK_HOST_PORT:-\d+\}:5010",
            f"${{FEEDBACK_HOST_PORT:-{port_int}}}:5010",
            new_text,
            count=1,
        )
        if n_port == 0:
            new_text2, n_port2 = re.subn(
                r"(\d+):5010",
                f"{port_int}:5010",
                new_text,
                count=1,
            )
            if n_port2 == 0:
                warnings.warn(
                    "[docker_generator] 未识别 compose 端口行格式，端口未改",
                    stacklevel=2,
                )
                new_text2 = new_text

    try:
        compose_path.write_text(new_text2, encoding="utf-8")
        print(f"[docker_generator] 已更新 {compose_path}（服务名≈{svc}，默认宿主端口={port_int}）")
    except OSError as e:
        warnings.warn(f"[docker_generator] 写回 compose 失败: {e}", stacklevel=2)
        return False

    return True
