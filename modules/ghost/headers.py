"""
Ghost Random Headers — rotate User-Agent and HTTP headers per request.

Patches requests.Session.request to inject random browser-like headers.
"""

import random
import logging

logger = logging.getLogger("ghost.headers")

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:134.0) Gecko/20100101 Firefox/134.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/116.0.0.0",
]

_ACCEPT = [
    "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "text/html,application/xhtml+xml,*/*;q=0.9",
    "application/json,text/plain,*/*",
    "*/*",
]

_ACCEPT_LANG = [
    "en-US,en;q=0.9",
    "en-GB,en;q=0.8,en-US;q=0.7",
    "en;q=0.9",
    "en-US,en;q=0.9,fr;q=0.8",
    "en-US,en;q=0.9,es;q=0.8",
]


def random_headers():
    return {
        "User-Agent": random.choice(_USER_AGENTS),
        "Accept": random.choice(_ACCEPT),
        "Accept-Language": random.choice(_ACCEPT_LANG),
        "Accept-Encoding": "gzip, deflate, br",
    }


def patch_headers():
    """Monkey-patch requests.Session.request to inject random headers."""
    try:
        import requests
    except ImportError:
        logger.warning("requests not installed — headers patch skipped")
        return

    original = requests.Session.request

    def patched(self, method, url, **kwargs):
        headers = kwargs.pop("headers", {})
        ghost_headers = random_headers()
        ghost_headers.update(headers)
        kwargs["headers"] = ghost_headers
        return original(self, method, url, **kwargs)

    requests.Session.request = patched
    logger.info("requests.Session.request patched with random headers")
