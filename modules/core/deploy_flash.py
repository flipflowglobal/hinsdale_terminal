"""
JDL.X Flash Loan Contract Deployer
Compiles & deploys AureonFlashLoan{Factory,Receiver} to target chain.
"""

import os
import sys
import json
import time
from pathlib import Path
from dotenv import load_dotenv

BASE = Path(__file__).parent.parent
load_dotenv(BASE / ".env")

SOL_PATH = BASE / "contracts" / "AureonFlashLoanFactory.sol"
SOL_RECV = BASE / "contracts" / "AureonFlashLoanReceiver.sol"


def _get_web3(chain, rpc_url=None):
    from web3 import Web3
    try:
        from web3.middleware import ExtraDataToPOAMiddleware as geth_poa_middleware
    except ImportError:
        from web3.middleware import geth_poa_middleware
    url = rpc_url or os.getenv(f"{chain.upper()}_RPC", "")
    if not url:
        return None, "No RPC URL configured"
    w3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 30}))
    if not w3.is_connected():
        return None, f"Cannot connect to {url}"
    if chain in ("bsc", "polygon"):
        w3.middleware_onion.inject(geth_poa_middleware, layer=0)
    return w3, None


def compile_contract():
    """Compile Solidity contracts; returns (abi, bytecode) or raises."""
    import solcx
    solcx.install_solc(version="0.8.20", show_progress=False)
    solcx.set_solc_version("0.8.20")

    # Read and flatten imports
    sources = {}
    for sol_file in [SOL_RECV, SOL_PATH]:
        if sol_file.exists():
            sources[sol_file.name] = {"content": sol_file.read_text(encoding="utf-8")}

    compiled = solcx.compile_standard(
        {
            "language": "Solidity",
            "sources": sources,
            "settings": {
                "outputSelection": {"*": {"*": ["abi", "evm.bytecode.object"]}},
                "evmVersion": "paris",
            },
        },
        allow_paths=[str(BASE / "contracts")],
    )

    factory_key = "AureonFlashLoanFactory.sol:AureonFlashLoanFactory"
    receiver_key = "AureonFlashLoanReceiver.sol:AureonFlashLoanReceiver"

    for key, label in [(receiver_key, "Receiver"), (factory_key, "Factory")]:
        if key in compiled.get("contracts", {}):
            c = compiled["contracts"][key]["AureonFlashLoan" + label]
            return c["abi"], c["evm"]["bytecode"]["object"]

    raise RuntimeError("Compilation produced no output — check Solidity source")


def deploy(chain, rpc_url=None, gas_limit=4000000):
    """Deploy AureonFlashLoanReceiver to chain; returns (address, tx_hash)."""
    from web3 import Web3
    from eth_account import Account

    w3, err = _get_web3(chain, rpc_url)
    if err:
        return None, err

    pk = os.getenv("PRIVATE_KEY", "")
    if not pk:
        return None, "PRIVATE_KEY not set in .env"
    acct = Account.from_key(pk)
    sender = acct.address

    abi, bytecode = compile_contract()
    Contract = w3.eth.contract(abi=abi, bytecode=bytecode)

    nonce = w3.eth.get_transaction_count(Web3.to_checksum_address(sender))
    gas_price = w3.eth.gas_price

    construct_txn = Contract.constructor().build_transaction({
        "from": sender,
        "nonce": nonce,
        "gas": gas_limit,
        "gasPrice": gas_price,
        "chainId": w3.eth.chain_id,
    })

    signed = acct.sign_transaction(construct_txn)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

    if receipt.status != 1:
        return None, f"Deployment failed (tx: {tx_hash.hex()})"

    return receipt.contractAddress, tx_hash.hex()


if __name__ == "__main__":
    chain = sys.argv[1] if len(sys.argv) > 1 else "arbitrum"
    print(f"Deploying AureonFlashLoanReceiver to {chain}...")
    addr, tx = deploy(chain)
    if addr:
        print(f"Deployed at: {addr}")
        print(f"TX: {tx}")
        env_path = BASE / ".env"
        env_path.write_text(
            env_path.read_text() + f"\nFLASH_RECEIVER_ADDRESS={addr}\n"
        )
        print(f"Saved FLASH_RECEIVER_ADDRESS to .env")
    else:
        print(f"FAILED: {tx}")
