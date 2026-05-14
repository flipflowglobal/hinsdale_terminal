"""Transaction monitor — polls for on-chain receipts with configurable retry."""

import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)

_POLL_INTERVAL = 2.0
_MAX_RETRIES = 60
_MAX_WATCHED = 500


class TxMonitor:
    def __init__(self, w3_manager=None):
        self._w3m = w3_manager
        self._watched: dict[str, Optional[dict]] = {}

    def _get_w3(self):
        if self._w3m is None:
            return None
        try:
            return self._w3m.get_connection()
        except Exception:
            return None

    def watch(self, tx_hash: str) -> dict:
        if not tx_hash or tx_hash == "0x" + "0" * 64 or tx_hash == "0x" + "d" * 64:
            return {"status": "skipped", "tx_hash": tx_hash}
        if len(self._watched) > _MAX_WATCHED:
            oldest = next(iter(self._watched))
            self._watched.pop(oldest, None)
        if tx_hash not in self._watched:
            self._watched[tx_hash] = None
        logger.info(f"Watching tx: {tx_hash[:18]}…")
        return {"status": "watching", "tx_hash": tx_hash}

    def get_receipt(self, tx_hash: str) -> Optional[dict]:
        if tx_hash in self._watched and self._watched[tx_hash] is not None:
            return self._watched[tx_hash]
        w3 = self._get_w3()
        if w3 is None:
            return None
        for attempt in range(_MAX_RETRIES):
            try:
                receipt = w3.eth.get_transaction_receipt(tx_hash)
                if receipt is not None:
                    result = {
                        "tx_hash": tx_hash,
                        "block_number": receipt["blockNumber"],
                        "gas_used": receipt["gasUsed"],
                        "status": "confirmed" if receipt["status"] == 1 else "failed",
                        "block_hash": receipt["blockHash"].hex(),
                    }
                    self._watched[tx_hash] = result
                    return result
            except Exception:
                pass
            if attempt < _MAX_RETRIES - 1:
                time.sleep(_POLL_INTERVAL)
        logger.warning(f"Receipt not found for {tx_hash[:18]}… after {_MAX_RETRIES * _POLL_INTERVAL:.0f}s")
        self._watched[tx_hash] = {"tx_hash": tx_hash, "status": "not_found"}
        return self._watched[tx_hash]
