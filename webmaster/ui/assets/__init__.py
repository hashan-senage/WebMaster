"""UI assets (icon loading)."""

from __future__ import annotations

import base64

from PySide6.QtCore import QByteArray
from PySide6.QtGui import QIcon, QPixmap

try:
    from .icon_data import ICON_PNG_B64
except ImportError:  # icon not yet generated
    ICON_PNG_B64 = ""


def app_icon() -> QIcon:
    """Return the application/window icon from the embedded PNG."""
    if not ICON_PNG_B64:
        return QIcon()
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(base64.b64decode(ICON_PNG_B64)), "PNG")
    return QIcon(pixmap)
