"""
Ghost RPC URL Builder — constructs RPC endpoints from keystore API keys.

Replaces hardcoded Alchemy API keys in .env RPC URLs with
dynamically-constructed URLs from keystore.

Usage:
    from modules.ghost.rpc_builder import build_rpc_urls
    rpcs = build_rpc_urls()
    os.environ["ETH_RPC"] = rpcs["ETH_RPC"]
"""

import os
import logging

logger = logging.getLogger("ghost.rpc_builder")

ALCHEMY_CHAINS = {
    "ETH_RPC":         "https://eth-mainnet.g.alchemy.com/v2/{key}",
    "ARBITRUM_RPC":    "https://arb-mainnet.g.alchemy.com/v2/{key}",
    "OPTIMISM_RPC":    "https://opt-mainnet.g.alchemy.com/v2/{key}",
    "BASE_RPC":        "https://base-mainnet.g.alchemy.com/v2/{key}",
    "POLYGON_RPC":     "https://polygon-mainnet.g.alchemy.com/v2/{key}",
    "SOLANA_RPC":      "https://solana-mainnet.g.alchemy.com/v2/{key}",
    "STARKNET_RPC":    "https://starknet-mainnet.g.alchemy.com/starknet/version/rpc/v0_10/{key}",
    "FLOW_RPC":        "https://flow-mainnet.g.alchemy.com/v2/{key}",
    "POLYGON_ZKEVM_RPC": "https://polygonzkevm-mainnet.g.alchemy.com/v2/{key}",
    "ARBNOVA_RPC":     "https://arbnova-mainnet.g.alchemy.com/v2/{key}",
    "OPBNB_RPC":       "https://opbnb-mainnet.g.alchemy.com/v2/{key}",
    "UNICHAIN_RPC":    "https://unichain-mainnet.g.alchemy.com/v2/{key}",
    "MONAD_RPC":       "https://monad-mainnet.g.alchemy.com/v2/{key}",
    "BITCOIN_RPC":     "https://bitcoin-mainnet.g.alchemy.com/v2/{key}",
    "ETH_BEACON_RPC":  "https://eth-mainnetbeacon.g.alchemy.com/v2/{key}",
    "ETH_HOODI_RPC":   "https://eth-hoodi.g.alchemy.com/v2/{key}",
    "ASTAR_RPC":       "https://astar-mainnet.g.alchemy.com/v2/{key}",
}


def build_rpc_urls(alchemy_key=None):
    if alchemy_key is None:
        alchemy_key = os.environ.get("ALCHEMY_KEY") or os.environ.get("ALCHEMY_API_KEY")
    if not alchemy_key:
        logger.warning("No Alchemy key found — RPC URLs remain unchanged")
        return {}

    urls = {}
    for env_key, template in ALCHEMY_CHAINS.items():
        urls[env_key] = template.format(key=alchemy_key)
    return urls


def inject_rpc_urls(alchemy_key=None):
    urls = build_rpc_urls(alchemy_key)
    for k, v in urls.items():
        os.environ.setdefault(k, v)
    logger.info("Injected %d Alchemy RPC URLs into os.environ", len(urls))
    return urls
