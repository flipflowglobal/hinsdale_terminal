import logging
from typing import Optional

logger = logging.getLogger(__name__)


class PoolRegistry:
    def __init__(self, w3_manager=None, multicall=None, config=None):
        self._w3 = w3_manager
        self._mc = multicall
        self._config = config
        self._pools: dict = {}

    def get_pools(self) -> dict:
        return self._pools

    def refresh(self):
        pass
