"""alg_009 — Hawkes Process Self-Exciting Model.

Intensity function: λ(t) = μ + Σ_{t_i < t} α * β * e^{-β(t - t_i)}

MLE via L-BFGS-B optimization of log-likelihood:
  LL = Σ ln λ(t_i) - ∫ λ(t) dt

Used for modeling clustered events (trade arrivals, flash crashes).
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy.optimize import minimize


@dataclass
class AlgorithmConfig:
    mu_init: float = 1.0
    alpha_init: float = 0.5
    beta_init: float = 2.0


class HawkesProcess:
    """Hawkes self-exciting point process with MLE."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        if "events" not in ctx:
            raise ValueError("ctx must contain 'events' list of timestamps")
        events = ctx["events"]
        if len(events) < 2:
            raise ValueError("need at least 2 events")
        if not all(events[i] < events[i + 1] for i in range(len(events) - 1)):
            raise ValueError("events must be sorted ascending")
        return True

    def _neg_log_likelihood(self, params, events, T):
        mu, alpha, beta = params
        if mu <= 0 or alpha <= 0 or beta <= 0 or alpha >= beta:
            return 1e18
        n = len(events)
        # Integral term: μT + (α/β) Σ (1 - e^{-β(T - t_i)})
        integral = mu * T + (alpha / beta) * np.sum(1 - np.exp(-beta * (T - events)))
        # Sum over events
        ll = 0.0
        for i in range(n):
            # λ(t_i) = μ + Σ_{t_j < t_i} α * β * e^{-β(t_i - t_j)}
            excit = alpha * beta * np.sum(np.exp(-beta * (events[i] - events[:i])))
            ll += np.log(mu + excit + 1e-16)
        return integral - ll

    def fit(self, ctx: dict) -> dict:
        """Fit Hawkes process via MLE.

        ctx = {"events": list[float], "T": Optional[float]}
        """
        self.validate_input(ctx)
        events = np.array(ctx["events"], dtype=np.float64)
        T = ctx.get("T", events[-1] + 1.0)

        result = minimize(
            self._neg_log_likelihood,
            x0=[self.config.mu_init, self.config.alpha_init, self.config.beta_init],
            args=(events, T),
            method="L-BFGS-B",
            bounds=[(1e-8, None), (1e-8, None), (1e-8, None)],
            options={"maxiter": 200, "ftol": 1e-12},
        )

        mu, alpha, beta = result.x
        return {
            "mu": float(mu), "alpha": float(alpha), "beta": float(beta),
            "neg_log_lik": float(result.fun),
            "converged": bool(result.success),
            "branching_ratio": float(alpha / beta) if beta > 0 else 0.0,
        }

    def intensity(self, ctx: dict) -> dict:
        """Compute intensity at given times.

        ctx = {"events": list[float], "times": list[float], "params": {"mu": float, "alpha": float, "beta": float}}
        """
        events = np.array(ctx["events"], dtype=np.float64)
        times = np.array(ctx["times"], dtype=np.float64)
        mu = ctx["params"]["mu"]
        alpha = ctx["params"]["alpha"]
        beta = ctx["params"]["beta"]

        intensities = np.full_like(times, mu)
        for j, t in enumerate(times):
            past = events[events < t]
            if len(past) > 0:
                intensities[j] += alpha * beta * np.sum(np.exp(-beta * (t - past)))
        return {"intensities": intensities.tolist()}

    def compute(self, ctx: dict) -> dict:
        if ctx.get("mode") == "intensity":
            return self.intensity(ctx)
        return self.fit(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            ctx = {"events": sorted(rng.exponential(0.5, 50).cumsum().tolist())}
        import time
        t0 = time.perf_counter()
        r = self.fit(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "branching": r["branching_ratio"]}
