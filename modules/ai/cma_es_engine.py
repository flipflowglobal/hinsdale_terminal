import logging

logger = logging.getLogger(__name__)

try:
    from engines.ml.cma_es_engine import CMAESEngine
except ImportError as e:
    logger.warning(f"engines.ml.cma_es_engine import failed: {e}")

    class CMAESEngine:
        def __init__(self, db=None):
            pass

        def get_best_params(self) -> dict:
            return {}

        def get_confidence(self) -> float:
            return 0.5
