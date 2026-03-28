"""Translation tab — collapsible log, large cards, clean professional layout."""

import os
import threading
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTextEdit, QFrame, QFileDialog, QMessageBox,
    QSizePolicy, QGridLayout, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSlot, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor, QFont

import data.db_manager as db
import core.config as cfg
import gui.theme as theme
import gui.font_loader as fonts
from core.file_parser import split_into_chunks, estimate_cost
from core.prompt_builder import build_system_prompt, build_user_message
from core.api_client import BatchPoller, submit_batch, translate_single


class InfoCard(QFrame):
    """Large metadata card with icon, label, value."""

    def __init__(self, icon: str, label: str, value: str = "—", accent: bool = False):
        super().__init__()
        self.setObjectName("info_card")
        self._accent = accent
        self._build(icon, label, value)

    def _build(self, icon, label, value):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(8)

        self._icon_lbl = QLabel(icon)
        self._icon_lbl.setStyleSheet(
            f"color: {theme.p('accent') if self._accent else theme.p('primary')};"
            f"font-size: 16px;")
        top.addWidget(self._icon_lbl)

        self._label = QLabel(label.upper())
        self._label.setStyleSheet(
            f"color: {theme.p('text_dim')}; font-size: 10px; "
            f"font-weight: 600; letter-spacing: 1.5px;")
        top.addWidget(self._label)
        top.addStretch()
        lay.addLayout(top)

        self._value = QLabel(value)
        val_font = QFont(fonts.heading_font(), 22)
        val_font.setWeight(QFont.Weight.DemiBold)
        self._value.setFont(val_font)
        self._value.setStyleSheet(f"color: {theme.p('text')}; letter-spacing: -0.5px;")
        lay.addWidget(self._value)

    def set_value(self, v: str):
        self._value.setText(str(v))


class CollapsibleLog(QWidget):
    """Log panel that can be collapsed/expanded."""

    def __init__(self):
        super().__init__()
        self._expanded = False
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Header row
        header = QWidget()
        header.setStyleSheet("background: transparent;")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(8)

        self._toggle_btn = QPushButton("▶  Лог событий")
        self._toggle_btn.setObjectName("btn_ghost")
        self._toggle_btn.setFixedHeight(30)
        self._toggle_btn.setStyleSheet(
            f"font-size: 11px; font-weight: 600; letter-spacing: 1px; "
            f"color: {theme.p('text_dim')}; border-radius: 8px; padding: 0 12px;")
        self._toggle_btn.clicked.connect(self._toggle)
        hl.addWidget(self._toggle_btn)
        hl.addStretch()

        self._clear_btn = QPushButton("очистить")
        self._clear_btn.setObjectName("btn_ghost")
        self._clear_btn.setFixedHeight(28)
        self._clear_btn.setStyleSheet(
            f"font-size: 11px; padding: 0 10px; border-radius: 8px; "
            f"color: {theme.p('text_dim')};")
        self._clear_btn.setVisible(False)
        self._clear_btn.clicked.connect(lambda: self._log_view.clear())
        hl.addWidget(self._clear_btn)

        lay.addWidget(header)

        # Log view (hidden by default)
        self._log_view = QTextEdit()
        self._log_view.setReadOnly(True)
        self._log_view.setObjectName("log_widget")
        self._log_view.setVisible(False)
        self._log_view.setMinimumHeight(160)
        self._log_view.setMaximumHeight(260)
        lay.addWidget(self._log_view)

    def _toggle(self):
        self._expanded = not self._expanded
        self._log_view.setVisible(self._expanded)
        self._clear_btn.setVisible(self._expanded)
        arrow = "▼" if self._expanded else "▶"
        self._toggle_btn.setText(f"{arrow}  Лог событий")

    def append(self, msg: str, error: bool = False):
        t = theme.current()
        ts = datetime.now().strftime("%H:%M:%S")
        color = t["error"] if error else t["text_dim"]
        dim = t["text_dim"] + "66"
        self._log_view.append(
            f'<span style="color:{dim};font-family:monospace">[{ts}]</span> '
            f'<span style="color:{color};font-family:monospace">{msg}</span>')


