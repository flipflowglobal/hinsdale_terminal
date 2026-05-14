"""alg_019 — Sage-Husa Adaptive Kalman Filter.

Adaptive estimation of measurement noise covariance:
  ε_k = z_k - H x̂_k
  R̂_k = (1 - d_k) R̂_{k-1} + d_k [ε_k ε_k^T - H P_k H^T]

With fading memory: d_k = (1 - b) / (1 - b^k), b ∈ [0.95, 0.99]

Used when measurement noise characteristics are unknown or time-varying.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    state_dim: int = 4
    obs_dim: int = 2
    b: float = 0.97
    R_init: float = 1.0


class SageHusaKalman:
    """Sage-Husa adaptive Kalman filter."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        D = self.config.state_dim
        M = self.config.obs_dim

        self.x = np.zeros(D)
        self.P = np.eye(D)
        self.Q = np.eye(D) * 0.01
        self.R = np.eye(M) * self.config.R_init
        self.step = 0

    def validate_input(self, ctx: dict) -> bool:
        mode = ctx.get("mode", "update")
        if mode == "predict":
            if "F" not in ctx:
                raise ValueError("ctx must contain 'F' for predict mode")
        else:
            if "observation" not in ctx or "H" not in ctx:
                raise ValueError("ctx must contain 'observation' and 'H' for update mode")
        return True

    def predict(self, ctx: dict) -> dict:
        """Predict step.

        ctx = {"F": np.ndarray (state transition), "Q": Optional[np.ndarray]}
        """
        F = np.array(ctx["F"], dtype=np.float64)
        Q = np.array(ctx.get("Q", self.Q), dtype=np.float64)

        self.x = F @ self.x
        self.P = F @ self.P @ F.T + Q

        return {"mean": self.x.tolist(), "cov": self.P.tolist()}

    def update(self, ctx: dict) -> dict:
        """Update step with Sage-Husa adaptive noise estimation.

        ctx = {
            "observation": np.array,
            "H": np.ndarray (measurement matrix),
            "R": Optional[np.ndarray],
        }
        """
        self.validate_input(ctx)
        z = np.array(ctx["observation"], dtype=np.float64)
        H = np.array(ctx["H"], dtype=np.float64)

        # Innovation
        innov = z - H @ self.x
        S = H @ self.P @ H.T + self.R

        # Kalman gain
        K = self.P @ H.T @ np.linalg.inv(S)

        # Update state
        self.x = self.x + K @ innov
        self.P = (np.eye(self.config.state_dim) - K @ H) @ self.P

        # Sage-Husa adaptive R update
        self.step += 1
        d = (1 - self.config.b) / (1 - self.config.b ** self.step)
        innov_outer = np.outer(innov, innov)
        residual = H @ self.P @ H.T
        self.R = (1 - d) * self.R + d * (innov_outer - residual)
        self.R = (self.R + self.R.T) / 2  # enforce symmetry
        self.R = np.clip(self.R, 1e-8, None)  # keep positive definite

        return {
            "mean": self.x.tolist(),
            "cov": self.P.tolist(),
            "innovation": innov.tolist(),
            "R_estimated": self.R.tolist(),
            "d": d,
        }

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "predict":
            return self.predict(ctx)
        return self.update(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            D, M = 4, 2
            F = np.eye(D)
            H = np.zeros((M, D))
            H[0, 0] = 1.0
            H[1, 2] = 1.0
            rng = np.random.default_rng(42)
            true_R = np.eye(M) * 2.0
            ctx = {"F": F, "H": H, "Q": np.eye(D) * 0.01}
        import time
        t0 = time.perf_counter()
        for i in range(100):
            self.predict({"F": ctx["F"], "Q": ctx["Q"]})
            z = rng.multivariate_normal(np.zeros(M), true_R) if i < 100 else np.zeros(M)
            self.update({"observation": z, "H": ctx["H"]})
        dt = time.perf_counter() - t0
        return {"time_s_100_steps": dt}
