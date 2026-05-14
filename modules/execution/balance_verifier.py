"""BalanceVerifier — Check balances before/after transaction to verify PnL."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class BalanceSnapshot:
    eth: float
    tokens: dict  # address -> balance (as float in human-readable units)


class BalanceVerifier:
    """Snapshot and compare wallet balances for PnL verification."""

    def __init__(self, w3):
        self.w3 = w3
        self._decimals_cache = {}

    def _get_decimals(self, token_address: str) -> int:
        """Get token decimals from cache or on-chain."""
        from web3 import Web3
        addr = Web3.to_checksum_address(token_address)
        if addr in self._decimals_cache:
            return self._decimals_cache[addr]

        erc20_abi = '[{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"}]'
        contract = self.w3.eth.contract(address=addr, abi=erc20_abi)
        try:
            decimals = contract.functions.decimals().call()
        except Exception:
            decimals = 18
        self._decimals_cache[addr] = decimals
        return decimals

    def get_balances(self, address: str, tokens: Optional[list[str]] = None) -> BalanceSnapshot:
        """Get ETH and token balances at current block."""
        from web3 import Web3
        addr = Web3.to_checksum_address(address)

        eth_balance = self.w3.eth.get_balance(addr)
        eth_float = float(eth_balance) / 1e18

        token_balances = {}
        if tokens:
            erc20_abi = '[{"constant":true,"inputs":[{"name":"_owner","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}]'
            for token_addr in tokens:
                t_addr = Web3.to_checksum_address(token_addr)
                try:
                    contract = self.w3.eth.contract(address=t_addr, abi=erc20_abi)
                    bal = contract.functions.balanceOf(addr).call()
                    decimals = self._get_decimals(t_addr)
                    token_balances[token_addr] = float(bal) / (10 ** decimals)
                except Exception:
                    token_balances[token_addr] = 0.0

        return BalanceSnapshot(eth=eth_float, tokens=token_balances)

    def verify_pnl(self, before: BalanceSnapshot, after: BalanceSnapshot,
                   gas_cost_eth: float = 0.0, eth_price_usd: float = 0.0) -> dict:
        """Compare before/after balance snapshots to compute net PnL.

        Returns {
            "eth_change": float, "token_changes": dict,
            "gas_cost_eth": float, "gas_cost_usd": float,
            "net_pnl_eth": float, "net_pnl_usd": Optional[float],
        }
        """
        eth_change = after.eth - before.eth
        token_changes = {}
        for token, bal in after.tokens.items():
            before_bal = before.tokens.get(token, 0.0)
            token_changes[token] = bal - before_bal

        net_pnl_eth = eth_change - gas_cost_eth
        net_pnl_usd = net_pnl_eth * eth_price_usd if eth_price_usd > 0 else None
        gas_cost_usd = gas_cost_eth * eth_price_usd if eth_price_usd > 0 else None

        return {
            "eth_change": eth_change,
            "token_changes": token_changes,
            "gas_cost_eth": gas_cost_eth,
            "gas_cost_usd": gas_cost_usd,
            "net_pnl_eth": net_pnl_eth,
            "net_pnl_usd": net_pnl_usd,
        }
