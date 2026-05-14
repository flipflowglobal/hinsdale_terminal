"""alg_005 — Unscented Kalman Filter (UKF).

Sigma-point filter for non-linear state estimation:
  χ = [μ, μ + √((n+λ)P), μ - √((n+λ)P)]
  Y = g(χ)  (propagate sigma points through non-linear function)
  μ' = Σ w_m_i * Y_i
  P' = Σ w_c_i * (Y_i - μ')(Y_i - μ')^T + Q

No Jacobians required — works for any non-linear system.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    alpha: float = 1.0
    beta: float = 2.0
    kappa: float = 0.0


class UnscentedKalmanFilter:
    """Unscented Kalman Filter for non-linear state estimation."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["mean", "cov", "process_noise", "measurement_noise", "measurement_fn"]
        for key in required:
            if key not in ctx:
                raise ValueError(f"ctx must contain '{key}'")
        return True

    def _sigma_points(self, mu, P):
        n = len(mu)
        lam = self.config.alpha ** 2 * (n + self.config.kappa) - n
        sqrt = np.linalg.cholesky((n + lam) * P)
        chi = np.zeros((2 * n + 1, n))
        chi[0] = mu
        for i in range(n):
            chi[i + 1] = mu + sqrt[i]
            chi[n + i + 1] = mu - sqrt[i]
        return chi, lam

    def _weights(self, n, lam):
        w_m = np.full(2 * n + 1, 1.0 / (2 * (n + lam)))
        w_c = np.full(2 * n + 1, 1.0 / (2 * (n + lam)))
        w_m[0] = lam / (n + lam)
        w_c[0] = lam / (n + lam) + (1 - self.config.alpha ** 2 + self.config.beta)
        return w_m, w_c

    def predict(self, ctx: dict) -> dict:
        """UKF predict step.

        ctx = {
            "mean": np.array,
            "cov": np.ndarray,
            "process_noise": np.ndarray (Q),
            "process_fn": callable(x) -> x_pred,
        }
        """
        self.validate_input(ctx)
        mu = np.array(ctx["mean"], dtype=np.float64)
        P = np.array(ctx["cov"], dtype=np.float64)
        Q = np.array(ctx["process_noise"], dtype=np.float64)
        f = ctx.get("process_fn", lambda x: x)

        n = len(mu)
        chi, lam = self._sigma_points(mu, P)
        w_m, w_c = self._weights(n, lam)

        # Propagate sigma points
        chi_pred = np.array([f(c) for c in chi])

        mu_pred = chi_pred.T @ w_m
        P_pred = Q.copy()
        for i in range(2 * n + 1):
            diff = chi_pred[i] - mu_pred
            P_pred += w_c[i] * np.outer(diff, diff)

        return {"mean": mu_pred, "cov": P_pred, "sigma_points": chi_pred}

    def update(self, ctx: dict) -> dict:
        """UKF update step.

        ctx = {
            "mean": np.array (predicted mean),
            "cov": np.ndarray (predicted cov),
            "measurement_noise": np.ndarray (R),
            "measurement_fn": callable(x) -> z_pred,
            "observation": np.array (z),
        }
        """
        self.validate_input(ctx)
        mu = np.array(ctx["mean"], dtype=np.float64)
        P = np.array(ctx["cov"], dtype=np.float64)
        R = np.array(ctx["measurement_noise"], dtype=np.float64)
        h = ctx["measurement_fn"]
        z = np.array(ctx["observation"], dtype=np.float64)

        n = len(mu)
        chi, lam = self._sigma_points(mu, P)
        w_m, w_c = self._weights(n, lam)

        # Propagate through measurement function
        Z = np.array([h(c) for c in chi])
        m = len(z)

        z_pred = Z.T @ w_m
        S = R.copy()
        cross = np.zeros((n, m))
        for i in range(2 * n + 1):
            dz = Z[i] - z_pred
            S += w_c[i] * np.outer(dz, dz)
            dx = chi[i] - mu
            cross += w_c[i] * np.outer(dx, dz)

        K = cross @ np.linalg.inv(S)
        mu_post = mu + K @ (z - z_pred)
        P_post = P - K @ S @ K.T

        return {"mean": mu_post, "cov": P_post, "innovation": z - z_pred}

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "update":
            return self.update(ctx)
        return self.predict(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            n = 5
            ctx = {
                "mean": np.zeros(n), "cov": np.eye(n),
                "process_noise": np.eye(n) * 0.01,
                "measurement_noise": np.eye(n) * 0.1,
                "measurement_fn": lambda x: x,
                "process_fn": lambda x: x,
            }
        import time
        t0 = time.perf_counter()
        for _ in range(100):
            self.predict(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_100_preds": dt}
