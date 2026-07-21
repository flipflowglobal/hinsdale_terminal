"""ProductionExecutor — Full verifiable transaction pipeline.

Pipeline: simulate → balance_before → build → sign → broadcast → verify → decode → balance_after → log

DRY_RUN defaults to True for safety. Override via config or env.
"""

import os, json, time, logging, threading
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

from web3 import Web3
from eth_account import Account

from modules.execution.tx_simulator import TxSimulator, SimulationResult
from modules.execution.tx_verifier import TxVerifier, VerificationResult
from modules.execution.event_decoder import EventDecoder
from modules.execution.balance_verifier import BalanceVerifier, BalanceSnapshot
from modules.execution.reorg_monitor import ReorgMonitor, ReorgAlert

logger = logging.getLogger("production_executor")

# Fallback gas limit used when eth_estimateGas fails: a sane baseline for a
# complex contract call (~250k gas) times a safety buffer. Overridable via env.
FALLBACK_GAS_BASELINE = int(os.getenv("FALLBACK_GAS_BASELINE", "250000"))
FALLBACK_GAS_SAFETY_MULTIPLIER = float(os.getenv("FALLBACK_GAS_SAFETY_MULTIPLIER", "2.0"))


@dataclass
class ExecutionLog:
    timestamp: float
    tx_hash: str
    chain_id: int
    chain_name: str
    action: str
    dry_run: bool
    simulation: Optional[dict] = None
    balance_before: Optional[dict] = None
    balance_after: Optional[dict] = None
    verification: Optional[dict] = None
    events: Optional[list] = None
    pnl: Optional[dict] = None
    reorg_alert: Optional[dict] = None
    error: Optional[str] = None


