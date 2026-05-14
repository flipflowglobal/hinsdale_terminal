"""EventDecoder — Decode EVM event logs from transaction receipts."""

from typing import Optional
from eth_abi import decode
from eth_abi.exceptions import DecodingError
from hexbytes import HexBytes


# Known event signatures (topic0)
KNOWN_EVENTS = {
    # Aave V3 FlashLoan
    "0xefefaba5e921573100900a74ad700b82f5a64d9e465c5f7e7a6bfe820f1ec71a": {
        "name": "FlashLoan",
        "params": ["address", "address", "uint256", "uint256", "uint16"],
        "fields": ["target", "initiator", "asset", "amount", "premium", "referralCode"],
    },
    # Uniswap V3 Swap
    "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67": {
        "name": "Swap",
        "params": ["address", "int256", "int256", "uint160", "uint128", "int24"],
        "fields": ["sender", "recipient", "amount0", "amount1", "sqrtPriceX96", "liquidity", "tick"],
    },
    # Transfer (ERC-20)
    "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef": {
        "name": "Transfer",
        "params": ["address", "address", "uint256"],
        "fields": ["from", "to", "value"],
    },
    # Approval (ERC-20)
    "0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925": {
        "name": "Approval",
        "params": ["address", "address", "uint256"],
        "fields": ["owner", "spender", "value"],
    },
}


class EventDecoder:
    """Decode EVM event logs from transaction receipts."""

    def __init__(self, w3=None):
        self.w3 = w3

    def decode_log(self, log_entry: dict) -> Optional[dict]:
        """Decode a single log entry given its known signature.

        Returns {"name": str, "address": str, "args": dict, "topics": list}
        """
        topic0 = log_entry.get("topics", [None])[0]
        if not topic0:
            return None
        if isinstance(topic0, HexBytes):
            topic0_hex = topic0.hex()
        else:
            topic0_hex = HexBytes(topic0).hex() if isinstance(topic0, (bytes, bytearray)) else str(topic0)

        spec = KNOWN_EVENTS.get(topic0_hex)
        if not spec:
            return None

        try:
            data_hex = log_entry.get("data", "")
            if isinstance(data_hex, HexBytes):
                data_bytes = data_hex
            else:
                data_bytes = HexBytes(data_hex) if data_hex else b""

            decoded = decode(spec["params"], data_bytes)
        except (DecodingError, Exception):
            decoded = tuple()

        args = {}
        for i, field in enumerate(spec["fields"]):
            args[field] = decoded[i] if i < len(decoded) else None

        if log_entry.get("topics"):
            for j, topic in enumerate(log_entry["topics"][1:], 1):
                if j <= len(spec["fields"]):
                    tp = bytes(topic) if hasattr(topic, "hex") else HexBytes(topic)
                    if len(tp) == 32:
                        args[spec["fields"][j - 1]] = int.from_bytes(tp, "big")

        return {
            "name": spec["name"],
            "address": log_entry.get("address", ""),
            "args": args,
            "topics": [HexBytes(t).hex() if hasattr(t, "hex") else t for t in log_entry.get("topics", [])],
        }

    def decode_tx_logs(self, receipt: dict, contract_abi: Optional[list] = None) -> list[dict]:
        """Decode all logs in a transaction receipt."""
        results = []
        for log in receipt.get("logs", []):
            decoded = self.decode_log(log)
            if decoded:
                results.append(decoded)
        return results
