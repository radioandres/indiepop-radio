"""Una sola puerta a Qt: PySide6 (Qt 6, Flatpak) y, si no está, PyQt5 (Ubuntu / Debian).

INDIEPOP_QT=pyqt5 fuerza Qt 5 (para probar).
"""
import os

try:
    if os.environ.get("INDIEPOP_QT", "").lower() == "pyqt5":
        raise ImportError
    from PySide6 import QtCore, QtGui, QtMultimedia, QtNetwork, QtWidgets
    from PySide6.QtCore import Signal
    from PySide6.QtGui import QAction, QActionGroup, QShortcut
    QT6 = True
except ImportError:
    from PyQt5 import QtCore, QtGui, QtMultimedia, QtNetwork, QtWidgets
    from PyQt5.QtCore import pyqtSignal as Signal
    from PyQt5.QtWidgets import QAction, QActionGroup, QShortcut
    QT6 = False
