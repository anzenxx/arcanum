"""
theme.py — Arcanum design system.
Dark: Тёмная магия  |  Light: Манускрипт
"""

from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtWidgets import QApplication

# ── Colour palettes ────────────────────────────────────────

DARK = {
    # Surfaces
    "bg":            "#1a0a2e",   # Ночь — main background
    "sidebar":       "#120720",   # Бездна — sidebar
    "card":          "#2a1245",   # Сумрак — card / panel
    "card_hover":    "#321555",   # slightly lighter card
    "elevated":      "#351760",   # elevated card / dropdown

    # Borders
    "border":        "#3d1a6b",   # Пурпур
    "border_focus":  "#7b2fff",

    # Brand
    "primary":       "#7b2fff",   # Магия
    "primary_hover": "#9040ff",
    "primary_press": "#6520df",
    "primary_muted": "#7b2fff28",
    "primary_subtle":"#7b2fff14",

    "accent":        "#c49a3c",   # Золото
    "accent_hover":  "#d4aa4c",
    "accent_muted":  "#c49a3c22",

    # Text
    "text":          "#e8d9a0",   # Пергамент — headings
    "text_body":     "#cfc0e8",   # body text (lighter purple-white)
    "text_dim":      "#a08090",   # Дымка — secondary
    "text_disabled": "#5a4060",

    # Inputs
    "input_bg":      "#200d38",
    "input_border":  "#4a2080",

    # Status
    "success":       "#22c55e",
    "success_muted": "#22c55e18",
    "warning":       "#f59e0b",
    "warning_muted": "#f59e0b18",
    "error":         "#ef4444",
    "error_muted":   "#ef444418",
    "info":          "#3b82f6",
    "info_muted":    "#3b82f618",

    # Misc
    "scrollbar":     "#3d1a6b",
    "selection":     "#7b2fff44",
    "shadow":        "rgba(0,0,0,0.5)",
    "overlay":       "rgba(18,7,32,0.85)",
}

LIGHT = {
    # Surfaces
    "bg":            "#f7f4fc",   # Туман
    "sidebar":       "#e0d8f0",   # Лаванда
    "card":          "#ffffff",   # Пергамент
    "card_hover":    "#f5f0ff",
    "elevated":      "#ffffff",

    # Borders
    "border":        "#d0c4e8",   # Сирень
    "border_focus":  "#7b2fff",

    # Brand
    "primary":       "#7b2fff",
    "primary_hover": "#6520df",
    "primary_press": "#5510cf",
    "primary_muted": "#7b2fff20",
    "primary_subtle":"#7b2fff0e",

    "accent":        "#c49a3c",
    "accent_hover":  "#b48a2c",
    "accent_muted":  "#c49a3c20",

    # Text
    "text":          "#1a0a2e",   # Ночь
    "text_body":     "#2e1650",
    "text_dim":      "#6b5a80",   # Аметист
    "text_disabled": "#b0a0c8",

    # Inputs
    "input_bg":      "#f0ebfa",
    "input_border":  "#c8b8e8",

    # Status
    "success":       "#16a34a",
    "success_muted": "#16a34a15",
    "warning":       "#d97706",
    "warning_muted": "#d9770615",
    "error":         "#dc2626",
    "error_muted":   "#dc262615",
    "info":          "#2563eb",
    "info_muted":    "#2563eb15",

    # Misc
    "scrollbar":     "#d0c4e8",
    "selection":     "#7b2fff30",
    "shadow":        "rgba(90,50,140,0.12)",
    "overlay":       "rgba(240,235,250,0.9)",
}

_current_name = "dark"


def current() -> dict:
    return DARK if _current_name == "dark" else LIGHT

def is_dark() -> bool:
    return _current_name == "dark"

def set_theme(name: str):
    global _current_name
    _current_name = name

def toggle():
    global _current_name
    _current_name = "light" if _current_name == "dark" else "dark"

def p(key: str) -> str:
    return current()[key]

def name() -> str:
    return _current_name


# ── Qt Palette ─────────────────────────────────────────────

