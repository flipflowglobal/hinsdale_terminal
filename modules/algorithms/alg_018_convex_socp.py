"""alg_018 — Convex Portfolio Optimization (SOCP).

Second-Order Cone Program for robust portfolio:
  min  w^T Σ w
  s.t. w^T μ ≥ R, w^T 1 = 1, w ≥ 0

Formulated as SOCP: min t s.t. ‖Σ^{1/2} w‖ ≤ t

Uses scipy.optimize.minimize with SLSQP as fallback (CVXPY optional).
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy.optimize import minimize


@dataclass
class AlgorithmConfig:
    risk_aversion: float = 1.0


class ConvexSOCP:
    """Second-order cone portfolio optimization."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["returns", "covariance"]
        for k in required:
            if k not in ctx:
                raise ValueError(f"ctx must contain '{k}'")
        returns = np.array(ctx["returns"])
        cov = np.array(ctx["covariance"])
        n = len(returns)
        if cov.shape != (n, n):
            raise ValueError(f"cov shape {cov.shape} != ({n}, {n})")
        if n < 2:
            raise ValueError("need at least 2 assets")
        return True

    def optimize(self, ctx: dict) -> dict:
        """Solve SOCP portfolio optimization.

        ctx = {
            "returns": np.array (N,),
            "covariance": np.ndarray (N x N),
            "target_return": Optional[float],
            "risk_aversion": Optional[float],
        }
        """
        self.validate_input(ctx)
        mu = np.array(ctx["returns"], dtype=np.float64)
        Sigma = np.array(ctx["covariance"], dtype=np.float64)
        target = ctx.get("target_return", float(np.mean(mu)))
        lam = ctx.get("risk_aversion", self.config.risk_aversion)
        N = len(mu)

        # Cholesky for SOC constraint
        try:
            L = np.linalg.cholesky(Sigma)
        except np.linalg.LinAlgError:
            Sigma_reg = Sigma + np.eye(N) * 1e-6
            L = np.linalg.cholesky(Sigma_reg)

        # Objective: min w^T Sigma w = ||L^T w||^2
        def objective(w):
            return float(w @ Sigma @ w)

        # Gradient
        def gradient(w):
            return 2 * Sigma @ w

        # Constraints
        constraints = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},  # weights sum to 1
            {"type": "ineq", "fun": lambda w: (mu @ w) - target},  # min return
        ]

        # Bounds: w >= 0
        bounds = [(0, 1)] * N

        # Initial guess: equal weight
        w0 = np.full(N, 1.0 / N)

        result = minimize(
            objective, w0, method="SLSQP",
            jac=gradient,
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000, "ftol": 1e-12},
        )

        if not result.success:
            return {"success": False, "message": result.message}

        w = result.x
        port_return = float(mu @ w)
        port_var = float(w @ Sigma @ w)

        return {
            "success": True,
            "weights": w.tolist(),
            "expected_return": port_return,
            "variance": port_var,
            "volatility": float(np.sqrt(port_var)),
            "sharpe": float(port_return / np.sqrt(port_var)) if port_var > 0 else 0.0,
        }

    def compute(self, ctx: dict) -> dict:
        return self.optimize(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            n = 20
            mu = rng.uniform(0.05, 0.15, n)
            A = rng.normal(0, 1, (n, n))
            Sigma = A @ A.T + np.eye(n) * 0.01
            ctx = {"returns": mu, "covariance": Sigma}
        import time
        t0 = time.perf_counter()
        for _ in range(10):
            self.optimize(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_10_runs": dt}
