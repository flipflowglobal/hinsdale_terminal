"""
Ghost Proxy Chain — route all outbound HTTP through SOCKS5 proxies.

Usage:
    from modules.ghost.proxy import patch_requests
    patch_requests(["socks5://host1:1080", "socks5://host2:1080"])
"""

import os
import random
import threading
import logging

logger = logging.getLogger("ghost.proxy")

_PROXY_LIST = []
_PROXY_INDEX = 0
_PROXY_LOCK = threading.Lock()


def load_proxy_list():
    """Load proxy list from GHOST_PROXIES env var (comma-separated)."""
    raw = os.getenv("GHOST_PROXIES", "")
    if raw:
        return [p.strip() for p in raw.split(",") if p.strip()]
    return []


def get_proxy():
    """Round-robin proxy selection."""
    proxies = _PROXY_LIST or load_proxy_list()
    if not proxies:
        return None
    with _PROXY_LOCK:
        idx = _PROXY_INDEX % len(proxies)
        _PROXY_INDEX += 1
    proxy = proxies[idx]
    return {"http": proxy, "https": proxy}


def patch_requests(proxy_list=None):
    """Monkey-patch requests.Session.request to route through proxy chain."""
    if proxy_list:
        _PROXY_LIST.extend(proxy_list)

    try:
        import requests
    except ImportError:
        logger.warning("requests not installed — proxy patch skipped")
        return

    original = requests.Session.request

    def patched(self, method, url, **kwargs):
        kwargs.setdefault("proxies", get_proxy() or kwargs.get("proxies"))
        return original(self, method, url, **kwargs)

    requests.Session.request = patched
    logger.info("requests.Session.request patched with proxy chain")
