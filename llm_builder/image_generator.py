# -*- coding: utf-8 -*-
"""
图像生成与落盘：若仓库根 ``.env`` 配置了生图 Key（见 ``api_hub``），则优先调用
OpenAI 兼容 ``/images/generations``；否则为 Mock（Picsum / urllib 占位图）。

依赖：优先使用 requests 下载；若未安装 requests，则降级为 urllib.request（标准库）。
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Optional


def _download_mock_placeholder(image_prompt: str, timeout_sec: int = 45) -> Optional[bytes]:
    """
    Mock：根据画面描述拼接到占位图 URL（不消耗生图 API）。

    使用 Picsum Lorem 固定尺寸图片；若 requests 不可用或网络失败，改用 urllib.request；
    仍失败则返回 None，由上层决定是否写入本地最小占位文件。
    """
    _ = image_prompt  # 预留：真实 API 将使用该提示词
    url = "https://picsum.photos/1200/400"
    try:
        import requests

        r = requests.get(url, timeout=timeout_sec, allow_redirects=True)
        r.raise_for_status()
        return r.content
    except Exception as e1:
        warnings.warn(
            f"[image_generator] requests 下载失败，尝试 urllib：{e1}",
            stacklevel=2,
        )
        try:
            from urllib.error import HTTPError, URLError
            from urllib.request import Request, urlopen

            req = Request(url, headers={"User-Agent": "llm_builder/1.0"})
            with urlopen(req, timeout=timeout_sec) as resp:
                return resp.read()
        except (HTTPError, URLError, OSError, TimeoutError) as e2:
            warnings.warn(
                f"[image_generator] urllib 下载仍失败，将使用 1x1 PNG 降级：{e2}",
                stacklevel=2,
            )
            return _minimal_png_bytes()


def _minimal_png_bytes() -> bytes:
    """1x1 透明 PNG 的最小合法字节序列（完全离线降级）。"""
    return (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
        b"\x00\x00\x05\x00\x01\r\n-\xdb\x00\x00\x00\x00IEND\xaeB`\x82"
    )


def generate_and_replace_image(
    image_prompt: str,
    save_path: str | Path,
    *,
    timeout_sec: int = 180,
) -> bool:
    """
    根据 image_prompt 获取图片字节并**强制覆盖**写入 save_path。

    - **真实 API**：当 ``api_hub.is_image_api_configured()`` 为真时优先尝试（超时 ``timeout_sec``）。
    - **Mock**：API 未配置或失败时下载占位图或 1x1 PNG。
    """
    path = Path(save_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        warnings.warn(f"[image_generator] 无法创建目录 {path.parent}: {e}", stacklevel=2)
        return False

    data: Optional[bytes] = None
    try:
        from . import api_hub

        data = api_hub.try_generate_image_bytes(image_prompt, timeout_sec=timeout_sec)
    except Exception as e:
        warnings.warn(f"[image_generator] 真实生图 API 调用异常，将降级：{e}", stacklevel=2)
    if data is None:
        data = _download_mock_placeholder(image_prompt, timeout_sec=timeout_sec)
    if data is None:
        data = _minimal_png_bytes()

    try:
        path.write_bytes(data)
    except OSError as e:
        warnings.warn(f"[image_generator] 写入失败 {path}: {e}", stacklevel=2)
        return False

    print(f"[image_generator] OK -> {path} ({len(data)} bytes)")
    return True
