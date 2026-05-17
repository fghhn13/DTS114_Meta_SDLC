# -*- coding: utf-8 -*-
"""
集中管理对外 API：从**仓库根目录** ``.env`` 与当前进程环境变量读取配置，
封装 OpenAI **兼容**的 Chat Completions 与 Images Generations。

设计目标
--------
- 单一入口文件，便于替换网关、模型名与鉴权方式。
- Chat / Images 使用官方 ``openai`` 库的 ``OpenAI`` 客户端（与 ``from openai import OpenAI`` 等价用法）；
  生图若返回 ``url``，再用 ``urllib`` 拉取二进制。

环境变量（优先级：**进程环境** 覆盖 ``.env`` 文件）
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
``APIFREE_API_KEY`` / ``OPENAI_API_KEY`` / ``LLM_API_KEY``
    任选一作为 Chat（及默认 Image）的 Bearer Token。

``APIFREE_BASE_URL`` / ``OPENAI_BASE_URL`` / ``LLM_BASE_URL``
    兼容网关根路径（勿尾缀 ``/`` 亦可）。未设置时：若配置了 ``APIFREE_API_KEY`` 则默认
    ``https://api.apifree.ai/v1``，否则 ``https://api.openai.com/v1``。

``LLM_MODEL``
    Chat 模型 id，默认 ``openai/gpt-5.2``（与 APIFree 等网关路由前缀一致）。

``IMAGE_MODEL`` / ``IMAGE_API_KEY`` / ``IMAGE_BASE_URL``
    生图；Key 与 Base 未设置时回退到 Chat 的 Key 与 Chat 的 base。

``LLM_USE_MOCK_ONLY``
    设为 ``1`` / ``true`` / ``yes`` 时，``is_llm_configured()`` 为假，规划器不调用 Chat。
"""

from __future__ import annotations

import base64
import json
import os
import re
import ssl
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional
from urllib.request import Request, urlopen

_REPO_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATH = _REPO_ROOT / ".env"


def repo_root() -> Path:
    """``blueeprint_web`` 根目录（含 ``.env`` 与 ``llm_builder/``）。"""
    return _REPO_ROOT


def load_env_file(path: Path) -> Dict[str, str]:
    """
    解析 ``KEY=VALUE`` 行（支持可选引号、行尾注释 ``#``），忽略 ``export `` 前缀。
    不写入 ``os.environ``。
    """
    out: Dict[str, str] = {}
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, _, rest = line.partition("=")
        key = k.strip()
        val = rest.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if "#" in val:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        if key:
            out[key] = val
    return out


def merged_env() -> Dict[str, str]:
    """``.env`` 先加载，再由 ``os.environ`` 覆盖（同名键以环境变量为准）。"""
    base = load_env_file(_ENV_PATH)
    for k, v in os.environ.items():
        if v is not None and str(v).strip() != "":
            base[k] = str(v).strip()
    return base


def _first_nonempty(env: Mapping[str, str], keys: tuple[str, ...]) -> str:
    for k in keys:
        v = (env.get(k) or "").strip()
        if v:
            return v
    return ""


def _bool_env(env: Mapping[str, str], key: str) -> bool:
    return (env.get(key) or "").strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class ApiHubConfig:
    """运行时可序列化快照，便于调试打印（勿打印完整 api_key）。"""

    llm_api_key: str
    llm_base_url: str
    llm_model: str
    image_api_key: str
    image_base_url: str
    image_model: str
    mock_llm_only: bool

    def llm_key_tail(self, n: int = 6) -> str:
        k = self.llm_api_key
        if not k:
            return ""
        return k[-n:] if len(k) > n else "*" * len(k)


def get_api_config(env: Optional[Mapping[str, str]] = None) -> ApiHubConfig:
    e = dict(env) if env is not None else merged_env()
    llm_key = _first_nonempty(
        e,
        ("APIFREE_API_KEY", "OPENAI_API_KEY", "LLM_API_KEY"),
    )
    base = _first_nonempty(
        e,
        ("APIFREE_BASE_URL", "OPENAI_BASE_URL", "LLM_BASE_URL"),
    ).rstrip("/")
    if not base:
        base = (
            "https://api.apifree.ai/v1"
            if _first_nonempty(e, ("APIFREE_API_KEY",))
            else "https://api.openai.com/v1"
        )
    model = (e.get("LLM_MODEL") or "openai/gpt-5.2").strip()
    img_key = _first_nonempty(e, ("IMAGE_API_KEY",)) or llm_key
    img_base = _first_nonempty(e, ("IMAGE_BASE_URL",)) or base
    img_base = img_base.rstrip("/")
    img_model = (e.get("IMAGE_MODEL") or "dall-e-3").strip()
    mock_only = _bool_env(e, "LLM_USE_MOCK_ONLY")
    return ApiHubConfig(
        llm_api_key=llm_key,
        llm_base_url=base,
        llm_model=model,
        image_api_key=img_key,
        image_base_url=img_base,
        image_model=img_model,
        mock_llm_only=mock_only,
    )


def is_llm_configured(cfg: Optional[ApiHubConfig] = None) -> bool:
    c = cfg or get_api_config()
    return bool(c.llm_api_key) and not c.mock_llm_only


def is_image_api_configured(cfg: Optional[ApiHubConfig] = None) -> bool:
    c = cfg or get_api_config()
    return bool(c.image_api_key)


def _require_openai_sdk():
    try:
        from openai import OpenAI

        return OpenAI
    except ImportError as e:
        raise RuntimeError("请安装 openai SDK：pip install openai") from e