def apply(app: QApplication, ui_font: str = "Poppins"):
    t = current()
    app.setStyle("Fusion")

    pal = QPalette()
    def c(key): return QColor(t[key])

    pal.setColor(QPalette.ColorRole.Window,           c("bg"))
    pal.setColor(QPalette.ColorRole.WindowText,       c("text_body"))
    pal.setColor(QPalette.ColorRole.Base,             c("card"))
    pal.setColor(QPalette.ColorRole.AlternateBase,    c("input_bg"))
    pal.setColor(QPalette.ColorRole.Text,             c("text_body"))
    pal.setColor(QPalette.ColorRole.BrightText,       c("text"))
    pal.setColor(QPalette.ColorRole.Button,           c("card"))
    pal.setColor(QPalette.ColorRole.ButtonText,       c("text_body"))
    pal.setColor(QPalette.ColorRole.Highlight,        c("primary"))
    pal.setColor(QPalette.ColorRole.HighlightedText,  QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.PlaceholderText,  c("text_dim"))
    pal.setColor(QPalette.ColorRole.ToolTipBase,      c("elevated"))
    pal.setColor(QPalette.ColorRole.ToolTipText,      c("text_body"))
    pal.setColor(QPalette.ColorRole.Mid,              c("border"))
    pal.setColor(QPalette.ColorRole.Midlight,         c("card_hover"))
    app.setPalette(pal)
    app.setStyleSheet(stylesheet(t, ui_font))


# ── Master stylesheet ──────────────────────────────────────

