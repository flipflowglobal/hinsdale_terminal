"""alg_017 — Monte Carlo with Antithetic Variates.

Variance reduction via antithetic pairs:
  Ŷ = (Y(ε) + Y(-ε)) / 2
  Var(Ŷ) = (Var(Y) + Cov(Y(ε), Y(-ε))) / n

For negatively correlated pairs, Cov < 0 → Var(Ŷ) < Var(Y)/n.

Used for efficient option pricing with reduced variance.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    n_paths: int = 10000


class MCAntithetic:
    """Monte Carlo with antithetic variates for option pricing."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["S0", "K", "r", "sigma", "T"]
        for k in required:
            if k not in ctx:
                raise ValueError(f"ctx must contain '{k}'")
        return True

    def price(self, ctx: dict) -> dict:
        """Price European option with antithetic MC.

        ctx = {
            "S0": float, "K": float, "r": float,
            "sigma": float, "T": float, "is_call": bool,
            "n_paths": Optional[int]
        }
        """
        self.validate_input(ctx)
        S0 = float(ctx["S0"])
        K = float(ctx["K"])
        r = float(ctx["r"])
        sigma = float(ctx["sigma"])
        T = float(ctx["T"])
        is_call = ctx.get("is_call", True)
        n = ctx.get("n_paths", self.config.n_paths)

        rng = np.random.default_rng()
        n_half = n // 2

        # Generate antithetic normal samples
        Z = rng.normal(0, 1, n_half)

        # GBM paths: S_T = S0 * exp((r - 0.5*σ²)T + σ√T * Z)
        drift = (r - 0.5 * sigma ** 2) * T
        diffusion = sigma * np.sqrt(T)

        ST_plus = S0 * np.exp(drift + diffusion * Z)
        ST_minus = S0 * np.exp(drift - diffusion * Z)

        # Payoffs
        if is_call:
            payoffs_plus = np.maximum(ST_plus - K, 0)
            payoffs_minus = np.maximum(ST_minus - K, 0)
        else:
            payoffs_plus = np.maximum(K - ST_plus, 0)
            payoffs_minus = np.maximum(K - ST_minus, 0)

        # Discounted average payoff
        discount = np.exp(-r * T)

        # Standard MC
        std_payoffs = np.concatenate([payoffs_plus, payoffs_minus])
        std_price = discount * float(np.mean(std_payoffs))
        std_se = discount * float(np.std(std_payoffs, ddof=1) / np.sqrt(2 * n_half))

        # Antithetic MC
        antithetic_payoffs = (payoffs_plus + payoffs_minus) / 2.0
        antithetic_price = discount * float(np.mean(antithetic_payoffs))
        antithetic_se = discount * float(np.std(antithetic_payoffs, ddof=1) / np.sqrt(n_half))

        # Variance reduction ratio
        var_std = float(np.var(std_payoffs, ddof=1))
        var_anti = float(np.var(antithetic_payoffs, ddof=1))
        var_reduction = var_std / var_anti if var_anti > 0 else 1.0

        return {
            "standard_mc_price": std_price,
            "standard_mc_se": std_se,
            "antithetic_price": antithetic_price,
            "antithetic_se": antithetic_se,
            "variance_reduction_ratio": var_reduction,
            "n_paths": 2 * n_half,
        }

    def compute(self, ctx: dict) -> dict:
        return self.price(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            ctx = {"S0": 100, "K": 105, "r": 0.05, "sigma": 0.2, "T": 1.0, "is_call": True, "n_paths": 5000}
        import time
        t0 = time.perf_counter()
        for _ in range(10):
            self.price(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_10_runs": dt}
