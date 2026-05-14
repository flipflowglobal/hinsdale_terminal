import logging

logger = logging.getLogger(__name__)

try:
    from engines.ml.ppo_engine import PPOEngine
except ImportError as e:
    logger.warning(f"engines.ml.ppo_engine import failed: {e}")

    class PPOEngine:
        def __init__(self, db=None):
            pass

        def select_action(self, state) -> tuple:
            return 0, 0.0

        def add_transition(self, *args, **kwargs):
            pass

        def get_confidence(self, *args, **kwargs) -> float:
            return 0.5
