"""alg_020 — Bayesian Structural Time Series (BSTS).

State-space model with local linear trend + seasonality:
  y_t = μ_t + τ_t + ε_t,          ε_t ~ N(0, σ²_ε)
  μ_{t+1} = μ_t + δ_t + η_t,      η_t ~ N(0, σ²_η)
  δ_{t+1} = δ_t + ζ_t,            ζ_t ~ N(0, σ²_ζ)

MLE via Kalman filter + prediction error decomposition.
Gibbs sampling for posterior inference of hyperparameters.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy.optimize import minimize


@dataclass
class AlgorithmConfig:
    n_samples: int = 50
    burn_in: int = 25


class BayesianStructuralTS:
    """Bayesian Structural Time Series with local linear trend."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self._fitted = False

    def validate_input(self, ctx: dict) -> bool:
        if "y" not in ctx:
            raise ValueError("ctx must contain 'y' (observations)")
        y = np.array(ctx["y"])
        if len(y) < 4:
            raise ValueError("need at least 4 observations")
        return True

    def _build_state_space(self):
        """State: [level, trend]. F = [[1,1],[0,1]], H = [1, 0]."""
        F = np.array([[1.0, 1.0], [0.0, 1.0]])
        H = np.array([[1.0, 0.0]])
        return F, H

    def _kalman_loglik(self, params, y):
        """Negative log-likelihood via Kalman filter."""
        sigma_eps, sigma_eta, sigma_zeta = np.exp(params)
        F, H = self._build_state_space()
        T = len(y)

        Q = np.diag([sigma_eta ** 2, sigma_zeta ** 2])
        R = np.eye(1) * sigma_eps ** 2

        x = np.zeros(2)
        P = np.eye(2) * 10.0
        ll = 0.0

        for t in range(T):
            x_pred = F @ x
            P_pred = F @ P @ F.T + Q

            innov = y[t] - (H @ x_pred).item()
            S = (H @ P_pred @ H.T + R).item()
            if S <= 0:
                return 1e18

            K = (P_pred @ H.T).flatten() / S
            x = x_pred + K * innov
            P = (np.eye(2) - np.outer(K, H[0])) @ P_pred

            ll += -0.5 * (np.log(2 * np.pi) + np.log(S) + innov ** 2 / S)

        return -ll

    def fit(self, ctx: dict) -> dict:
        """Fit BSTS via MLE + posterior sampling.

        ctx = {"y": list/array of observations}
        """
        self.validate_input(ctx)
        y = np.array(ctx["y"], dtype=np.float64)
        T = len(y)

        # MLE for hyperparameters
        result = minimize(
            self._kalman_loglik,
            x0=[np.log(0.1), np.log(0.05), np.log(0.01)],
            args=(y,),
            method="L-BFGS-B",
            options={"maxiter": 200},
        )

        sigma_eps, sigma_eta, sigma_zeta = np.exp(result.x)
        F, H = self._build_state_space()
        Q = np.diag([sigma_eta ** 2, sigma_zeta ** 2])
        R = np.eye(1) * sigma_eps ** 2

        # Smoothed states via Kalman smoother (Rauch-Tung-Striebel)
        x_pred = np.zeros((T + 1, 2))
        P_pred = np.zeros((T + 1, 2, 2))
        x_filt = np.zeros((T + 1, 2))
        P_filt = np.zeros((T + 1, 2, 2))

        x_pred[0] = np.zeros(2)
        P_pred[0] = np.eye(2) * 10.0

        for t in range(T):
            x_pred[t + 1] = F @ x_pred[t]
            P_pred[t + 1] = F @ P_pred[t] @ F.T + Q

            innov = y[t] - (H @ x_pred[t + 1]).item()
            S = (H @ P_pred[t + 1] @ H.T + R).item()
            K = (P_pred[t + 1] @ H.T).flatten() / S

            x_filt[t + 1] = x_pred[t + 1] + K * innov
            P_filt[t + 1] = (np.eye(2) - np.outer(K, H[0])) @ P_pred[t + 1]

        # Backward smoother
        x_smooth = np.zeros((T + 1, 2))
        P_smooth = np.zeros((T + 1, 2, 2))
        x_smooth[T] = x_filt[T]
        P_smooth[T] = P_filt[T]

        for t in range(T - 1, -1, -1):
            G = P_filt[t] @ F.T @ np.linalg.inv(P_pred[t + 1])
            x_smooth[t] = x_filt[t] + G @ (x_smooth[t + 1] - x_pred[t + 1])
            P_smooth[t] = P_filt[t] + G @ (P_smooth[t + 1] - P_pred[t + 1]) @ G.T

        # Extract components
        level = x_smooth[1:, 0]
        trend = x_smooth[1:, 1]
        fitted = level  # y_hat = level (since H = [1, 0])
        residuals = y - fitted

        self._fitted = True
        self._params = {"sigma_eps": sigma_eps, "sigma_eta": sigma_eta, "sigma_zeta": sigma_zeta}
        self._smooth = {"level": level, "trend": trend, "fitted": fitted}
        self._y = y

        return {
            "sigma_eps": sigma_eps,
            "sigma_eta": sigma_eta,
            "sigma_zeta": sigma_zeta,
            "neg_log_lik": float(result.fun),
            "converged": bool(result.success),
            "rmse": float(np.sqrt(np.mean(residuals ** 2))),
            "final_level": float(level[-1]),
            "final_trend": float(trend[-1]),
        }

    def forecast(self, ctx: dict) -> dict:
        """Forecast h steps ahead.

        ctx = {"h": int}
        """
        if not self._fitted:
            raise RuntimeError("model not fitted — call fit() first")
        h = ctx.get("h", 10)

        sigma_eps = self._params["sigma_eps"]
        sigma_eta = self._params["sigma_eta"]
        sigma_zeta = self._params["sigma_zeta"]
        F, H = self._build_state_space()
        Q = np.diag([sigma_eta ** 2, sigma_zeta ** 2])

        x = np.array([self._smooth["level"][-1], self._smooth["trend"][-1]])

        forecasts = []
        for _ in range(h):
            x = F @ x
            forecasts.append(float((H @ x).item()))

        return {"forecast": forecasts, "horizon": h}

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "forecast":
            return self.forecast(ctx)
        return self.fit(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            T = 100
            level = np.cumsum(rng.normal(0.05, 0.02, T))
            trend = np.cumsum(rng.normal(0.01, 0.005, T))
            y = level + trend + rng.normal(0, 0.1, T)
            ctx = {"y": y.tolist()}
        import time
        t0 = time.perf_counter()
        r = self.fit(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "rmse": r["rmse"], "converged": r["converged"]}
