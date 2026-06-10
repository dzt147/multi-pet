"""Pet manager: multi-instance lifecycle and focus management."""

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from src.asset_loader import PetAsset
from src.sprite_renderer import SpriteRenderer
from src.pet_engine import PetEngine
from src.pet_window import PetWindow
from src.ai_behavior import AIBehavior
from src.config_manager import ConfigManager
from src.utils import get_random_position


class PetManager(QObject):
    """Manages multiple pet instances: create, destroy, focus."""

    def __init__(self, config: ConfigManager):
        super().__init__()
        self._pets: list[PetWindow] = []
        self._ai_behaviors: dict[PetWindow, AIBehavior] = {}
        self._focused_index: int = -1
        self._config = config

    @property
    def pets(self) -> list[PetWindow]:
        return self._pets

    @property
    def focused_pet(self) -> PetWindow | None:
        if 0 <= self._focused_index < len(self._pets):
            return self._pets[self._focused_index]
        return None

    @property
    def pet_count(self) -> int:
        return len(self._pets)

    def spawn(self, asset: PetAsset, scale: float | None = None) -> PetWindow:
        """Create a new pet instance from an asset."""
        if scale is None:
            scale = self._config.get("default_scale", 1.0)

        sprite = SpriteRenderer(asset)
        anim_speed = self._config.get("animation_speed", 100)
        engine = PetEngine(sprite, anim_speed)

        pet = PetWindow(sprite, engine, scale)
        pet._manager = self

        # Position near screen center with random offset
        import random
        cell_w = max(1, int(asset.atlas.cell_width * scale))
        cell_h = max(1, int(asset.atlas.cell_height * scale))
        pos = get_random_position(cell_w, cell_h)
        pet.move(pos)

        # Attach AI behavior
        walk_speed = self._config.get("walk_speed", 5)
        auto_enabled = self._config.get("auto_behavior", True)
        ai = AIBehavior(engine, walk_speed, auto_enabled)
        ai.on_move_request = lambda dx, dy, p=pet: p.move_by(dx, dy)
        self._ai_behaviors[pet] = ai

        self._pets.append(pet)
        self._focused_index = len(self._pets) - 1
        pet.set_focus(True)

        # Unfocus all others
        for i, p in enumerate(self._pets):
            if i != self._focused_index:
                p.set_focus(False)

        pet.show()
        return pet

    def destroy(self, index: int) -> None:
        """Destroy a pet instance by index."""
        if 0 <= index < len(self._pets):
            pet = self._pets[index]
            self._destroy_pet(pet)
            del self._pets[index]

            # Adjust focused index
            if self._focused_index >= len(self._pets):
                self._focused_index = len(self._pets) - 1
            if self._focused_index >= 0:
                self._pets[self._focused_index].set_focus(True)

    def destroy_focused(self) -> None:
        """Destroy the currently focused pet."""
        if self._focused_index >= 0:
            self.destroy(self._focused_index)

    def set_focus(self, pet: PetWindow) -> None:
        """Set focus to a specific pet instance."""
        if pet in self._pets:
            idx = self._pets.index(pet)
            if self._focused_index != idx:
                # Unfocus previous
                if self._focused_index >= 0 and self._focused_index < len(self._pets):
                    self._pets[self._focused_index].set_focus(False)
                self._focused_index = idx
                pet.set_focus(True)

    def on_pet_closed(self, pet: PetWindow) -> None:
        """Callback when a pet window is closed externally."""
        if pet in self._pets:
            idx = self._pets.index(pet)
            self.destroy(idx)

    def close_all(self) -> None:
        """Destroy all pets and clean up."""
        for pet in list(self._pets):
            self._destroy_pet(pet)
        self._pets.clear()
        self._ai_behaviors.clear()
        self._focused_index = -1

    def _destroy_pet(self, pet: PetWindow) -> None:
        """Internal: clean up a single pet."""
        ai = self._ai_behaviors.pop(pet, None)
        if ai:
            ai.stop()
        pet.engine.stop()
        pet.hide()
        pet.deleteLater()

    def focus_previous(self) -> None:
        """Cycle focus to the previous pet."""
        if len(self._pets) <= 1:
            return
        if self._focused_index >= 0 and self._focused_index < len(self._pets):
            self._pets[self._focused_index].set_focus(False)
        self._focused_index = (self._focused_index - 1) % len(self._pets)
        self._pets[self._focused_index].set_focus(True)

    def focus_next(self) -> None:
        """Cycle focus to the next pet."""
        if len(self._pets) <= 1:
            return
        if self._focused_index >= 0 and self._focused_index < len(self._pets):
            self._pets[self._focused_index].set_focus(False)
        self._focused_index = (self._focused_index + 1) % len(self._pets)
        self._pets[self._focused_index].set_focus(True)
