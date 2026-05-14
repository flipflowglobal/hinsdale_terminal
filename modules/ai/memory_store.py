"""
ai/memory_store.py
==================
Prioritized replay buffer for experience replay in RL training.
"""

from __future__ import annotations

import json
import logging
import random
from typing import Optional

logger = logging.getLogger(__name__)


class PrioritizedReplayBuffer:
    def __init__(self, db=None, capacity: int = 10000):
        self._db = db
        self._buffer: list[dict] = []
        self._capacity = capacity

    def push(self, transition: dict):
        self._buffer.append(transition)
        if len(self._buffer) > self._capacity:
            self._buffer.pop(0)

    def sample(self, batch_size: int = 32) -> list[dict]:
        if not self._buffer:
            return []
        return random.sample(self._buffer, min(batch_size, len(self._buffer)))

    def __len__(self) -> int:
        return len(self._buffer)
