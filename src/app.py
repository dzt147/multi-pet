"""Application bootstrap: wires together all modules."""

import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from src.config_manager import ConfigManager
from src.asset_loader import AssetLoader
from src.pet_manager import PetManager
from src.preview_window import PreviewWindow
from src.input_handler import InputHandler
from src.pet_engine import (
    STATE_IDLE, STATE_RUNNING_RIGHT, STATE_RUNNING_LEFT,
    STATE_WAVING, STATE_JUMPING, STATE_FAILED, STATE_WAITING,
    STATE_RUNNING, STATE_REVIEW,
)


class App:
    """Main application controller."""

    def __init__(self):
        self._qt_app = QApplication(sys.argv)
        self._qt_app.setQuitOnLastWindowClosed(False)

        # Determine root path (where main.py / exe lives)
        self._root = os.path.dirname(os.path.abspath(sys.argv[0]))
        os.chdir(self._root)

        # Init modules
        self._config = ConfigManager(os.path.join(self._root, "config.json"))
        self._asset_loader = AssetLoader(self._root)
        self._pet_manager = PetManager(self._config)
        self._input_handler = InputHandler()

        # Install global event filter for keyboard shortcuts
        self._qt_app.installEventFilter(self._input_handler)

        # Wire input signals
        self._wire_input()

        # Track preview window
        self._preview_window: PreviewWindow | None = None

    def _wire_input(self):
        """Connect input handler signals to pet actions."""
        h = self._input_handler

        h.move_left.connect(self._on_move_left)
        h.move_right.connect(self._on_move_right)
        h.action_jump.connect(self._on_action_jump)
        h.action_wave.connect(self._on_action_wave)
        h.action_failed.connect(self._on_action_failed)
        h.action_wait.connect(self._on_action_wait)
        h.action_review.connect(self._on_action_review)
        h.spawn_pet.connect(self._on_spawn)
        h.close_focused.connect(self._on_close_focused)

    # ─── Movement ───────────────────────────────────────────

    def _on_move_left(self):
        pet = self._pet_manager.focused_pet
        if pet:
            speed = self._config.get("walk_speed", 5)
            pet.move_by(-speed, 0)
            pet.set_animation(STATE_RUNNING_LEFT)

    def _on_move_right(self):
        pet = self._pet_manager.focused_pet
        if pet:
            speed = self._config.get("walk_speed", 5)
            pet.move_by(speed, 0)
            pet.set_animation(STATE_RUNNING_RIGHT)

    # ─── Actions ────────────────────────────────────────────

    def _on_action_jump(self):
        pet = self._pet_manager.focused_pet
        if pet:
            pet.set_animation(STATE_JUMPING)

    def _on_action_wave(self):
        pet = self._pet_manager.focused_pet
        if pet:
            pet.set_animation(STATE_WAVING)

    def _on_action_failed(self):
        pet = self._pet_manager.focused_pet
        if pet:
            pet.set_animation(STATE_FAILED)

    def _on_action_wait(self):
        pet = self._pet_manager.focused_pet
        if pet:
            pet.set_animation(STATE_WAITING)

    def _on_action_review(self):
        pet = self._pet_manager.focused_pet
        if pet:
            pet.set_animation(STATE_REVIEW)

    # ─── Spawn / Close ──────────────────────────────────────

    def _on_spawn(self):
        """Open the preview gallery to select and spawn a pet."""
        # Reuse existing preview window if it's still open
        if self._preview_window and self._preview_window.isVisible():
            self._preview_window.raise_()
            self._preview_window.activateWindow()
            return

        assets = self._asset_loader.scan()
        if not assets:
            print("[App] No pet assets found!")
            return

        default_scale = self._config.get("default_scale", 1.0)
        self._preview_window = PreviewWindow(assets, default_scale)
        self._preview_window.pet_selected.connect(self._do_spawn)
        self._preview_window.rejected.connect(self._on_preview_closed)
        # Clear reference when dialog is destroyed
        self._preview_window.destroyed.connect(
            lambda: setattr(self, '_preview_window', None)
        )

        # Auto-delete on close so it properly unregisters from input handler
        self._preview_window.setAttribute(Qt.WA_DeleteOnClose)

        # Register dialog to suppress global shortcuts while open
        self._input_handler.register_dialog(self._preview_window)
        self._preview_window.show()

    def _do_spawn(self, asset, scale: float):
        """Spawn a pet from the selected asset."""
        self._pet_manager.spawn(asset, scale)
        # Update default scale for next spawn
        self._config.set("default_scale", scale)

    def _on_preview_closed(self):
        """Called when the preview window is closed without spawning."""
        # If no pets exist and preview was closed, quit the app
        if self._pet_manager.pet_count == 0:
            self._quit()

    def _on_close_focused(self):
        """Close the focused pet. Reopen gallery if no pets remain."""
        if self._pet_manager.pet_count > 0:
            self._pet_manager.destroy_focused()
            # If that was the last pet, reopen gallery for convenience
            if self._pet_manager.pet_count == 0:
                self._on_spawn()
        # If no pets and no gallery (shouldn't happen with above logic, but safe)
        elif self._preview_window is None or not self._preview_window.isVisible():
            self._on_spawn()

    # ─── Lifecycle ──────────────────────────────────────────

    def run(self):
        """Start the application. Returns exit code."""
        # Auto-open preview on first launch
        self._on_spawn()
        return self._qt_app.exec()

    def _quit(self):
        """Clean shutdown."""
        self._pet_manager.close_all()
        self._qt_app.quit()
