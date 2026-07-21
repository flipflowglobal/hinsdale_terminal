#!/usr/bin/env python3
"""
Ghost Keystore Migration — encrypt .env secrets into data/keystore.enc.

Run once:
    python ghost/migrate_keystore.py

This will:
1. Generate a GHOST_MASTER_KEY (Fernet-compatible)
2. Encrypt sensitive values into data/keystore.enc
3. Remove plaintext secrets from .env (replace with comments)
4. Add GHOST_MASTER_KEY to .env

After migration, restart services. The ghost module will auto-load
the keystore on startup and inject secrets into os.environ.
"""

import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
DOT_ENV = BASE / ".env"
KEYSTORE_PATH = BASE / "data" / "keystore.enc"

# Map .env keys -> keystore keys (using uppercase = env var names)
MIGRATE_KEYS = {
    "PRIVATE_KEY": "PRIVATE_KEY",
    "ALCHEMY_API_KEY": "ALCHEMY_API_KEY",
    "ALCHEMY_ETH_KEY": "ALCHEMY_ETH_KEY",
    "ETHERSCAN_API": "ETHERSCAN_API",
    "ALCHEMY_KEY": "ALCHEMY_KEY",
    "ANTHROPIC_API_KEY": "ANTHROPIC_API_KEY",
    "JWT_SECRET": "JWT_SECRET",
    "API_KEY": "API_KEY",
    "WALLET_ADDRESS": "WALLET_ADDRESS",
}


def _generate_master_key():
    from cryptography.fernet import Fernet
    return Fernet.generate_key().decode()


def _load_dotenv(path):
    result = {}
    if not path.exists():
        return result
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, _, v = line.partition("=")
        result[k.strip()] = v.strip().strip('"').strip("'")
    return result


def _update_dotenv(path, master_key):
    """Remove plaintext secrets, add GHOST_MASTER_KEY."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    secrets_keys = set(MIGRATE_KEYS.keys())

    new_lines = []
    for line in lines:
        stripped = line.strip()
        if "=" in stripped and not stripped.startswith("#"):
            k = stripped.split("=", 1)[0].strip()
            if k in secrets_keys:
                new_lines.append(f"# {k}=[migrated to data/keystore.enc]\n")
                continue
        new_lines.append(line)

    master_entry = f"\n# ── Ghost Keystore Master Key (auto-generated, keep secret!) ──\nGHOST_MASTER_KEY={master_key}\n"
    # Insert after the WALLET section
    insert_pos = 0
    for i, line in enumerate(new_lines):
        if "# ── WALLET" in line:
            insert_pos = i
            break
    new_lines.insert(insert_pos, master_entry)

    path.write_text("".join(new_lines), encoding="utf-8")


def main():
    print("=" * 60)
    print("  Ghost Keystore Migration")
    print("=" * 60)

    env = _load_dotenv(DOT_ENV)
    if not env:
        print("  ERROR: .env not found or empty")
        return 1

    print(f"\n  Found {len(env)} variables in .env")
    print(f"  Secrets to migrate: {len(MIGRATE_KEYS)}")

    # Generate master key
    master_key = _generate_master_key()
    print(f"\n  [1/4] Generated GHOST_MASTER_KEY")

    from modules.ghost.keystore import Keystore
    ks = Keystore.create(str(KEYSTORE_PATH), master_key)

    for env_key, ks_key in MIGRATE_KEYS.items():
        if env_key in env and env[env_key]:
            ks.set(ks_key, env[env_key])
            print(f"  [2/4] Packed {env_key}")
        else:
            print(f"  [SKIP] {env_key} not found in .env")

    ks.save()
    print(f"  [3/4] Keystore saved: {KEYSTORE_PATH}")

    _update_dotenv(DOT_ENV, master_key)
    print(f"  [4/4] .env updated: secrets removed, GHOST_MASTER_KEY added")

    print(f"\n  {'=' * 50}")
    print(f"  Migration complete. Restart services — ghost will")
    print(f"  auto-load keystore and inject secrets at startup.")
    print(f"  {'=' * 50}")

    # Verify
    ks2 = Keystore.load(str(KEYSTORE_PATH), master_key)
    loaded = ks2.all_keys()
    print(f"\n  Verification: {len(loaded)} secrets in keystore")
    for k in loaded:
        print(f"    [{chr(10003)}] {k}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