def stylesheet(t: dict, ui_font: str = "Poppins") -> str:
    R = 16   # base border-radius
    r = 10   # small border-radius
    rs = 6   # extra-small

    return f"""

/* ════════════════════════════════════════
   BASE
════════════════════════════════════════ */
* {{
    font-family: '{ui_font}', 'Segoe UI', 'Ubuntu', sans-serif;
    font-size: 14px;
    color: {t['text_body']};
}}

QMainWindow, QDialog, QWidget {{
    background-color: {t['bg']};
}}

/* ════════════════════════════════════════
   SIDEBAR
════════════════════════════════════════ */
#sidebar {{
    background-color: {t['sidebar']};
    border-right: 1px solid {t['border']};
}}

#app_logo {{
    font-size: 21px;
    font-weight: 700;
    letter-spacing: 2px;
    color: {t['accent']};
    /* Uncial Antiqua handled via setFont() in code */
}}

#sidebar_section {{
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.5px;
    color: {t['text_dim']};
    text-transform: uppercase;
    padding: 0 4px;
}}

/* ════════════════════════════════════════
   PROJECT TREE
════════════════════════════════════════ */
QTreeWidget {{
    background: transparent;
    border: none;
    outline: none;
    font-size: 13px;
    font-weight: 400;
    color: {t['text_body']};
    padding: 2px 0;
}}
QTreeWidget::item {{
    padding: 6px 8px 6px 4px;
    border-radius: {rs}px;
    margin: 1px 6px;
    min-height: 26px;
}}
QTreeWidget::item:hover:!selected {{
    background: {t['primary_subtle']};
    color: {t['text_body']};
}}
QTreeWidget::item:selected {{
    background: {t['primary_muted']};
    color: {t['primary']};
    font-weight: 500;
}}
QTreeWidget::branch {{
    background: transparent;
}}

/* ════════════════════════════════════════
   BUTTONS
════════════════════════════════════════ */
QPushButton {{
    background-color: {t['card']};
    border: 1px solid {t['border']};
    border-radius: {r}px;
    padding: 8px 18px;
    color: {t['text_body']};
    font-size: 14px;
    font-weight: 500;
    outline: none;
}}
QPushButton:hover {{
    background-color: {t['card_hover']};
    border-color: {t['primary']};
    color: {t['primary']};
}}
QPushButton:pressed {{
    background-color: {t['primary_muted']};
    border-color: {t['primary']};
}}
QPushButton:disabled {{
    background-color: {t['card']};
    border-color: {t['border']};
    color: {t['text_disabled']};
    opacity: 1;
}}

/* — Primary — */
QPushButton#btn_primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['primary']}, stop:1 #a050ff);
    border: none;
    color: #ffffff;
    font-weight: 600;
    font-size: 14px;
    letter-spacing: 0.2px;
}}
QPushButton#btn_primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['primary_hover']}, stop:1 #b060ff);
    color: #ffffff;
}}
QPushButton#btn_primary:pressed {{
    background: {t['primary_press']};
}}
QPushButton#btn_primary:disabled {{
    background: {t['border']};
    color: {t['text_disabled']};
}}

/* — Accent (gold) — */
QPushButton#btn_accent {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent']}, stop:1 #d4aa4c);
    border: none;
    color: #1a0a2e;
    font-weight: 600;
    font-size: 14px;
}}
QPushButton#btn_accent:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent_hover']}, stop:1 #e4ba5c);
    color: #1a0a2e;
}}
QPushButton#btn_accent:disabled {{
    background: {t['border']};
    color: {t['text_disabled']};
}}

/* — Ghost — */
QPushButton#btn_ghost {{
    background: transparent;
    border: 1px solid {t['border']};
    color: {t['text_dim']};
    font-size: 13px;
}}
QPushButton#btn_ghost:hover {{
    background: {t['primary_subtle']};
    border-color: {t['primary']};
    color: {t['primary']};
}}

/* — Danger — */
QPushButton#btn_danger {{
    background: transparent;
    border: 1px solid {t['error']};
    color: {t['error']};
}}
QPushButton#btn_danger:hover {{
    background: {t['error_muted']};
}}

/* — Icon (small, no border) — */
QPushButton#btn_icon {{
    background: transparent;
    border: none;
    padding: 5px 8px;
    color: {t['text_dim']};
    font-size: 15px;
    border-radius: {rs}px;
    min-width: 28px;
    max-width: 32px;
}}
QPushButton#btn_icon:hover {{
    background: {t['primary_subtle']};
    color: {t['primary']};
}}

/* — Settings bottom — */
QPushButton#btn_settings {{
    background: transparent;
    border: none;
    border-top: 1px solid {t['border']};
    color: {t['text_dim']};
    text-align: left;
    padding: 13px 18px;
    font-size: 13px;
    border-radius: 0;
}}
QPushButton#btn_settings:hover {{
    color: {t['text_body']};
    background: {t['primary_subtle']};
}}

/* — Theme toggle pill — */
QPushButton#btn_theme {{
    background: {t['input_bg']};
    border: 1px solid {t['border']};
    border-radius: 14px;
    padding: 3px 12px;
    color: {t['text_dim']};
    font-size: 14px;
    min-width: 36px;
    max-width: 44px;
}}
QPushButton#btn_theme:hover {{
    border-color: {t['accent']};
    color: {t['accent']};
    background: {t['accent_muted']};
}}

/* ════════════════════════════════════════
   INPUTS
════════════════════════════════════════ */
QLineEdit {{
    background: {t['input_bg']};
    border: 1px solid {t['input_border']};
    border-radius: {r}px;
    padding: 8px 12px;
    color: {t['text_body']};
    font-size: 14px;
    selection-background-color: {t['selection']};
}}
QLineEdit:focus {{
    border-color: {t['primary']};
    background: {t['card']};
}}
QLineEdit:disabled {{
    color: {t['text_disabled']};
}}

QTextEdit, QPlainTextEdit {{
    background: {t['input_bg']};
    border: 1px solid {t['input_border']};
    border-radius: {R}px;
    padding: 12px 14px;
    color: {t['text_body']};
    font-size: 14px;
    line-height: 1.5;
    selection-background-color: {t['selection']};
}}
QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {t['primary']};
}}

QSpinBox {{
    background: {t['input_bg']};
    border: 1px solid {t['input_border']};
    border-radius: {r}px;
    padding: 7px 10px;
    color: {t['text_body']};
    font-size: 14px;
}}
QSpinBox:focus {{ border-color: {t['primary']}; }}
QSpinBox::up-button, QSpinBox::down-button {{
    background: transparent;
    border: none;
    width: 18px;
}}

/* ════════════════════════════════════════
   COMBOBOX
════════════════════════════════════════ */
QComboBox {{
    background: {t['input_bg']};
    border: 1px solid {t['input_border']};
    border-radius: {r}px;
    padding: 7px 10px 7px 12px;
    color: {t['text_body']};
    font-size: 13px;
}}
QComboBox:focus, QComboBox:on {{
    border-color: {t['primary']};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
    subcontrol-origin: padding;
    subcontrol-position: right center;
}}
QComboBox::down-arrow {{
    width: 10px;
    height: 6px;
}}
QComboBox QAbstractItemView {{
    background: {t['elevated']};
    border: 1px solid {t['border']};
    border-radius: {r}px;
    padding: 4px;
    selection-background-color: {t['primary_muted']};
    selection-color: {t['primary']};
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    padding: 8px 12px;
    border-radius: {rs}px;
    min-height: 28px;
    color: {t['text_body']};
}}

/* ════════════════════════════════════════
   TABS
════════════════════════════════════════ */
QTabWidget::pane {{
    border: 1px solid {t['border']};
    border-radius: {R}px;
    background: {t['bg']};
    top: -1px;
}}
QTabBar {{
    background: transparent;
    border: none;
}}
QTabBar::tab {{
    background: transparent;
    color: {t['text_dim']};
    padding: 10px 24px;
    font-size: 13px;
    font-weight: 500;
    border: none;
    border-bottom: 2px solid transparent;
    margin-right: 2px;
}}
QTabBar::tab:selected {{
    color: {t['primary']};
    border-bottom: 2px solid {t['primary']};
    font-weight: 600;
}}
QTabBar::tab:hover:!selected {{
    color: {t['text_body']};
    background: {t['primary_subtle']};
    border-radius: {rs}px {rs}px 0 0;
}}

/* ════════════════════════════════════════
   TABLE
════════════════════════════════════════ */
QTableWidget {{
    background: {t['card']};
    border: 1px solid {t['border']};
    border-radius: {R}px;
    gridline-color: {t['border']};
    alternate-background-color: {t['input_bg']};
    outline: none;
    font-size: 13px;
}}
QTableWidget::item {{
    padding: 8px 12px;
    border: none;
    color: {t['text_body']};
}}
QTableWidget::item:selected {{
    background: {t['primary_muted']};
    color: {t['primary']};
}}
QTableWidget::item:hover {{
    background: {t['primary_subtle']};
}}
QHeaderView::section {{
    background: {t['sidebar']};
    color: {t['text_dim']};
    border: none;
    border-bottom: 1px solid {t['border']};
    border-right: 1px solid {t['border']};
    padding: 9px 12px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
}}
QHeaderView::section:first {{
    border-top-left-radius: {R}px;
}}
QHeaderView::section:last {{
    border-top-right-radius: {R}px;
    border-right: none;
}}

/* ════════════════════════════════════════
   SCROLLBARS
════════════════════════════════════════ */
QScrollBar:vertical {{
    background: transparent;
    width: 5px;
    margin: 0;
    border-radius: 3px;
}}
QScrollBar::handle:vertical {{
    background: {t['scrollbar']};
    border-radius: 3px;
    min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{
    background: {t['primary']};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{ background: transparent; }}

QScrollBar:horizontal {{
    background: transparent;
    height: 5px;
    border-radius: 3px;
}}
QScrollBar::handle:horizontal {{
    background: {t['scrollbar']};
    border-radius: 3px;
    min-width: 32px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {t['primary']};
}}
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{ width: 0; }}

/* ════════════════════════════════════════
   PROGRESS BAR
════════════════════════════════════════ */
QProgressBar {{
    background: {t['border']};
    border: none;
    border-radius: 3px;
    height: 4px;
    text-align: center;
    font-size: 0px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['primary']}, stop:1 {t['accent']});
    border-radius: 3px;
}}

/* ════════════════════════════════════════
   MISC
════════════════════════════════════════ */
QSplitter::handle {{
    background: {t['border']};
}}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}

QToolTip {{
    background: {t['elevated']};
    color: {t['text_body']};
    border: 1px solid {t['border']};
    border-radius: {rs}px;
    padding: 5px 10px;
    font-size: 12px;
}}

QMenu {{
    background: {t['elevated']};
    border: 1px solid {t['border']};
    border-radius: {r}px;
    padding: 4px;
}}
QMenu::item {{
    padding: 8px 16px;
    border-radius: {rs}px;
    font-size: 13px;
    color: {t['text_body']};
}}
QMenu::item:selected {{
    background: {t['primary_muted']};
    color: {t['primary']};
}}
QMenu::separator {{
    height: 1px;
    background: {t['border']};
    margin: 4px 8px;
}}

QMessageBox {{
    background: {t['bg']};
}}
QMessageBox QLabel {{
    color: {t['text_body']};
    font-size: 13px;
}}

QGroupBox {{
    border: 1px solid {t['border']};
    border-radius: {R}px;
    margin-top: 12px;
    padding-top: 12px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
    color: {t['text_dim']};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    background: {t['bg']};
}}

#divider {{
    background: {t['border']};
    min-height: 1px;
    max-height: 1px;
    border: none;
}}

#project_bar {{
    background: {t['card']};
    border-bottom: 1px solid {t['border']};
}}

#info_card {{
    background: {t['card']};
    border: 1px solid {t['border']};
    border-radius: {R}px;
}}

#log_widget {{
    background: {t['card']};
    border: 1px solid {t['border']};
    border-radius: {R}px;
    font-family: 'DejaVu Sans Mono', 'Consolas', 'Menlo', monospace;
    font-size: 12px;
    color: {t['text_dim']};
    padding: 10px 12px;
    line-height: 1.5;
}}
"""
