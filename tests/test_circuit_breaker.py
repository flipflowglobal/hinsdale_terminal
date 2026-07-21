"""Behavioral tests for modules/executor/circuit_breaker.py (CircuitBreaker).

Covers: consecutive-failure cooldown, daily trade cap, drawdown kill-switch,
recovery/reset paths, and the VaR/CVaR risk metrics. No network, no DB —
time is faked via a controllable clock injected into the module.
"""

import time as real_time
from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")
pytest.importorskip("scipy")

from modules.executor.circuit_breaker import CircuitBreaker


class FakeClock:
    """Deterministic stand-in for the `time` module used by circuit_breaker."""

    def __init__(self, start: float = 1_000.0):
        self.now = start

    def monotonic(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds

    # circuit_breaker also calls time.localtime() for day-reset logic.
    localtime = staticmethod(real_time.localtime)


@pytest.fixture
def clock(monkeypatch):
    clk = FakeClock()
    import modules.executor.circuit_breaker as cb_mod

    monkeypatch.setattr(
        cb_mod,
        "time",
        SimpleNamespace(monotonic=clk.monotonic, localtime=real_time.localtime),
    )
    return clk


# ── Consecutive-failure cooldown ──────────────────────────────────────


def test_consecutive_failures_trigger_cooldown(clock):
    cb = CircuitBreaker(max_consecutive_fails=3, cooldown_seconds=300.0)
    assert cb.can_trade() is True

    cb.record_trade(-10.0)
    cb.record_trade(-10.0)
    # Two fails: still under the threshold.
    assert cb.can_trade() is True

    cb.record_trade(-10.0)
    # Third consecutive fail trips the cooldown.
    assert cb.can_trade() is False
    assert cb.stats()["consecutive_fails"] == 3
    assert cb.stats()["cooldown_remaining"] == pytest.approx(300.0)


def test_cooldown_expires_and_trading_resumes(clock):
    cb = CircuitBreaker(max_consecutive_fails=2, cooldown_seconds=60.0)
    cb.record_trade(-1.0)
    cb.record_trade(-1.0)
    assert cb.can_trade() is False

    clock.advance(59.0)
    assert cb.can_trade() is False  # still inside cooldown window

    clock.advance(2.0)
    assert cb.can_trade() is True  # cooldown elapsed


def test_winning_trade_resets_consecutive_fail_counter(clock):
    cb = CircuitBreaker(max_consecutive_fails=3, cooldown_seconds=300.0)
    cb.record_trade(-5.0)
    cb.record_trade(-5.0)
    # A large win resets the streak (and keeps later small losses well
    # under the drawdown threshold so only the fail-streak gate is tested).
    cb.record_trade(+1000.0)
    assert cb.stats()["consecutive_fails"] == 0
    cb.record_trade(-5.0)
    cb.record_trade(-5.0)
    # Only 2 consecutive fails since the win — no cooldown.
    assert cb.can_trade() is True


# ── Daily trade cap ───────────────────────────────────────────────────


def test_daily_trade_cap_blocks_further_trades(clock):
    cb = CircuitBreaker(max_daily_trades=5)
    for _ in range(4):
        cb.record_trade(+1.0)
    assert cb.can_trade() is True
    cb.record_trade(+1.0)  # 5th trade hits the cap
    assert cb.can_trade() is False
    assert cb.stats()["daily_trades"] == 5


def test_daily_cap_resets_on_new_day(clock):
    cb = CircuitBreaker(max_daily_trades=2)
    cb.record_trade(+1.0)
    cb.record_trade(+1.0)
    assert cb.can_trade() is False
    # Simulate the calendar rolling over.
    cb._last_reset_day = (cb._last_reset_day % 365) + 1
    assert cb.can_trade() is True
    assert cb.stats()["daily_trades"] == 0


# ── Drawdown kill-switch ──────────────────────────────────────────────


def test_drawdown_kill_switch_trips_at_threshold(clock):
    cb = CircuitBreaker(max_drawdown_pct=0.15)
    cb.record_trade(+1000.0)  # peak equity = 1000
    assert cb.can_trade() is True

    cb.record_trade(-100.0)  # drawdown 10% < 15%
    assert cb.can_trade() is True
    assert cb.current_drawdown() == pytest.approx(0.10)

    cb.record_trade(-50.0)  # drawdown exactly 15% -> trips (>= threshold)
    assert cb.current_drawdown() == pytest.approx(0.15)
    assert cb.can_trade() is False


def test_drawdown_recovers_after_profitable_trade(clock):
    cb = CircuitBreaker(max_drawdown_pct=0.15)
    cb.record_trade(+1000.0)
    cb.record_trade(-200.0)  # 20% drawdown -> blocked
    assert cb.can_trade() is False

    cb.record_trade(+150.0)  # equity 950, drawdown back to 5%
    assert cb.current_drawdown() == pytest.approx(0.05)
    assert cb.can_trade() is True


def test_no_drawdown_block_before_any_peak(clock):
    cb = CircuitBreaker(max_drawdown_pct=0.15, max_consecutive_fails=99)
    # Losses from zero equity never establish a positive peak, so the
    # drawdown gate must not divide by zero or block.
    cb.record_trade(-10.0)
    assert cb.current_drawdown() == 0.0
    assert cb.can_trade() is True


# ── VaR / CVaR risk metrics ───────────────────────────────────────────


def test_var_requires_min_samples_and_is_negative_tail(clock):
    cb = CircuitBreaker()
    for pnl in (10.0, -5.0, 8.0):
        cb.record_trade(pnl)
    assert cb.compute_var() == 0.0  # < 5 samples -> no estimate

    for pnl in (-12.0, 6.0, -4.0, 9.0):
        cb.record_trade(pnl)
    var = cb.compute_var()
    # 5% parametric VaR of a mixed win/loss series must lie below the mean.
    pnl_mean = sum([10.0, -5.0, 8.0, -12.0, 6.0, -4.0, 9.0]) / 7
    assert var < pnl_mean


def test_cvar_is_at_least_as_extreme_as_var(clock):
    cb = CircuitBreaker(var_alpha=0.05)
    for pnl in (10.0, -5.0, 8.0, -12.0, 6.0, -4.0, 9.0, -7.0):
        cb.record_trade(pnl)
    assert cb.compute_cvar() <= cb.compute_var()


def test_stats_snapshot_keys(clock):
    cb = CircuitBreaker()
    cb.record_trade(+100.0)
    s = cb.stats()
    for key in (
        "consecutive_fails",
        "cooldown_remaining",
        "daily_trades",
        "drawdown_pct",
        "var_95",
        "cvar_95",
        "peak_equity",
        "current_equity",
    ):
        assert key in s
    assert s["peak_equity"] == pytest.approx(100.0)
    assert s["current_equity"] == pytest.approx(100.0)
