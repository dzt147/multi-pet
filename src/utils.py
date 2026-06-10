"""Utility functions for screen geometry and window positioning."""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QRect, QPoint


def get_screen_geometry() -> QRect:
    """Return the primary screen's available geometry (excluding taskbar)."""
    app = QApplication.instance()
    if app:
        return app.primaryScreen().availableGeometry()
    return QRect(0, 0, 1920, 1080)


def get_random_position(pet_width: int, pet_height: int) -> QPoint:
    """Return a random position on screen that keeps the pet fully visible."""
    import random
    screen = get_screen_geometry()
    x = random.randint(screen.left(), screen.right() - pet_width)
    # Keep pet near bottom half of screen by default
    y = random.randint(
        screen.top() + screen.height() // 2,
        screen.bottom() - pet_height
    )
    return QPoint(x, y)


def clamp_to_screen(x: int, y: int, width: int, height: int) -> tuple[int, int]:
    """Clamp a position so the window stays within the screen bounds."""
    screen = get_screen_geometry()
    x = max(screen.left(), min(x, screen.right() - width))
    y = max(screen.top(), min(y, screen.bottom() - height))
    return x, y
