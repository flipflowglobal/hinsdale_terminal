"""alg_010 — Kelly Criterion Position Sizing.

Optimal fraction of capital to bet:
  f* = (p * b - q) / b

Where:
  p = probability of winning
  q = 1 - p = probability of losing
  b = net odds received on bet (payout ratio)

Fractional Kelly: f_frac = α * f* for α ∈ [0.1, 0.25] (conservative).
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    fractional_kelly: float = 0.25
    max_fraction: float = 0.5
    min_fraction: float = 0.01


class KellyCriterion:
    """Kelly Criterion for optimal position sizing."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["win_prob", "odds"]
        for k in required:
            if k not in ctx:
                raise ValueError(f"ctx must contain '{k}'")
        p = ctx["win_prob"]
        b = ctx["odds"]
        if not 0 < p < 1:
            raise ValueError(f"win_prob must be in (0, 1), got {p}")
        if b <= 0:
            raise ValueError(f"odds must be positive, got {b}")
        return True

    def compute_fraction(self, ctx: dict) -> dict:
        """Compute optimal Kelly fraction.

        ctx = {"win_prob": float (p), "odds": float (b)}
        """
        self.validate_input(ctx)
        p = float(ctx["win_prob"])
        b = float(ctx["odds"])
        q = 1.0 - p

        # Full Kelly
        f_star = (p * b - q) / b

        # Fractional Kelly
        f_frac = self.config.fractional_kelly * f_star

        # Clip to bounds
        f_frac = max(self.config.min_fraction, min(f_frac, self.config.max_fraction))

        # Growth rate
        if f_star > 0:
            g = p * np.log(1 + b * f_frac) + q * np.log(1 - f_frac)
        else:
            g = 0.0

        return {
            "full_kelly_fraction": float(f_star),
            "fractional_kelly_fraction": float(f_frac),
            "growth_rate": float(g),
            "is_favorable": bool(f_star > 0),
        }

    def compute_portfolio(self, ctx: dict) -> dict:
        """Compute Kelly-optimal allocations across multiple assets.

        ctx = {"assets": [{"win_prob": p, "odds": b}, ...]}
        """
        assets = ctx["assets"]
        fractions = []
        for asset in assets:
            f = self.compute_fraction(asset)
            fractions.append(f["fractional_kelly_fraction"])

        total = sum(fractions)
        if total > 1.0:
            fractions = [f / total for f in fractions]

        return {
            "allocations": fractions,
            "total_allocated": sum(fractions),
            "cash_reserve": 1.0 - sum(fractions),
        }

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "portfolio":
            return self.compute_portfolio(ctx)
        return self.compute_fraction(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            ctx = {"win_prob": 0.6, "odds": 2.0}
        import time
        t0 = time.perf_counter()
        for _ in range(10000):
            self.compute_fraction(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_10000_calls": dt}
