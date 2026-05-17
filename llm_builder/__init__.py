# -*- coding: utf-8 -*-
"""
llm_builder：按插槽向 FeedbackPortal_Skeleton 等脚手架注入 LLM 产出片段。

图像下载可选依赖 requests（见 requirements.txt）；其余以标准库为主。
"""

from .docker_generator import generate_docker_env
from .api_hub import get_api_config, is_image_api_configured, is_llm_configured
from .planner import BlueprintPlanner
from .html_modifier import inject_html
from .image_generator import generate_and_replace_image
from .js_modifier import inject_js
from .python_modifier import inject_python_constants

__all__ = [
    "BlueprintPlanner",
    "get_api_config",
    "is_image_api_configured",
    "is_llm_configured",
    "generate_and_replace_image",
    "generate_docker_env",
    "inject_html",
    "inject_js",
    "inject_python_constants",
]