def _llm_openai_client(c: ApiHubConfig, *, timeout_sec: int):
    OpenAI = _require_openai_sdk()
    org = (merged_env().get("OPENAI_ORGANIZATION") or "").strip()
    kw: Dict[str, Any] = {
        "api_key": c.llm_api_key,
        "base_url": c.llm_base_url.rstrip("/"),
        "timeout": float(timeout_sec),
        "max_retries": 0,
    }
    if org:
        kw["organization"] = org
    return OpenAI(**kw)


def _image_openai_client(c: ApiHubConfig, *, timeout_sec: int):
    OpenAI = _require_openai_sdk()
    return OpenAI(
        api_key=c.image_api_key,
        base_url=c.image_base_url.rstrip("/"),
        timeout=float(timeout_sec),
        max_retries=0,
    )


def chat_completion(
    messages: List[Dict[str, str]],
    *,
    temperature: float = 0.6,
    cfg: Optional[ApiHubConfig] = None,
    timeout_sec: int = 120,
) -> str:
    """
    OpenAI 兼容 ``POST {base}/chat/completions``，返回 assistant 纯文本内容。
    """
    c = cfg or get_api_config()
    if not c.llm_api_key:
        raise RuntimeError("未配置 LLM API Key（APIFREE_API_KEY / OPENAI_API_KEY / LLM_API_KEY）")
    client = _llm_openai_client(c, timeout_sec=timeout_sec)
    try:
        from openai import APIConnectionError, APIError, APITimeoutError

        resp = client.chat.completions.create(
            model=c.llm_model,
            messages=messages,
            temperature=temperature,
            stream=False,
        )
    except APIError as e:
        detail = ""
        if getattr(e, "body", None) is not None:
            try:
                detail = str(e.body)[:800]
            except Exception:
                detail = str(e)[:800]
        else:
            detail = (getattr(e, "message", None) or str(e))[:800]
        code = getattr(e, "status_code", None) or "?"
        raise RuntimeError(f"Chat HTTP {code}: {detail}") from e
    except (APIConnectionError, APITimeoutError) as e:
        raise RuntimeError(f"Chat 网络错误: {e}") from e
    choices = getattr(resp, "choices", None) or []
    if not choices:
        err = getattr(resp, "error", None)
        if err:
            raise RuntimeError(f"Chat 网关错误: {err}")
        raise RuntimeError(f"Chat 响应结构异常（无 choices）: {resp!r}")
    try:
        return str(choices[0].message.content).strip()
    except (AttributeError, IndexError, TypeError) as e:
        raise RuntimeError(f"Chat 响应结构异常: {resp!r}") from e


def planner_natural_language(
    phase: str,
    context_dict: Dict[str, Any],
    user_tail: str,
    *,
    cfg: Optional[ApiHubConfig] = None,
) -> str:
    """
    供 ``BlueprintPlanner`` 在澄清 / 草案阶段调用：根据阶段与上下文生成一段中文自然语言。
    """
    ctx_json = json.dumps(context_dict, ensure_ascii=False, indent=2)
    if phase == "elicit":
        sys_prompt = (
            "你是资深产品经理，正在收集「单页反馈门户」需求。"
            "脚手架固定能力：首页门槛字段、反馈页含两选一(是/否)、四选一(四档)、"
            "多选(5 个标签)、文本题、Banner 英文描述、Docker 端口等。\n"
            "下面是当前已收集的 JSON 上下文；请根据缺失项，用**中文**向用户提出**唯一、简短**的下一条追问"
            "（不要罗列清单，一段话即可）。若信息已足够进入草案，请只输出一行：「信息已齐」。\n"
            f"上下文：\n{ctx_json}"
        )
    elif phase == "draft":
        sys_prompt = (
            "你是技术写作者。根据下列 JSON 上下文，输出一份**Markdown** 系统设计草案："
            "含门户与反馈页标题、题型表（对应 radio_a / radio_b / multiselect）、Banner 描述、部署 slug 与端口。\n"
            f"上下文：\n{ctx_json}"
        )
    else:
        raise ValueError(f"planner_natural_language 不支持 phase={phase!r}")
    user_msg = (user_tail or "").strip() or "（本轮无额外用户说明）"
    return chat_completion(
        [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.5,
        cfg=cfg,
        timeout_sec=120,
    )


def try_generate_image_bytes(
    image_prompt: str,
    *,
    size: str = "1024x1024",
    cfg: Optional[ApiHubConfig] = None,
    timeout_sec: int = 180,
) -> Optional[bytes]:
    """
    通过 ``openai`` 客户端调用 ``images/generations``；未配置 Key 时返回 ``None``。
    支持响应中 ``b64_json`` 或 ``url``（再 GET 拉取）。
    """
    c = cfg or get_api_config()
    if not c.image_api_key:
        return None
    prompt = (image_prompt or "").strip() or "abstract wide banner"
    client = _image_openai_client(c, timeout_sec=timeout_sec)
    from openai import APIConnectionError, APIError, APITimeoutError

    item0: Any = None
    for response_format in ("b64_json", "url"):
        try:
            out = client.images.generate(
                model=c.image_model,
                prompt=prompt,
                n=1,
                size=size,
                response_format=response_format,  # type: ignore[arg-type]
            )
            data = getattr(out, "data", None) or []
            if not data:
                continue
            item0 = data[0]
            break
        except (APIError, APIConnectionError, APITimeoutError, OSError, TypeError, ValueError):
            item0 = None
            continue
    if item0 is None:
        return None
    b64 = getattr(item0, "b64_json", None)
    if b64:
        try:
            return base64.b64decode(str(b64))
        except Exception:
            return None
    img_url = getattr(item0, "url", None)
    if not img_url:
        return None
    try:
        req = Request(str(img_url), headers={"User-Agent": "llm_builder/api_hub"})
        with urlopen(req, timeout=timeout_sec, context=ssl.create_default_context()) as resp:
            return resp.read()
    except Exception:
        return None
