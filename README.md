# Arcanum — Literary Translation Tool

> Десктопный инструмент для перевода книг и новелл (EN → RU) на базе Claude API.
> Тёмная / светлая тема · Batch API · Prompt Caching · Глоссарий на проект

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-6.6%2B-41CD52?logo=qt&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-Sonnet%204-cc785c?logo=anthropic&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

<p align="center">
  <img src="Arcanum_icon.png" width="300">
</p>

## Возможности

- **Перевод одной кнопкой** — загрузи `.txt` или `.docx`, нажми «Перевести»
- **Batch API** — 50% экономия на стоимости, фоновая обработка с polling
- **Быстрый перевод** — стандартный API для маленьких глав (10–30 сек)
- **Prompt Caching** — системный промпт + глоссарий кешируются
- **Проекты и главы** — дерево проектов, каждая глава = отдельный файл
- **Глоссарий на проект** — термины, персонажи, локации; импорт/экспорт CSV
- **Авто-извлечение терминов** — Claude сам предлагает термины из текста
- **Стили перевода** — глобальная типографика + индивидуальный стиль книги
- **Side-by-side просмотр** — оригинал и перевод рядом с синхронным скроллом
- **Тёмная и светлая тема** — переключение одной кнопкой, запоминается

## Установка

### Требования
- Python 3.11 или 3.12
- [Anthropic API ключ](https://console.anthropic.com)

### Шаги

```bash
git clone https://github.com/anzenxx/arcanum.git
cd arcanum
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Первый запуск
1. Нажми **⚙ Настройки** (внизу левой панели)
2. Вставь **API ключ** Anthropic (`sk-ant-...`)
3. Нажми **Сохранить**

## Рабочий процесс

```
1. [+ Проект]       → создай проект (книга / новелла)
2. ПКМ на проекте   → «Добавить главу» → выбери .txt / .docx
3. Кликни на главу  → загружается на вкладку «Перевод»
4. Настрой жанр/тон → верхняя панель
5. Глоссарий        → вкладка «Глоссарий» (вручную или авто-извлечение)
6. [▶ Перевести]    → Batch API (дёшево, ~1–5 мин)
   [⚡ Быстрый]     → стандартный API (~10–30 сек)
7. [↓ .txt/.docx]  → скачать результат
```

## Структура проекта

```
arcanum/
├── main.py
├── requirements.txt
├── arcanum.spec                  # PyInstaller конфиг
├── BUILD.md                      # Инструкция по сборке .exe
├── core/
│   ├── api_client.py             # Claude API + Batch API + Polling
│   ├── prompt_builder.py         # Системный промпт + Prompt Caching
│   ├── file_parser.py            # Парсинг .txt/.docx, чанкинг
│   ├── glossary_extractor.py     # Авто-извлечение терминов
│   └── config.py
├── data/
│   └── db_manager.py             # SQLite: проекты, главы, глоссарий
├── gui/
│   ├── main_window.py
│   ├── theme.py                  # Тёмная / светлая тема
│   ├── font_loader.py
│   ├── tab_translation.py
│   ├── tab_glossary.py
│   ├── tab_preview.py
│   ├── tab_settings.py
│   └── glossary_review_dialog.py
├── fonts/                        # Скачиваются при первом запуске
└── output/                       # Готовые переводы (gitignored)
```

## Зависимости

| Пакет | Версия | Назначение |
|---|---|---|
| `anthropic` | ≥0.40 | Claude API SDK |
| `PyQt6` | ≥6.6 | GUI фреймворк |
| `python-docx` | ≥1.1 | Чтение/запись .docx |
| `chardet` | ≥5.2 | Определение кодировки .txt |

## Сборка в .exe

```powershell
pip install pyinstaller
pyinstaller arcanum.spec
# Результат: dist\Arcanum\Arcanum.exe
```

Подробнее — в [BUILD.md](BUILD.md).

## Лицензия

[MIT](LICENSE)
