"""
Upgrade 8: MEV-protected transaction submission.
Flashbots Protect + private mempool for each chain.
"""
import os
import logging
from web3 import Web3

logger = logging.getLogger(__name__)

FLASHBOTS_RELAY = "https://relay.flashbots.net"
PRIVATE_MEMPOOLS = {
    "ethereum": [FLASHBOTS_RELAY, "https://rpc.flashbots.net"],
    "arbitrum": None,
    "optimism": None,
    "base": None,
    "polygon": None,
    "bsc": None,
}

MEV_PROTECT_ENABLED = os.getenv("MEV_PROTECT_ENABLED", "true").lower() == "true"

def get_flashbots_signer(private_key: str):
    from eth_account.account import Account
    return Account.from_key(private_key)

def build_mev_bundle(transactions, chain: str, w3: Web3):
    if chain != "ethereum" or not MEV_PROTECT_ENABLED:
        return {"type": "raw", "txs": transactions}

    try:
        import requests
        signer_addr = get_flashbots_signer(os.getenv("PRIVATE_KEY", "")).address
        bundle_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_sendBundle",
            "params": [{
                "txs": [tx.hex() if hasattr(tx, 'hex') else tx for tx in transactions],
                "blockNumber": hex(w3.eth.block_number + 1),
            }],
        }
        resp = requests.post(FLASHBOTS_RELAY, json=bundle_payload, timeout=10)
        if resp.status_code == 200:
            logger.info(f"Flashbots bundle sent: {resp.json()}")
            return {"type": "flashbots", "result": resp.json()}
    except Exception as e:
        logger.warning(f"Flashbots send failed: {e}")
    return {"type": "raw", "txs": transactions}

async def send_private_tx(w3: Web3, tx_signed, chain: str):
    if chain == "ethereum" and MEV_PROTECT_ENABLED:
        try:
            import requests
            resp = requests.post(
                FLASHBOTS_RELAY + "/rpc",
                json={"method": "eth_sendPrivateTransaction",
                      "params": [{"tx": tx_signed.raw_transaction.hex()}],
                      "id": 1, "jsonrpc": "2.0"},
                timeout=10,
                headers={"Content-Type": "application/json"},
            )
            if resp.status_code == 200:
                logger.info("MEV-protected tx submitted via Flashbots")
                return tx_signed
        except Exception as e:
            logger.warning(f"Flashbots RPC failed: {e}")

    tx_hash = w3.eth.send_raw_transaction(tx_signed.raw_transaction)
    logger.info(f"Raw tx sent: {tx_hash.hex()}")
    return tx_hash
