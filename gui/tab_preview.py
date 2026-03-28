"""Preview tab — side-by-side with synchronized scrolling."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLabel, QSplitter, QFrame
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

import data.db_manager as db
import gui.theme as theme
import gui.font_loader as fonts


class PreviewTab(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._syncing = False
        self._build()

    def _build(self):
        t = theme.current()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 8, 4, 4)
        lay.setSpacing(10)

        # Column headers
        hdr = QHBoxLayout()
        for txt in ["ОРИГИНАЛ", "ПЕРЕВОД"]:
            l = QLabel(txt)
            l.setStyleSheet(f"color: {t['text_dim']}; font-size: 10px; "
                            f"font-weight: 600; letter-spacing: 2px;")
            hdr.addWidget(l)
            if txt == "ОРИГИНАЛ":
                hdr.addStretch()
        lay.addLayout(hdr)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(12)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background: {t['border']};
                border-radius: 2px;
                width: 2px;
                margin: 0 5px;
            }}
        """)

        text_style = f"""
            QTextEdit {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-radius: 16px;
                color: {t['text_body']};
                font-family: '{fonts.heading_font()}', 'Georgia', serif;
                font-size: 15px;
                line-height: 1.7;
                padding: 22px 26px;
                selection-background-color: {t['selection']};
            }}
        """

        self._orig = QTextEdit()
        self._orig.setReadOnly(True)
        self._orig.setStyleSheet(text_style)
        self._orig.setPlaceholderText("Оригинальный текст появится здесь после выбора главы...")

        self._trans = QTextEdit()
        self._trans.setReadOnly(True)
        self._trans.setStyleSheet(text_style)
        self._trans.setPlaceholderText("Перевод появится здесь после завершения обработки...")

        splitter.addWidget(self._orig)
        splitter.addWidget(self._trans)
        splitter.setSizes([500, 500])
        lay.addWidget(splitter)

        self._orig.verticalScrollBar().valueChanged.connect(self._sync_orig)
        self._trans.verticalScrollBar().valueChanged.connect(self._sync_trans)

    def load_chapter(self, chapter_id: int):
        ch = db.get_chapter(chapter_id)
        if not ch: return
        self._orig.setPlainText(ch.get("original_text", ""))
        tr = ch.get("translation_text", "")
        self._trans.setPlainText(tr if tr else "(Перевод ещё не готов)")

    def _sync_orig(self, val):
        if not self._syncing:
            self._syncing = True
            b = self._orig.verticalScrollBar()
            o = self._trans.verticalScrollBar()
            if b.maximum() > 0:
                o.setValue(int(val / b.maximum() * o.maximum()))
            self._syncing = False

    def _sync_trans(self, val):
        if not self._syncing:
            self._syncing = True
            b = self._trans.verticalScrollBar()
            o = self._orig.verticalScrollBar()
            if b.maximum() > 0:
                o.setValue(int(val / b.maximum() * o.maximum()))
            self._syncing = False
