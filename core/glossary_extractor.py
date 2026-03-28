"""
glossary_extractor.py — AI-powered term extraction from chapter text.

Sends the chapter text to Claude and asks it to extract named entities
(characters, locations, terms) with suggested translations.
Returns a list of candidate entries for user review before saving.
"""

import json
import anthropic

MODEL = "claude-sonnet-4-5"
MAX_TOKENS = 2048

SYSTEM_PROMPT = """Ты — редактор литературного перевода с английского на русский.
Твоя задача — извлечь из текста все значимые именованные сущности и предложить их перевод.

Извлекай:
- Имена персонажей (люди, существа, боги, духи)
- Топонимы (города, страны, локации, здания, горы, реки)
- Специфические термины (магические системы, артефакты, организации, титулы, расы, существа)

НЕ извлекай:
- Обычные слова из словаря
- Местоимения и обращения (he, she, sir, my lord — если не являются именами)
- Термины, которые уже есть в переданном глоссарии

Для каждой сущности укажи:
- original: точное написание из текста (первая буква заглавная)
- translation: предложенный перевод на русский
- category: одно из "character", "location", "term"
- notes: краткая заметка если полезна (пол персонажа, суть термина), или пустая строка

Отвечай ТОЛЬКО валидным JSON-массивом, без пояснений и markdown-обёрток.
Пример: [{"original": "Aldric", "translation": "Олдрик", "category": "character", "notes": "главный герой"}, ...]
Если сущностей нет — верни пустой массив: []"""


def extract_terms(
    api_key: str,
    text: str,
    existing_glossary: list[dict],
) -> list[dict]:
    """
    Extract named entities from text using Claude.

    Args:
        api_key: Anthropic API key
        text: Original (English) chapter text
        existing_glossary: Already saved glossary entries (to avoid duplicates)

    Returns:
        List of dicts: [{original, translation, category, notes}, ...]
    """
    client = anthropic.Anthropic(api_key=api_key)

    # Build user message
    parts = []

    if existing_glossary:
        lines = ["Уже существующие записи в глоссарии (НЕ предлагай их повторно):"]
        for e in existing_glossary:
            lines.append(f"  {e['original']} -> {e['translation']}")
        parts.append("\n".join(lines))

    # Limit text to ~6000 words to keep costs low
    words = text.split()
    if len(words) > 6000:
        text = " ".join(words[:6000]) + "\n[...текст обрезан для анализа...]"

    parts.append(f"Текст для анализа:\n\n{text}")

    user_message = "\n\n".join(parts)

    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw = "".join(
        block.text for block in response.content if hasattr(block, "text")
    ).strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        entries = json.loads(raw)
    except json.JSONDecodeError:
        return []

    # Validate and sanitise
    result = []
    existing_originals = {e["original"].lower() for e in existing_glossary}
    seen = set()

    for item in entries:
        if not isinstance(item, dict):
            continue
        orig = str(item.get("original", "")).strip()
        trans = str(item.get("translation", "")).strip()
        cat = str(item.get("category", "term")).strip()
        notes = str(item.get("notes", "")).strip()

        if not orig or not trans:
            continue
        if orig.lower() in existing_originals:
            continue
        if orig.lower() in seen:
            continue
        if cat not in ("character", "location", "term"):
            cat = "term"

        seen.add(orig.lower())
        result.append({
            "original": orig,
            "translation": trans,
            "category": cat,
            "notes": notes,
        })

    return result
