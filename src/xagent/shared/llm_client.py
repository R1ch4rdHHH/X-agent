# AI Generated Start
"""OpenAI-compatible LLM client."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import OpenAI

from xagent.shared.config import load_config

_DEFAULT_BASE = "https://api.openai.com/v1"

# 全局注入：所有经 chat_completion 的调用均附加中文输出约束
_CHINESE_OUTPUT_SYSTEM = (
    "【全局语言约束】你的自然语言说明、推理过程、错误提示、摘要等必须使用简体中文。"
    "若任务要求输出 JSON、YAML 或其它结构化文本：语法所需的英文键名、类型名、代码标识符可保持英文；"
    "所有面向人阅读的字符串值（如 rationale、description、summary、label、reasoning 等）须使用中文。"
)


def _messages_with_chinese_locale(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = [{"role": "system", "content": _CHINESE_OUTPUT_SYSTEM}]
    out.extend(messages)
    return out


def _llm_settings(config: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = config or load_config()
    llm = dict(cfg.get("llm") or {})
    api_key = (llm.get("api_key") or os.environ.get("LLM_API_KEY") or "").strip()
    base_url = (llm.get("base_url") or os.environ.get("BASE_URL") or "").strip()
    model = (llm.get("model") or os.environ.get("BASE_MODEL") or "gpt-4o").strip()
    if not base_url:
        base_url = _DEFAULT_BASE
    return {
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "temperature": float(llm.get("temperature", 0.2)),
        "max_tokens": int(llm.get("max_tokens", 4096)),
        "timeout_sec": float(llm.get("timeout_sec", 120)),
    }


def create_client(config: dict[str, Any] | None = None) -> OpenAI:
    s = _llm_settings(config)
    return OpenAI(api_key=s["api_key"], base_url=s["base_url"], timeout=s["timeout_sec"])


def chat_completion(
    messages: list[dict[str, str]],
    *,
    config: dict[str, Any] | None = None,
    client: OpenAI | None = None,
    project_id: str | None = None,
    module: str | None = None,
    label: str | None = None,
    stream_progress: bool = True,
) -> str:
    s = _llm_settings(config)
    c = client or create_client(config)
    messages_out = _messages_with_chinese_locale(messages)
    use_stream = bool(stream_progress and project_id and module and s.get("api_key"))
    if use_stream:
        try:
            return _chat_completion_stream(
                c,
                s,
                messages_out,
                project_id=project_id,
                module=module,
                label=label or module,
            )
        except Exception:
            from xagent.shared.llm_progress import clear_llm_activity

            clear_llm_activity(project_id)
    resp = c.chat.completions.create(
        model=s["model"],
        messages=messages_out,
        temperature=s["temperature"],
        max_tokens=s["max_tokens"],
    )
    text = (resp.choices[0].message.content or "").strip()
    if project_id and module:
        from xagent.shared.llm_trace import append_llm_trace

        append_llm_trace(
            project_id,
            module=module,
            label=label or module,
            messages=messages_out,
            response=text,
        )
    return text


def _chat_completion_stream(
    client: OpenAI,
    settings: dict[str, Any],
    messages_out: list[dict[str, str]],
    *,
    project_id: str,
    module: str,
    label: str,
) -> str:
    from xagent.shared.llm_progress import clear_llm_activity, set_llm_activity, update_llm_activity
    from xagent.shared.llm_trace import append_llm_trace

    set_llm_activity(project_id, module=module, label=label)
    parts: list[str] = []
    stream = client.chat.completions.create(
        model=settings["model"],
        messages=messages_out,
        temperature=settings["temperature"],
        max_tokens=settings["max_tokens"],
        stream=True,
    )
    for chunk in stream:
        choice = chunk.choices[0] if chunk.choices else None
        if not choice:
            continue
        delta = getattr(choice.delta, "content", None) or ""
        if not delta:
            continue
        parts.append(delta)
        update_llm_activity(project_id, delta_text=delta)
    text = "".join(parts).strip()
    clear_llm_activity(project_id)
    append_llm_trace(
        project_id,
        module=module,
        label=label,
        messages=messages_out,
        response=text,
    )
    return text


def parse_json_response(text: str) -> dict[str, Any]:
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    raw = fenced.group(1) if fenced else text.strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start >= 0 and end > start:
        raw = raw[start : end + 1]
    return json.loads(raw)
# AI Generated End
