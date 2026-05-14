"""alg_011 — Markowitz Mean-CVaR Portfolio Optimization.

Minimizes Conditional Value-at-Risk (CVaR) at level α:
  CVaR_α = min_{β, w} β + (1/(α·T)) Σ_t max(0, -w^T r_t - β)

Subject to w^T μ ≥ R, Σ w_i = 1, w_i ≥ 0.

Solved via linear programming on scenario returns.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy.optimize import linprog


@dataclass
class AlgorithmConfig:
    alpha: float = 0.05
    target_return: Optional[float] = None


class MarkowitzCVaR:
    """Mean-CVaR portfolio optimization via LP."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        if "returns" not in ctx:
            raise ValueError("ctx must contain 'returns' matrix (T x N)")
        returns = np.array(ctx["returns"])
        if returns.ndim != 2:
            raise ValueError("returns must be 2D (T x N)")
        if returns.shape[0] < 2 or returns.shape[1] < 2:
            raise ValueError("returns needs T>=2, N>=2")
        return True

    def optimize(self, ctx: dict) -> dict:
        """Minimize CVaR via LP.

        ctx = {"returns": np.ndarray (T x N), "target_return": Optional[float]}
        """
        self.validate_input(ctx)
        R = np.array(ctx["returns"], dtype=np.float64)
        T, N = R.shape
        alpha = self.config.alpha
        target = ctx.get("target_return", self.config.target_return)

        if target is None:
            target = float(np.mean(R) * 1.5)  # auto target

        # Variables: [w_1..w_N, β, z_1..z_T]
        # Minimize β + (1/(αT)) Σ z_t
        c = np.zeros(N + 1 + T)
        c[N] = 1.0  # β coefficient
        c[N + 1:] = 1.0 / (alpha * T)  # z_t coefficients

        # Constraints:
        # 1. z_t ≥ 0
        bounds = [(0, 1)] * N + [(None, None)] + [(0, None)] * T

        # 2. z_t + w^T r_t + β ≥ 0  →  -r_t^T w - z_t - β ≤ 0
        A_ub = []
        b_ub = []
        for t in range(T):
            row = np.zeros(N + 1 + T)
            row[:N] = -R[t]
            row[N] = -1.0  # -β
            row[N + 1 + t] = -1.0  # -z_t
            A_ub.append(row)
            b_ub.append(0.0)

        # 3. w^T μ ≥ target  →  -w^T μ ≤ -target
        mu = np.mean(R, axis=0)
        row = np.zeros(N + 1 + T)
        row[:N] = -mu
        A_ub.append(row)
        b_ub.append(-target)

        # 4. Σ w_i = 1
        A_eq = [np.zeros(N + 1 + T)]
        A_eq[0][:N] = 1.0
        b_eq = [1.0]

        result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")

        if not result.success:
            return {"success": False, "message": result.message, "weights": None}

        w = result.x[:N]
        portfolio_return = float(mu @ w)
        portfolio_vol = float(np.sqrt(w @ np.cov(R.T) @ w))

        # Compute CVaR
        portfolio_returns = R @ w
        VaR = float(np.percentile(portfolio_returns, alpha * 100))
        CVaR_val = float(np.mean(portfolio_returns[portfolio_returns <= VaR]))

        return {
            "success": True,
            "weights": w.tolist(),
            "expected_return": portfolio_return,
            "volatility": portfolio_vol,
            "sharpe": float(portfolio_return / portfolio_vol) if portfolio_vol > 0 else 0.0,
            "VaR_95": VaR,
            "CVaR_95": CVaR_val,
        }

    def compute(self, ctx: dict) -> dict:
        return self.optimize(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            ctx = {"returns": rng.normal(0.001, 0.02, (252, 10))}
        import time
        t0 = time.perf_counter()
        r = self.optimize(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "success": r["success"]}
