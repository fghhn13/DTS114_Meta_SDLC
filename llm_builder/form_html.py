# -*- coding: utf-8 -*-
"""根据 RequirementContext 生成反馈页横幅与题型区块 HTML。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Dict, List

if TYPE_CHECKING:
    from .planner import RequirementContext

BANNER_STATIC_FILENAME = "img/banners/feedback-banner.jpg"
BANNER_SAVE_PATH = "static/img/banners/feedback-banner.jpg"

_VALID_QUESTION_BLOCKS = frozenset({"radio_a", "radio_b", "multiselect", "text"})


def esc_html(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_feedback_banner_html() -> str:
    fn = BANNER_STATIC_FILENAME
    lines = [
        '    <div class="feedback-banner-wrap mb-3 shadow-sm" aria-busy="true" id="feedbackBannerWrap">',
        '      <img id="feedbackBannerImg" class="feedback-banner-img"',
        f'        src="{{{{ url_for(\'static\', filename=\'{fn}\') }}}}"',
        '        alt="反馈页横幅" width="1200" height="400" loading="eager" decoding="async">',
        '      <div class="feedback-banner-loading" id="feedbackBannerLoading">图片加载中…</div>',
        "    </div>",
    ]
    return "\n".join(lines)


def html_radio_a_block(ctx: "RequirementContext") -> str:
    q = esc_html(ctx.radio2_question or "（两选一题干）")
    y, n = esc_html(ctx.radio2_opt_yes), esc_html(ctx.radio2_opt_no)
    lines = [
        '      <div class="card shadow-sm mb-3">',
        '        <div class="card-header bg-white fw-semibold">两选一</div>',
        '        <div class="card-body">',
        f'          <p class="small text-muted mb-2">{q}</p>',
        '          <div class="form-check">',
        '            <input class="form-check-input" type="radio" name="radio_a" id="ra_yes" value="1" required>',
        f'            <label class="form-check-label" for="ra_yes">{y}</label>',
        "          </div>",
        '          <div class="form-check">',
        '            <input class="form-check-input" type="radio" name="radio_a" id="ra_no" value="0" required>',
        f'            <label class="form-check-label" for="ra_no">{n}</label>',
        "          </div>",
        '          <div class="invalid-feedback d-block">请选择一个选项。</div>',
        "        </div>",
        "      </div>",
    ]
    return "\n".join(lines)


def html_radio_b_block(ctx: "RequirementContext") -> str:
    q = esc_html(ctx.radio4_question or "（四选一题干）")
    opts = list(ctx.radio4_options[:4])
    while len(opts) < 4:
        opts.append(f"选项{len(opts)}")
    lines = [
        '      <div class="card shadow-sm mb-3">',
        '        <div class="card-header bg-white fw-semibold">四选一</div>',
        '        <div class="card-body">',
        f'          <p class="small text-muted mb-2">{q}</p>',
    ]
    for i, label in enumerate(opts):
        lines.append(
            f'          <div class="form-check"><input class="form-check-input" type="radio" '
            f'name="radio_b" id="rb{i}" value="{i}" required>'
            f'<label class="form-check-label" for="rb{i}">{esc_html(label)}</label></div>'
        )
    lines += [
        '          <div class="invalid-feedback d-block">请选择一个选项。</div>',
        "        </div>",
        "      </div>",
    ]
    return "\n".join(lines)


def html_multiselect_block(ctx: "RequirementContext") -> str:
    labels = list(ctx.multi_labels[:5])
    while len(labels) < 5:
        labels.append(f"维度{len(labels)}")
    lines = [
        '      <div class="card shadow-sm mb-3">',
        '        <div class="card-header bg-white fw-semibold">多选</div>',
        '        <div class="card-body">',
        '          <p class="small text-muted mb-2">您更关注哪些方面？（可多选）</p>',
    ]
    for i, label in enumerate(labels):
        lines.append(
            f'          <div class="form-check"><input class="form-check-input" type="checkbox" '
            f'name="multi" id="m{i}" value="{i}">'
            f'<label class="form-check-label" for="m{i}">{esc_html(label)}</label></div>'
        )
    lines += ["        </div>", "      </div>"]
    return "\n".join(lines)


def html_text_block(ctx: "RequirementContext") -> str:
    hint = esc_html(ctx.text_module_hint or "其它意见或建议（至少 4 字）")
    lines = [
        '      <div class="card shadow-sm mb-3">',
        '        <div class="card-header bg-white fw-semibold">文本反馈</div>',
        '        <div class="card-body">',
        f'          <label for="text_body" class="form-label">{hint}</label>',
        '          <textarea class="form-control" id="text_body" name="text_body" rows="5" '
        'required minlength="4" placeholder="请至少输入 4 个字符"></textarea>',
        '          <div class="invalid-feedback">请输入不少于 4 个字符的文本反馈。</div>',
        "        </div>",
        "      </div>",
    ]
    return "\n".join(lines)


_BLOCK_BUILDERS: Dict[str, Callable[["RequirementContext"], str]] = {
    "radio_a": html_radio_a_block,
    "radio_b": html_radio_b_block,
    "multiselect": html_multiselect_block,
    "text": html_text_block,
}


def normalize_question_order(order: List[str] | None) -> List[str]:
    default = ["radio_a", "radio_b", "multiselect", "text"]
    seen: set[str] = set()
    out: List[str] = []
    for bid in order or default:
        key = (bid or "").strip()
        if key in _VALID_QUESTION_BLOCKS and key not in seen:
            seen.add(key)
            out.append(key)
    return out or list(default)


def build_feedback_form_blocks_html(ctx: "RequirementContext") -> str:
    order = normalize_question_order(ctx.question_order)
    parts: List[str] = [
        f'      <input type="hidden" id="feedbackActiveBlocks" value="{",".join(order)}">',
    ]
    for bid in order:
        parts.append(_BLOCK_BUILDERS[bid](ctx))
    return "\n".join(parts)
