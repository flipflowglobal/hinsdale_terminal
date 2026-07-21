"""
Ghost OpSec Layer — hidden presence, full capabilities.

Additive monkey-patch layer that transparently applies:
  - SOCKS5 proxy chain for all outbound HTTP
  - Random browser User-Agent / header rotation
  - Jitter on all timing intervals
  - Auto-load encrypted keystore into os.environ
  - SQLite encryption wrapper

Usage (single import at entrypoint):
    from modules.ghost import apply_ghost_patches
    apply_ghost_patches()
"""

import os
import logging
from pathlib import Path

logger = logging.getLogger("ghost")


def _auto_load_keystore():
    """Load encrypted keystore and inject secrets into os.environ."""
    master_key = os.getenv("GHOST_MASTER_KEY", "")
    if not master_key:
        return
    keystore_path = Path(__file__).resolve().parent.parent / "data" / "keystore.enc"
    if not keystore_path.exists():
        logger.warning("GHOST_MASTER_KEY set but keystore not found: %s", keystore_path)
        return
    try:
        from modules.ghost.keystore import Keystore
        ks = Keystore.load(str(keystore_path), master_key)
        ks.export_env(prefix="")
        logger.info("Keystore loaded — %d secrets injected into os.environ", len(ks.all_keys()))
    except Exception as ex:
        logger.error("Keystore load failed: %s", ex)


def apply_ghost_patches(proxy_list=None):
    _auto_load_keystore()

    # Inject RPC URLs from keystore (replaces hardcoded API keys in .env)
    from modules.ghost.rpc_builder import inject_rpc_urls as _inject_rpc
    _inject_rpc()

    from modules.ghost.proxy import patch_requests as _patch_proxy
    from modules.ghost.headers import patch_headers as _patch_headers
    from modules.ghost.jitter import patch_time_sleep as _patch_jitter

    _patch_proxy(proxy_list)
    _patch_headers()
    _patch_jitter()
    logger.info("Ghost opsec patches active — proxy, headers, jitter, RPC builder")
