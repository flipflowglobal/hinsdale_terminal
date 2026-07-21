"""
Upgrade 8: MEV-protected transaction submission.
Flashbots Protect + private mempool for each chain.
"""
import os
import json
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

def _get_signing_account(private_key: str | None = None):
    """Return the Flashbots signing account, or None if no key is configured.

    Uses the same key source as the rest of the module (PRIVATE_KEY env var)
    unless an explicit key is passed. Never hardcode a key here.
    """
    key = private_key or os.getenv("PRIVATE_KEY", "")
    if not key:
        return None
    try:
        return get_flashbots_signer(key)
    except Exception as e:
        logger.warning(f"Invalid Flashbots signing key: {e}")
        return None

def _flashbots_headers(body: str, signer) -> dict:
    """Build headers for a Flashbots relay request.

    X-Flashbots-Signature = "<signer_address>:<signature>" where the
    signature is the EIP-191 personal_sign of the keccak256 hash of the
    JSON request body, hex-encoded.
    """
    from eth_account.messages import encode_defunct
    body_hash = Web3.to_hex(Web3.keccak(text=body))
    message = encode_defunct(text=body_hash)
    signature = Web3.to_hex(signer.sign_message(message).signature)
    return {
        "Content-Type": "application/json",
        "X-Flashbots-Signature": f"{signer.address}:{signature}",
    }

def build_mev_bundle(transactions, chain: str, w3: Web3, private_key: str | None = None):
    if chain != "ethereum" or not MEV_PROTECT_ENABLED:
        return {"type": "raw", "txs": transactions}

    try:
        import requests
        signer = _get_signing_account(private_key)
        if signer is None:
            logger.warning(
                "MEV protection DISABLED: no Flashbots signing key available "
                "(set PRIVATE_KEY); bundle will go to the PUBLIC mempool"
            )
            return {"type": "raw", "txs": transactions}

        bundle_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_sendBundle",
            "params": [{
                "txs": [tx.hex() if hasattr(tx, 'hex') else tx for tx in transactions],
                "blockNumber": hex(w3.eth.block_number + 1),
            }],
        }
        body = json.dumps(bundle_payload)
        resp = requests.post(
            FLASHBOTS_RELAY,
            data=body,
            headers=_flashbots_headers(body, signer),
            timeout=10,
        )
        if resp.status_code == 200:
            logger.info(f"Flashbots bundle sent: {resp.json()}")
            return {"type": "flashbots", "result": resp.json()}
        logger.warning(
            f"Flashbots relay rejected bundle (HTTP {resp.status_code}): {resp.text}"
        )
    except Exception as e:
        logger.warning(f"Flashbots send failed: {e}")

    logger.warning(
        "Falling back to PUBLIC mempool for bundle — MEV protection is NOT active"
    )
    return {"type": "raw", "txs": transactions}

async def send_private_tx(w3: Web3, tx_signed, chain: str, private_key: str | None = None):
    if chain == "ethereum" and MEV_PROTECT_ENABLED:
        try:
            import requests
            signer = _get_signing_account(private_key)
            if signer is None:
                logger.warning(
                    "MEV protection DISABLED: no Flashbots signing key available "
                    "(set PRIVATE_KEY); tx will go to the PUBLIC mempool"
                )
            else:
                body = json.dumps({
                    "method": "eth_sendPrivateTransaction",
                    "params": [{"tx": tx_signed.raw_transaction.hex()}],
                    "id": 1, "jsonrpc": "2.0",
                })
                resp = requests.post(
                    FLASHBOTS_RELAY + "/rpc",
                    data=body,
                    timeout=10,
                    headers=_flashbots_headers(body, signer),
                )
                if resp.status_code == 200:
                    logger.info("MEV-protected tx submitted via Flashbots")
                    return tx_signed
                logger.warning(
                    f"Flashbots relay rejected private tx (HTTP {resp.status_code}): {resp.text}"
                )
        except Exception as e:
            logger.warning(f"Flashbots RPC failed: {e}")
        logger.warning(
            "Falling back to PUBLIC mempool — MEV protection is NOT active for this tx"
        )

    tx_hash = w3.eth.send_raw_transaction(tx_signed.raw_transaction)
    logger.info(f"Raw tx sent: {tx_hash.hex()}")
    return tx_hash
