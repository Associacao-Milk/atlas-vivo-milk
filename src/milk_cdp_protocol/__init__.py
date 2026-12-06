"""CDP sovereign boundary protocol.

This package deliberately lives outside ``milk_ai``. MILK can exchange
advisory envelopes through CDP, but CDP cannot grant execution, training,
publication, or production authority.
"""

from .envelope import ALLOWED_TYPES, CDPEnvelope, build, verify

__all__ = ["ALLOWED_TYPES", "CDPEnvelope", "build", "verify"]
