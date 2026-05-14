"""
executor/execution_router.py
=============================
Almgren-Chriss optimal execution with TWAP/VWAP fallback.

Almgren-Chriss (2001) optimal execution model:
    x(t) = X * sinh(κ(T-t)) / sinh(κT)
    where:
      X = total order size
      T = total execution horizon
      κ = √(λσ²/η)  (market impact parameter)
      λ = risk aversion
      σ = price volatility
      η = temporary impact coefficient

    Expected cost = η ∫_0^T v(t)² dt + σ ∫_0^T x(t) dW(t)
    where v(t) = dx/dt = trading rate

TWAP (Time-Weighted Average Price):
    Slice order into N equal tranches, execute at regular intervals.
    VWAP (Volume-Weighted Average Price):
    Slice proportional to historical volume profile.
"""

from __future__ import annotations

import logging
import math
from typing import Optional

logger = logging.getLogger(__name__)


def ac_trajectory(
    total_size: float,
    horizon_seconds: float,
    n_slices: int,
    volatility: float,
    risk_aversion: float = 1e-6,
    impact_cost: float = 1e-6,
) -> list[dict]:
    if n_slices < 1 or total_size <= 0 or horizon_seconds <= 0:
        return [{"time": 0, "size": total_size, "remaining": 0}]
    kappa = math.sqrt(max(risk_aversion * volatility**2 / max(impact_cost, 1e-12), 1e-12))
    dt = horizon_seconds / n_slices
    trajectory = []
    remaining = total_size
    for i in range(n_slices):
        t = (i + 1) * dt
        sinh_kt = math.sinh(kappa * (horizon_seconds - t)) if kappa > 0 else (horizon_seconds - t)
        sinh_kT = math.sinh(kappa * horizon_seconds) if kappa > 0 else horizon_seconds
        if sinh_kT == 0:
            slice_size = total_size / n_slices
        else:
            x_t = total_size * sinh_kt / sinh_kT
            slice_size = max(0, remaining - x_t)
            remaining = x_t
        trajectory.append({
            "time": round(t, 2),
            "size": round(slice_size, 6),
            "remaining": round(remaining, 6),
        })
    return trajectory


def twap_schedule(total_size: float, n_slices: int) -> list[float]:
    if n_slices <= 0:
        return [total_size]
    size_per_slice = total_size / n_slices
    return [size_per_slice] * n_slices


class ExecutionRouter:
    def __init__(self, config=None):
        self._config = config

    def compute_schedule(
        self,
        total_size_eth: float,
        horizon_seconds: float = 10.0,
        n_slices: int = 5,
        method: str = "almgren_chriss",
        volatility: float = 0.02,
    ) -> list[dict]:
        if total_size_eth <= 0:
            return []
        if method == "twap":
            sizes = twap_schedule(total_size_eth, n_slices)
            dt = horizon_seconds / n_slices if n_slices > 0 else horizon_seconds
            return [{"time": (i + 1) * dt, "size": s, "remaining": total_size_eth - sum(sizes[:i+1])} for i, s in enumerate(sizes)]
        return ac_trajectory(total_size_eth, horizon_seconds, n_slices, volatility)

    def select_router(self, dex_availability: dict) -> str:
        preferred_order = ["uniswap_v3", "sushiswap", "balancer", "curve"]
        for dex in preferred_order:
            if dex_availability.get(dex, False):
                return dex
        return "uniswap_v3"
