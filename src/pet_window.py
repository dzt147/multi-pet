"""Pet window: a single transparent, frameless, always-on-top pet instance."""

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QPainter, QMouseEvent, QWheelEvent

from src.pet_engine import PetEngine, STATE_IDLE, STATE_JUMPING
from src.sprite_renderer import SpriteRenderer
from src.utils import clamp_to_screen


class PetWindow(QWidget):
    """A single desktop pet window.

    Features:
    - Transparent, frameless, always-on-top
    - Renders current animation frame via QPainter
    - Supports mouse drag, click-to-focus, scroll-to-resize
    """

    def __init__(
        self,
        sprite: SpriteRenderer,
        engine: PetEngine,
        scale: float = 1.0,
    ):
        super().__init__()
        self._sprite = sprite
        self._engine = engine
        self._scale = scale
        self._is_focused = False
        self._dragging = False
        self._drag_offset = QPoint(0, 0)

        self._setup_window()
        self._connect_engine()

    def _setup_window(self):
        """Configure window appearance and behavior."""
        # Frameless, always-on-top, tool window (no taskbar entry per pet)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)

        # Set initial size based on sprite cell at current scale
        w, h = self._engine.current_cell_size(self._scale)
        self.setFixedSize(w, h)

        # Focus policy: accept mouse clicks
        self.setMouseTracking(True)

    def _connect_engine(self):
        """Connect the animation engine's signals."""
        self._engine.frame_changed.connect(self._on_frame_changed)

    def _on_frame_changed(self, frame_idx: int, total: int):
        """Redraw when the animation frame changes."""
        self.update()

    # ─── Painting ────────────────────────────────────────────

    def paintEvent(self, event):
        """Paint the current animation frame."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        pixmap = self._engine.get_current_pixmap(self._scale)
        if not pixmap.isNull():
            painter.drawPixmap(0, 0, pixmap)
        painter.end()

    # ─── Mouse Events ───────────────────────────────────────

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.pos()
            # Notify manager to switch focus to this pet
            if hasattr(self, '_manager') and self._manager:
                self._manager.set_focus(self)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._dragging:
            new_pos = event.globalPosition().toPoint() - self._drag_offset
            x, y = clamp_to_screen(new_pos.x(), new_pos.y(), self.width(), self.height())
            self.move(x, y)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._dragging = False

    def wheelEvent(self, event: QWheelEvent):
        """Scroll to resize the pet when focused."""
        if self._is_focused:
            delta = event.angleDelta().y()
            if delta > 0:
                self._scale = min(5.0, self._scale * 1.1)
            else:
                self._scale = max(0.2, self._scale / 1.1)
            self._apply_scale()

    # ─── Focus ──────────────────────────────────────────────

    def set_focus(self, focused: bool):
        """Set focus state. Focused pet gets visual indicator."""
        self._is_focused = focused
        # Visual indicator: slight border or glow could be added here
        self.update()

    @property
    def is_focused(self) -> bool:
        return self._is_focused

    # ─── Scale ──────────────────────────────────────────────

    @property
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, value: float):
        self._scale = max(0.2, min(5.0, value))
        self._apply_scale()

    def _apply_scale(self):
        """Resize window to match scaled sprite."""
        w, h = self._engine.current_cell_size(self._scale)
        self.setFixedSize(w, h)
        self.update()

    # ─── Animation Control ──────────────────────────────────

    @property
    def engine(self) -> PetEngine:
        return self._engine

    @property
    def sprite(self) -> SpriteRenderer:
        return self._sprite

    def set_animation(self, state_name: str):
        """Set the current animation state."""
        self._engine.set_state(state_name)

    # ─── Movement ───────────────────────────────────────────

    def move_by(self, dx: int, dy: int):
        """Move the pet by delta pixels, clamped to screen."""
        new_x, new_y = clamp_to_screen(
            self.x() + dx, self.y() + dy, self.width(), self.height()
        )
        self.move(new_x, new_y)

    # ─── Lifecycle ──────────────────────────────────────────

    def closeEvent(self, event):
        """Clean up when the window is closed."""
        self._engine.stop()
        # Notify manager to remove this instance
        if hasattr(self, '_manager') and self._manager:
            self._manager.on_pet_closed(self)
        super().closeEvent(event)
