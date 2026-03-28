"""Glossary tab — clean professional design."""

import csv
import threading
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QComboBox, QLineEdit, QLabel, QDialog,
    QFormLayout, QDialogButtonBox, QFileDialog, QMessageBox,
    QHeaderView, QSizePolicy, QFrame, QAbstractItemView
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont

import data.db_manager as db
import gui.theme as theme
import gui.font_loader as fonts
from core.glossary_extractor import extract_terms
from gui.glossary_review_dialog import GlossaryReviewDialog
from core.config import get as cfg_get


class _ExtractSignals(QObject):
    done = pyqtSignal(list)
    error = pyqtSignal(str)

CATEGORIES  = ["term", "character", "location"]
CAT_LABELS  = {"term": "Термин", "character": "Персонаж", "location": "Локация"}

def _cat_color(cat: str) -> str:
    t = theme.current()
    return {"term": t["info"], "character": t["accent"], "location": t["success"]}.get(cat, t["text_dim"])


class EntryDialog(QDialog):
    def __init__(self, parent=None, entry=None):
        super().__init__(parent)
        self.setWindowTitle("Запись глоссария")
        self.setFixedWidth(460)
        t = theme.current()
        self.setStyleSheet(f"""
            QDialog {{ background: {t['bg']}; }}
            QLabel {{ color: {t['text_dim']}; font-size: 12px; font-weight: 600; letter-spacing: 0.5px; }}
            QLineEdit, QComboBox {{
                background: {t['input_bg']}; border: 1px solid {t['input_border']};
                border-radius: 10px; padding: 8px 12px; color: {t['text_body']}; font-size: 14px;
            }}
            QLineEdit:focus {{ border-color: {t['primary']}; }}
            QPushButton {{
                background: {t['card']}; border: 1px solid {t['border']};
                border-radius: 10px; padding: 8px 18px; color: {t['text_body']};
                font-size: 13px; font-weight: 500;
            }}
            QPushButton:hover {{ border-color: {t['primary']}; color: {t['primary']}; }}
        """)

        lay = QVBoxLayout(self)
        lay.setSpacing(16)
        lay.setContentsMargins(24, 24, 24, 24)

        # Title
        title_lbl = QLabel("Запись глоссария")
        title_font = QFont(fonts.heading_font(), 18)
        title_font.setWeight(QFont.Weight.DemiBold)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet(f"color: {t['text']}; letter-spacing: 0.3px;")
        lay.addWidget(title_lbl)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self._orig = QLineEdit(entry["original"] if entry else "")
        self._orig.setPlaceholderText("Термин на английском")
        form.addRow("Оригинал (EN)", self._orig)

        self._trans = QLineEdit(entry["translation"] if entry else "")
        self._trans.setPlaceholderText("Перевод на русском")
        form.addRow("Перевод (RU)", self._trans)

        self._cat = QComboBox()
        for c in CATEGORIES:
            self._cat.addItem(CAT_LABELS[c], c)
        if entry:
            self._cat.setCurrentIndex(CATEGORIES.index(entry.get("category", "term")))
        form.addRow("Категория", self._cat)

        self._notes = QLineEdit(entry.get("notes", "") if entry else "")
        self._notes.setPlaceholderText("Необязательно")
        form.addRow("Заметки", self._notes)

        lay.addLayout(form)
        lay.addStretch()

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def get_data(self):
        return {"original": self._orig.text().strip(),
                "translation": self._trans.text().strip(),
                "category": self._cat.currentData(),
                "notes": self._notes.text().strip()}


