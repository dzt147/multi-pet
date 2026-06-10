"""Pet animation engine: state machine and frame advancement."""

from PySide6.QtCore import QObject, QTimer, Signal

from src.sprite_renderer import SpriteRenderer


# Standard state names
STATE_IDLE = "idle"
STATE_RUNNING_RIGHT = "running-right"
STATE_RUNNING_LEFT = "running-left"
STATE_WAVING = "waving"
STATE_JUMPING = "jumping"
STATE_FAILED = "failed"
STATE_WAITING = "waiting"
STATE_RUNNING = "running"
STATE_REVIEW = "review"

# States that should auto-return to idle after playing once
ONE_SHOT_STATES = {STATE_WAVING, STATE_JUMPING, STATE_FAILED, STATE_REVIEW}


class PetEngine(QObject):
    """Animation state machine for a single pet."""

    frame_changed = Signal(int, int)  # state_frame_index, total_frames
    state_finished = Signal(str)      # emitted when a one-shot animation completes

    def __init__(self, sprite: SpriteRenderer, animation_speed_ms: int = 100):
        super().__init__()
        self._sprite = sprite
        self._current_state = STATE_IDLE
        self._current_frame = 0
        self._animation_speed = animation_speed_ms
        self._is_one_shot = False

        self._timer = QTimer()
        self._timer.timeout.connect(self._advance_frame)
        self._timer.start(self._animation_speed)

    @property
    def current_state(self) -> str:
        return self._current_state

    @property
    def current_frame(self) -> int:
        return self._current_frame

    @property
    def animation_speed(self) -> int:
        return self._animation_speed

    @animation_speed.setter
    def animation_speed(self, ms: int):
        self._animation_speed = ms
        self._timer.setInterval(ms)

    def set_state(self, state_name: str) -> None:
        """Switch to a new animation state."""
        if self._sprite.frame_count(state_name) == 0:
            return
        if state_name == self._current_state and not self._is_one_shot:
            return  # Avoid restarting loop states

        self._current_state = state_name
        self._current_frame = 0
        self._is_one_shot = state_name in ONE_SHOT_STATES
        total = self._sprite.frame_count(state_name)
        self.frame_changed.emit(0, total)

    def get_current_pixmap(self, scale: float = 1.0) -> 'QPixmap':
        """Return the current frame as a QPixmap."""
        return self._sprite.scaled_frame(self._current_state, self._current_frame, scale)

    def current_cell_size(self, scale: float = 1.0) -> tuple[int, int]:
        """Return (width, height) of the current frame at given scale."""
        atlas = self._sprite.asset.atlas
        return (
            max(1, int(atlas.cell_width * scale)),
            max(1, int(atlas.cell_height * scale))
        )

    def stop(self) -> None:
        """Stop the animation timer."""
        self._timer.stop()

    def start(self) -> None:
        """Start/resume the animation timer."""
        self._timer.start(self._animation_speed)

    def _advance_frame(self) -> None:
        """Advance to the next frame in the current animation."""
        total = self._sprite.frame_count(self._current_state)
        if total == 0:
            return

        if self._is_one_shot:
            if self._current_frame + 1 >= total:
                # Animation finished, return to idle
                finished_state = self._current_state
                self._current_state = STATE_IDLE
                self._current_frame = 0
                self._is_one_shot = False
                idle_total = self._sprite.frame_count(STATE_IDLE)
                self.frame_changed.emit(0, idle_total)
                self.state_finished.emit(finished_state)
                return

        self._current_frame = (self._current_frame + 1) % total
        self.frame_changed.emit(self._current_frame, total)
