"""Hinsdale Terminal v2.0 — Modular trading, decompilation, and execution framework."""


def apply_ghost_patches():
    """Apply OpSec patches (proxy, headers, jitter, RPC injection) when ghost/ is available."""
    try:
        from modules.ghost import apply_ghost_patches as _ghost
        _ghost()
    except ImportError:
        pass
