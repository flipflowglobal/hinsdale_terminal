"""TxSimulator — Simulate transaction via eth_call before sending."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class SimulationResult:
    success: bool
    gas_used: int
    return_data: str
    error: Optional[str] = None


class TxSimulator:
    """Simulate transactions via eth_call on pending block."""

    def __init__(self, w3):
        self.w3 = w3

    def simulate(self, tx_params: dict) -> SimulationResult:
        """Call eth_call on pending block to simulate execution.

        tx_params: {
            "from": address,
            "to": address,
            "value": int (wei),
            "data": hex str,
            "gas": int (optional),
        }
        """
        sim = tx_params.copy()
        sim.setdefault("from", sim.get("from"))
        block = sim.pop("block", "pending")

        try:
            result = self.w3.eth.call(sim, block)
            gas_est = sim.get("gas", 0)
            return SimulationResult(success=True, gas_used=gas_est, return_data=result.hex())
        except Exception as e:
            err_str = str(e)
            return SimulationResult(success=False, gas_used=0, return_data="", error=err_str)

    def simulate_flash_loan(self, asset: str, amount: int, params: bytes, contract_addr: str) -> SimulationResult:
        """Simulate flash loan via static call to the receiver contract."""
        from eth_abi import encode
        data = encode(["address", "uint256", "bytes"], [asset, amount, params])
        from web3 import Web3
        tx = {
            "to": Web3.to_checksum_address(contract_addr),
            "data": "0x" + data.hex(),
            "gas": 1_000_000,
        }
        return self.simulate(tx)
