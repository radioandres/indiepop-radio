"""Identidad visual: los colores salen del logo (tinta azul noche, azul eléctrico y verde)."""
from pathlib import Path

from .qt import QtGui

QColor = QtGui.QColor
QFont = QtGui.QFont
QFontDatabase = QtGui.QFontDatabase

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" if (ROOT / "data").is_dir() else ROOT
LOGO = str(DATA / "indie-pop-logo.png")

GREEN = "#14e676"
BLUE = "#2440ee"
INK = "#0b0f2e"

PALETTES = {
    "dark": {
        "bg": "#0b0f2e", "bar": "#11163c", "surface": "#171d49", "hover": "#1e255a",
        "text": "#f1f4f3", "muted": "#a3abd0", "line": "#272e63", "accent": GREEN, "error": "#ff8089",
        "button": "#f1f4f3", "button_icon": INK,
    },
    "light": {
        "bg": "#eef2f1", "bar": "#ffffff", "surface": "#ffffff", "hover": "#dfe6e8",
        "text": "#0b0f2e", "muted": "#535b7c", "line": "#d3dbde", "accent": "#087a43", "error": "#c22a3d",
        "button": INK, "button_icon": "#ffffff",
    },
}

_family = None


def load_fonts():
    global _family
    for path in sorted((DATA / "fonts").glob("*.ttf")):
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id >= 0 and _family is None:
            _family = QFontDatabase.applicationFontFamilies(font_id)[0]


def font(size, weight=400):
    """Fuente de la app en píxeles, con el peso en escala CSS."""
    qt_weight = {400: QFont.Normal, 500: QFont.Medium, 600: QFont.DemiBold, 700: QFont.Bold, 800: QFont.ExtraBold}[weight]
    result = QFont(_family) if _family else QFont()
    result.setPixelSize(max(1, int(round(size))))
    result.setWeight(qt_weight)
    if weight >= 600 and _family:
        result.setStyleName({600: "SemiBold", 700: "Bold", 800: "ExtraBold"}[weight])
    return result


def color(value, alpha=None):
    result = QColor(value)
    if alpha is not None:
        result.setAlpha(alpha)
    return result


def stylesheet(p):
    return f"""
QToolTip {{ background: {p['surface']}; color: {p['text']}; border: 1px solid {p['line']}; padding: 5px 8px; }}
QMenu {{ background: {p['surface']}; color: {p['text']}; border: 1px solid {p['line']}; padding: 6px; }}
QMenu::item {{ padding: 7px 26px; border-radius: 6px; }}
QMenu::item:selected {{ background: {p['hover']}; }}
QMenu::separator {{ height: 1px; background: {p['line']}; margin: 5px 8px; }}
QDialog, QMessageBox {{ background: {p['surface']}; }}
QMessageBox QLabel {{ color: {p['text']}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: 0; }}
QScrollBar:vertical {{ background: {p['bg']}; border: 0; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {p['line']}; border-radius: 4px; min-height: 28px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; border: 0; background: {p['bg']}; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: {p['bg']}; }}
"""
