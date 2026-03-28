"""
glossary_review_dialog.py — Dialog for reviewing AI-extracted glossary terms.

Shows a table of proposed entries with checkboxes.
User selects what to keep, then confirms.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QCheckBox, QWidget, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

import gui.theme as theme
import gui.font_loader as fonts

CATEGORIES = {"character": "Персонаж", "location": "Локация", "term": "Термин"}

def _cat_color(cat: str) -> str:
    t = theme.current()
    return {"term": t["info"], "character": t["accent"], "location": t["success"]}.get(cat, t["text_dim"])


class GlossaryReviewDialog(QDialog):
    """
    Shows AI-proposed glossary entries in a table with checkboxes.
    User can deselect entries they don't want, then click Save.
    """

    def __init__(self, parent, entries: list[dict]):
        super().__init__(parent)
        self.entries = entries
        self._checks: list[QCheckBox] = []
        self.accepted_entries: list[dict] = []

        self.setWindowTitle("Найденные термины")
        self.setMinimumSize(700, 480)
        self.resize(780, 540)

        t = theme.current()
        self.setStyleSheet(f"""
            QDialog {{ background: {t['bg']}; }}
            QLabel {{ color: {t['text_body']}; }}
            QTableWidget {{
                background: {t['card']}; border: 1px solid {t['border']};
                border-radius: 10px; gridline-color: {t['border']};
                color: {t['text_body']}; font-size: 13px;
            }}
            QTableWidget::item {{ padding: 6px 10px; border: none; }}
            QTableWidget::item:selected {{ background: {t['primary']}22; }}
            QHeaderView::section {{
                background: {t['bg']}; color: {t['text_dim']};
                font-size: 11px; font-weight: 600; letter-spacing: 0.5px;
                border: none; border-bottom: 1px solid {t['border']}; padding: 8px 10px;
            }}
            QPushButton {{
                background: {t['card']}; border: 1px solid {t['border']};
                border-radius: 10px; padding: 8px 20px;
                color: {t['text_body']}; font-size: 13px;
            }}
            QPushButton:hover {{ border-color: {t['primary']}; color: {t['primary']}; }}
            QPushButton#btn_primary {{
                background: {t['primary']}; border-color: {t['primary']};
                color: white; font-weight: 600;
            }}
            QPushButton#btn_primary:hover {{ background: {t['primary_hover']}; }}
        """)

        self._build_ui(t)

    def _build_ui(self, t):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 20)
        lay.setSpacing(16)

        # Header
        title = QLabel("Найденные термины и имена")
        f = QFont(fonts.heading_font(), 18)
        f.setWeight(QFont.Weight.DemiBold)
        title.setFont(f)
        title.setStyleSheet(f"color: {t['text']};")
        lay.addWidget(title)

        hint = QLabel(
            f"Claude нашёл <b>{len(self.entries)}</b> новых записей. "
            "Снимите галочку с тех, которые не нужны, и нажмите «Добавить выбранные»."
        )
        hint.setStyleSheet(f"color: {t['text_dim']}; font-size: 13px;")
        hint.setWordWrap(True)
        lay.addWidget(hint)

        # Select all / none
        sel_row = QHBoxLayout()
        for label, state in [("Выбрать все", True), ("Снять все", False)]:
            b = QPushButton(label)
            b.setFixedHeight(30)
            b.clicked.connect(lambda _, s=state: self._set_all(s))
            sel_row.addWidget(b)
        sel_row.addStretch()
        lay.addLayout(sel_row)

        # Table
        self._table = QTableWidget(len(self.entries), 5)
        self._table.setHorizontalHeaderLabels(["", "Оригинал (EN)", "Перевод (RU)", "Категория", "Заметки"])
        hh = self._table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self._table.setColumnWidth(0, 40)
        self._table.setColumnWidth(3, 100)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(True)

        self._checks = []
        for row, e in enumerate(self.entries):
            self._table.setRowHeight(row, 40)

            # Checkbox cell
            cb = QCheckBox()
            cb.setChecked(True)
            cw = QWidget()
            cl = QHBoxLayout(cw)
            cl.addWidget(cb)
            cl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cl.setContentsMargins(0, 0, 0, 0)
            self._table.setCellWidget(row, 0, cw)
            self._checks.append(cb)

            self._table.setItem(row, 1, QTableWidgetItem(e["original"]))
            self._table.setItem(row, 2, QTableWidgetItem(e["translation"]))

            cat_item = QTableWidgetItem(CATEGORIES.get(e["category"], e["category"]))
            cat_item.setForeground(QColor(_cat_color(e["category"])))
            self._table.setItem(row, 3, cat_item)
            self._table.setItem(row, 4, QTableWidgetItem(e.get("notes", "")))

        lay.addWidget(self._table)

        # Buttons
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {theme.p('border')};")
        lay.addWidget(sep)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel = QPushButton("Отмена")
        cancel.setFixedHeight(38)
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)

        save = QPushButton("Добавить выбранные")
        save.setObjectName("btn_primary")
        save.setFixedHeight(38)
        save.clicked.connect(self._save)
        btn_row.addWidget(save)

        lay.addLayout(btn_row)

    def _set_all(self, state: bool):
        for cb in self._checks:
            cb.setChecked(state)

    def _save(self):
        self.accepted_entries = [
            e for cb, e in zip(self._checks, self.entries) if cb.isChecked()
        ]
        if not self.accepted_entries:
            QMessageBox.warning(self, "Ничего не выбрано", "Выберите хотя бы одну запись.")
            return
        self.accept()
