"""alg_012 — GARCH(1,1) Volatility Model.

Conditional variance: σ²_t = ω + α * ε²_{t-1} + β * σ²_{t-1}

MLE via L-BFGS-B:
  LL = -½ Σ [ln(2π) + ln(σ²_t) + ε²_t / σ²_t]

Used for volatility forecasting and risk estimation.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy.optimize import minimize


@dataclass
class AlgorithmConfig:
    omega_init: float = 0.00001
    alpha_init: float = 0.1
    beta_init: float = 0.85


class GARCH:
    """GARCH(1,1) volatility model with MLE."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self._fitted = False
        self._params = None

    def validate_input(self, ctx: dict) -> bool:
        if "returns" not in ctx:
            raise ValueError("ctx must contain 'returns' list/array")
        returns = np.array(ctx["returns"])
        if len(returns) < 10:
            raise ValueError("need at least 10 returns")
        return True

    def _neg_log_likelihood(self, params, returns):
        omega, alpha, beta = params
        if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 1:
            return 1e18
        T = len(returns)
        sigma2 = np.full(T, omega / (1 - alpha - beta) if alpha + beta < 1 else omega)
        ll = 0.0
        for t in range(1, T):
            sigma2[t] = omega + alpha * returns[t - 1] ** 2 + beta * sigma2[t - 1]
            ll += -0.5 * (np.log(2 * np.pi) + np.log(sigma2[t] + 1e-16) + returns[t] ** 2 / (sigma2[t] + 1e-16))
        return -ll

    def fit(self, ctx: dict) -> dict:
        """Fit GARCH(1,1) via MLE.

        ctx = {"returns": list/array of log returns}
        """
        self.validate_input(ctx)
        returns = np.array(ctx["returns"], dtype=np.float64)
        returns = returns - np.mean(returns)

        result = minimize(
            self._neg_log_likelihood,
            x0=[self.config.omega_init, self.config.alpha_init, self.config.beta_init],
            args=(returns,),
            method="L-BFGS-B",
            bounds=[(1e-10, None), (1e-6, 0.999), (1e-6, 0.999)],
            options={"maxiter": 500, "ftol": 1e-12},
        )

        omega, alpha, beta = result.x
        self._params = {"omega": omega, "alpha": alpha, "beta": beta}
        self._fitted = True

        # Compute fitted variances
        T = len(returns)
        sigma2 = np.full(T, omega / (1 - alpha - beta))
        for t in range(1, T):
            sigma2[t] = omega + alpha * returns[t - 1] ** 2 + beta * sigma2[t - 1]

        return {
            "omega": float(omega),
            "alpha": float(alpha),
            "beta": float(beta),
            "persistence": float(alpha + beta),
            "unconditional_variance": float(omega / (1 - alpha - beta)),
            "converged": bool(result.success),
            "neg_log_lik": float(result.fun),
            "final_sigma": float(np.sqrt(sigma2[-1])),
        }

    def predict(self, ctx: dict) -> dict:
        """Predict volatility for h steps ahead.

        ctx = {"h": int, "last_return": Optional[float], "last_variance": Optional[float]}
        """
        if not self._fitted:
            raise RuntimeError("model not fitted — call fit() first")
        h = ctx.get("h", 1)
        p = self._params
        sigma2 = ctx.get("last_variance", p["omega"] / (1 - p["alpha"] - p["beta"]))
        forecasts = []
        for _ in range(h):
            sigma2 = p["omega"] + p["alpha"] * 0 + p["beta"] * sigma2
            forecasts.append(float(np.sqrt(sigma2)))
        return {"forecasts": forecasts}

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "predict":
            return self.predict(ctx)
        return self.fit(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            ctx = {"returns": rng.normal(0, 0.02, 1000).tolist()}
        import time
        t0 = time.perf_counter()
        r = self.fit(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "converged": r["converged"]}
