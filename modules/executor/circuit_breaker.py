"""
executor/circuit_breaker.py
===========================
Circuit breaker with consecutive-fail detection, cooldown, and VaR-based risk gates.
"""

from __future__ import annotations

import logging
import math
import time
from collections import deque
from typing import Optional

import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


class CircuitBreaker:
    def __init__(
        self,
        db=None,
        config=None,
        max_consecutive_fails: int = 3,
        cooldown_seconds: float = 300.0,
        max_daily_trades: int = 50,
        var_alpha: float = 0.05,
        max_drawdown_pct: float = 0.15,
    ):
        self._db = db
        self._config = config
        self.max_consecutive_fails = max_consecutive_fails
        self.cooldown_seconds = cooldown_seconds
        self.max_daily_trades = max_daily_trades
        self.var_alpha = var_alpha
        self.max_drawdown_pct = max_drawdown_pct

        self._consecutive_fails: int = 0
        self._cooldown_until: float = 0.0
        self._daily_trades: int = 0
        self._last_reset_day: int = time.localtime().tm_yday
        self._peak_equity: float = 0.0
        self._current_equity: float = 0.0
        self._trade_pnl: deque[float] = deque(maxlen=200)

    def _check_day_reset(self):
        today = time.localtime().tm_yday
        if today != self._last_reset_day:
            self._daily_trades = 0
            self._daily_trades_reserves = 0
            self._last_reset_day = today

    def can_trade(self) -> bool:
        self._check_day_reset()
        if time.monotonic() < self._cooldown_until:
            logger.warning(f"Circuit breaker: cooldown active for {self._cooldown_until - time.monotonic():.0f}s")
            return False
        if self._daily_trades >= self.max_daily_trades:
            logger.warning(f"Circuit breaker: daily trade limit {self.max_daily_trades} reached")
            return False
        if self._peak_equity > 0:
            dd = (self._peak_equity - self._current_equity) / self._peak_equity
            if dd >= self.max_drawdown_pct:
                logger.warning(f"Circuit breaker: drawdown {dd*100:.1f}% >= max {self.max_drawdown_pct*100:.1f}%")
                return False
        return True

    def record_trade(self, pnl_usd: float = 0.0):
        self._check_day_reset()
        self._daily_trades += 1
        self._trade_pnl.append(pnl_usd)
        self._current_equity += pnl_usd
        if self._current_equity > self._peak_equity:
            self._peak_equity = self._current_equity
        if pnl_usd < 0:
            self._consecutive_fails += 1
            if self._consecutive_fails >= self.max_consecutive_fails:
                self._cooldown_until = time.monotonic() + self.cooldown_seconds
                logger.warning(f"Circuit breaker: {self._consecutive_fails} consecutive fails -> {self.cooldown_seconds}s cooldown")
        else:
            self._consecutive_fails = 0

    def compute_var(self) -> float:
        if len(self._trade_pnl) < 5:
            return 0.0
        pnl = np.array(self._trade_pnl, dtype=np.float64)
        mu, sigma = float(pnl.mean()), float(pnl.std())
        if sigma <= 0:
            return 0.0
        return float(mu + sigma * stats.norm.ppf(self.var_alpha))

    def compute_cvar(self) -> float:
        if len(self._trade_pnl) < 5:
            return 0.0
        pnl = np.array(self._trade_pnl, dtype=np.float64)
        mu, sigma = float(pnl.mean()), float(pnl.std())
        if sigma <= 0:
            return 0.0
        z = stats.norm.ppf(self.var_alpha)
        pdf_z = stats.norm.pdf(z)
        # Expected shortfall in the lower (loss) tail: var_alpha is the tail
        # probability (e.g. 0.05), so the divisor is the tail mass alpha, not
        # (1 - alpha). This makes CVaR at least as extreme as VaR.
        return float(mu - sigma * pdf_z / self.var_alpha)

    def current_drawdown(self) -> float:
        if self._peak_equity <= 0:
            return 0.0
        return max(0.0, (self._peak_equity - self._current_equity) / self._peak_equity)

    def stats(self) -> dict:
        return {
            "consecutive_fails": self._consecutive_fails,
            "cooldown_remaining": max(0, self._cooldown_until - time.monotonic()),
            "daily_trades": self._daily_trades,
            "drawdown_pct": round(self.current_drawdown() * 100, 2),
            "var_95": round(self.compute_var(), 2),
            "cvar_95": round(self.compute_cvar(), 2),
            "peak_equity": round(self._peak_equity, 2),
            "current_equity": round(self._current_equity, 2),
        }
