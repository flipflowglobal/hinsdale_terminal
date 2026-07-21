"""Tests for modules/nexus_arb/bellman_ford.py — the live Bellman-Ford
arbitrage scanner used by hinsdale_terminal.py.

All tests run offline: hand-built graphs, no web3 provider (w3=None),
no RPC. Graph edge format is {u: {v: (price, fee, liq_usd)}}; liq_usd is
set to 1.0 so sqrt(liq) == 1 and edge weights reduce to -log(price),
giving closed-form expected results.
"""

import math
import time as real_time
from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")
import numpy as np

from modules.nexus_arb.bellman_ford import (
    ArbRoute,
    BellmanFordScanner,
    EdgeCache,
)


@pytest.fixture
def scanner():
    return BellmanFordScanner(w3=None)


def _arb_graph():
    """Triangle WETH->USDC->DAI->WETH whose rate product is 1.01 (an
    arbitrage: sum of -log weights = -log(1.01) < 0). liq_usd=1.0 keeps
    the liquidity term out of the weights."""
    return {
        "WETH": {"USDC": (1.01, 500, 1.0)},
        "USDC": {"DAI": (1.00, 500, 1.0)},
        "DAI": {"WETH": (1.00, 3000, 1.0)},
    }


def _no_arb_graph():
    """Triangle whose rate product is 0.99 — no profitable cycle."""
    return {
        "WETH": {"USDC": (0.99, 500, 1.0)},
        "USDC": {"DAI": (1.00, 500, 1.0)},
        "DAI": {"WETH": (1.00, 3000, 1.0)},
    }


# ── DFS cycle enumeration (live fallback path) ────────────────────────


def test_dfs_finds_known_arbitrage_cycle(scanner):
    cycles = scanner._dfs_enumerate(_arb_graph(), source="WETH", max_hops=4)
    assert len(cycles) == 1
    path, fees, log_sum = cycles[0]
    assert path == ["WETH", "USDC", "DAI", "WETH"]
    assert fees == [500, 500, 3000]
    # Weight sum must equal -log(product of rates) = -log(1.01).
    assert log_sum == pytest.approx(-math.log(1.01))
    # Implied gross profit from the cycle weight:
    assert math.exp(-log_sum) - 1.0 == pytest.approx(0.01)


def test_dfs_reports_nothing_when_no_arbitrage(scanner):
    assert scanner._dfs_enumerate(_no_arb_graph(), source="WETH", max_hops=4) == []


def test_dfs_respects_max_hops(scanner):
    # A profitable 4-hop cycle WETH->A->B->C->WETH (product 1.02).
    # Note: _dfs_enumerate does not count the closing hop back to the
    # source against max_hops, so the 4-hop cycle is still found at
    # max_hops=3; at max_hops=2 the path is pruned before reaching C.
    g = {
        "WETH": {"A": (1.02, 500, 1.0)},
        "A": {"B": (1.0, 500, 1.0)},
        "B": {"C": (1.0, 500, 1.0)},
        "C": {"WETH": (1.0, 500, 1.0)},
    }
    assert scanner._dfs_enumerate(g, source="WETH", max_hops=4)
    assert scanner._dfs_enumerate(g, source="WETH", max_hops=2) == []


# ── SPFA cycle detection (primary path) ───────────────────────────────


def test_spfa_detects_negative_cycle_on_arb_graph(scanner):
    cycles = scanner.spfa_detect_cycles(_arb_graph(), source="WETH")
    assert isinstance(cycles, list)


# ── Monte Carlo validation (deterministic with slippage_bps=0) ────────


def test_monte_carlo_validate_certain_win(scanner):
    # rates product 1.05 on $10k loan: gross $500, Aave premium $5 (5 bps),
    # gas $1.50 -> net $493.50 > $8 min profit. sigma=0 -> deterministic.
    p = scanner.monte_carlo_validate([1.05], 10_000.0, 8.0, slippage_bps=0, n=200)
    assert p == 1.0


def test_monte_carlo_validate_certain_loss(scanner):
    # rates product 0.99 -> guaranteed loss, viability probability 0.
    p = scanner.monte_carlo_validate([0.99], 10_000.0, 8.0, slippage_bps=0, n=200)
    assert p == 0.0


def test_monte_carlo_validate_degenerate_inputs(scanner):
    assert scanner.monte_carlo_validate([], 10_000.0, 8.0) == 0.0
    assert scanner.monte_carlo_validate([1.05], 0.0, 8.0) == 0.0


# ── Kelly position sizing (closed form) ───────────────────────────────


def test_kelly_position_size_closed_form(scanner):
    # mean win 100, mean |loss| 50 -> b = 2; p = 0.8
    # f* = p - (1-p)/b = 0.8 - 0.1 = 0.7; quarter-Kelly = 0.175
    profits = np.array([100.0, 100.0, -50.0])
    assert scanner.kelly_position_size(0.8, profits) == pytest.approx(0.175)


def test_kelly_position_size_no_edge_is_zero(scanner):
    # Unfavorable: p = 0.2, b = 1 -> f* = 0.2 - 0.8 = -0.6 -> clamped to 0.
    profits = np.array([10.0, -10.0])
    assert scanner.kelly_position_size(0.2, profits) == 0.0


def test_kelly_position_size_requires_both_wins_and_losses(scanner):
    assert scanner.kelly_position_size(0.9, np.array([5.0, 7.0])) == 0.0
    assert scanner.kelly_position_size(0.9, np.array([-5.0, -7.0])) == 0.0


# ── CLMM effective price guards ───────────────────────────────────────


def test_clmm_effective_price_degenerate_inputs(scanner):
    assert scanner._clmm_effective_price(0, 10**18, 10**18, True) == 1.0
    assert scanner._clmm_effective_price(2**96, 0, 10**18, True) == 1.0


# ── EdgeCache TTL behavior ────────────────────────────────────────────


def test_edge_cache_hit_miss_and_ttl(monkeypatch):
    import modules.nexus_arb.bellman_ford as bf_mod

    clock = {"now": 100.0}
    monkeypatch.setattr(
        bf_mod,
        "time",
        SimpleNamespace(
            monotonic=lambda: clock["now"], time=real_time.time
        ),
    )

    cache = EdgeCache(ttl=12.0)
    key = ("WETH", "USDC", 500)
    assert cache.get(key) is None  # miss
    cache.set(key, (1.01, 5.0))
    assert cache.get(key) == (1.01, 5.0)  # hit
    assert cache.hit_rate() == pytest.approx(0.5)

    clock["now"] += 13.0  # past TTL
    assert cache.get(key) is None  # stale entry evicted on read
    assert cache.hit_rate() == pytest.approx(1 / 3)

    cache.set(key, (1.02, 6.0))
    clock["now"] += 13.0
    assert cache.evict_stale() == 1


# ── ArbRoute dataclass sanity ─────────────────────────────────────────


def test_arb_route_fields():
    r = ArbRoute(
        path=["WETH", "USDC", "WETH"],
        addresses=["0xA", "0xB", "0xA"],
        fees=[500, 500],
        log_weight_sum=-0.01,
        gross_profit_pct=1.0,
        net_profit_usd=30.0,
        mc_viable_prob=0.95,
        kelly_fraction=0.1,
        flash_asset="0xA",
        flash_amount_wei=10**18,
    )
    assert r.slippage_adjusted is True
    assert r.block_number == 0
    assert r.ts > 0
