import logging

logger = logging.getLogger(__name__)

try:
    from engines.mempool_watcher import MempoolWatcher
except ImportError as e:
    logger.warning(f"engines.mempool_watcher import failed: {e}")

    class MempoolWatcher:
        def __init__(self, w3_manager=None, config=None):
            self._running = False

        def start(self):
            self._running = True

        def stop(self):
            self._running = False

        def pool_is_threatened(self, pool: str) -> bool:
            return False
