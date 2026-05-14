"""
Ghost Jitter — add random timing variance to all intervals.

Patches time.sleep to add uniform jitter of +/-pct%.
Also provides utility functions for timing obfuscation.
"""

import os
import time
import random
import logging

logger = logging.getLogger("ghost.jitter")

_JITTER_PCT = float(os.getenv("GHOST_JITTER_PCT", "30"))


def jitter(base, pct=None):
    if pct is None:
        pct = _JITTER_PCT
    delta = base * (pct / 100.0)
    return base + random.uniform(-delta, delta)


def jittered_sleep(seconds):
    time.sleep(jitter(seconds))


def patch_time_sleep():
    """Monkey-patch time.sleep to add jitter."""
    original = time.sleep

    def patched(seconds):
        original(jitter(seconds))

    time.sleep = patched
    logger.info("time.sleep patched with jitter (+/-%s%%)", _JITTER_PCT)
