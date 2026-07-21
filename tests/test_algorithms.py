"""Tests for pure, deterministic algorithm modules in modules/algorithms/.

Covers:
- alg_010 KellyCriterion against the closed-form Kelly formula.
- alg_001 SPFABellmanFord negative-cycle (arbitrage) detection on tiny
  hand-built price graphs with known answers.

No network, no DB, no randomness (fixed inputs only).
"""

import math

import pytest

pytest.importorskip("numpy")

from modules.algorithms.alg_001_spfa_bellman_ford import (
    AlgorithmConfig as SPFAConfig,
    SPFABellmanFord,
)
from modules.algorithms.alg_010_kelly_criterion import (
    AlgorithmConfig as KellyConfig,
    KellyCriterion,
)


# ── KellyCriterion (alg_010) ──────────────────────────────────────────


def test_kelly_closed_form_favorable_bet():
    # p=0.6, b=2: f* = (p*b - q)/b = (1.2 - 0.4)/2 = 0.4
    # quarter-Kelly = 0.1; growth g = p*ln(1 + b*f) + q*ln(1 - f)
    k = KellyCriterion()
    out = k.compute_fraction({"win_prob": 0.6, "odds": 2.0})
    assert out["full_kelly_fraction"] == pytest.approx(0.4)
    assert out["fractional_kelly_fraction"] == pytest.approx(0.1)
    expected_growth = 0.6 * math.log(1 + 2.0 * 0.1) + 0.4 * math.log(1 - 0.1)
    assert out["growth_rate"] == pytest.approx(expected_growth)
    assert out["is_favorable"] is True


def test_kelly_unfavorable_bet_flagged():
    # p=0.3, b=1: f* = (0.3 - 0.7)/1 = -0.4 -> not favorable.
    # (The fractional value is floor-clamped to min_fraction by design.)
    k = KellyCriterion()
    out = k.compute_fraction({"win_prob": 0.3, "odds": 1.0})
    assert out["full_kelly_fraction"] == pytest.approx(-0.4)
    assert out["is_favorable"] is False
    assert out["growth_rate"] == 0.0
    assert out["fractional_kelly_fraction"] == pytest.approx(k.config.min_fraction)


def test_kelly_fraction_respects_max_cap():
    # p=0.9, b=10: f* = (9 - 0.1)/10 = 0.89; full Kelly (alpha=1) would be
    # 0.89 but must clip at max_fraction.
    k = KellyCriterion(KellyConfig(fractional_kelly=1.0, max_fraction=0.5))
    out = k.compute_fraction({"win_prob": 0.9, "odds": 10.0})
    assert out["full_kelly_fraction"] == pytest.approx(0.89)
    assert out["fractional_kelly_fraction"] == 0.5


def test_kelly_input_validation():
    k = KellyCriterion()
    with pytest.raises(ValueError):
        k.compute_fraction({"win_prob": 1.5, "odds": 2.0})
    with pytest.raises(ValueError):
        k.compute_fraction({"win_prob": 0.5, "odds": -1.0})
    with pytest.raises(ValueError):
        k.compute_fraction({"win_prob": 0.5})  # missing 'odds'


def test_kelly_portfolio_allocations_and_cash_reserve():
    k = KellyCriterion()
    out = k.compute_portfolio(
        {"assets": [{"win_prob": 0.6, "odds": 2.0}, {"win_prob": 0.6, "odds": 2.0}]}
    )
    assert out["allocations"] == pytest.approx([0.1, 0.1])
    assert out["total_allocated"] == pytest.approx(0.2)
    assert out["cash_reserve"] == pytest.approx(0.8)


def test_kelly_portfolio_normalizes_overallocation():
    # Many strong bets: raw fractions sum > 1 and must be normalized to 1.
    k = KellyCriterion(KellyConfig(fractional_kelly=1.0, max_fraction=0.5))
    assets = [{"win_prob": 0.9, "odds": 10.0}] * 4  # 4 x 0.5 = 2.0 raw
    out = k.compute_portfolio({"assets": assets})
    assert out["total_allocated"] == pytest.approx(1.0)
    assert out["cash_reserve"] == pytest.approx(0.0)


# ── SPFABellmanFord (alg_001) ─────────────────────────────────────────


def test_spfa_detects_arbitrage_triangle():
    # A->B->C->A multiplies to 1.02: a genuine negative cycle in -log space.
    algo = SPFABellmanFord(SPFAConfig(max_cycles=10))
    cycles = algo.find_negative_cycles(
        {"prices": {"A-B": 1.0, "B-C": 1.0, "C-A": 1.02}}
    )
    assert len(cycles) > 0
    # Every reported cycle involves only the three known currencies.
    for c in cycles:
        assert set(c.path) <= {"A", "B", "C"}


def test_spfa_no_cycles_on_fair_prices():
    # All rate products equal 1.0 exactly -> no negative cycle anywhere
    # (reverse edges are exact inverses).
    algo = SPFABellmanFord()
    cycles = algo.find_negative_cycles(
        {"prices": {"A-B": 1.0, "B-C": 1.0, "C-A": 1.0}}
    )
    assert cycles == []


def test_spfa_input_validation():
    algo = SPFABellmanFord()
    with pytest.raises(ValueError):
        algo.find_negative_cycles({})  # missing prices
    with pytest.raises(ValueError):
        algo.find_negative_cycles({"prices": {}})  # empty
    with pytest.raises(ValueError):
        algo.find_negative_cycles({"prices": {"AB": 1.0}})  # bad key format
    with pytest.raises(ValueError):
        algo.find_negative_cycles({"prices": {"A-B": -1.0}})  # bad rate


def test_spfa_reports_nonzero_profit_for_known_2pct_cycle():
    algo = SPFABellmanFord(SPFAConfig(max_cycles=5))
    cycles = algo.find_negative_cycles(
        {"prices": {"A-B": 1.0, "B-C": 1.0, "C-A": 1.02}}
    )
    assert cycles
    assert any(c.profit_pct > 0.0 for c in cycles)