class GlossaryTab(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.project_id = None
        self._all = []
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 8, 4, 4)
        lay.setSpacing(12)

        # Toolbar
        tb = QHBoxLayout()
        tb.setSpacing(8)

        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Поиск...")
        self._search.setFixedWidth(240)
        self._search.textChanged.connect(self._filter)
        tb.addWidget(self._search)

        self._cat_filter = QComboBox()
        self._cat_filter.addItem("Все категории", None)
        for c in CATEGORIES:
            self._cat_filter.addItem(CAT_LABELS[c], c)
        self._cat_filter.setFixedWidth(148)
        self._cat_filter.currentIndexChanged.connect(self._filter)
        tb.addWidget(self._cat_filter)

        tb.addStretch()

        for label, obj, slot in [
            ("＋  Добавить", "btn_primary", self._add),
            ("✏  Изменить",  "btn_ghost",   self._edit),
            ("🗑  Удалить",  "btn_ghost",   self._delete),
        ]:
            b = QPushButton(label)
            b.setObjectName(obj)
            b.setFixedHeight(38)
            b.clicked.connect(slot)
            tb.addWidget(b)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet(f"color: {theme.p('border')}; max-width: 1px;")
        sep.setFixedHeight(24)
        tb.addWidget(sep)

        for label, slot in [("↓ CSV", self._import), ("↑ CSV", self._export)]:
            b = QPushButton(label)
            b.setObjectName("btn_ghost")
            b.setFixedHeight(38)
            b.clicked.connect(slot)
            tb.addWidget(b)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.VLine)
        sep2.setStyleSheet(f"color: {theme.p('border')}; max-width: 1px;")
        sep2.setFixedHeight(24)
        tb.addWidget(sep2)

        self._btn_extract = QPushButton("✨  Извлечь термины")
        self._btn_extract.setObjectName("btn_primary")
        self._btn_extract.setFixedHeight(38)
        self._btn_extract.clicked.connect(self._extract_terms)
        tb.addWidget(self._btn_extract)

        lay.addLayout(tb)

        # Table
        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["Оригинал (EN)", "Перевод (RU)", "Категория", "Заметки"])
        hh = self._table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self._table.setColumnWidth(2, 112)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setWordWrap(False)
        self._table.doubleClicked.connect(self._edit)
        lay.addWidget(self._table)

        self._count_lbl = QLabel("0 записей")
        self._count_lbl.setStyleSheet(
            f"color: {theme.p('text_dim')}; font-size: 12px;")
        lay.addWidget(self._count_lbl)

    def load_project(self, pid: int):
        self.project_id = pid
        self._reload()

    def _reload(self):
        if not self.project_id: return
        self._all = db.get_glossary(self.project_id)
        self._filter()

    def _filter(self):
        s = self._search.text().lower()
        cat = self._cat_filter.currentData()
        entries = [e for e in self._all
                   if (not cat or e["category"] == cat)
                   and (not s or s in e["original"].lower() or s in e["translation"].lower())]
        self._populate(entries)

    def _populate(self, entries):
        self._table.setRowCount(len(entries))
        for row, e in enumerate(entries):
            self._table.setRowHeight(row, 40)
            i0 = QTableWidgetItem(e["original"])
            i0.setData(Qt.ItemDataRole.UserRole, e["id"])
            self._table.setItem(row, 0, i0)
            self._table.setItem(row, 1, QTableWidgetItem(e["translation"]))
            ci = QTableWidgetItem(CAT_LABELS.get(e["category"], e["category"]))
            ci.setForeground(QColor(_cat_color(e["category"])))
            font = ci.font()
            font.setWeight(QFont.Weight(57))
            ci.setFont(font)
            self._table.setItem(row, 2, ci)
            self._table.setItem(row, 3, QTableWidgetItem(e.get("notes", "")))
        self._count_lbl.setText(f"{len(entries)} записей")

    def _selected_id(self):
        row = self._table.currentRow()
        if row < 0: return None
        item = self._table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _add(self):
        if not self.project_id:
            QMessageBox.warning(self, "Глоссарий", "Сначала выберите проект."); return
        dlg = EntryDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            d = dlg.get_data()
            if d["original"] and d["translation"]:
                db.add_glossary_entry(self.project_id, **d)
                self._reload()

    def _edit(self):
        eid = self._selected_id()
        if not eid: return
        entry = next((e for e in self._all if e["id"] == eid), None)
        if not entry: return
        dlg = EntryDialog(self, entry=entry)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            db.update_glossary_entry(eid, **dlg.get_data())
            self._reload()

    def _delete(self):
        eid = self._selected_id()
        if not eid: return
        if QMessageBox.question(self, "Удалить", "Удалить запись?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes:
            db.delete_glossary_entry(eid)
            self._reload()

    def _extract_terms(self):
        if not self.project_id:
            QMessageBox.warning(self, "Глоссарий", "Сначала выберите проект."); return

        # Need a chapter to analyse — take original_text from first available chapter
        from data.db_manager import get_chapters, get_chapter
        chapters = get_chapters(self.project_id)
        if not chapters:
            QMessageBox.warning(self, "Нет глав", "Добавьте хотя бы одну главу с текстом."); return

        # Find chapter with text
        text = ""
        for ch in chapters:
            full = get_chapter(ch["id"])
            if full and full.get("original_text", "").strip():
                text = full["original_text"]
                break

        if not text:
            QMessageBox.warning(self, "Нет текста", "Ни одна глава не содержит оригинального текста."); return

        api_key = cfg_get("api_key")
        if not api_key:
            QMessageBox.warning(self, "API ключ", "Укажите API ключ в настройках."); return

        self._btn_extract.setEnabled(False)
        self._btn_extract.setText("⏳  Анализирую...")

        existing = db.get_glossary(self.project_id)
        signals = _ExtractSignals()
        signals.done.connect(self._on_extract_done)
        signals.error.connect(self._on_extract_error)

        def run():
            try:
                entries = extract_terms(api_key, text, existing)
                signals.done.emit(entries)
            except Exception as e:
                signals.error.emit(str(e))

        self._extract_signals = signals  # keep reference
        threading.Thread(target=run, daemon=True).start()

    def _on_extract_done(self, entries: list):
        self._btn_extract.setEnabled(True)
        self._btn_extract.setText("✨  Извлечь термины")

        if not entries:
            QMessageBox.information(self, "Анализ завершён",
                "Claude не нашёл новых терминов в тексте."); return

        dlg = GlossaryReviewDialog(self, entries)
        if dlg.exec() == dlg.DialogCode.Accepted and dlg.accepted_entries:
            for e in dlg.accepted_entries:
                db.add_glossary_entry(self.project_id, **e)
            self._reload()
            QMessageBox.information(self, "Готово",
                f"Добавлено {len(dlg.accepted_entries)} записей в глоссарий.")

    def _on_extract_error(self, error: str):
        self._btn_extract.setEnabled(True)
        self._btn_extract.setText("✨  Извлечь термины")
        QMessageBox.critical(self, "Ошибка извлечения", error)

    def _import(self):
        if not self.project_id: return
        path, _ = QFileDialog.getOpenFileName(self, "Импорт CSV", "", "CSV (*.csv)")
        if not path: return
        try:
            count = 0
            with open(path, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    orig  = row.get("original", row.get("Оригинал", "")).strip()
                    trans = row.get("translation", row.get("Перевод", "")).strip()
                    if orig and trans:
                        db.add_glossary_entry(self.project_id, orig, trans,
                                              row.get("category","term"),
                                              row.get("notes",""))
                        count += 1
            QMessageBox.information(self, "Импорт", f"Импортировано {count} записей.")
            self._reload()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def _export(self):
        if not self.project_id: return
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт CSV", "glossary.csv", "CSV (*.csv)")
        if not path: return
        try:
            entries = db.get_glossary(self.project_id)
            with open(path, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["original","translation","category","notes"])
                w.writeheader()
                for e in entries:
                    w.writerow({k: e[k] for k in ["original","translation","category","notes"]})
            QMessageBox.information(self, "Экспорт", f"Экспортировано {len(entries)} записей.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
