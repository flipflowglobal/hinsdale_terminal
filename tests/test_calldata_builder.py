"""Tests for the pure, offline helpers in modules/compiler/calldata_builder.py.

Only stable pure helpers are exercised (SwapStep serialization and
encode_steps ABI round-trip). The transaction builders require a live
web3 provider (gas estimation, nonces) and are intentionally not tested
here. No network access is performed.
"""

import time

import pytest

web3 = pytest.importorskip("web3")
eth_abi = pytest.importorskip("eth_abi")

from modules.compiler.calldata_builder import DEX, SwapStep, encode_steps

# Well-known mainnet addresses (used only as constants — no RPC calls).
WETH_LOWER = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
WETH_CHECKSUM = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
USDC_LOWER = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
ROUTER_LOWER = "0xe592427a0aece92de3edee1f18e0157c05861564"


def _step(**overrides):
    base = dict(
        dex=DEX.UNI_V3,
        router=ROUTER_LOWER,
        token_in=WETH_LOWER,
        token_out=USDC_LOWER,
        amount_out_min=12345,
        fee=3000,
        deadline=1_700_000_000,
    )
    base.update(overrides)
    return SwapStep(**base)


def test_dex_constants_match_solidity_enum_order():
    assert (DEX.UNI_V3, DEX.SUSHI_V2, DEX.CURVE, DEX.BALANCER, DEX.CAMELOT) == (
        0,
        1,
        2,
        3,
        4,
    )


def test_swap_step_to_tuple_checksums_and_orders_fields():
    t = _step().to_tuple()
    assert t == (
        DEX.UNI_V3,
        "0xE592427A0AEce92De3Edee1F18E0157C05861564",  # checksummed router
        WETH_CHECKSUM,
        "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # checksummed USDC
        12345,
        3000,
        b"\x00" * 32,
        0,
        1,
        1_700_000_000,
    )


def test_swap_step_amount_out_min_passthrough():
    # The slippage guard (amountOutMin) must be carried through verbatim.
    assert _step(amount_out_min=0).to_tuple()[4] == 0
    big = 987_654_321_000_000_000_000
    assert _step(amount_out_min=big).to_tuple()[4] == big


def test_swap_step_resolved_deadline_auto():
    s = _step(deadline=0)
    now = int(time.time())
    resolved = s.resolved_deadline()
    # 0 means "auto": now + 120s (allow slack for slow CI).
    assert now + 110 <= resolved <= now + 130
    # Explicit deadlines are honored as-is.
    assert _step(deadline=42).resolved_deadline() == 42


def test_swap_step_balancer_pool_id_hex_string_normalized():
    s = _step(balancer_pool_id="0xdeadbeef")
    pool_id = s.to_tuple()[6]
    assert isinstance(pool_id, bytes)
    assert len(pool_id) == 32
    assert pool_id.startswith(bytes.fromhex("deadbeef"))
    assert pool_id[4:] == b"\x00" * 28


def test_encode_steps_abi_round_trip():
    steps = [
        _step(),
        _step(
            dex=DEX.SUSHI_V2,
            token_in=USDC_LOWER,
            token_out=WETH_LOWER,
            amount_out_min=777,
            fee=0,
            curve_i=2,
            curve_j=3,
            deadline=1_700_000_999,
        ),
    ]
    blob = encode_steps(steps)
    assert isinstance(blob, bytes) and len(blob) > 0

    step_type = "(uint8,address,address,address,uint256,uint24,bytes32,int128,int128,uint256)"
    (decoded,) = eth_abi.decode([f"{step_type}[]"], blob)
    assert len(decoded) == 2
    d0, d1 = decoded
    assert d0[0] == DEX.UNI_V3 and d1[0] == DEX.SUSHI_V2
    # Addresses come back lowercased from eth_abi; compare case-insensitively.
    assert d0[2].lower() == WETH_LOWER
    assert d1[2].lower() == USDC_LOWER
    assert d0[4] == 12345 and d1[4] == 777
    assert d1[7] == 2 and d1[8] == 3
    assert d0[9] == 1_700_000_000 and d1[9] == 1_700_000_999


def test_encode_steps_empty_list():
    blob = encode_steps([])
    step_type = "(uint8,address,address,address,uint256,uint24,bytes32,int128,int128,uint256)"
    (decoded,) = eth_abi.decode([f"{step_type}[]"], blob)
    assert decoded == ()
