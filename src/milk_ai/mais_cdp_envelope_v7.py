"""Compatibility surface for the historical CDP V7 module name.

The active protocol lives outside the ``milk_ai`` namespace in
``milk_cdp_protocol``. Existing imports remain valid through this wrapper.
"""

from milk_cdp_protocol import ALLOWED_TYPES, CDPEnvelope, build, verify

__all__ = ["ALLOWED_TYPES", "CDPEnvelope", "build", "verify"]
