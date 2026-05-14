"""alg_008 — HMM Viterbi Decoding.

Finds the most likely sequence of hidden states given observations:
  δ_t(j) = max_i [δ_{t-1}(i) * a_ij] * b_j(o_t)
  ψ_t(j) = argmax_i [δ_{t-1}(i) * a_ij]

Backtrace: s*_T = argmax δ_T(i), then s*_t = ψ_{t+1}(s*_{t+1})

Used for regime detection in market conditions.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    n_states: int = 3
    n_obs: int = 5


class HMMViterbi:
    """Viterbi decoder for Hidden Markov Models."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["observations", "transition", "emission", "initial"]
        for k in required:
            if k not in ctx:
                raise ValueError(f"ctx must contain '{k}'")
        return True

    def viterbi(self, ctx: dict) -> dict:
        """Viterbi decoding.

        ctx = {
            "observations": list[int] (encoded observations 0..n_obs-1),
            "transition": np.ndarray (n_states x n_states),
            "emission": np.ndarray (n_states x n_obs),
            "initial": np.ndarray (n_states,),
        }
        """
        self.validate_input(ctx)
        obs = np.array(ctx["observations"], dtype=int)
        A = np.array(ctx["transition"], dtype=np.float64)
        B = np.array(ctx["emission"], dtype=np.float64)
        pi = np.array(ctx["initial"], dtype=np.float64)

        T = len(obs)
        N = self.config.n_states

        delta = np.zeros((T, N))
        psi = np.zeros((T, N), dtype=int)

        # Initialization
        delta[0] = pi * B[:, obs[0]]
        delta[0] /= np.sum(delta[0]) + 1e-16

        # Recursion
        for t in range(1, T):
            for j in range(N):
                probs = delta[t - 1] * A[:, j]
                psi[t, j] = int(np.argmax(probs))
                delta[t, j] = probs[psi[t, j]] * B[j, obs[t]]
            delta[t] /= np.sum(delta[t]) + 1e-16

        # Termination
        best_path = np.zeros(T, dtype=int)
        best_path[T - 1] = int(np.argmax(delta[T - 1]))

        # Backtrace
        for t in range(T - 2, -1, -1):
            best_path[t] = psi[t + 1, best_path[t + 1]]

        return {
            "path": best_path.tolist(),
            "log_likelihood": float(np.log(np.max(delta[T - 1]) + 1e-16)),
            "path_probs": delta[np.arange(T), best_path].tolist(),
        }

    def compute(self, ctx: dict) -> dict:
        return self.viterbi(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            rng = np.random.default_rng(42)
            ctx = {
                "observations": list(rng.integers(0, 5, 100)),
                "transition": rng.dirichlet([1] * 3, 3).tolist(),
                "emission": rng.dirichlet([1] * 5, 3).tolist(),
                "initial": [0.6, 0.3, 0.1],
            }
        import time
        t0 = time.perf_counter()
        for _ in range(100):
            self.viterbi(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_100_runs": dt, "path_length": len(ctx["observations"])}