class ProductionExecutor:
    """Orchestrate full on-chain transaction lifecycle."""

    def __init__(self, w3: Web3, private_key: str, chain_id: int,
                 dry_run: bool = True, chain_name: str = "ethereum"):
        self.w3 = w3
        self.account = Account.from_key(private_key)
        self.address = self.account.address
        self.chain_id = chain_id
        self.chain_name = chain_name
        self.dry_run = dry_run

        self.simulator = TxSimulator(w3)
        self.verifier = TxVerifier(w3)
        self.event_decoder = EventDecoder(w3)
        self.balance_checker = BalanceVerifier(w3)
        self.reorg_monitor = ReorgMonitor(w3)

        self._nonce = None
        self._nonce_lock = threading.Lock()
        self.history: list[ExecutionLog] = []

        load_dotenv()
        if os.getenv("DRY_RUN", "true").lower() == "false":
            self.dry_run = False

    def _get_nonce(self) -> int:
        """Get next nonce, reconciling the local cache with the chain.

        Re-queries the pending nonce on every call and takes the max of
        (chain pending, local + 1) so concurrent sends or dropped txs can
        never cause a reused or skipped nonce. Thread-safe.
        """
        with self._nonce_lock:
            try:
                chain_nonce = self.w3.eth.get_transaction_count(self.address, "pending")
            except Exception as e:
                if not self.dry_run:
                    raise
                # Dry run may have no chain connection; fall back to local counter
                logger.warning(f"Nonce query failed in dry run, using local counter: {e}")
                chain_nonce = 0
            if self._nonce is None:
                self._nonce = chain_nonce
            else:
                self._nonce = max(self._nonce + 1, chain_nonce)
            return self._nonce

    def reset_nonce(self):
        """Force nonce refresh on next call."""
        with self._nonce_lock:
            self._nonce = None

    def execute(self, tx_params: dict, action: str = "transaction",
                tokens: Optional[list[str]] = None,
                eth_price_usd: float = 0.0,
                gas_limit_buffer: float = 1.2) -> ExecutionLog:
        """Execute full verification pipeline.

        tx_params: {
            "to": address,
            "data": hex string,
            "value": int (wei),
            "gas": Optional[int],
            "nonce": Optional[int],
        }

        Returns ExecutionLog with all pipeline stages.
        """
        log = ExecutionLog(
            timestamp=time.time(),
            tx_hash="",
            chain_id=self.chain_id,
            chain_name=self.chain_name,
            action=action,
            dry_run=self.dry_run,
        )

        try:
            # ── 1. Balance snapshot before
            log.balance_before = self._snapshot_dict(tokens)

            # ── 2. Build transaction
            tx = tx_params.copy()
            tx.setdefault("from", self.address)
            tx.setdefault("chainId", self.chain_id)
            if "nonce" not in tx:
                tx["nonce"] = self._get_nonce()
            if "gas" not in tx:
                try:
                    tx["gas"] = int(self.w3.eth.estimate_gas(tx) * gas_limit_buffer)
                except Exception as e:
                    tx["gas"] = int(FALLBACK_GAS_BASELINE * FALLBACK_GAS_SAFETY_MULTIPLIER)
                    logger.warning(
                        f"Gas estimation failed ({e}); using fallback gas limit {tx['gas']} "
                        f"({FALLBACK_GAS_BASELINE} baseline x {FALLBACK_GAS_SAFETY_MULTIPLIER} buffer)"
                    )

            # EIP-1559 fees
            try:
                fee_history = self.w3.eth.fee_history(4, "latest", [25.0, 75.0])
                base_fee = fee_history.get("baseFeePerGas", [20e9])[-1]
                priority = self.w3.eth.max_priority_fee
                tx["maxFeePerGas"] = int(base_fee * 1.5 + priority)
                tx["maxPriorityFeePerGas"] = int(priority)
            except Exception:
                pass

            # ── 3. Simulate
            sim = self.simulator.simulate(tx)
            log.simulation = {"success": sim.success, "gas_used": sim.gas_used,
                              "return_data": sim.return_data, "error": sim.error}

            if not sim.success and not self.dry_run:
                raise RuntimeError(f"Simulation failed: {sim.error}")

            # ── 4. Execute (if not dry run)
            if not self.dry_run:
                signed = self.account.sign_transaction(tx)
                tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
                tx_hash_hex = tx_hash.hex() if hasattr(tx_hash, "hex") else str(tx_hash)
                log.tx_hash = tx_hash_hex

                # ── 5. Verify receipt
                ver = self.verifier.verify_receipt(tx_hash_hex)
                log.verification = {
                    "block_number": ver.block_number,
                    "gas_used": ver.gas_used,
                    "gas_price_gwei": ver.effective_gas_price_gwei,
                    "status": ver.status,
                    "confirmations": ver.confirmations,
                }

                if not ver.status:
                    raise RuntimeError(f"Transaction reverted: {tx_hash_hex}")

                # ── 6. Decode events
                log.events = self.event_decoder.decode_tx_logs({
                    "logs": ver.logs,
                })

                # ── 7. Balance snapshot after
                log.balance_after = self._snapshot_dict(tokens)

                # ── 8. Compute PnL
                gas_cost_eth = (ver.gas_used * ver.effective_gas_price_gwei * 1e-9) if ver.effective_gas_price_gwei > 0 else 0.0
                before_obj = BalanceSnapshot(eth=log.balance_before.get("eth", 0.0),
                                              tokens={k: v for k, v in log.balance_before.items() if k != "eth"})
                after_obj = BalanceSnapshot(eth=log.balance_after.get("eth", 0.0),
                                             tokens={k: v for k, v in log.balance_after.items() if k != "eth"})
                log.pnl = self.balance_checker.verify_pnl(before_obj, after_obj, gas_cost_eth, eth_price_usd)

                # ── 9. Reorg check
                alert = self.reorg_monitor.check_reorg(tx_hash_hex, ver.block_number)
                if alert:
                    log.reorg_alert = {
                        "original_block": alert.original_block,
                        "depth": alert.depth,
                    }
            else:
                log.tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000000"
                log.verification = {"status": True, "dry_run": True}

        except Exception as e:
            log.error = str(e)
            logger.error(f"Execution failed: {e}")

        self.history.append(log)
        return log

    def _snapshot_dict(self, tokens: Optional[list[str]] = None) -> dict:
        """Get balance snapshot as flat dict."""
        snap = self.balance_checker.get_balances(self.address, tokens)
        result = {"eth": snap.eth}
        for addr, bal in snap.tokens.items():
            result[addr] = bal
        return result

    @property
    def last_log(self) -> Optional[ExecutionLog]:
        return self.history[-1] if self.history else None

    def summary(self) -> dict:
        """Return execution summary for terminal display."""
        total = len(self.history)
        succeeded = sum(1 for h in self.history if h.verification and h.verification.get("status", False))
        failed = sum(1 for h in self.history if h.error)
        dry_runs = sum(1 for h in self.history if h.dry_run)
        total_pnl = sum(h.pnl.get("net_pnl_eth", 0.0) for h in self.history if h.pnl)
        return {
            "total_executions": total,
            "succeeded": succeeded,
            "failed": failed,
            "dry_runs": dry_runs,
            "total_pnl_eth": total_pnl,
            "address": self.address,
            "dry_run": self.dry_run,
            "chain": self.chain_name,
        }