class TranslationTab(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.chapter_id = None
        self.chapter_data = None
        self.chunks = []
        self.poller = None
        self._build_ui()

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 8, 4, 4)
        lay.setSpacing(14)

        # ── Info cards (2×2 grid)
        grid = QGridLayout()
        grid.setSpacing(12)
        self._card_chapter = InfoCard("📄", "Глава")
        self._card_tokens  = InfoCard("🧮", "Токены (оценка)", accent=False)
        self._card_chunks  = InfoCard("⚡", "Чанков", accent=False)
        self._card_cost    = InfoCard("💰", "Стоимость ~", accent=True)
        cards = [self._card_chapter, self._card_tokens, self._card_chunks, self._card_cost]
        for i, card in enumerate(cards):
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            grid.addWidget(card, 0, i)
        lay.addLayout(grid)

        # ── Action buttons row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self._btn_batch = QPushButton("  ▶  Перевести (Batch API)")
        self._btn_batch.setObjectName("btn_primary")
        self._btn_batch.setFixedHeight(42)
        self._btn_batch.setMinimumWidth(200)
        self._btn_batch.setEnabled(False)
        self._btn_batch.setToolTip("Batch API — 50% дешевле, ожидание 1–5 мин")
        self._btn_batch.clicked.connect(self._start_batch)
        btn_row.addWidget(self._btn_batch)

        self._btn_quick = QPushButton("  ⚡  Быстрый перевод")
        self._btn_quick.setObjectName("btn_accent")
        self._btn_quick.setFixedHeight(42)
        self._btn_quick.setMinimumWidth(170)
        self._btn_quick.setEnabled(False)
        self._btn_quick.setToolTip("Стандартный API — результат за 10–30 сек, полная цена")
        self._btn_quick.clicked.connect(self._start_quick)
        btn_row.addWidget(self._btn_quick)

        btn_row.addStretch()

        self._status_lbl = QLabel("")
        self._status_lbl.setStyleSheet(
            f"color: {theme.p('text_dim')}; font-size: 13px; font-weight: 500;")
        btn_row.addWidget(self._status_lbl)

        # Divider
        vsep = QFrame()
        vsep.setFrameShape(QFrame.Shape.VLine)
        vsep.setStyleSheet(f"color: {theme.p('border')}; max-width: 1px;")
        vsep.setFixedHeight(28)
        btn_row.addWidget(vsep)

        self._btn_dl_txt = QPushButton("↓  .txt")
        self._btn_dl_txt.setObjectName("btn_ghost")
        self._btn_dl_txt.setFixedHeight(42)
        self._btn_dl_txt.setEnabled(False)
        self._btn_dl_txt.clicked.connect(lambda: self._download("txt"))
        btn_row.addWidget(self._btn_dl_txt)

        self._btn_dl_docx = QPushButton("↓  .docx")
        self._btn_dl_docx.setObjectName("btn_ghost")
        self._btn_dl_docx.setFixedHeight(42)
        self._btn_dl_docx.setEnabled(False)
        self._btn_dl_docx.clicked.connect(lambda: self._download("docx"))
        btn_row.addWidget(self._btn_dl_docx)

        lay.addLayout(btn_row)

        # ── Progress bar
        self._progress = QProgressBar()
        self._progress.setFixedHeight(4)
        self._progress.setTextVisible(False)
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        lay.addWidget(self._progress)

        # ── Collapsible log
        self._log = CollapsibleLog()
        lay.addWidget(self._log)

        lay.addStretch()

    # ── Load chapter ──────────────────────────────────────

    def load_chapter(self, chapter_id: int):
        self.chapter_id = chapter_id
        self.chapter_data = db.get_chapter(chapter_id)
        if not self.chapter_data:
            return

        text = self.chapter_data.get("original_text", "")
        self.chunks = split_into_chunks(text) if text else []
        est = estimate_cost(self.chunks) if self.chunks else {}

        self._card_chapter.set_value(self.chapter_data.get("title", "—"))
        self._card_tokens.set_value(f"{est.get('input_tokens', 0):,}")
        self._card_chunks.set_value(str(est.get("chunks", 0)))
        self._card_cost.set_value(f"${est.get('estimated_cost_usd', 0):.4f}")

        status = self.chapter_data.get("status", "idle")
        can = status in ("idle", "error") and bool(text)
        self._btn_batch.setEnabled(can)
        self._btn_quick.setEnabled(can)
        has_tr = bool(self.chapter_data.get("translation_text"))
        self._btn_dl_txt.setEnabled(has_tr)
        self._btn_dl_docx.setEnabled(has_tr)
        self._set_status(status)

        self._log.append(
            f"📄 «{self.chapter_data.get('title')}» — "
            f"{len(self.chunks)} чанков, ~{est.get('input_tokens', 0):,} токенов")

        if status == "pending" and self.chapter_data.get("batch_id"):
            self._log.append("Возобновляю polling незавершённого батча...")
            self._start_polling(self.chapter_data["batch_id"])

    # ── Batch ─────────────────────────────────────────────

    def _start_batch(self):
        api_key = cfg.get("api_key")
        if not api_key:
            QMessageBox.warning(self, "API ключ", "Укажите API ключ в Настройках."); return
        if not self.chunks: return

        try:
            sys_blocks = build_system_prompt(
                self.main_window.current_project_id,
                self.main_window.get_global_style())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка промпта", str(e)); return

        self._lock()
        self._progress.setValue(5)
        self._log.append("Отправка в Anthropic Batch API...")

        try:
            batch_id = submit_batch(api_key, self.chunks, sys_blocks, build_user_message)
        except Exception as e:
            self._log.append(f"✕ Ошибка отправки: {e}", error=True)
            self._unlock(); return

        db.update_chapter(self.chapter_id, status="pending", batch_id=batch_id)
        self._log.append(f"✓ Батч отправлен. ID: {batch_id}")
        self._set_status("pending")
        self._start_polling(batch_id)

    def _start_polling(self, batch_id: str):
        self.poller = BatchPoller(
            api_key=cfg.get("api_key"),
            batch_id=batch_id,
            chunks=self.chunks,
            poll_interval=cfg.get("poll_interval") or 15,
            on_progress=self._on_progress,
            on_complete=self._on_complete,
            on_error=self._on_error,
        )
        self.poller.start()

    def _on_progress(self, status: dict):
        counts = status.get("request_counts", {})
        done  = counts.get("succeeded", 0) + counts.get("errored", 0)
        total = sum(counts.values()) or 1
        pct   = int(done / total * 100)
        proc  = status.get("processing_status", "?")
        from PyQt6.QtCore import QMetaObject, Q_ARG
        QMetaObject.invokeMethod(self, "_update_progress",
            Qt.ConnectionType.QueuedConnection,
            Q_ARG(int, pct), Q_ARG(str, f"Статус: {proc} | завершено: {done}/{total}"))

    @pyqtSlot(int, str)
    def _update_progress(self, pct: int, msg: str):
        self._progress.setValue(pct)
        self._log.append(msg)

    def _on_complete(self, translation: str):
        from PyQt6.QtCore import QMetaObject, Q_ARG
        QMetaObject.invokeMethod(self, "_finish",
            Qt.ConnectionType.QueuedConnection, Q_ARG(str, translation))

    @pyqtSlot(str)
    def _finish(self, translation: str):
        db.update_chapter(self.chapter_id, status="done", translation_text=translation)
        self.chapter_data = db.get_chapter(self.chapter_id)
        self._progress.setValue(100)
        self._set_status("done")
        self._log.append("✨ Перевод завершён!")
        self._btn_dl_txt.setEnabled(True)
        self._btn_dl_docx.setEnabled(True)
        self.main_window._refresh_tree()
        self.main_window.tab_preview.load_chapter(self.chapter_id)

    def _on_error(self, error: str):
        from PyQt6.QtCore import QMetaObject, Q_ARG
        QMetaObject.invokeMethod(self, "_handle_error",
            Qt.ConnectionType.QueuedConnection, Q_ARG(str, error))

    @pyqtSlot(str)
    def _handle_error(self, error: str):
        db.update_chapter(self.chapter_id, status="error")
        self._set_status("error")
        self._log.append(f"✕ {error}", error=True)
        self._unlock()
        self.main_window._refresh_tree()

    # ── Quick translate ───────────────────────────────────

    def _start_quick(self):
        api_key = cfg.get("api_key")
        if not api_key:
            QMessageBox.warning(self, "API ключ", "Укажите API ключ в Настройках."); return
        if not self.chunks: return

        try:
            sys_blocks = build_system_prompt(
                self.main_window.current_project_id,
                self.main_window.get_global_style())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e)); return

        self._lock()
        self._progress.setValue(5)
        self._log.append(f"⚡ Быстрый перевод: {len(self.chunks)} чанков...")

        def run():
            try:
                parts, total = [], len(self.chunks)
                for i, chunk in enumerate(self.chunks):
                    user_msg = build_user_message(chunk, i, total)
                    text = translate_single(api_key, chunk, sys_blocks, user_msg)
                    parts.append(text)
                    pct = int((i + 1) / total * 100)
                    from PyQt6.QtCore import QMetaObject, Q_ARG
                    QMetaObject.invokeMethod(self, "_update_progress",
                        Qt.ConnectionType.QueuedConnection,
                        Q_ARG(int, pct), Q_ARG(str, f"⚡ Чанк {i+1}/{total} готов"))
                from PyQt6.QtCore import QMetaObject, Q_ARG
                QMetaObject.invokeMethod(self, "_finish",
                    Qt.ConnectionType.QueuedConnection,
                    Q_ARG(str, "\n\n".join(parts)))
            except Exception as e:
                from PyQt6.QtCore import QMetaObject, Q_ARG
                QMetaObject.invokeMethod(self, "_handle_error",
                    Qt.ConnectionType.QueuedConnection, Q_ARG(str, str(e)))

        threading.Thread(target=run, daemon=True).start()

    # ── Download ──────────────────────────────────────────

    def _download(self, fmt: str = "txt"):
        if not self.chapter_data: return
        text = self.chapter_data.get("translation_text", "")
        if not text: return
        title = self.chapter_data.get("title", "translation")
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить перевод", f"{title}_ru.{fmt}",
            f"{'Text' if fmt=='txt' else 'Word'} (*.{fmt})")
        if not path: return
        if fmt == "txt":
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        else:
            try:
                from docx import Document
                doc = Document()
                for para in text.split("\n\n"):
                    if para.strip():
                        doc.add_paragraph(para.strip())
                doc.save(path)
            except ImportError:
                QMessageBox.warning(self, "python-docx", "Установите python-docx"); return
        self._log.append(f"💾 Сохранено: {path}")

    # ── Helpers ───────────────────────────────────────────

    def _lock(self):
        self._btn_batch.setEnabled(False)
        self._btn_quick.setEnabled(False)

    def _unlock(self):
        status = self.chapter_data.get("status", "idle") if self.chapter_data else "idle"
        can = status in ("idle", "error") and bool(self.chunks)
        self._btn_batch.setEnabled(can)
        self._btn_quick.setEnabled(can)

    def _set_status(self, status: str):
        t = theme.current()
        LABELS = {"idle": "Ожидает", "pending": "⏳ Обрабатывается...",
                  "done": "✓ Готово", "error": "✕ Ошибка"}
        COLORS = {"idle": t["text_dim"], "pending": t["warning"],
                  "done": t["success"], "error": t["error"]}
        self._status_lbl.setText(LABELS.get(status, status))
        self._status_lbl.setStyleSheet(
            f"color: {COLORS.get(status, t['text_dim'])}; "
            f"font-size: 13px; font-weight: 600;")
