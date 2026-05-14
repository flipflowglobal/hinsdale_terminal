"""alg_002 — Newton-Raphson AMM Slippage Solver.

Solves the AMM constant-product formula for exact output given input:
  x * y = k
  (x + dx) * (y - dy) = k

Newton-Raphson iteration on f(dy) = (x + dx)(y - dy) - k = 0
  f'(dy) = -(x + dx)
  dy_{n+1} = dy_n - f(dy_n) / f'(dy_n)

5 iterations typically converge to 1e-12 precision.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    max_iter: int = 5
    tol: float = 1e-12


class NewtonRaphsonAMM:
    """Newton-Raphson solver for constant-product AMM swaps."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        required = ["reserve_in", "reserve_out", "amount_in", "fee_bps"]
        for key in required:
            if key not in ctx:
                raise ValueError(f"ctx must contain '{key}'")
        if ctx["reserve_in"] <= 0 or ctx["reserve_out"] <= 0:
            raise ValueError("reserves must be positive")
        if ctx["amount_in"] <= 0:
            raise ValueError("amount_in must be positive")
        if not 0 <= ctx["fee_bps"] <= 10000:
            raise ValueError("fee_bps must be in [0, 10000]")
        return True

    def solve_swap(self, ctx: dict) -> dict:
        """Compute output amount and price impact for a swap."""
        self.validate_input(ctx)

        r_in = float(ctx["reserve_in"])
        r_out = float(ctx["reserve_out"])
        amount_in = float(ctx["amount_in"])
        fee_bps = int(ctx["fee_bps"])

        # Apply fee
        fee_pct = fee_bps / 10000.0
        amount_in_after_fee = amount_in * (1.0 - fee_pct)

        # Newton-Raphson: solve for dy
        # f(dy) = (r_in + amount_in) * (r_out - dy) - r_in * r_out
        # f'(dy) = -(r_in + amount_in)

        dy = amount_in * (r_out / r_in) * 0.997  # initial guess
        k = r_in * r_out
        x_new = r_in + amount_in_after_fee

        for _ in range(self.config.max_iter):
            f = x_new * (r_out - dy) - k
            fp = -x_new
            if abs(fp) < 1e-18:
                break
            dy_new = dy - f / fp
            dy_new = max(0.0, min(dy_new, r_out * 0.999))
            if abs(dy_new - dy) < self.config.tol:
                dy = dy_new
                break
            dy = dy_new

        dy = max(0.0, min(dy, r_out * 0.999))
        price_impact = (r_out / r_in - dy / amount_in) / (r_out / r_in) * 100.0 if amount_in > 0 else 0.0

        return {
            "amount_out": dy,
            "price_impact_pct": price_impact,
            "effective_price": dy / amount_in if amount_in > 0 else 0.0,
            "iterations_used": self.config.max_iter,
        }

    def multi_hop(self, ctx: dict) -> dict:
        """Compute output across multiple sequential pools."""
        self.validate_input(ctx)
        if "pools" not in ctx:
            raise ValueError("ctx must contain 'pools' list")

        pools = ctx["pools"]
        amount_in = float(ctx["amount_in"])

        for i, pool in enumerate(pools):
            pool_ctx = {
                "reserve_in": pool["reserve_in"],
                "reserve_out": pool["reserve_out"],
                "amount_in": amount_in,
                "fee_bps": pool.get("fee_bps", 30),
            }
            result = self.solve_swap(pool_ctx)
            amount_in = result["amount_out"]

        return {
            "final_amount_out": amount_in,
            "num_hops": len(pools),
        }

    def compute(self, ctx: dict) -> dict:
        if "pools" in ctx:
            return self.multi_hop(ctx)
        return self.solve_swap(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            ctx = {"reserve_in": 1000.0, "reserve_out": 3500000.0, "amount_in": 10.0, "fee_bps": 30}
        import time
        t0 = time.perf_counter()
        for _ in range(1000):
            self.compute(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_1000_iters": dt, "avg_ms": dt * 1000 / 1000}
