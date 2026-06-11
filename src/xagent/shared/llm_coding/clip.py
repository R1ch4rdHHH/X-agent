# AI Generated Start
"""Context truncation limits for LLM coding prompts."""

ERROR_CLIP = 8000
SOURCE_CLIP = 12000
LOG_CLIP = 4000


def clip_text(text: str, limit: int) -> str:
    text = str(text or "")
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n...[truncated {len(text) - limit} chars]"
# AI Generated End
