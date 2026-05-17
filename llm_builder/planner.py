# -*- coding: utf-8 -*-
"""
需求澄清与施工图生成（Interactive Planner）。

三段式状态机：需求澄清 -> 草案确认 -> 编译为 ``config.json``（默认 ``llm_builder/config.json``，
或通过 ``--output-dir`` 写入指定目录）。

**Mock 与依赖**
    追问/草案的 **Mock** 路径仅使用标准库。若配置了 ``.env`` 中的 LLM 变量，澄清与草案会经
    ``api_hub.planner_natural_language`` 调用真实 Chat（可能依赖项目中的 ``openai`` 等包）。

**日后接入真实 OpenAI / 其它网关**
    替换点：``_elicit_message_for_context``、``_draft_markdown_for_context``（已封装 ``api_hub``），
    或扩展 ``api_hub`` 后保持上述两函数签名不变。编译为 JSON 的确定性逻辑在
    ``compile_context_to_config`` / ``_compile_with_llm``；若需模型直接产出 JSON，在
    ``_compile_with_llm`` 内增加解析分支即可。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import textwrap
from dataclasses import asdict, dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import api_hub

# 真实 HTTP 调用封装于 ``api_hub``；本模块保留 Mock 作为降级路径。


class PlannerState(Enum):
    """规划器状态。"""

    ELICITATION = auto()
    PROPOSAL = auto()
    COMPILATION = auto()


@dataclass
class RequirementContext:
    """
    与 FeedbackPortal_Skeleton 脚手架物理能力对齐的上下文。

    约束：1 个门户门槛（姓名/手机/邮箱）、1 个两选一、1 个四选一、1 个多选（5 项）、
    1 个文本题、1 个 Banner 生图描述；后台图表与 LABELS_* / chart-kit 插槽对应。
    """

    raw_intent: str = ""
    system_title: str = ""
    portal_lead: str = ""
    feedback_title: str = ""
    feedback_lead: str = ""
    radio2_question: str = ""
    radio2_opt_yes: str = "是"
    radio2_opt_no: str = "否"
    radio4_question: str = ""
    radio4_options: List[str] = field(default_factory=list)
    multi_labels: List[str] = field(default_factory=list)
    text_module_hint: str = "其它意见或建议（至少 4 字）"
    banner_image_prompt: str = ""
    project_slug: str = ""
    host_port: int = 5010  # 默认 5010；澄清阶段不强制追问端口
    revision_notes: List[str] = field(default_factory=list)
    # 反馈页题型出现顺序（可省略某一类以实现「不是每次都出现全部题型」）
    question_order: List[str] = field(
        default_factory=lambda: ["radio_a", "radio_b", "multiselect", "text"]
    )


def call_llm_mock(
    prompt: str,
    *,
    phase: str,
    context: RequirementContext,
) -> str:
    """
    Mock 大模型：按 phase 返回追问、Markdown 草案或占位说明。

    :param prompt: 当前轮用户输入或拼接的上下文字符串。
    :param phase: ``elicit`` | ``draft`` | ``compile``。
    :param context: 已收集的需求上下文。
    :return: 展示给用户的自然语言文本。
    """
    _ = prompt
    if phase == "compile":
        return (
            "（Mock）编译阶段由本地 ``compile_context_to_config`` 生成 JSON，"
            "此处不返回模型文本。"
        )
    if phase == "draft":
        return _build_markdown_draft(context)
    if phase == "elicit":
        return _elicit_prompt_mock(context)
    # 未知 phase 时按澄清处理，保持向后兼容
    return _elicit_prompt_mock(context)


def _elicit_prompt_mock(ctx: RequirementContext) -> str:
    """根据缺失项生成产品经理式追问（Mock，可预测）。"""
    if not (ctx.system_title or "").strip():
        return textwrap.dedent(
            """
            【产品经理 Mock】您好，我先对齐一下范围：
            本脚手架固定包含：首页信息门槛、反馈页「两选一 + 四选一 + 五维多选 + 文本」、
            Banner 占位图、以及 Docker 端口与密钥生成。

            请先给系统起一个**正式名称**（将出现在首页大标题），一行即可。
            """
        ).strip()
    if not (ctx.radio2_question or "").strip():
        return textwrap.dedent(
            """
            【产品经理 Mock】接下来需要「两选一」题干的完整表述（例如：您是否愿意参与满意度回访？）。
            选项将固定为「是 / 否」，只需描述题干，一行即可。
            """
        ).strip()
    if not (ctx.radio4_question or "").strip():
        return textwrap.dedent(
            """
            【产品经理 Mock】需要「四选一」满意度题——请先写**题干**一行
            （例如：您对今日食堂整体满意度？）。
            """
        ).strip()
    if len(ctx.radio4_options) != 4:
        return textwrap.dedent(
            """
            【产品经理 Mock】请在同一行给出**四个选项**文案，用英文逗号分隔
            （顺序即 0~3 档，例如：非常满意,比较满意,一般,不满意）。
            """
        ).strip()
    if len(ctx.multi_labels) != 5:
        return textwrap.dedent(
            """
            【产品经理 Mock】多选模块需要 **5 个**关注点标签，请用英文逗号分隔一行输入
            （将对应后台横向条形图的 5 个维度）。
            """
        ).strip()
    if not (ctx.banner_image_prompt or "").strip():
        return textwrap.dedent(
            """
            【产品经理 Mock】请用**英文或 ASCII** 写一句 Banner 画面描述（宽屏、偏抽象即可），
            便于后续接入生图 API；当前 Mock 会下载占位摄影图。
            """
        ).strip()
    return "信息已收集完整，即将进入草案确认阶段。"


def _build_markdown_draft(ctx: RequirementContext) -> str:
    """由上下文拼 Markdown 草案（Mock，不调用外网）。"""
    r4 = " / ".join(ctx.radio4_options) if ctx.radio4_options else "（待填）"
    ml = "、".join(ctx.multi_labels) if ctx.multi_labels else "（待填）"
    notes = "\n".join(f"- {n}" for n in ctx.revision_notes) or "（无）"
    return textwrap.dedent(
        f"""
        # 系统设计草案（Mock 生成）

        ## 1. 门户与反馈页
        - **系统名称**：{ctx.system_title}
        - **首页引导**：{ctx.portal_lead or "（默认）"}
        - **反馈页标题**：{ctx.feedback_title or ctx.system_title}
        - **反馈页副文案**：{ctx.feedback_lead or "（默认）"}

        ## 2. 题型（与 API 字段对应）
        | 模块 | 说明 |
        |------|------|
        | 两选一 (radio_a) | {ctx.radio2_question}（{ctx.radio2_opt_yes}/{ctx.radio2_opt_no}） |
        | 四选一 (radio_b) | {ctx.radio4_question}；选项：{r4} |
        | 多选 (multiselect) | {ml} |
        | 文本 | {ctx.text_module_hint} |

        ## 3. Banner
        - **画面描述**：{ctx.banner_image_prompt}

        ## 4. 部署
        - **项目 slug**：{ctx.project_slug or _slugify(ctx.system_title)}
        - **宿主端口**：{ctx.host_port or 5010}

        ## 5. 修订记录
        {notes}
        """
    ).strip()


def _elicit_message_for_context(ctx: RequirementContext) -> str:
    """优先使用 ``api_hub`` 生成追问，失败或未配置时回退 Mock。"""
    if api_hub.is_llm_configured():
        try:
            reply = api_hub.planner_natural_language(
                "elicit", asdict(ctx), ctx.raw_intent
            )
            t = (reply or "").strip()
            if t and "信息已齐" not in t:
                return t
        except Exception as e:
            print(f"\n[planner] LLM 追问失败，改用 Mock：{e}\n")
    return _elicit_prompt_mock(ctx)


def _normalize_draft_markdown(text: str) -> str:
    """去掉模型常包裹的 ```markdown ... ``` 围栏，便于 Notebook 展示与 audit 文件阅读。"""
    t = (text or "").strip()
    m = re.match(r"^```(?:markdown|md)?\s*\n(.*)\n```\s*$", t, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    if t.startswith("```"):
        lines = t.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()
    return t


def _draft_markdown_for_context(ctx: RequirementContext) -> str:
    """优先使用 ``api_hub`` 生成 Markdown 草案，失败或未配置时回退本地模板。"""
    if api_hub.is_llm_configured():
        try:
            reply = api_hub.planner_natural_language("draft", asdict(ctx), "")
            if (reply or "").strip():
                return _normalize_draft_markdown(reply)
        except Exception as e:
            print(f"\n[planner] LLM 草案失败，改用 Mock：{e}\n")
    return _build_markdown_draft(ctx)


def preview_draft_markdown(ctx: RequirementContext) -> str:
    """
    公开预览：与 ``export_from_context`` 写入 ``draft_llm.md`` 的正文一致
    （若已配置 LLM 则含远程草案，否则为 Mock 模板）。
    """
    return _draft_markdown_for_context(ctx)


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-").lower()
    if s and s[0].isdigit():
        s = "p" + s
    if s:
        return s[:48]
    h = hashlib.sha256(name.encode("utf-8")).hexdigest()[:10]
    return f"portal-{h}"


def _is_requirement_complete(ctx: RequirementContext) -> bool:
    if not (ctx.system_title or "").strip():
        return False
    if not (ctx.radio2_question or "").strip():
        return False
    if not (ctx.radio4_question or "").strip() or len(ctx.radio4_options) != 4:
        return False
    if len(ctx.multi_labels) != 5:
        return False
    if not (ctx.banner_image_prompt or "").strip():
        return False
    return True


def _apply_elicit_line(ctx: RequirementContext, line: str) -> None:
    """将用户单行/多行回答写入上下文（Mock 解析规则，尽量宽容）。"""
    text = (line or "").strip()
    if not text:
        return
    if not (ctx.system_title or "").strip():
        ctx.system_title = text
        ctx.project_slug = _slugify(text)
        if not (ctx.feedback_title or "").strip():
            ctx.feedback_title = f"{text} · 反馈问卷"
        if not (ctx.portal_lead or "").strip():
            ctx.portal_lead = "步骤 1/2：请填写基本信息后进入反馈问卷。"
        if not (ctx.feedback_lead or "").strip():
            ctx.feedback_lead = "步骤 2/2：请完成下列题目（与后台统计字段对应）。"
        return
    if not (ctx.radio2_question or "").strip():
        ctx.radio2_question = text
        return
    if not (ctx.radio4_question or "").strip():
        ctx.radio4_question = text
        return
    if len(ctx.radio4_options) != 4:
        parts = [p.strip() for p in re.split(r"[，,、]", text) if p.strip()]
        if len(parts) >= 4:
            ctx.radio4_options = parts[:4]
        return
    if len(ctx.multi_labels) != 5:
        parts = [p.strip() for p in re.split(r"[，,、]", text) if p.strip()]
        if len(parts) >= 5:
            ctx.multi_labels = parts[:5]
        return
    if not (ctx.banner_image_prompt or "").strip():
        ctx.banner_image_prompt = text
        return
    if text.lower().startswith("port:"):
        try:
            p = int(text.split(":", 1)[1].strip())
            if 1 <= p <= 65535:
                ctx.host_port = p
        except (ValueError, IndexError):
            pass


def absorb_elicit_reply(ctx: RequirementContext, reply: str) -> None:
    """
    将用户一次输入（可含换行）写入上下文；优先处理四选一「题干 + 选项行」双行块。
    """
    blob = (reply or "").strip()
    if not blob:
        return
    need_r4 = len(ctx.radio4_options) != 4
    if need_r4 and (ctx.radio4_question or "").strip():
        lines = [x.strip() for x in blob.replace("\r", "").split("\n") if x.strip()]
        if len(lines) >= 2:
            parts = [p.strip() for p in lines[0].split(",") if p.strip()]
            if len(parts) >= 4:
                ctx.radio4_options = parts[:4]
                return
            parts2 = [p.strip() for p in lines[1].split(",") if p.strip()]
            if len(parts2) >= 4:
                ctx.radio4_options = parts2[:4]
                return
    for line in blob.split("\n"):
        _apply_elicit_line(ctx, line)


def compile_context_to_config(
    ctx: RequirementContext,
    *,
    target_root: str = "../FeedbackPortal_Skeleton",
) -> Dict[str, Any]:
    """
    将上下文**严格翻译**为 ``runner.run_from_config`` 可消费的 JSON 字典。

    不调用外网；字段与 ``config.example.json`` 对齐。

    :param target_root: 相对**配置文件所在目录**的注入根路径。默认 ``../FeedbackPortal_Skeleton``
        （配置文件放在 ``llm_builder/`` 时指向仓库内脚手架）。若配置与脚手架副本放在同一目录下，
        可设为 ``FeedbackPortal_Skeleton``。
    """
    from .form_html import (
        BANNER_SAVE_PATH,
        build_feedback_banner_html,
        build_feedback_form_blocks_html,
    )

    slug = (ctx.project_slug or _slugify(ctx.system_title)).strip() or "feedback-app"
    home_html = (
        f'<h1 class="h3 mb-4 text-center">{_esc_html(ctx.system_title)}</h1>\n'
        f'<p class="text-muted small text-center mb-4">'
        f'{_esc_html(ctx.portal_lead)}</p>'
    )
    fb_html = (
        f'<h1 class="h3 mb-2">{_esc_html(ctx.feedback_title)}</h1>\n'
        f'<p class="text-muted small mb-4">{_esc_html(ctx.feedback_lead)}</p>'
    )
    labels_a = [ctx.radio2_opt_yes, ctx.radio2_opt_no]
    labels_b = list(ctx.radio4_options[:4])
    labels_m = list(ctx.multi_labels[:5])
    js_block = (
        "    var a = safeBlock(s.radio_a, "
        f"{json.dumps(ctx.radio2_question, ensure_ascii=False)});\n"
        "    var b = safeBlock(s.radio_b, "
        f"{json.dumps(ctx.radio4_question, ensure_ascii=False)});\n"
        "    var m = safeBlock(s.multiselect, "
        f"{json.dumps('、'.join(labels_m), ensure_ascii=False)});"
    )
    return {
        "schema_version": 2,
        "target_root": target_root,
        "project_name": slug,
        "default_port": int(ctx.host_port or 5010),
        "steps": [
            {
                "modifier": "docker",
                "project_name": slug,
                "port": int(ctx.host_port or 5010),
            },
            {
                "modifier": "image",
                "image_prompt": ctx.banner_image_prompt,
                "save_path": BANNER_SAVE_PATH,
            },
            {
                "modifier": "html",
                "path": "templates/public_home.html",
                "slot": "PORTAL_HOME_COPY",
                "content": home_html,
            },
            {
                "modifier": "html",
                "path": "templates/public_feedback.html",
                "slot": "FEEDBACK_BANNER",
                "content": build_feedback_banner_html(),
            },
            {
                "modifier": "html",
                "path": "templates/public_feedback.html",
                "slot": "FEEDBACK_PAGE_HEADER",
                "content": fb_html,
            },
            {
                "modifier": "html",
                "path": "templates/public_feedback.html",
                "slot": "FEEDBACK_FORM_BLOCKS",
                "content": build_feedback_form_blocks_html(ctx),
            },
            {
                "modifier": "python",
                "path": "app.py",
                "slot": "LABELS_BLOCK",
                "constants": {
                    "LABELS_RADIO_A": labels_a,
                    "LABELS_RADIO_B": labels_b,
                    "LABELS_MULTI": labels_m,
                },
            },
            {
                "modifier": "js",
                "path": "static/js/admin/charts/chart-kit.js",
                "slot": "CHART_FALLBACK_STRINGS",
                "content": js_block,
            },
        ],
    }


def _esc_html(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


class BlueprintPlanner:
    """
    命令行交互式规划器：收集需求、确认草案、写出 config.json。

    Notebook 可复用：``elicit_until_complete`` / ``run_proposal_interactive`` /
    ``finalize_blueprint``，或一键 ``run_notebook_interactive_pipeline``。

    异常策略：用户输入空行时提示重试，不退出；仅 ``KeyboardInterrupt`` / EOF 中断循环。
    """

    def __init__(
        self,
        *,
        output_dir: Optional[Path] = None,
        output_config: Optional[Path] = None,
    ) -> None:
        self.context = RequirementContext()
        self.state = PlannerState.ELICITATION
        self._last_draft_markdown: str = ""
        pkg_dir = Path(__file__).resolve().parent

        if output_dir is not None:
            od = Path(output_dir).expanduser().resolve()
            od.mkdir(parents=True, exist_ok=True)
            self.output_config = od / "config.json"
        elif output_config is not None:
            self.output_config = Path(output_config).expanduser().resolve()
            self.output_config.parent.mkdir(parents=True, exist_ok=True)
        else:
            self.output_config = pkg_dir / "config.json"

    def _target_root_for_output(self) -> str:
        """
        与 ``config.json`` 所在目录对齐的 ``target_root``：
        配置在 ``llm_builder/`` 包内时用 ``../FeedbackPortal_Skeleton``；
        否则假定脚手架副本与配置文件同父目录（如 ``result/<ts>/``）。
        """
        pkg_dir = Path(__file__).resolve().parent
        if self.output_config.resolve().parent == pkg_dir:
            return "../FeedbackPortal_Skeleton"
        return "FeedbackPortal_Skeleton"

    def run(self) -> int:
        """
        启动交互主循环；成功写出配置文件返回 0，否则 1。
        """
        out_hint = self.output_config.resolve()
        print(
            textwrap.dedent(
                f"""
                ========== BlueprintPlanner（脚手架施工图交互）==========
                本工具将生成：{out_hint}
                编译通过后同目录写入 draft_llm.md（草案审计）。供 runner 执行注入。
                输入空行会提示重试；Ctrl+C 可中断退出。
                """
            ).strip()
        )
        if api_hub.is_llm_configured():
            cfg = api_hub.get_api_config()
            print(
                f"[planner] 已加载 LLM 配置：base={cfg.llm_base_url} model={cfg.llm_model} "
                f"key=…{cfg.llm_key_tail()}"
            )
        try:
            while True:
                if self.state == PlannerState.ELICITATION:
                    self._run_elicitation()
                    if _is_requirement_complete(self.context):
                        self.state = PlannerState.PROPOSAL
                elif self.state == PlannerState.PROPOSAL:
                    self._run_proposal()
                elif self.state == PlannerState.COMPILATION:
                    return self._run_compilation()
        except (KeyboardInterrupt, EOFError):
            print("\n已取消。")
            return 1

    def _run_elicitation(self) -> None:
        if not (self.context.raw_intent or "").strip():
            raw = input("请用一句话描述您的需求（例如：我要一个食堂反馈系统）：").strip()
            if not raw:
                print("（提示）请至少输入一些描述。")
                return
            self.context.raw_intent = raw

        msg = _elicit_message_for_context(self.context)
        print("\n" + msg + "\n")
        if _is_requirement_complete(self.context):
            return
        ans = input("您的回复（可直接多行粘贴；改端口可另起一行写 port:5012）：\n> ")
        if not (ans or "").strip():
            print("（提示）输入不能为空，请根据上文提示补充。")
            return
        absorb_elicit_reply(self.context, ans)

    def _run_proposal(self) -> None:
        draft = _draft_markdown_for_context(self.context)
        self._last_draft_markdown = draft
        print("\n---------- 草案（Markdown）----------\n")
        print(draft)
        print("\n------------------------------------\n")
        hint = (
            f'输入「确认」（或 ok / yes，不区分大小写）生成 {self.output_config.as_posix()}；\n'
            "其它任意文字视为**修改意见**：将退回需求澄清阶段并附带您的备注。"
        )
        print(hint)
        choice = input("> ").strip()
        if _is_confirm(choice):
            self.state = PlannerState.COMPILATION
            return
        if choice:
            self.context.revision_notes.append(choice)
        print("\n已记录修改意见，返回需求澄清阶段。\n")
        self.state = PlannerState.ELICITATION
        # 清空需重答的字段：保留 raw 与 system_title，要求重填题型与 Banner
        self.context.radio2_question = ""
        self.context.radio4_question = ""
        self.context.radio4_options = []
        self.context.multi_labels = []
        self.context.banner_image_prompt = ""

    def elicit_until_complete(self) -> None:
        """
        多轮澄清（Notebook / 脚本复用）：在 ``input()`` 可交互环境中循环追问，
        直到 ``RequirementContext`` 满足编译前置条件（与 CLI 澄清阶段一致）。
        """
        self.state = PlannerState.ELICITATION
        while not _is_requirement_complete(self.context):
            self._run_elicitation()

    def run_proposal_interactive(self) -> bool:
        """
        展示 Markdown 草案并读取确认或修改意见。

        :return: ``True`` 表示用户已确认，可调用 ``finalize_blueprint()``；``False`` 表示已退回澄清阶段。
        """
        self.state = PlannerState.PROPOSAL
        self._run_proposal()
        return self.state == PlannerState.COMPILATION

    def finalize_blueprint(self) -> int:
        """
        写入 ``config.json`` 与 ``draft_llm.md``。请在 ``run_proposal_interactive`` 返回 ``True`` 后调用。
        """
        if self.state != PlannerState.COMPILATION:
            print("⚠️  当前未处于「已确认」状态，请先完成澄清并通过草案确认。")
            return 1
        return self._run_compilation()

    def run_notebook_interactive_pipeline(self) -> int:
        """
        单格编排：澄清 → 草案（可多次退回重填）→ 编译落盘。成功返回 ``0``。
        """
        try:
            self.elicit_until_complete()
            while True:
                if self.run_proposal_interactive():
                    return self.finalize_blueprint()
                print("\n📝 已记录修改意见，请继续补充需求。\n")
                self.elicit_until_complete()
        except (KeyboardInterrupt, EOFError):
            print("\n已取消。")
            return 1

    def run_notebook_linear_pipeline(self, ctx: RequirementContext) -> Path:
        """
        单格线性流程（**无** ``input()`` 多轮澄清）：展示草案后直接编译落盘。

        ``ctx`` 须已包含编译所需字段（可用 Notebook 预填 ``RequirementContext``）。
        返回 ``config.json`` 绝对路径。
        """
        if not _is_requirement_complete(ctx):
            missing = []
            if not (ctx.system_title or "").strip():
                missing.append("system_title")
            if not (ctx.radio2_question or "").strip():
                missing.append("radio2_question")
            if not (ctx.radio4_question or "").strip() or len(ctx.radio4_options) != 4:
                missing.append("radio4_question/options")
            if len(ctx.multi_labels) != 5:
                missing.append("multi_labels(5)")
            if not (ctx.banner_image_prompt or "").strip():
                missing.append("banner_image_prompt")
            raise ValueError(
                "线性流程要求 RequirementContext 字段齐全，当前缺少: "
                + ", ".join(missing)
            )
        self.context = ctx
        draft = _draft_markdown_for_context(ctx)
        self._last_draft_markdown = draft
        print("\n---------- 草案（Markdown，线性预览）----------\n")
        print(draft)
        print("\n----------------------------------------------\n")
        self.state = PlannerState.COMPILATION
        self._write_compilation_artifacts()
        return self.output_config.resolve()

    def _compile_with_llm(self, ctx: RequirementContext) -> Dict[str, Any]:
        """
        将 ``RequirementContext`` 编译为 runner 可用的 JSON（稳定、可离线）。

        若将来需由模型直接产出 JSON，可在 ``api_hub`` 增加解析入口后在此接入。
        """
        return compile_context_to_config(ctx, target_root=self._target_root_for_output())

    def _write_compilation_artifacts(self) -> int:
        """写入 ``config.json`` 与 ``draft_llm.md``（编译阶段核心落盘逻辑）。"""
        _ = call_llm_mock("", phase="compile", context=self.context)
        cfg = self._compile_with_llm(self.context)
        self.output_config.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(cfg, ensure_ascii=False, indent=2)
        self.output_config.write_text(text + "\n", encoding="utf-8")
        draft_path = self.output_config.parent / "draft_llm.md"
        md_body = (self._last_draft_markdown or "").strip()
        if not md_body:
            print("⚠️  未缓存草案 Markdown，draft_llm.md 将仅含占位说明。")
            md_body = "# （无草案缓存：未经过草案确认流程或内容为空）\n"
        try:
            draft_path.write_text(md_body + "\n", encoding="utf-8")
        except OSError as e:
            print(f"⚠️  无法写入草案审计文件 {draft_path}: {e}")
        print(
            f"\n✅ 施工图纸生成完毕：{self.output_config.resolve()}\n"
            f"✅ 草案审计已写入：{draft_path.resolve()}\n"
            "准备交由执行器施工！示例命令：\n"
            f"  python -m llm_builder.runner --config {self.output_config.as_posix()}\n"
        )
        return 0

    def _run_compilation(self) -> int:
        return self._write_compilation_artifacts()

    @classmethod
    def export_from_context(
        cls,
        ctx: RequirementContext,
        output_dir: Path,
    ) -> Path:
        """
        非交互编译：等价于交互流程中用户在 PROPOSAL 确认后的 COMPILATION 产物。

        写入 ``output_dir/config.json`` 与 ``draft_llm.md``。返回 ``config.json`` 的绝对路径。
        """
        od = Path(output_dir).expanduser().resolve()
        od.mkdir(parents=True, exist_ok=True)
        p = cls(output_dir=od)
        p.context = ctx
        p._last_draft_markdown = _draft_markdown_for_context(ctx)
        p._write_compilation_artifacts()
        return p.output_config.resolve()


def _is_confirm(s: str) -> bool:
    t = (s or "").strip().lower()
    return t in ("确认", "确认。", "ok", "yes", "y", "是", "好的")


def main(argv: Optional[List[str]] = None) -> int:
    """CLI：``python -m llm_builder.planner [--output-dir DIR]``。"""
    if hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(encoding="utf-8")
            sys.stdout.reconfigure(encoding="utf-8")
        except (OSError, ValueError, AttributeError):
            pass
    parser = argparse.ArgumentParser(
        description="BlueprintPlanner：交互式生成 config.json（与 runner 契约一致）",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=str,
        default=None,
        metavar="DIR",
        help="本轮产物目录（将创建）；写入 config.json 与 draft_llm.md，且 target_root 指向同目录下 FeedbackPortal_Skeleton",
    )
    args = parser.parse_args(argv)
    out_dir: Optional[Path] = None
    if args.output_dir:
        out_dir = Path(args.output_dir).expanduser()
        if not out_dir.is_absolute():
            out_dir = (Path.cwd() / out_dir).resolve()
        else:
            out_dir = out_dir.resolve()
    return BlueprintPlanner(output_dir=out_dir).run()


if __name__ == "__main__":
    raise SystemExit(main())
