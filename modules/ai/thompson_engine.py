import logging

logger = logging.getLogger(__name__)

try:
    from engines.ml.thompson_engine import ThompsonEngine
except ImportError as e:
    logger.warning(f"engines.ml.thompson_engine import failed: {e}")

    class ThompsonEngine:
        def __init__(self, db=None):
            pass

        def sample_expected_reward(self, *args, **kwargs) -> float:
            return 0.0

        def get_confidence(self, *args, **kwargs) -> float:
            return 0.5

        def update(self, *args, **kwargs):
            pass
