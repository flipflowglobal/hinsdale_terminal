"""TxVerifier — Verify on-chain transaction execution."""

import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class VerificationResult:
    tx_hash: str
    status: bool
    block_number: int
    gas_used: int
    gas_limit: int
    effective_gas_price_gwei: float
    logs: list
    confirmations: int
    success: bool


class TxVerifier:
    """Verify transaction receipts on-chain."""

    def __init__(self, w3):
        self.w3 = w3

    def verify_receipt(self, tx_hash: str, timeout: float = 120.0, poll_interval: float = 2.0) -> VerificationResult:
        """Wait for receipt and verify transaction.

        Returns VerificationResult with status and details.
        """
        from web3 import Web3
        tx_hash_bytes = Web3.to_bytes(hexstr=tx_hash) if isinstance(tx_hash, str) else tx_hash

        start = time.time()
        receipt = None
        while time.time() - start < timeout:
            try:
                receipt = self.w3.eth.get_transaction_receipt(tx_hash_bytes)
                if receipt is not None:
                    break
            except Exception:
                pass
            time.sleep(poll_interval)

        if receipt is None:
            return VerificationResult(
                tx_hash=tx_hash, status=False, block_number=0, gas_used=0,
                gas_limit=0, effective_gas_price_gwei=0.0, logs=[],
                confirmations=0, success=False,
            )

        status = receipt.get("status", 0)
        block_num = receipt.get("blockNumber", 0)
        current_block = self.w3.eth.block_number
        confirmations = current_block - block_num if block_num > 0 else 0

        gas_price = receipt.get("effectiveGasPrice", 0)
        gas_price_gwei = float(gas_price) / 1e9 if gas_price else 0.0

        return VerificationResult(
            tx_hash=tx_hash,
            status=bool(status),
            block_number=block_num,
            gas_used=receipt.get("gasUsed", 0),
            gas_limit=receipt.get("gasLimit", receipt.get("gasUsed", 0)),
            effective_gas_price_gwei=gas_price_gwei,
            logs=receipt.get("logs", []),
            confirmations=confirmations,
            success=bool(status),
        )

    def wait_confirmations(self, tx_hash: str, required: int = 2, timeout: float = 300.0) -> bool:
        """Wait for N block confirmations."""
        from web3 import Web3
        tx_hash_bytes = Web3.to_bytes(hexstr=tx_hash) if isinstance(tx_hash, str) else tx_hash
        start_block = self.w3.eth.block_number
        start = time.time()

        while time.time() - start < timeout:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash_bytes)
            if receipt:
                tx_block = receipt.get("blockNumber", 0)
                current = self.w3.eth.block_number
                if current - tx_block >= required:
                    return True
            time.sleep(12.0)  # wait for next block
        return False
