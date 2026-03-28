# -*- mode: python ; coding: utf-8 -*-
"""
arcanum.spec — PyInstaller build config for Arcanum.

Как собрать:
    pip install pyinstaller
    pyinstaller arcanum.spec

Готовый .exe появится в папке dist\Arcanum\Arcanum.exe
"""

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# ── Скрытые импорты ──────────────────────────────────────────────────────────
hidden_imports = [
    # Arcanum modules
    "core.glossary_extractor",
    "gui.glossary_review_dialog",
    # PyQt6
    "PyQt6",
    "PyQt6.QtCore",
    "PyQt6.QtGui",
    "PyQt6.QtWidgets",
    "PyQt6.sip",
    # Anthropic SDK
    "anthropic",
    "anthropic._models",
    "anthropic.types",
    "httpx",
    "httpcore",
    "anyio",
    "sniffio",
    # python-docx
    "docx",
    "docx.oxml",
    "docx.oxml.ns",
    # chardet
    "chardet",
    # stdlib (на всякий случай)
    "sqlite3",
    "json",
    "urllib.request",
]

# ── Дополнительные данные (data files) ───────────────────────────────────────
datas = []

# Иконка приложения
datas += [("Arcanum_icon.ico", ".")]

# Папка с шрифтами (если уже скачаны)
fonts_dir = os.path.join(os.getcwd(), "fonts")
if os.path.isdir(fonts_dir):
    datas += [("fonts", "fonts")]

# Данные из пакетов
datas += collect_data_files("docx")
datas += collect_data_files("anthropic")

# ── Анализ ───────────────────────────────────────────────────────────────────
a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "pandas",
        "PIL",
        "scipy",
        "test",
        "unittest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Arcanum",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,                          # сжатие (нужен UPX, опционально)
    console=False,                     # без консольного окна
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="Arcanum_icon.ico",           # иконка .exe
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Arcanum",
)
