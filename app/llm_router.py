\
import os
from typing import List, Dict, Any
from litellm import completion

SUPPORTED = {
    # You can add more models here. The "provider" string comes from the client.
    "openai": {
        "default_model": "gpt-4o-mini",
        "model_map": {
            "fast": "gpt-4o-mini",
            "quality": "gpt-4o",
        },
    },
    "anthropic": {
        "default_model": "claude-3-5-haiku-latest",
        "model_map": {
            "fast": "claude-3-5-haiku-latest",
            "quality": "claude-3-5-sonnet-latest",
        },
    },
    "gemini": {
        "default_model": "gemini/gemini-1.5-flash",
        "model_map": {
            "fast": "gemini/gemini-1.5-flash",
            "quality": "gemini/gemini-1.5-pro",
        },
    },
}

def build_prompt(user_text: str, guidance: str | None) -> str:
    return f"""
You are a meticulous presentation content designer.
Transform the user's text into a slide outline in strict JSON.

Rules:
- Do not invent facts.
- Use concise, scannable bullets.
- Titles must fit on a single line.
- Optionally include speaker_notes as helpful guidance; keep it brief.
- Target 5–15 slides unless guidance suggests otherwise.
- Combine or split topics as needed for clarity.

If GUIDANCE is provided, honor it for tone/structure/use-case.

Return JSON with this schema:
{{
  "slides": [
    {{
      "title": "string",
      "bullets": ["string", "..."],
      "speaker_notes": "optional string"
    }}
  ]
}}

USER_TEXT:
{user_text}

GUIDANCE:
{guidance or ""}
""".strip()

def call_llm(provider: str, api_key: str, user_text: str, guidance: str | None) -> Dict[str, Any]:
    if provider not in SUPPORTED:
        raise ValueError(f"Unsupported provider: {provider}")
    info = SUPPORTED[provider]
    model = info["default_model"]

    # LiteLLM supports passing api_key directly.
    prompt = build_prompt(user_text, guidance)

    resp = completion(
        model=model,
        api_key=api_key,
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=2000,
    )
    # LiteLLM normalizes to OpenAI format
    content = resp.choices[0].message["content"]  # type: ignore
    import json
    try:
        data = json.loads(content)
        assert isinstance(data, dict) and "slides" in data
        return data
    except Exception:
        # Fallback: wrap as a single-slide deck if JSON couldn't be parsed
        return {"slides": [{"title": "Summary", "bullets": [content[:1500]], "speaker_notes": ""}]}

