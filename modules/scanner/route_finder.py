import logging

logger = logging.getLogger(__name__)

try:
    from engines.route_finder import RouteFinder
except ImportError as e:
    logger.warning(f"engines.route_finder import failed: {e}")

    class RouteFinder:
        def __init__(self, config=None):
            self._config = config

        def find_arbitrage_cycles(self, start_token: str = "", max_hops: int = 4, quote_map: dict = None) -> list:
            return []
