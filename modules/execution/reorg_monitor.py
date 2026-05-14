"""ReorgMonitor — Monitor for chain reorganizations affecting transactions."""

import time
import threading
from dataclasses import dataclass
from typing import Optional


@dataclass
class ReorgAlert:
    tx_hash: str
    original_block: int
    original_hash: str
    current_block_hash: str
    depth: int


class ReorgMonitor:
    """Monitor block hashes for chain reorganizations."""

    def __init__(self, w3, depth: int = 10):
        self.w3 = w3
        self.depth = depth
        self._running = False
        self._thread = None
        self._block_cache = {}
        self.alerts = []

    def check_reorg(self, tx_hash: str, confirmed_block: int) -> Optional[ReorgAlert]:
        """Check if a reorg occurred affecting the given transaction.

        Compares block hashes from confirmed_block - depth to confirmed_block.
        If any block hash changed, a reorg was detected.
        """
        current = self.w3.eth.block_number
        start_block = max(0, confirmed_block - self.depth)

        for block_num in range(start_block, confirmed_block + 1):
            try:
                block = self.w3.eth.get_block(block_num)
                current_hash = block.get("hash", b"").hex() if hasattr(block.get("hash"), "hex") else str(block.get("hash", ""))
                cached = self._block_cache.get(block_num)
                if cached is None:
                    self._block_cache[block_num] = current_hash
                elif cached != current_hash:
                    alert = ReorgAlert(
                        tx_hash=tx_hash,
                        original_block=confirmed_block,
                        original_hash=cached,
                        current_block_hash=current_hash,
                        depth=block_num - confirmed_block,
                    )
                    self.alerts.append(alert)
                    self._block_cache[block_num] = current_hash
                    return alert
            except Exception:
                pass

        return None

    def start_monitoring(self, interval: float = 12.0):
        """Start background monitoring thread."""
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, args=(interval,), daemon=True)
        self._thread.start()

    def stop(self):
        """Stop background monitoring."""
        self._running = False

    def _monitor_loop(self, interval):
        while self._running:
            try:
                current = self.w3.eth.block_number
                for block_num in range(max(0, current - self.depth), current + 1):
                    block = self.w3.eth.get_block(block_num)
                    h = block.get("hash", b"").hex() if hasattr(block.get("hash"), "hex") else str(block.get("hash", ""))
                    cached = self._block_cache.get(block_num)
                    if cached is None:
                        self._block_cache[block_num] = h
                    elif cached != h:
                        self.alerts.append(ReorgAlert(
                            tx_hash="", original_block=block_num,
                            original_hash=cached, current_block_hash=h,
                            depth=0,
                        ))
            except Exception:
                pass
            time.sleep(interval)
