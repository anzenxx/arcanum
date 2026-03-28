"""Arcanum — Main Window. VS Code-style layout with Notion-width sidebar."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def _base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
    QFrame, QComboBox, QLineEdit, QTabWidget, QInputDialog,
    QFileDialog, QMessageBox, QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QIcon, QPixmap, QColor

import data.db_manager as db
import core.config as cfg
import gui.theme as theme
import gui.font_loader as fonts

from gui.tab_translation import TranslationTab
from gui.tab_glossary import GlossaryTab
from gui.tab_preview import PreviewTab
from gui.tab_settings import SettingsDialog

STATUS_ICON = {"idle": "○", "pending": "◌", "done": "●", "error": "✕"}

def _status_color(s):
    t = theme.current()
    return {"idle": t["text_dim"], "pending": t["warning"],
            "done": t["success"], "error": t["error"]}.get(s, t["text_dim"])


class Divider(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("divider")
        self.setFixedHeight(1)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)


class SidebarSection(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text.upper(), parent)
        self.setObjectName("sidebar_section")
        self.setContentsMargins(18, 12, 18, 6)


class MainWindow(QMainWindow):
    project_selected = pyqtSignal(int)
    chapter_selected = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        db.init_db()
        self.current_project_id = None
        self.current_chapter_id = None
        self._setup_window()
        self._build_ui()
        self._refresh_tree()

    def _setup_window(self):
        self.setWindowTitle("Arcanum")
        self.setMinimumSize(1100, 720)
        self.resize(1340, 860)
        icon_path = os.path.join(_base_dir(), "Arcanum_icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setHandleWidth(1)
        root.addWidget(self._splitter)

        self._splitter.addWidget(self._build_sidebar())
        self._splitter.addWidget(self._build_main())
        self._splitter.setSizes([268, 1072])
        self._splitter.setCollapsible(0, False)
        self._splitter.setCollapsible(1, False)

    # ══════════════════════════════════════════
    # SIDEBAR
    # ══════════════════════════════════════════

    def _build_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(268)
        lay = QVBoxLayout(sidebar)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # ── Logo header
        header = QWidget()
        header.setStyleSheet("background: transparent;")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 18, 14, 14)
        hl.setSpacing(10)

        icon_path = os.path.join(_base_dir(), "Arcanum_icon.png")
        if os.path.exists(icon_path):
            ico = QLabel()
            pix = QPixmap(icon_path).scaled(
                34, 34, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            ico.setPixmap(pix)
            ico.setFixedSize(34, 34)
            hl.addWidget(ico)

        logo = QLabel("Arcanum")
        logo.setObjectName("app_logo")
        logo_font = QFont(fonts.logo_font(), 21)
        logo_font.setWeight(QFont.Weight.Bold)
        logo_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        logo.setFont(logo_font)
        hl.addWidget(logo)
        hl.addStretch()

        self._theme_btn = QPushButton("☀" if theme.is_dark() else "☾")
        self._theme_btn.setObjectName("btn_theme")
        self._theme_btn.setFixedSize(36, 28)
        self._theme_btn.setToolTip("Переключить тему")
        self._theme_btn.clicked.connect(self._toggle_theme)
        hl.addWidget(self._theme_btn)

        lay.addWidget(header)
        lay.addWidget(Divider())

        # ── Projects heading
        ph = QWidget()
        ph.setStyleSheet("background: transparent;")
        phl = QHBoxLayout(ph)
        phl.setContentsMargins(18, 10, 10, 4)
        phl.setSpacing(0)
        phl.addWidget(SidebarSection("Проекты"))
        phl.addStretch()
        self._add_proj_btn = QPushButton("+")
        self._add_proj_btn.setObjectName("btn_icon")
        self._add_proj_btn.setFixedSize(28, 28)
        self._add_proj_btn.setToolTip("Новый проект")
        self._add_proj_btn.clicked.connect(self._add_project)
        phl.addWidget(self._add_proj_btn)
        lay.addWidget(ph)

        # ── Tree
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(16)
        self.tree.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tree.itemClicked.connect(self._on_tree_click)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._tree_context_menu)
        lay.addWidget(self.tree)

        lay.addWidget(Divider())

        # ── Style section
        lay.addWidget(SidebarSection("Стиль письма"))

        sp = QWidget()
        sp.setStyleSheet("background: transparent;")
        spl = QVBoxLayout(sp)
        spl.setContentsMargins(14, 4, 14, 10)
        spl.setSpacing(8)

        def style_row(label_text, widget):
            r = QWidget()
            r.setStyleSheet("background: transparent;")
            rl = QHBoxLayout(r)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(10)
            lbl = QLabel(label_text)
            lbl.setObjectName("sidebar_section")
            lbl.setContentsMargins(0, 0, 0, 0)
            lbl.setFixedWidth(60)
            lbl.setStyleSheet(f"color: {theme.p('text_dim')}; font-size: 11px; "
                              f"font-weight: 600; letter-spacing: 1px;")
            rl.addWidget(lbl)
            rl.addWidget(widget, 1)
            return r

        self._quotes_combo = QComboBox()
        self._quotes_combo.addItems(["\u00ab\u00bb ёлочки", "\u201c\u201d двойные", "\u201e\u201c немецкие"])
        self._quotes_combo.setCurrentIndex(
            {"guillemets": 0, "double": 1, "german": 2}.get(cfg.get("quotes"), 0))
        self._quotes_combo.currentIndexChanged.connect(
            lambda i: cfg.set("quotes", ["guillemets", "double", "german"][i]))
        spl.addWidget(style_row("Кавычки", self._quotes_combo))

        self._thoughts_combo = QComboBox()
        self._thoughts_combo.addItems(["*курсив*", "'одинарные'", "без"])
        self._thoughts_combo.setCurrentIndex(
            {"italic": 0, "single": 1, "plain": 2}.get(cfg.get("thoughts"), 0))
        self._thoughts_combo.currentIndexChanged.connect(
            lambda i: cfg.set("thoughts", ["italic", "single", "plain"][i]))
        spl.addWidget(style_row("Мысли", self._thoughts_combo))

        self._dash_combo = QComboBox()
        self._dash_combo.addItems(["\u2014 длинное", "\u2013 среднее"])
        self._dash_combo.setCurrentIndex({"em": 0, "en": 1}.get(cfg.get("dash"), 0))
        self._dash_combo.currentIndexChanged.connect(
            lambda i: cfg.set("dash", ["em", "en"][i]))
        spl.addWidget(style_row("Тире", self._dash_combo))

        lay.addWidget(sp)
        lay.addItem(QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        lay.addWidget(Divider())

        settings_btn = QPushButton("  ⚙  Настройки")
        settings_btn.setObjectName("btn_settings")
        settings_btn.clicked.connect(self._open_settings)
        lay.addWidget(settings_btn)

        return sidebar

    # ══════════════════════════════════════════
    # MAIN AREA
    # ══════════════════════════════════════════

    def _build_main(self):
        area = QWidget()
        lay = QVBoxLayout(area)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # ── Project bar
        self._project_bar = QWidget()
        self._project_bar.setObjectName("project_bar")
        self._project_bar.setFixedHeight(64)
        pbl = QHBoxLayout(self._project_bar)
        pbl.setContentsMargins(24, 0, 24, 0)
        pbl.setSpacing(14)

        self._proj_title = QLabel("Выберите проект")
        title_font = QFont(fonts.heading_font(), 17)
        title_font.setWeight(QFont.Weight.DemiBold)
        self._proj_title.setFont(title_font)
        self._proj_title.setStyleSheet(f"color: {theme.p('text')}; letter-spacing: 0.3px;")
        pbl.addWidget(self._proj_title)

        # separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet(f"color: {theme.p('border')}; max-width: 1px;")
        sep.setFixedHeight(28)
        pbl.addWidget(sep)

        def bar_lbl(txt):
            l = QLabel(txt)
            l.setStyleSheet(f"color: {theme.p('text_dim')}; font-size: 10px; "
                            f"font-weight: 600; letter-spacing: 1.5px;")
            return l

        pbl.addWidget(bar_lbl("ЖАНР"))
        self._genre_combo = QComboBox()
        self._genre_combo.addItems(["фэнтези", "романтика", "экшн", "хоррор", "фантастика", "другое"])
        self._genre_combo.setFixedWidth(108)
        self._genre_combo.currentIndexChanged.connect(self._on_genre_changed)
        pbl.addWidget(self._genre_combo)

        pbl.addWidget(bar_lbl("ТОН"))
        self._tone_combo = QComboBox()
        self._tone_combo.addItems(["нейтральный", "книжный", "разговорный"])
        self._tone_combo.setFixedWidth(122)
        self._tone_combo.currentIndexChanged.connect(self._on_tone_changed)
        pbl.addWidget(self._tone_combo)

        pbl.addWidget(bar_lbl("ИНСТРУКЦИЯ"))
        self._style_edit = QLineEdit()
        self._style_edit.setPlaceholderText("Дополнительные указания по стилю для этой книги...")
        self._style_edit.editingFinished.connect(self._on_style_changed)
        pbl.addWidget(self._style_edit)

        lay.addWidget(self._project_bar)
        lay.addWidget(Divider())

        # ── Tabs
        self.tabs = QTabWidget()
        self.tab_translation = TranslationTab(self)
        self.tab_glossary = GlossaryTab(self)
        self.tab_preview = PreviewTab(self)
        self.tabs.addTab(self.tab_translation, "  📄  Перевод  ")
        self.tabs.addTab(self.tab_glossary,    "  📖  Глоссарий  ")
        self.tabs.addTab(self.tab_preview,     "  ⇄  Просмотр  ")

        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(20, 16, 20, 20)
        wl.setSpacing(0)
        wl.addWidget(self.tabs)
        lay.addWidget(wrap)

        return area

    # ══════════════════════════════════════════
    # THEME
    # ══════════════════════════════════════════

    def _toggle_theme(self):
        theme.toggle()
        new_name = theme.name()
        cfg.set("theme", new_name)
        self._theme_btn.setText("☀" if theme.is_dark() else "☾")
        theme.apply(QApplication.instance(), fonts.ui_font())
        self._refresh_inline_styles()
        self._refresh_tree()

    def _refresh_inline_styles(self):
        t = theme.current()
        self._proj_title.setStyleSheet(f"color: {t['text']}; letter-spacing: 0.3px;")

    # ══════════════════════════════════════════
    # PROJECT TREE
    # ══════════════════════════════════════════

    def _refresh_tree(self):
        self.tree.clear()
        for proj in db.get_all_projects():
            pi = QTreeWidgetItem()
            pi.setText(0, f"  📚  {proj['title']}")
            pi.setData(0, Qt.ItemDataRole.UserRole, ("project", proj["id"]))
            pi.setForeground(0, QColor(theme.p("text_body")))
            f = pi.font(0)
            f.setWeight(QFont.Weight(57))
            f.setPointSize(13)
            pi.setFont(0, f)

            for ch in db.get_chapters(proj["id"]):
                status = ch.get("status", "idle")
                ci = QTreeWidgetItem()
                ci.setText(0, f"    {STATUS_ICON.get(status,'○')}  {ch['title']}")
                ci.setData(0, Qt.ItemDataRole.UserRole, ("chapter", ch["id"], proj["id"]))
                ci.setForeground(0, QColor(_status_color(status)))
                f2 = ci.font(0)
                f2.setPointSize(12)
                ci.setFont(0, f2)
                pi.addChild(ci)

            self.tree.addTopLevelItem(pi)
            pi.setExpanded(True)

    def _on_tree_click(self, item, _col):
        d = item.data(0, Qt.ItemDataRole.UserRole)
        if not d:
            return
        if d[0] == "project":
            self._select_project(d[1])
        elif d[0] == "chapter":
            self._select_chapter(d[2], d[1])

    def _tree_context_menu(self, pos):
        from PyQt6.QtWidgets import QMenu
        item = self.tree.itemAt(pos)
        if not item:
            return
        d = item.data(0, Qt.ItemDataRole.UserRole)
        if not d:
            return
        menu = QMenu(self)
        if d[0] == "project":
            a1 = menu.addAction("＋  Добавить главу")
            a2 = menu.addAction("✏  Переименовать")
            menu.addSeparator()
            a3 = menu.addAction("🗑  Удалить проект")
            act = menu.exec(self.tree.mapToGlobal(pos))
            if act == a1:   self._add_chapter(d[1])
            elif act == a2: self._rename_project(d[1])
            elif act == a3: self._delete_project(d[1])
        elif d[0] == "chapter":
            a1 = menu.addAction("🗑  Удалить главу")
            if menu.exec(self.tree.mapToGlobal(pos)) == a1:
                self._delete_chapter(d[1])

    def _select_project(self, pid):
        self.current_project_id = pid
        proj = db.get_project(pid)
        if proj:
            self._proj_title.setText(proj["title"])
            gm = {"fantasy":0,"romance":1,"action":2,"horror":3,"scifi":4,"other":5}
            tm = {"neutral":0,"formal":1,"conversational":2}
            self._genre_combo.blockSignals(True)
            self._tone_combo.blockSignals(True)
            self._genre_combo.setCurrentIndex(gm.get(proj.get("genre","fantasy"),0))
            self._tone_combo.setCurrentIndex(tm.get(proj.get("tone","neutral"),0))
            self._style_edit.setText(proj.get("style_prompt",""))
            self._genre_combo.blockSignals(False)
            self._tone_combo.blockSignals(False)
        self.tab_glossary.load_project(pid)
        self.project_selected.emit(pid)

    def _select_chapter(self, pid, cid):
        self._select_project(pid)
        self.current_chapter_id = cid
        self.tab_translation.load_chapter(cid)
        self.tab_preview.load_chapter(cid)
        self.chapter_selected.emit(cid)

    def _add_project(self):
        name, ok = QInputDialog.getText(self, "Новый проект", "Название книги:")
        if ok and name.strip():
            db.create_project(name.strip())
            self._refresh_tree()

    def _rename_project(self, pid):
        proj = db.get_project(pid)
        if not proj: return
        name, ok = QInputDialog.getText(self, "Переименовать", "Новое название:", text=proj["title"])
        if ok and name.strip():
            db.update_project(pid, title=name.strip())
            self._refresh_tree()
            if self.current_project_id == pid:
                self._proj_title.setText(name.strip())

    def _delete_project(self, pid):
        proj = db.get_project(pid)
        if QMessageBox.question(self, "Удалить проект",
            f"Удалить «{proj['title']}» и все главы?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes:
            db.delete_project(pid)
            self.current_project_id = None
            self._proj_title.setText("Выберите проект")
            self._refresh_tree()

    def _add_chapter(self, pid):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать файл главы", "", "Text files (*.txt *.docx)")
        if not path: return
        title = os.path.splitext(os.path.basename(path))[0]
        from core.file_parser import read_file
        try:
            text = read_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        db.create_chapter(pid, title, file_path=path, original_text=text)
        self._refresh_tree()

    def _delete_chapter(self, cid):
        ch = db.get_chapter(cid)
        if QMessageBox.question(self, "Удалить", f"Удалить «{ch['title']}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes:
            db.delete_chapter(cid)
            self._refresh_tree()

    def _on_genre_changed(self, idx):
        if self.current_project_id:
            db.update_project(self.current_project_id,
                genre=["fantasy","romance","action","horror","scifi","other"][idx])

    def _on_tone_changed(self, idx):
        if self.current_project_id:
            db.update_project(self.current_project_id,
                tone=["neutral","formal","conversational"][idx])

    def _on_style_changed(self):
        if self.current_project_id:
            db.update_project(self.current_project_id, style_prompt=self._style_edit.text())

    def _open_settings(self):
        SettingsDialog(self).exec()

    def get_global_style(self) -> dict:
        return {
            "quotes":   ["guillemets","double","german"][self._quotes_combo.currentIndex()],
            "thoughts": ["italic","single","plain"][self._thoughts_combo.currentIndex()],
            "dash":     ["em","en"][self._dash_combo.currentIndex()],
        }


def run():
    app = QApplication(sys.argv)
    app.setApplicationName("Arcanum")

    icon_path = os.path.join(_base_dir(), "Arcanum_icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Register fonts
    fonts.register_fonts(app)

    # Restore last theme
    saved = cfg.get("theme") or "dark"
    theme.set_theme(saved)
    theme.apply(app, fonts.ui_font())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run()
