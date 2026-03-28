"""Settings dialog — clean professional design."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QComboBox,
    QSpinBox, QPushButton, QLabel, QHBoxLayout, QFileDialog,
    QCheckBox, QFrame, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

import core.config as cfg
import gui.theme as theme
import gui.font_loader as fonts


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки — Arcanum")
        self.setFixedWidth(520)
        t = theme.current()
        self.setStyleSheet(f"""
            QDialog {{ background: {t['bg']}; }}
            QLabel {{ color: {t['text_dim']}; font-size: 12px; font-weight: 600; letter-spacing: 0.5px; }}
            QLineEdit, QComboBox, QSpinBox {{
                background: {t['input_bg']}; border: 1px solid {t['input_border']};
                border-radius: 12px; padding: 8px 12px; color: {t['text_body']};
                font-size: 14px; min-height: 32px;
            }}
            QLineEdit:focus, QSpinBox:focus {{ border-color: {t['primary']}; }}
            QPushButton {{
                background: {t['card']}; border: 1px solid {t['border']};
                border-radius: 12px; padding: 8px 18px;
                color: {t['text_body']}; font-size: 13px; font-weight: 500;
            }}
            QPushButton:hover {{ border-color: {t['primary']}; color: {t['primary']}; }}
            QCheckBox {{ color: {t['text_body']}; font-size: 13px; spacing: 10px; }}
            QCheckBox::indicator {{
                width: 18px; height: 18px;
                border: 2px solid {t['border']}; border-radius: 6px;
                background: {t['input_bg']};
            }}
            QCheckBox::indicator:checked {{
                background: {t['primary']}; border-color: {t['primary']};
            }}
        """)

        c = cfg.load()
        lay = QVBoxLayout(self)
        lay.setSpacing(20)
        lay.setContentsMargins(28, 28, 28, 28)

        # Heading
        h = QLabel("НАСТРОЙКИ")
        h.setStyleSheet(f"color: {t['accent']}; font-size: 11px; font-weight: 700; letter-spacing: 3px;")
        lay.addWidget(h)

        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setStyleSheet(f"color: {t['border']};")
        lay.addWidget(div)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # API key row
        key_row = QHBoxLayout()
        self._api_key = QLineEdit(c.get("api_key", ""))
        self._api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._api_key.setPlaceholderText("sk-ant-...")
        key_row.addWidget(self._api_key)
        show = QPushButton("👁")
        show.setFixedSize(40, 40)
        show.setToolTip("Показать/скрыть")
        def _toggle_vis():
            echo = QLineEdit.EchoMode
            self._api_key.setEchoMode(
                echo.Normal if self._api_key.echoMode() == echo.Password else echo.Password)
        show.clicked.connect(_toggle_vis)
        key_row.addWidget(show)
        form.addRow("API ключ", key_row)

        self._model = QComboBox()
        self._model.addItems([
            "claude-sonnet-4-5",
            "claude-opus-4-5",
            "claude-haiku-4-5-20251001",
        ])
        idx = self._model.findText(c.get("model", "claude-sonnet-4-5"))
        self._model.setCurrentIndex(max(idx, 0))
        form.addRow("Модель", self._model)

        self._poll = QSpinBox()
        self._poll.setRange(10, 300)
        self._poll.setSuffix(" сек")
        self._poll.setValue(c.get("poll_interval", 15))
        form.addRow("Интервал polling", self._poll)

        out_row = QHBoxLayout()
        self._out = QLineEdit(c.get("output_dir", ""))
        self._out.setPlaceholderText("Папка для сохранения переводов...")
        out_row.addWidget(self._out)
        browse = QPushButton("📁")
        browse.setFixedSize(40, 40)
        browse.clicked.connect(self._browse)
        out_row.addWidget(browse)
        form.addRow("Папка вывода", out_row)

        self._cache = QCheckBox("Включить Prompt Caching")
        self._cache.setChecked(c.get("prompt_caching", True))
        form.addRow("", self._cache)

        lay.addLayout(form)
        lay.addStretch()

        div2 = QFrame()
        div2.setFrameShape(QFrame.Shape.HLine)
        div2.setStyleSheet(f"color: {t['border']};")
        lay.addWidget(div2)

        btns = QHBoxLayout()
        btns.addStretch()

        cancel = QPushButton("Отмена")
        cancel.setFixedHeight(40)
        cancel.clicked.connect(self.reject)
        btns.addWidget(cancel)

        save = QPushButton("Сохранить")
        save.setObjectName("btn_primary")
        save.setFixedHeight(40)
        save.setFixedWidth(130)
        save.clicked.connect(self._save)
        btns.addWidget(save)

        lay.addLayout(btns)

    def _browse(self):
        p = QFileDialog.getExistingDirectory(self, "Папка для сохранения")
        if p: self._out.setText(p)

    def _save(self):
        c = cfg.load()
        c["api_key"]        = self._api_key.text().strip()
        c["model"]          = self._model.currentText()
        c["poll_interval"]  = self._poll.value()
        c["output_dir"]     = self._out.text().strip()
        c["prompt_caching"] = self._cache.isChecked()
        cfg.save(c)
        self.accept()
