"""Dialogue translation into Haitian Creole with an LLM (OpenAI Chat Completions, JSON mode)."""
from __future__ import annotations

import json

from ..config import Settings
from .base import NotConfigured, ProviderError, request

# Natural spoken Kreyòl runs at roughly 5-6 syllables per second; we ask for lines that fit the slot.
SYLLABLES_PER_SECOND = 5.5

SYSTEM_PROMPT = """You are a native Haitian Creole (Kreyòl Ayisyen) dubbing translator and script adapter.
You translate film and video dialogue so a Haitian voice actor can perform it naturally.

Rules:
- Write natural, spoken Haitian Creole as people actually talk in Haiti today — not French, not a word-for-word
  calque of the source, and not "frenchified" Kreyòl. Prefer everyday Kreyòl words and idioms
  (e.g. "Kijan ou ye?", "M pa konnen", "Sa k pase?", "Pa gen pwoblèm", "Mwen renmen w anpil").
- Use the official orthography (IPN / Akademi Kreyòl Ayisyen): è, ò, an, en, on, ou, ch, j, y; no silent
  French letters. Use short pronoun forms where speech would (m, w, l, n, y) and full forms where natural.
- Keep the speaker's tone, register, emotion and intent (formal/informal, jokes, anger, tenderness).
- Keep names of people, brands and places. Adapt idioms to an equivalent Haitian expression.
- DUBBING TIMING: each line must be speakable in its time slot. Stay at or under the given syllable budget.
  If the literal translation is too long, rephrase more concisely while keeping the meaning.
- Write numbers as they would be spoken when that helps the voice actor.
- Do not add explanations, quotes, stage directions or notes. One translated line per input line.

Respond with JSON only:
{"source_language": "<English name of the language of the input>",
 "segments": [{"id": <same id>, "kreyol": "<Haitian Creole line>"}]}"""


def syllable_budget(seconds: float) -> int:
    return max(2, int(round(seconds * SYLLABLES_PER_SECOND)))


def build_user_message(segments: list[dict], source_language: str | None, context: str = "") -> str:
    lines = [{"id": s["id"], "speaker": s.get("speaker", "A"), "seconds": round(s["end"] - s["start"], 2),
              "max_syllables": syllable_budget(s["end"] - s["start"]), "text": s["text"]} for s in segments]
    head = f"Source language (detected): {source_language or 'unknown — identify it'}\n"
    if context.strip():
        head += f"Context from the user about this video: {context.strip()[:1000]}\n"
    return head + "Translate these dialogue lines into Haitian Creole:\n" + json.dumps(lines, ensure_ascii=False)


def parse_response(content: str, ids: list[int]) -> tuple[str | None, dict[int, str]]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise ProviderError("The translation model returned invalid JSON; please retry.", provider="openai") from e
    out: dict[int, str] = {}
    for item in data.get("segments") or []:
        try:
            out[int(item["id"])] = " ".join(str(item.get("kreyol", "")).split())
        except (KeyError, TypeError, ValueError):
            continue
    missing = [i for i in ids if not out.get(i)]
    if missing:
        raise ProviderError(f"The translation is missing lines {missing[:8]}; please retry.", provider="openai")
    return data.get("source_language"), out


def _call(settings: Settings, model: str, segments: list[dict], source_language: str | None, context: str) -> tuple:
    body = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": build_user_message(segments, source_language, context)}],
    }
    if not model.startswith(("gpt-5", "o1", "o3", "o4")):  # reasoning models reject a custom temperature
        body["temperature"] = 0.3
    resp = request("OpenAI translation", "POST", f"{settings.openai_base_url}/chat/completions",
                   headers={"Authorization": f"Bearer {settings.openai_api_key}"}, json=body, timeout=300)
    try:
        content = resp.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise ProviderError("Unexpected response from the translation model.", provider="openai") from e
    return parse_response(content or "", [s["id"] for s in segments])


def translate(settings: Settings, segments: list[dict], source_language: str | None, context: str = "") -> dict:
    if not settings.openai_api_key:
        raise NotConfigured("Translation is not configured: set OPENAI_API_KEY on the server.")
    if not segments:
        return {"source_language": source_language, "lines": {}}
    from .openai_models import translate_model

    model = translate_model(settings)
    lines: dict[int, str] = {}
    lang = source_language
    batch = 40  # keep each request small enough for reliable JSON
    for i in range(0, len(segments), batch):
        chunk = segments[i:i + batch]
        # earlier lines give the model the conversation so far
        ctx = context
        if i:
            prev = " / ".join(f"{s['text']} => {lines.get(s['id'], '')}" for s in segments[max(0, i - 6):i])
            ctx = (context + "\nPrevious lines (original => Kreyòl): " + prev)[:1500]
        for attempt in range(2):
            try:
                got_lang, got = _call(settings, model, chunk, lang, ctx)
                break
            except ProviderError as e:
                # status None = invalid JSON or missing lines: asking once more usually fixes it
                retryable = e.status is None or e.status in (429, 500, 502, 503, 504)
                if attempt == 1 or not retryable:
                    raise
        lines.update(got)
        lang = lang or got_lang
    return {"source_language": lang, "lines": lines, "model": model}
