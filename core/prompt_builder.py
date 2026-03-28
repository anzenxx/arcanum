"""
Builds the system prompt for translation.
The system prompt is designed for Prompt Caching:
the large static block (instructions + glossary) gets cache_control=ephemeral.
"""

from data import db_manager

CATEGORY_LABELS = {
    "character": "ПЕРСОНАЖИ",
    "location":  "ЛОКАЦИИ И МЕСТА",
    "term":      "ТЕРМИНЫ И ЛЕКСИКА",
}

GENRE_HINTS = {
    "fantasy":  "Текст является фэнтези-произведением. Сохраняй возвышенный, эпический тон там, где он присутствует.",
    "romance":  "Текст является романтическим произведением. Передавай эмоциональность и лиричность оригинала.",
    "action":   "Текст является экшн-произведением. Сохраняй ритм и динамику боевых и напряжённых сцен.",
    "horror":   "Текст является хоррор-произведением. Передавай атмосферу тревоги и напряжения.",
    "scifi":    "Текст является научной фантастикой. Точно передавай технические термины.",
    "other":    "",
}

TONE_HINTS = {
    "formal":       "Используй книжный, формальный стиль русского языка.",
    "neutral":      "Используй нейтральный литературный стиль.",
    "conversational": "Используй живой, разговорный стиль, избегай канцеляризмов.",
}

QUOTE_STYLES = {
    "guillemets":   ("«", "»"),
    "double":       ("“", "”"),
    "german":       ("„", "“"),
}

THOUGHT_STYLES = {
    "italic":       "Мысли персонажей оформляй курсивом (используй символы *мысль*).",
    "single":       "Мысли персонажей заключай в одинарные кавычки ('мысль').",
    "plain":        "Мысли персонажей не выделяй особо, передавай через контекст.",
}

DASH_STYLES = {
    "em":   "Для диалогового тире используй длинное тире (—).",
    "en":   "Для диалогового тире используй короткое тире (–).",
}


def build_system_prompt(project_id: int, global_style: dict) -> list[dict]:
    """
    Returns a list of content blocks suitable for the Anthropic API `system` parameter.
    The main block has cache_control set for Prompt Caching.
    """
    project = db_manager.get_project(project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found")

    glossary = db_manager.get_glossary(project_id)

    # ── Build the cacheable text block ────────────────────
    parts = []

    parts.append(
        "Ты — профессиональный литературный переводчик. "
        "Переводи с английского на русский язык.\n"
        "Переводи ТОЛЬКО предоставленный текст. Не добавляй комментариев, пояснений или примечаний переводчика."
    )

    # Genre hint
    genre_hint = GENRE_HINTS.get(project.get("genre", "other"), "")
    if genre_hint:
        parts.append(genre_hint)

    # Tone hint
    tone_hint = TONE_HINTS.get(project.get("tone", "neutral"), "")
    if tone_hint:
        parts.append(tone_hint)

    # Custom style prompt
    style_prompt = project.get("style_prompt", "").strip()
    if style_prompt:
        parts.append(f"Дополнительные инструкции по стилю:\n{style_prompt}")

    # Global typography rules
    quote_style = global_style.get("quotes", "guillemets")
    q_open, q_close = QUOTE_STYLES.get(quote_style, ("«", "»"))
    parts.append(f"Диалоги оформляй с использованием кавычек {q_open}{q_close}.")

    thought_style = global_style.get("thoughts", "italic")
    parts.append(THOUGHT_STYLES.get(thought_style, THOUGHT_STYLES["italic"]))

    dash_style = global_style.get("dash", "em")
    parts.append(DASH_STYLES.get(dash_style, DASH_STYLES["em"]))

    # Glossary
    if glossary:
        parts.append("\n═══════════════════════════════")
        parts.append("ГЛОССАРИЙ — строго соблюдай следующие соответствия:")

        # Group by category
        by_cat: dict[str, list] = {}
        for entry in glossary:
            cat = entry.get("category", "term")
            by_cat.setdefault(cat, []).append(entry)

        for cat, entries in by_cat.items():
            label = CATEGORY_LABELS.get(cat, cat.upper())
            parts.append(f"\n{label}:")
            for e in entries:
                note = f"  [{e['notes']}]" if e.get("notes") else ""
                arrow = "->"
                parts.append(f"  {e['original']} {arrow} {e['translation']}{note}")

        parts.append("═══════════════════════════════")

    cacheable_text = "\n".join(parts)

    # Return as content blocks with cache_control on the large block
    return [
        {
            "type": "text",
            "text": cacheable_text,
            "cache_control": {"type": "ephemeral"},
        }
    ]


def build_user_message(chunk: str, chunk_index: int, total_chunks: int) -> str:
    """Wrap a text chunk in translation instructions."""
    return (
        f"[Фрагмент {chunk_index + 1} из {total_chunks}]\n\n"
        f"Переведи следующий текст:\n\n"
        f"{chunk}"
    )
