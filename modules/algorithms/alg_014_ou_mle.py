"""alg_014 — Ornstein-Uhlenbeck MLE (Mean Reversion).

dx = θ(μ - x)dt + σdW

Discrete OLS form: X_{t+1} = α + β X_t + ε
  β = e^{-θΔt}
  α = μ(1 - e^{-θΔt})
  σ̂ = std(ε) / √(Δt)

Mean reversion time: τ = -1/θ * ln(0.5) = ln(2) / θ

Used to model mean-reverting spreads in pairs trading.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    dt: float = 1.0 / 365.0


class OUMLE:
    """Ornstein-Uhlenbeck process MLE via OLS."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self._params = None

    def validate_input(self, ctx: dict) -> bool:
        if "prices" not in ctx:
            raise ValueError("ctx must contain 'prices' list/array")
        prices = np.array(ctx["prices"])
        if len(prices) < 5:
            raise ValueError("need at least 5 prices")
        if np.any(prices <= 0):
            raise ValueError("prices must be positive")
        return True

    def fit(self, ctx: dict) -> dict:
        """Estimate OU parameters via OLS.

        ctx = {"prices": list/array, "dt": Optional[float]}
        """
        self.validate_input(ctx)
        X = np.array(ctx["prices"], dtype=np.float64)
        dt = ctx.get("dt", self.config.dt)

        # OLS: X_{t+1} = α + β X_t + ε
        X_t = X[:-1]
        X_t1 = X[1:]
        n = len(X_t)

        # [β, α] = (Z^T Z)^{-1} Z^T y
        Z = np.column_stack([X_t, np.ones(n)])
        theta = np.linalg.lstsq(Z, X_t1, rcond=None)[0]
        beta, alpha = theta

        residuals = X_t1 - (alpha + beta * X_t)
        sigma_eps = np.std(residuals, ddof=2)

        # OU parameters
        theta_ou = -np.log(beta) / dt if beta > 0 else 1.0
        mu = alpha / (1 - beta) if abs(1 - beta) > 1e-12 else np.mean(X)
        sigma = sigma_eps * np.sqrt(-2 * np.log(beta) / (dt * (1 - beta ** 2))) if beta > 0 and beta < 1 else sigma_eps / np.sqrt(dt)

        # Half-life of mean reversion
        half_life = np.log(2) / theta_ou if theta_ou > 0 else float("inf")

        self._params = {"theta": theta_ou, "mu": mu, "sigma": sigma, "beta": beta, "alpha": alpha}

        return {
            "theta": float(theta_ou),
            "mu": float(mu),
            "sigma": float(sigma),
            "half_life": float(half_life),
            "beta": float(beta),
            "alpha": float(alpha),
            "r_squared": float(1 - np.var(residuals) / np.var(X_t1)),
            "n_obs": n,
        }

    def mean_reversion_time(self, ctx: dict) -> dict:
        """Time to revert given percentage from mean.

        ctx = {"current_price": float, "pct_of_deviation": float (e.g. 0.5 for 50%)}
        """
        if self._params is None:
            raise RuntimeError("model not fitted — call fit() first")
        price = ctx["current_price"]
        pct = ctx.get("pct_of_deviation", 0.5)
        theta = self._params["theta"]
        mu = self._params["mu"]
        if theta <= 0:
            return {"time_to_revert": float("inf")}
        deviation = abs(price - mu)
        target = deviation * pct
        t = -np.log(target / (deviation + 1e-16)) / theta
        return {"time_to_revert_years": float(max(t, 0.0)), "theta": float(theta), "half_life": float(np.log(2) / theta)}

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "reversion_time":
            return self.mean_reversion_time(ctx)
        return self.fit(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            theta, mu, sigma, dt = 10.0, 100.0, 2.0, 1.0 / 365
            X = [mu]
            for _ in range(500):
                dX = theta * (mu - X[-1]) * dt + sigma * np.sqrt(dt) * float(rng.normal(0, 1))
                X.append(X[-1] + dX)
            ctx = {"prices": X}
        import time
        t0 = time.perf_counter()
        r = self.fit(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "theta": r["theta"], "half_life": r["half_life"]}
