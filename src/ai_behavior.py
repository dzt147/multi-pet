"""AI behavior: automatic random movement and actions when idle."""

import random
from PySide6.QtCore import QObject, QTimer, Qt

from src.pet_engine import (
    PetEngine,
    STATE_IDLE, STATE_RUNNING_RIGHT, STATE_RUNNING_LEFT,
    STATE_WAVING, STATE_JUMPING,
)


class AIBehavior(QObject):
    """Drives autonomous pet behavior via timers."""

    # Possible AI states
    AI_IDLE = "ai_idle"
    AI_WALKING_RIGHT = "ai_walking_right"
    AI_WALKING_LEFT = "ai_walking_left"
    AI_ACTION = "ai_action"

    def __init__(
        self,
        engine: PetEngine,
        walk_speed: int = 5,
        enabled: bool = True,
    ):
        super().__init__()
        self._engine = engine
        self._walk_speed = walk_speed
        self._enabled = enabled
        self._ai_state = self.AI_IDLE

        # Decision timer: makes a new decision every 2-5 seconds
        self._decision_timer = QTimer()
        self._decision_timer.timeout.connect(self._make_decision)

        # Walk timer: moves the pet step by step
        self._walk_timer = QTimer()
        self._walk_timer.timeout.connect(self._walk_step)

        if enabled:
            self._schedule_next_decision()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value
        if value:
            self._schedule_next_decision()
        else:
            self._decision_timer.stop()
            self._walk_timer.stop()
            self._engine.set_state(STATE_IDLE)

    # Callbacks the host (PetWindow) must wire up
    on_move_request: callable = lambda dx, dy: None

    def _schedule_next_decision(self):
        """Schedule the next behavior decision."""
        if not self._enabled:
            return
        delay = random.randint(2000, 5000)
        self._decision_timer.start(delay)

    def _make_decision(self):
        """Decide what to do next."""
        self._decision_timer.stop()

        roll = random.random()
        if roll < 0.5:
            # Walk
            direction = random.choice([self.AI_WALKING_RIGHT, self.AI_WALKING_LEFT])
            self._start_walking(direction)
        elif roll < 0.8:
            # Idle pause
            self._ai_state = self.AI_IDLE
            self._engine.set_state(STATE_IDLE)
            self._schedule_next_decision()
        else:
            # Random action (one-shot, auto-returns to idle)
            self._ai_state = self.AI_ACTION
            action = random.choice([STATE_WAVING, STATE_JUMPING])
            self._engine.set_state(action)
            # Use SingleShotConnection so it only fires once
            self._engine.state_finished.connect(
                self._on_action_done,
                Qt.ConnectionType.SingleShotConnection,
            )

    def _start_walking(self, direction: str):
        """Begin walking in a direction for a random duration."""
        self._ai_state = direction
        if direction == self.AI_WALKING_RIGHT:
            self._engine.set_state(STATE_RUNNING_RIGHT)
        else:
            self._engine.set_state(STATE_RUNNING_LEFT)

        # Walk for a random number of steps, then stop
        self._walk_steps_remaining = random.randint(10, 40)
        self._walk_timer.start(16)  # ~60 fps smooth movement

    def _walk_step(self):
        """Move the pet one step in the current walk direction."""
        dx = self._walk_speed if self._ai_state == self.AI_WALKING_RIGHT else -self._walk_speed
        self.on_move_request(dx, 0)

        self._walk_steps_remaining -= 1
        if self._walk_steps_remaining <= 0:
            self._walk_timer.stop()
            self._engine.set_state(STATE_IDLE)
            self._ai_state = self.AI_IDLE
            self._schedule_next_decision()

    def _on_action_done(self, state_name: str):
        """Called when a one-shot action animation completes."""
        self._ai_state = self.AI_IDLE
        self._schedule_next_decision()

    def stop(self):
        """Stop all AI timers."""
        self._decision_timer.stop()
        self._walk_timer.stop()
