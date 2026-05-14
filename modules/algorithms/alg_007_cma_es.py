"""alg_007 — CMA-ES (Covariance Matrix Adaptation Evolution Strategy).

Samples from N(m, σ²C), ranks by fitness, updates distribution:
  m ← Σ w_i x_i  (weighted recombo)
  C ← (1-cov) C + cov * (rank-μ + rank-one update)
  σ ← σ * exp(c_σ/d_σ * (‖p_σ‖/E‖N(0,I)‖ - 1))
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Callable


@dataclass
class AlgorithmConfig:
    pop_size: Optional[int] = None
    max_gen: int = 100
    tol: float = 1e-10
    patience: int = 30


class CMAES:
    """Covariance Matrix Adaptation Evolution Strategy."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self.rng = np.random.default_rng()

    def validate_input(self, ctx: dict) -> bool:
        if "objective" not in ctx:
            raise ValueError("ctx must contain 'objective' callable")
        if "x0" not in ctx:
            raise ValueError("ctx must contain 'x0' initial point")
        if "sigma0" not in ctx:
            raise ValueError("ctx must contain 'sigma0' initial step size")
        return True

    def optimize(self, ctx: dict) -> dict:
        """CMA-ES optimization.

        ctx = {"objective": callable, "x0": list/array, "sigma0": float, "bounds": Optional[list]}
        """
        self.validate_input(ctx)
        f = ctx["objective"]
        x0 = np.array(ctx["x0"], dtype=np.float64)
        sigma0 = float(ctx["sigma0"])
        bounds = ctx.get("bounds", None)
        D = len(x0)

        if self.config.pop_size:
            lam = self.config.pop_size
        else:
            lam = int(4 + 3 * np.log(D))

        # Strategy params
        mu = lam // 2
        weights = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
        weights /= weights.sum()
        mueff = 1.0 / np.sum(weights ** 2)

        cc = (4 + mueff / D) / (D + 4 + 2 * mueff / D)
        cs = (mueff + 2) / (D + mueff + 5)
        c1 = 2 / ((D + 1.3) ** 2 + mueff)
        cmu = min(1 - c1, 2 * (mueff - 2 + 1 / mueff) / ((D + 2) ** 2 + mueff))
        damps = 1 + 2 * max(0, np.sqrt((mueff - 1) / (D + 1)) - 1) + cs

        m = x0.copy()
        sigma = sigma0
        C = np.eye(D)
        pc = np.zeros(D)
        ps = np.zeros(D)
        chiN = np.sqrt(D) * (1 - 1 / (4 * D) + 1 / (21 * D ** 2))

        best_f = float("inf")
        best_x = m.copy()
        no_improve = 0

        for gen in range(self.config.max_gen):
            # Sampling
            A = np.linalg.cholesky(C)
            Z = self.rng.normal(0, 1, (lam, D))
            X = m + sigma * (Z @ A.T)

            if bounds:
                lo = np.array([b[0] for b in bounds])
                hi = np.array([b[1] for b in bounds])
                X = np.clip(X, lo, hi)

            # Evaluation
            F = np.array([f(x) for x in X])
            idx = np.argsort(F)

            if F[idx[0]] < best_f:
                best_f = F[idx[0]]
                best_x = X[idx[0]].copy()
                no_improve = 0
            else:
                no_improve += 1

            if no_improve >= self.config.patience:
                break

            # Selection & recombo
            x_old = m.copy()
            m = np.sum(weights[:, None] * X[idx[:mu]], axis=0)

            # Cumulation
            dx = (m - x_old) / sigma
            pc = (1 - cc) * pc + np.sqrt(cc * (2 - cc) * mueff) * dx
            dx_invC = np.linalg.solve(C, dx)
            ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * mueff) * A @ dx_invC

            # Covariance update
            rank_one = c1 * np.outer(pc, pc)
            rank_mu = cmu * np.sum(
                [weights[i] * np.outer(X[idx[i]] - x_old, X[idx[i]] - x_old) for i in range(mu)],
                axis=0
            ) / (sigma ** 2)
            C = (1 - c1 - cmu) * C + rank_one + rank_mu
            C = (C + C.T) / 2  # enforce symmetry

            # Step size control
            sigma *= np.exp((cs / damps) * (np.linalg.norm(ps) / chiN - 1))

        return {
            "best_x": best_x.tolist(),
            "best_fitness": float(best_f),
            "generations": gen + 1,
            "sigma_final": float(sigma),
        }

    def compute(self, ctx: dict) -> dict:
        return self.optimize(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            def sphere(x):
                return float(np.sum(x ** 2))
            ctx = {"objective": sphere, "x0": [1.0] * 5, "sigma0": 0.5}
        import time
        t0 = time.perf_counter()
        r = self.optimize(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "best_f": r["best_fitness"], "gen": r["generations"]}
