"""
font_loader.py — Arcanum font management.

On first run, attempts to download Inter, Cormorant Garamond, Uncial Antiqua
from Google Fonts into the local fonts/ directory.
Falls back gracefully to Poppins / Lora (bundled on most Linux systems).
"""

import os
import sys


def _base_dir() -> str:
    """Project root — works both in source and PyInstaller .exe."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


FONTS_DIR = os.path.join(_base_dir(), "fonts")

GOOGLE_FONTS = {
    "Inter-Regular.ttf":        "https://fonts.gstatic.com/s/inter/v13/UcCO3FwrK3iLTeHuS_fvQtMwCp50KnMw2boKoduKmMEVuLyfAZ9hiJ-Ek-_EeA.woff2",
    "Inter-Medium.ttf":         "https://fonts.gstatic.com/s/inter/v13/UcCO3FwrK3iLTeHuS_fvQtMwCp50KnMw2boKoduKmMEVuGKZAZ9hiJ-Ek-_EeA.woff2",
    "Inter-SemiBold.ttf":       "https://fonts.gstatic.com/s/inter/v13/UcCO3FwrK3iLTeHuS_fvQtMwCp50KnMw2boKoduKmMEVuI_Ayz9hiJ-Ek-_EeA.woff2",
    "Inter-Bold.ttf":           "https://fonts.gstatic.com/s/inter/v13/UcCO3FwrK3iLTeHuS_fvQtMwCp50KnMw2boKoduKmMEVuFuYAZ9hiJ-Ek-_EeA.woff2",
    "CormorantGaramond-Regular.ttf": "https://fonts.gstatic.com/s/cormorantgaramond/v16/co3YmX5slCNuHLi8bLeY9MK7whWMhyjYqXtK.woff2",
    "CormorantGaramond-SemiBold.ttf":"https://fonts.gstatic.com/s/cormorantgaramond/v16/co3bmX5slCNuHLi8bLeY9MK7whWMhyjornFLsS6V7w.woff2",
    "UncialAntiqua-Regular.ttf":     "https://fonts.gstatic.com/s/uncialantiqua/v16/N0bM2S5WOex4OUbESzoESK-i.woff2",
}

_loaded: set[str] = set()


def _try_download():
    """Try to download fonts if not already present."""
    os.makedirs(FONTS_DIR, exist_ok=True)
    try:
        import urllib.request
        for name, url in GOOGLE_FONTS.items():
            path = os.path.join(FONTS_DIR, name)
            if not os.path.exists(path):
                urllib.request.urlretrieve(url, path)
    except Exception:
        pass  # Silently fail — fallbacks will be used


def register_fonts(app):
    """Register all available fonts with Qt. Call once after QApplication created."""
    from PyQt6.QtGui import QFontDatabase

    # Try downloading first (silent if no network)
    _try_download()

    # Register all .ttf/.otf files in fonts dir
    if os.path.isdir(FONTS_DIR):
        for fname in os.listdir(FONTS_DIR):
            if fname.lower().endswith((".ttf", ".otf", ".woff2")):
                path = os.path.join(FONTS_DIR, fname)
                fid = QFontDatabase.addApplicationFont(path)
                if fid >= 0:
                    families = QFontDatabase.applicationFontFamilies(fid)
                    for fam in families:
                        _loaded.add(fam)

    # Also register system google-fonts if available (Linux)
    sys_gf = "/usr/share/fonts/truetype/google-fonts"
    if os.path.isdir(sys_gf):
        for fname in os.listdir(sys_gf):
            if fname.lower().endswith(".ttf"):
                path = os.path.join(sys_gf, fname)
                fid = QFontDatabase.addApplicationFont(path)
                if fid >= 0:
                    for fam in QFontDatabase.applicationFontFamilies(fid):
                        _loaded.add(fam)


def ui_font() -> str:
    """Primary UI font family name."""
    for f in ["Inter", "Poppins", "Segoe UI", "SF Pro Text", "Ubuntu", "DejaVu Sans"]:
        if f in _loaded or _font_available(f):
            return f
    return "sans-serif"


def heading_font() -> str:
    """Heading / display font."""
    for f in ["Cormorant Garamond", "Lora", "DejaVu Serif", "Georgia"]:
        if f in _loaded or _font_available(f):
            return f
    return "serif"


def logo_font() -> str:
    """Logo-only font (Uncial Antiqua or fallback)."""
    for f in ["Uncial Antiqua", "Lora", "DejaVu Serif"]:
        if f in _loaded or _font_available(f):
            return f
    return "serif"


def mono_font() -> str:
    return "DejaVu Sans Mono, Consolas, Menlo, monospace"


def _font_available(name: str) -> bool:
    try:
        from PyQt6.QtGui import QFontDatabase
        return name in QFontDatabase.families()
    except Exception:
        return False
