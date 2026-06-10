"""Sprite renderer: slice spritesheet into frames and cache them."""

import os
from PySide6.QtGui import QPixmap
from PySide6.QtCore import QRect

from src.asset_loader import PetAsset, PetState


class SpriteRenderer:
    """Loads a spritesheet and provides frame access by state name."""

    def __init__(self, asset: PetAsset):
        self._asset = asset
        self._frames: dict[str, list[QPixmap]] = {}
        self._base_pixmap: QPixmap | None = None
        self._load()

    @property
    def asset(self) -> PetAsset:
        return self._asset

    @property
    def states(self) -> list[PetState]:
        return self._asset.states

    def _load(self) -> None:
        """Load spritesheet and slice into frames."""
        image_path = os.path.join(self._asset.path, self._asset.image_name)
        self._base_pixmap = QPixmap(image_path)
        if self._base_pixmap.isNull():
            raise RuntimeError(f"Failed to load spritesheet: {image_path}")

        atlas = self._asset.atlas
        for state in self._asset.states:
            frames = []
            for col in range(state.frames):
                x = col * atlas.cell_width
                y = state.row * atlas.cell_height
                # Clamp to atlas bounds
                if x + atlas.cell_width > atlas.width:
                    break
                frame = self._base_pixmap.copy(QRect(x, y, atlas.cell_width, atlas.cell_height))
                frames.append(frame)
            self._frames[state.name] = frames

    def get_frames(self, state_name: str) -> list[QPixmap]:
        """Return the list of frames for a given state."""
        return self._frames.get(state_name, [])

    def get_frame(self, state_name: str, index: int) -> QPixmap:
        """Return a single frame by state name and index (with wrapping)."""
        frames = self._frames.get(state_name, [])
        if not frames:
            return QPixmap()
        return frames[index % len(frames)]

    def frame_count(self, state_name: str) -> int:
        """Return number of frames for a state."""
        return len(self._frames.get(state_name, []))

    def scaled_frame(self, state_name: str, index: int, scale: float) -> QPixmap:
        """Return a scaled version of a frame."""
        frame = self.get_frame(state_name, index)
        if frame.isNull():
            return frame
        new_w = max(1, int(frame.width() * scale))
        new_h = max(1, int(frame.height() * scale))
        return frame.scaled(new_w, new_h)
