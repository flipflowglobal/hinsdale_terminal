"""
ai/composite_brain.py
======================
Ensemble decision engine combining PPO, Thompson, UKF, and CMA-ES scores
into a single composite decision via weighted ensemble averaging.
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class CompositeBrain:
    def __init__(self, ppo, thompson, ukf, cma_es, replay, db=None):
        self._ppo = ppo
        self._thompson = thompson
        self._ukf = ukf
        self._cma_es = cma_es
        self._replay = replay
        self._db = db

    def decide(self, score: dict) -> dict:
        ppo_score = 0.5
        thompson_score = 0.5
        ukf_score = 0.5
        cma_score = 0.5
        try:
            ppo_score = self._ppo.get_confidence()
        except Exception:
            pass
        try:
            thompson_score = self._thompson.get_confidence()
        except Exception:
            pass
        try:
            ukf_score = self._ukf.get_confidence()
        except Exception:
            pass
        try:
            cma_score = self._cma_es.get_confidence()
        except Exception:
            pass
        composite = (ppo_score + thompson_score + ukf_score + cma_score) / 4.0
        viable = score.get("viable", False)
        expected = score.get("expected_profit_usd", 0)
        prob = score.get("profit_probability", 0)

        # Detect stub mode: all engines returning exactly 0.5 (fallback defaults)
        all_default = all(
            abs(s - 0.5) < 0.01
            for s in (ppo_score, thompson_score, ukf_score, cma_score)
        )
        if all_default and composite <= 0.6:
            stub_mode = True
            logger.warning("All engines returning default 0.5 — stub mode detected, using score-only heuristic")
            execute = viable and expected > 0 and prob > 0.3
            reasoning = (
                f"stub_mode composite={composite:.2f} viable={viable} "
                f"profit=${expected:.2f} prob={prob:.2f}"
            )
        else:
            stub_mode = False
            execute = composite > 0.6 and viable
            reasoning = f"composite={composite:.2f} viable={viable} profit=${expected:.2f}"

        return {
            "engine_scores": {
                "ppo": ppo_score, "thompson": thompson_score,
                "ukf": ukf_score, "cma_es": cma_score,
            },
            "composite_score": composite,
            "execute": execute,
            "stub_mode": stub_mode,
            "recommended_loan_usd": expected * 2,
            "reasoning": reasoning,
        }
