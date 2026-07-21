"""WalletConfig — wallet credentials and derived signing account.

Centralises how the execution layer obtains a private key, its address, and an
``eth_account`` signer. The key is taken from an explicit argument or the
``PRIVATE_KEY`` environment variable; it is never logged or included in repr.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from eth_account import Account
from eth_account.signers.local import LocalAccount


class WalletConfig:
    """Holds a wallet's signing key plus its derived address/account.

    Parameters
    ----------
    private_key:
        Hex private key (with or without ``0x``). Falls back to the
        ``PRIVATE_KEY`` env var when omitted.
    rpc_url:
        Optional RPC endpoint; falls back to the ``ETH_RPC`` env var.
    """

    def __init__(self, private_key: Optional[str] = None, rpc_url: Optional[str] = None) -> None:
        key = (private_key or os.getenv("PRIVATE_KEY", "")).strip()
        if not key:
            raise ValueError(
                "WalletConfig requires a private key (pass private_key or set PRIVATE_KEY)"
            )
        if not key.startswith("0x"):
            key = "0x" + key

        self.private_key: str = key
        self.account: LocalAccount = Account.from_key(key)
        self.address: str = self.account.address
        self.rpc_url: Optional[str] = rpc_url or os.getenv("ETH_RPC")

    def sign(self, tx: dict) -> Any:
        """Sign a transaction dict with this wallet's account."""
        return self.account.sign_transaction(tx)

    def __repr__(self) -> str:  # never expose the private key
        return f"WalletConfig(address={self.address})"
