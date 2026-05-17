# -*- coding: utf-8 -*-
"""
快速校验：施工图 ``config.json`` 里**会参与 runner 注入**的字段，是否已出现在目标脚手架目录的对应文件中。

说明（为何「API 草案」和站点可能不一致）
----------------------------------------
``planner_natural_language(..., phase="draft")`` 返回的是**展示用 Markdown**，Notebook 里
**没有**把它写回 ``compile_context_to_config``；真正注入站点的是 **JSON 里各 step 的
content / constants / image_prompt**，它们由 ``RequirementContext`` 确定性编译而来。
因此 LLM 在草案里改写的标题/段落若未同步到 ``ctx``，**不会**出现在结果站里。
本脚本不调用外网，只比对「config ↔ 磁盘上的副本」。

用法（仓库根 ``Survey_Feedback_SDLC``）::

    python verify_result_injection.py
    python verify_result_injection.py --dir result/20260515_093611
    python verify_result_injection.py --config result/20260515_093611/config.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _repo_root() -> Path:
    here = Path(__file__).resolve().parent
    if (here / "dev_toolbox.py").is_file():
        return here
    raise RuntimeError("请在 Survey_Feedback_SDLC 仓库根目录运行本脚本")


def _pick_config_path(repo: Path, explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_absolute():
            p = (repo / p).resolve()
        if p.is_dir():
            p = p / "config.json"
        if not p.is_file():
            raise FileNotFoundError(f"找不到配置文件: {p}")
        return p
    result = repo / "result"
    if result.is_dir():
        candidates = sorted(
            result.glob("*/config.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True,
        )
        if candidates:
            return candidates[0]
    fallback = repo / "llm_builder" / "config.json"
    if fallback.is_file():
        return fallback.resolve()
    raise FileNotFoundError(
        "未找到 result/*/config.json 或 llm_builder/config.json；"
        "请用 --dir 或 --config 指定路径"
    )


def _resolve_target_root(cfg: Dict[str, Any], config_path: Path) -> Path:
    rel = (cfg.get("target_root") or ".").strip() or "."
    tr = Path(rel)
    if not tr.is_absolute():
        tr = (config_path.parent / tr).resolve()
    return tr


def _norm_ws(s: str) -> str:
    return "\n".join(line.rstrip() for line in s.replace("\r\n", "\n").splitlines()).strip()


def _check_html(step: Dict[str, Any], root: Path) -> Tuple[bool, str]:
    content = step.get("content")
    rel = step.get("path") or step.get("relative_path")
    slot = step.get("slot") or step.get("slot_tag")
    if not rel or content is None:
        return False, "html 步骤缺少 path 或 content"
    fp = (root / rel).resolve()
    if not fp.is_file():
        return False, f"文件不存在: {fp}"
    body = fp.read_text(encoding="utf-8")
    if f"LLM_SLOT:{slot}" not in body:
        return False, f"{fp} 中未找到插槽标记 LLM_SLOT:{slot}"
    needle = _norm_ws(str(content))
    hay = _norm_ws(body)
    if needle not in hay:
        return False, f"{fp} 内未找到 config 中该步的 HTML 片段（slot={slot}）"
    return True, f"OK html slot={slot} -> {fp.name}"


def _check_python(step: Dict[str, Any], root: Path) -> Tuple[bool, str]:
    consts = step.get("constants") or {}
    rel = step.get("path") or step.get("relative_path")
    slot = step.get("slot") or step.get("slot_tag")
    if not rel or not consts:
        return False, "python 步骤缺少 path 或 constants"
    fp = (root / rel).resolve()
    if not fp.is_file():
        return False, f"文件不存在: {fp}"
    text = fp.read_text(encoding="utf-8")
    for name, val in consts.items():
        if not isinstance(val, (list, tuple)):
            continue
        line = f"{name} = {repr(list(val))}"
        if line not in text:
            return False, f"{fp} 中未找到预期行: {line[:120]}..."
    return True, f"OK python slot={slot} -> {fp.name}"


def _check_js(step: Dict[str, Any], root: Path) -> Tuple[bool, str]:
    content = step.get("content")
    rel = step.get("path") or step.get("relative_path")
    slot = step.get("slot") or step.get("slot_tag")
    if not rel or content is None:
        return False, "js 步骤缺少 path 或 content"
    fp = (root / rel).resolve()
    if not fp.is_file():
        return False, f"文件不存在: {fp}"
    needle = _norm_ws(str(content))
    hay = _norm_ws(fp.read_text(encoding="utf-8"))
    if needle not in hay:
        return False, f"{fp} 内未找到 config 中该步的 JS 片段（slot={slot}）"
    return True, f"OK js slot={slot} -> {fp.name}"


def _check_image(step: Dict[str, Any], root: Path) -> Tuple[bool, str]:
    rel = step.get("save_path") or step.get("path")
    if not rel:
        return False, "image 步骤缺少 save_path"
    fp = (root / rel).resolve()
    if not fp.is_file():
        return False, f"Banner 文件不存在: {fp}"
    n = fp.stat().st_size
    if n < 200:
        return False, f"Banner 过小 ({n} bytes)，可能仅为占位图: {fp}"
    return True, f"OK image -> {fp.relative_to(root)} ({n} bytes)"


def _check_draft_audit(config_path: Path) -> List[str]:
    """若存在 draft_llm.md，提示其与注入链路的关系。"""
    draft = config_path.parent / "draft_llm.md"
    out: List[str] = []
    if draft.is_file():
        out.append(
            f"[提示] 发现 {draft.name}（LLM 草案，仅供人工对照；"
            "当前流水线不会把其正文自动写入 HTML/JSON 步骤）"
        )
    return out


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 config.json 与已注入脚手架文件是否一致")
    parser.add_argument(
        "--config",
        "-c",
        default=None,
        help="config.json 路径；默认取 result 下最新一轮",
    )
    parser.add_argument(
        "--dir",
        "-d",
        default=None,
        help="某次运行目录（内含 config.json），等价于 --config <dir>/config.json",
    )
    args = parser.parse_args(argv)

    repo = _repo_root()
    cfg_path = _pick_config_path(repo, args.config or args.dir)
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    target_root = _resolve_target_root(data, cfg_path)

    print(f"config:      {cfg_path}")
    print(f"target_root: {target_root}")
    if not target_root.is_dir():
        print(f"[FAIL] target_root 不是目录: {target_root}", file=sys.stderr)
        return 1

    for line in _check_draft_audit(cfg_path):
        print(line)

    steps: List[Dict[str, Any]] = data.get("steps") or []
    all_ok = True
    for i, step in enumerate(steps):
        mod = (step.get("modifier") or "").strip().lower()
        ok, msg = True, ""
        if mod == "html":
            ok, msg = _check_html(step, target_root)
        elif mod == "python":
            ok, msg = _check_python(step, target_root)
        elif mod == "js":
            ok, msg = _check_js(step, target_root)
        elif mod == "image":
            ok, msg = _check_image(step, target_root)
        elif mod == "docker":
            compose = target_root / "docker-compose.yml"
            ok, msg = (
                (True, f"OK docker（已跳过内容校验，存在 compose={compose.is_file()}）")
                if compose.is_file() or (target_root / "Dockerfile").is_file()
                else (False, "docker：未找到 docker-compose.yml 或 Dockerfile")
            )
        else:
            ok, msg = True, f"(skip) 未知或未校验 modifier={mod!r} step={i}"
        tag = "OK" if ok else "FAIL"
        print(f"  [{tag}] step {i} {mod}: {msg}")
        if not ok:
            all_ok = False

    if all_ok:
        print("\n结论：config 中的 html/python/js/image（及 docker 文件存在性）已与磁盘副本对齐。")
        print(
            "若你期望的是「Chat 草案里的改写字句」出现在网页上，请把对应文案写进 "
            "RequirementContext / compile 逻辑；草案本身不会自动注入。"
        )
        return 0
    print("\n结论：存在不一致或未注入项，请先成功运行 runner 再执行本脚本。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
