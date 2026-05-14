"""
Import bridge: tries Cython-accelerated Bellman-Ford first, falls back to pure Python.
"""
import logging
import sys

logger = logging.getLogger(__name__)

_sys_path_fixed = False
if 'nexus_arb' not in sys.modules:
    import os
    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _base not in sys.path:
        sys.path.insert(0, _base)

try:
    from core.bellman_ford_cy import find_negative_cycles
    logger.info("Using Cython-accelerated Bellman-Ford")
except ImportError:
    try:
        from nexus_arb.algorithms.bellman_ford import find_negative_cycles
        logger.info("Using pure Python Bellman-Ford (nexus_arb)")
    except ImportError:
        from bellman_ford import find_negative_cycles
        logger.info("Using pure Python Bellman-Ford (direct)")

__all__ = ["find_negative_cycles"]
