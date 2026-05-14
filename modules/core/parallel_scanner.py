"""
Upgrade 3: Parallel multi-chain scanner using ThreadPoolExecutor.
Scans all configured chains concurrently instead of sequentially.
"""
import os
import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

SCAN_CHAINS = os.getenv("SCAN_CHAINS", "arbitrum,optimism,base,polygon,ethereum,bsc").split(",")
MAX_WORKERS = int(os.getenv("SCAN_WORKERS", "6"))

class ParallelScanner:
    def __init__(self):
        self._executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)
        self._results = {}

    def scan_all(self, scan_fn, use_ga=False):
        futures = {}
        for chain in SCAN_CHAINS:
            if self._is_chain_disabled(chain):
                logger.debug(f"Skipping disabled chain: {chain}")
                continue
            fut = self._executor.submit(scan_fn, chain, use_ga)
            futures[fut] = chain

        results = {}
        for fut in as_completed(futures, timeout=30):
            chain = futures[fut]
            try:
                result = fut.result(timeout=5)
                results[chain] = result
                if result:
                    logger.info(f"[{chain}] Opportunity found: {result}")
            except Exception as e:
                logger.warning(f"[{chain}] Scan failed: {e}")
                results[chain] = None

        self._results = results
        return results

    def _is_chain_disabled(self, chain):
        return False

    def get_results(self):
        return self._results

    def shutdown(self):
        self._executor.shutdown(wait=False)

_parallel_scanner = ParallelScanner()

def get_scanner():
    return _parallel_scanner
