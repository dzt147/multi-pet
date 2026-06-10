"""Input handler: global keyboard shortcuts and mouse event routing."""

from PySide6.QtWidgets import QApplication, QDialog
from PySide6.QtCore import QObject, QEvent, Signal, Qt
from PySide6.QtGui import QKeyEvent


class InputHandler(QObject):
    """Captures keyboard input and emits signals for pet control.

    Installed as an event filter on the QApplication to catch
    key presses globally. Skips events when a modal or preview
    dialog has focus to avoid double-processing.
    """

    move_left = Signal()
    move_right = Signal()
    action_jump = Signal()
    action_wave = Signal()
    action_failed = Signal()
    action_wait = Signal()
    action_review = Signal()
    spawn_pet = Signal()        # Enter key
    close_focused = Signal()    # Esc key
    focus_previous = Signal()
    focus_next = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._active_dialogs: set = set()  # track open dialog windows

    def register_dialog(self, dialog: QDialog):
        """Register an open dialog so global shortcuts are suppressed."""
        self._active_dialogs.add(dialog)
        dialog.destroyed.connect(lambda: self._active_dialogs.discard(dialog))

    @property
    def has_active_dialog(self) -> bool:
        return len(self._active_dialogs) > 0

    def eventFilter(self, obj, event):
        """Global event filter for keyboard input."""
        if event.type() == QEvent.KeyPress:
            # Suppress global shortcuts when a dialog is active
            if self.has_active_dialog:
                return False
            return self._handle_key(event)
        return super().eventFilter(obj, event)

    def _handle_key(self, event: QKeyEvent) -> bool:
        """Route key press to the appropriate signal."""
        key = event.key()

        # Ignore auto-repeat events for action keys
        if event.isAutoRepeat():
            if key in (Qt.Key_Left, Qt.Key_Right):
                pass  # Allow repeat for movement
            else:
                return True  # Block repeat for actions

        if key == Qt.Key_Left:
            self.move_left.emit()
            return True
        elif key == Qt.Key_Right:
            self.move_right.emit()
            return True
        elif key == Qt.Key_Space:
            self.action_jump.emit()
            return True
        elif key == Qt.Key_W:
            self.action_wave.emit()
            return True
        elif key == Qt.Key_E:
            self.action_failed.emit()
            return True
        elif key == Qt.Key_Q:
            self.action_wait.emit()
            return True
        elif key == Qt.Key_R:
            self.action_review.emit()
            return True
        elif key == Qt.Key_Return or key == Qt.Key_Enter:
            self.spawn_pet.emit()
            return True
        elif key == Qt.Key_Escape:
            self.close_focused.emit()
            return True

        return False  # Don't consume other keys
