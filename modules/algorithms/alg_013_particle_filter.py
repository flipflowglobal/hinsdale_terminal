"""alg_013 — Particle Filter (Sequential Importance Resampling).

State-space model: x_t = f(x_{t-1}) + noise, z_t = h(x_t) + noise

SIR algorithm:
  1. Propagate: x^{(i)}_t ~ f(x_t | x^{(i)}_{t-1})
  2. Weight: w^{(i)}_t ∝ p(z_t | x^{(i)}_t)
  3. Resample: systematic resampling proportional to w

Used for non-linear price tracking and latent state estimation.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Callable


@dataclass
class AlgorithmConfig:
    n_particles: int = 1000
    resample_threshold: float = 0.5


class ParticleFilter:
    """SIR particle filter for non-linear state estimation."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self.rng = np.random.default_rng()

    def validate_input(self, ctx: dict) -> bool:
        required = ["observations", "state_dim", "process_fn", "observation_fn", "process_noise", "observation_noise"]
        for k in required:
            if k not in ctx:
                raise ValueError(f"ctx must contain '{k}'")
        return True

    def filter(self, ctx: dict) -> dict:
        """Run SIR particle filter.

        ctx = {
            "observations": list of observation vectors,
            "state_dim": int,
            "process_fn": callable(x, noise) -> x_next,
            "observation_fn": callable(x) -> z_pred,
            "process_noise": callable() -> noise_sample,
            "observation_noise": callable() -> noise_sample,
        }
        """
        self.validate_input(ctx)
        obs = ctx["observations"]
        D = ctx["state_dim"]
        f = ctx["process_fn"]
        h = ctx["observation_fn"]
        q = ctx["process_noise"]
        r = ctx["observation_noise"]

        N = self.config.n_particles
        T = len(obs)

        # Initialize
        particles = np.zeros((T, N, D))
        weights = np.zeros((T, N))
        neff = np.zeros(T)

        # Prior: sample from initial distribution
        particles[0] = np.array([q() for _ in range(N)])
        n_obs_dims = len(obs[0]) if hasattr(obs[0], "__len__") else 1

        # Weight
        for i in range(N):
            z_pred = h(particles[0, i])
            innov = np.array(obs[0]) - np.array(z_pred)
            weights[0, i] = np.exp(-0.5 * np.sum(innov ** 2))
        weights[0] /= np.sum(weights[0]) + 1e-16
        neff[0] = 1.0 / (np.sum(weights[0] ** 2) + 1e-16)

        for t in range(1, T):
            # Propagate
            particles[t] = np.array([f(particles[t - 1, i], q()) for i in range(N)])

            # Weight
            for i in range(N):
                z_pred = h(particles[t, i])
                innov = np.array(obs[t]) - np.array(z_pred)
                weights[t, i] = np.exp(-0.5 * np.sum(innov ** 2))
            weights[t] /= np.sum(weights[t]) + 1e-16
            neff[t] = 1.0 / (np.sum(weights[t] ** 2) + 1e-16)

            # Resample if needed
            if neff[t] < self.config.resample_threshold * N:
                idx = self._systematic_resample(weights[t])
                particles[t] = particles[t][idx]
                weights[t] = np.full(N, 1.0 / N)

        # State estimate (weighted mean)
        state_estimate = np.zeros((T, D))
        for t in range(T):
            state_estimate[t] = np.average(particles[t], weights=weights[t], axis=0)

        return {
            "state_estimate": state_estimate.tolist(),
            "neff": neff.tolist(),
            "final_particles": particles[-1].tolist(),
        }

    def _systematic_resample(self, weights):
        N = len(weights)
        positions = (self.rng.random() + np.arange(N)) / N
        cumsum = np.cumsum(weights)
        cumsum[-1] = 1.0
        return np.searchsorted(cumsum, positions)

    def compute(self, ctx: dict) -> dict:
        return self.filter(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            D = 2
            def f(x, n):
                return x + n
            def h(x):
                return x[:1]
            rng = np.random.default_rng(42)
            def q():
                return rng.normal(0, 0.1, D)
            def r_noise():
                return rng.normal(0, 0.1)
            true_state = np.cumsum(rng.normal(0, 0.1, 50))
            ctx = {
                "observations": [(float(s) + float(rng.normal(0, 0.1))) for s in true_state],
                "state_dim": D, "process_fn": f, "observation_fn": h,
                "process_noise": q, "observation_noise": r_noise,
            }
        import time
        t0 = time.perf_counter()
        r = self.filter(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "T": len(ctx["observations"]), "N": self.config.n_particles}
