"""Price fetcher — live on-chain quotes via Uniswap V3 pool slot0 + multicall."""

import logging
import os
import time
from typing import Optional
from web3 import Web3

logger = logging.getLogger(__name__)

_SLOT0_SELECTOR = "0x3850c7bd"
_CACHE_TTL = 15.0
_DECIMALS_ABI = '[{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"}]'


class PriceFetcher:
    def __init__(self, w3_manager=None, multicall=None, config=None):
        self._w3m = w3_manager
        self._mc = multicall
        self._config = config
        self._gas = None
        self._cache: dict[str, tuple[float, float]] = {}
        self._decimals_cache: dict[str, int] = {}

    def _get_w3(self):
        if self._w3m is None:
            return None
        try:
            return self._w3m.get_connection()
        except Exception:
            return None

    def _pool_rate(self, token_in: str, token_out: str, pool_addr: str) -> Optional[float]:
        cache_key = f"{token_in}→{token_out}@{pool_addr}"
        now = time.monotonic()
        cached = self._cache.get(cache_key)
        if cached and (now - cached[1]) < _CACHE_TTL:
            return cached[0]

        w3 = self._get_w3()
        if w3 is None:
            return None

        try:
            pool = Web3.to_checksum_address(pool_addr)
            slot0_data = w3.eth.call({
                "to": pool,
                "data": _SLOT0_SELECTOR,
            })
            if not slot0_data or len(slot0_data) < 66:
                return None

            sqrt_price_x96 = int(slot0_data.hex()[:66], 16) if isinstance(slot0_data, bytes) else int(slot0_data[2:66], 16)
            if sqrt_price_x96 == 0:
                return None

            rate = (sqrt_price_x96 / 2 ** 96) ** 2

            # Adjust for token decimals if we have them
            dec_in = self._get_decimals(token_in, w3)
            dec_out = self._get_decimals(token_out, w3)
            if dec_in is not None and dec_out is not None:
                rate *= 10 ** (dec_in - dec_out)

            self._cache[cache_key] = (rate, now)
            return rate
        except Exception as exc:
            logger.debug(f"slot0 failed for {pool_addr}: {exc}")
            return None

    def _get_decimals(self, token: str, w3) -> Optional[int]:
        if token in self._decimals_cache:
            return self._decimals_cache[token]
        try:
            addr = Web3.to_checksum_address(token)
            data = w3.eth.call({"to": addr, "data": "0x313ce567"})
            dec = int(data.hex()[-2:], 16) if isinstance(data, bytes) else int(data[-2:], 16) if data else 18
            self._decimals_cache[token] = dec
            return dec
        except Exception:
            return 18

    def fetch_all_quotes(self) -> dict:
        w3 = self._get_w3()
        if w3 is None:
            logger.debug("PriceFetcher: no Web3 connection")
            return {}

        pools = self._load_pools()
        if not pools:
            logger.debug("PriceFetcher: no pools to quote")
            return {}

        quote_map = {}
        for token_in, token_out, pool_addr in pools:
            rate = self._pool_rate(token_in, token_out, pool_addr)
            if rate is not None and rate > 0:
                quote_map[(token_in, token_out, pool_addr)] = rate
        logger.debug(f"PriceFetcher: {len(quote_map)}/{len(pools)} quotes fetched")
        return quote_map

    def fetch_quote(self, token_in: str, token_out: str, pool: str) -> Optional[float]:
        return self._pool_rate(token_in, token_out, pool)

    def _load_pools(self) -> list[tuple[str, str, str]]:
        pools: list[tuple[str, str, str]] = []
        if self._config and hasattr(self._config, 'pools'):
            pools.extend(self._config.pools)
        env_pools = os.getenv("POOLS", "")
        if env_pools:
            for entry in env_pools.split(";"):
                parts = entry.strip().split(",")
                if len(parts) == 3:
                    pools.append((parts[0].strip(), parts[1].strip(), parts[2].strip()))
        return pools
