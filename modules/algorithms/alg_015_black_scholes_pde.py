"""alg_015 — Black-Scholes PDE (Crank-Nicolson Finite Difference).

∂V/∂t + ½σ²S²∂²V/∂S² + rS∂V/∂S - rV = 0

Crank-Nicolson discretization (θ = 0.5):
  (I - 0.5Δt·A) V^{n+1} = (I + 0.5Δt·A) V^n

Solves for European/American option prices with ~O(N²) complexity.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy import linalg


@dataclass
class AlgorithmConfig:
    n_price: int = 100
    n_time: int = 100
    s_max_mult: float = 3.0


class BlackScholesPDE:
    """Crank-Nicolson solver for Black-Scholes PDE."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["S", "K", "T", "r", "sigma"]
        for k in required:
            if k not in ctx:
                raise ValueError(f"ctx must contain '{k}'")
        if ctx["S"] <= 0 or ctx["K"] <= 0:
            raise ValueError("S and K must be positive")
        if ctx["T"] <= 0:
            raise ValueError("T must be positive")
        if ctx["sigma"] <= 0:
            raise ValueError("sigma must be positive")
        return True

    def _build_grid(self, S, K, T):
        Ns = self.config.n_price
        Nt = self.config.n_time
        S_max = S * self.config.s_max_mult
        ds = S_max / Ns
        dt = T / Nt
        return np.linspace(0, S_max, Ns + 1), Nt, ds, dt

    def _build_matrices(self, r, sigma, ds, dt, Ns):
        # Crank-Nicolson coefficients
        alpha = 0.5 * dt * (sigma ** 2 * np.arange(Ns + 1) ** 2 - r * np.arange(Ns + 1))
        beta = dt * (sigma ** 2 * np.arange(Ns + 1) ** 2 + r)
        gamma = 0.5 * dt * (-sigma ** 2 * np.arange(Ns + 1) ** 2 - r * np.arange(Ns + 1))

        # M = I - 0.5*dt*A (implicit step)
        # N = I + 0.5*dt*A (explicit step)
        M = np.zeros((Ns + 1, Ns + 1))
        N_mat = np.zeros((Ns + 1, Ns + 1))

        for i in range(1, Ns):
            M[i, i - 1] = -alpha[i]
            M[i, i] = 1 + beta[i]
            M[i, i + 1] = -gamma[i]

            N_mat[i, i - 1] = alpha[i]
            N_mat[i, i] = 1 - beta[i]
            N_mat[i, i + 1] = gamma[i]

        # Boundary conditions
        M[0, 0] = 1.0
        M[Ns, Ns] = 1.0
        N_mat[0, 0] = 1.0
        N_mat[Ns, Ns] = 1.0

        return M, N_mat

    def price(self, ctx: dict) -> dict:
        """Price European option via Crank-Nicolson.

        ctx = {
            "S": float (spot), "K": float (strike), "T": float (years),
            "r": float (rate), "sigma": float (vol),
            "is_call": bool, "is_american": Optional[bool]
        }
        """
        self.validate_input(ctx)
        S = float(ctx["S"])
        K = float(ctx["K"])
        T = float(ctx["T"])
        r = float(ctx["r"])
        sigma = float(ctx["sigma"])
        is_call = ctx.get("is_call", True)
        is_american = ctx.get("is_american", False)

        grid, Nt, ds, dt = self._build_grid(S, K, T)
        Ns = self.config.n_price
        M, N_mat = self._build_matrices(r, sigma, ds, dt, Ns)

        # Initial condition (payoff at expiry)
        if is_call:
            V = np.maximum(grid - K, 0)
        else:
            V = np.maximum(K - grid, 0)

        M_inv = linalg.inv(M)

        # Backward time-stepping
        for t in range(Nt):
            # Apply boundary conditions
            if is_call:
                V[0] = 0.0
                V[Ns] = grid[Ns] - K * np.exp(-r * (T - t * dt))
            else:
                V[0] = K * np.exp(-r * (T - t * dt))
                V[Ns] = 0.0

            # Crank-Nicolson step
            rhs = N_mat @ V
            V = M_inv @ rhs

            # American exercise
            if is_american:
                if is_call:
                    V = np.maximum(V, grid - K)
                else:
                    V = np.maximum(V, K - grid)

        # Interpolate at S
        idx = int(S / ds)
        if idx >= Ns:
            price = V[Ns]
        else:
            frac = (S - grid[idx]) / ds
            price = V[idx] * (1 - frac) + V[idx + 1] * frac

        # Greeks (finite difference)
        delta = (V[min(idx + 1, Ns)] - V[max(idx - 1, 0)]) / (2 * ds) if idx > 0 and idx < Ns else 0.0
        gamma_val = (V[min(idx + 1, Ns)] - 2 * V[idx] + V[max(idx - 1, 0)]) / (ds ** 2) if idx > 0 and idx < Ns else 0.0

        return {
            "price": float(price),
            "delta": float(delta),
            "gamma": float(gamma_val),
            "option_type": "call" if is_call else "put",
            "is_american": is_american,
            "grid_points": Ns,
            "time_steps": Nt,
        }

    def compute(self, ctx: dict) -> dict:
        return self.price(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            ctx = {"S": 100, "K": 100, "T": 1.0, "r": 0.05, "sigma": 0.2, "is_call": True}
        import time
        t0 = time.perf_counter()
        for _ in range(10):
            self.price(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_10_runs": dt}
