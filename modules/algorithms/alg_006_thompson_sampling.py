"""alg_006 — Thompson Sampling Multi-Armed Bandit.

Selects actions via probability matching:
  θ_i ~ Beta(α_i, β_i)  (posterior for each arm)
  a* = argmax θ_i

Beta update after observing reward r ∈ {0, 1}:
  α_i ← α_i + r
  β_i ← β_i + (1 - r)
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    n_arms: int = 5
    alpha_prior: float = 1.0
    beta_prior: float = 1.0


class ThompsonSampling:
    """Thompson Sampling bandit algorithm."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self.alpha = np.full(self.config.n_arms, self.config.alpha_prior)
        self.beta = np.full(self.config.n_arms, self.config.beta_prior)
        self.rng = np.random.default_rng()

    def validate_input(self, ctx: dict) -> bool:
        if "reward" in ctx:
            r = ctx["reward"]
            if not isinstance(r, (int, float)):
                raise ValueError("reward must be numeric")
        if "arm" in ctx:
            a = ctx["arm"]
            if not 0 <= a < self.config.n_arms:
                raise ValueError(f"arm {a} out of range [0, {self.config.n_arms})")
        return True

    def select_arm(self, ctx: Optional[dict] = None) -> dict:
        """Sample from each arm's Beta posterior and select max."""
        samples = self.rng.beta(self.alpha, self.beta)
        arm = int(np.argmax(samples))
        return {"arm": arm, "samples": samples.tolist(), "alpha": self.alpha.tolist(), "beta": self.beta.tolist()}

    def update(self, ctx: dict) -> dict:
        """Update Beta posterior with observed reward.

        ctx = {"arm": int, "reward": float (0 or 1)}
        """
        self.validate_input(ctx)
        arm = ctx["arm"]
        reward = ctx["reward"]
        self.alpha[arm] += reward
        self.beta[arm] += (1 - reward)
        return {"alpha": self.alpha[arm], "beta": self.beta[arm], "posterior_mean": self.alpha[arm] / (self.alpha[arm] + self.beta[arm] + 1e-8)}

    def compute(self, ctx: dict) -> dict:
        if "reward" in ctx:
            return self.update(ctx)
        return self.select_arm(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        import time
        t0 = time.perf_counter()
        for _ in range(1000):
            self.select_arm()
        for i in range(1000):
            self.update({"arm": i % self.config.n_arms, "reward": 1.0 if i % 2 == 0 else 0.0})
        dt = time.perf_counter() - t0
        return {"time_s_2000_ops": dt}
