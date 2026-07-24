import logging

logger = logging.getLogger(__name__)

try:
    from engines.ml.ukf_engine import UKFEngine
except ImportError as e:
    logger.warning(f"engines.ml.ukf_engine import failed: {e}")

    class UKFEngine:
        def __init__(self, db=None):
            pass

        def update(self, observed_spread: float) -> tuple:
            return 0.0, 1.0

        def get_confidence(self, *args, **kwargs) -> float:
            return 0.5
