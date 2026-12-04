"""
Pytest configuration and fixtures for TrustLine ZW tests.
"""

import pytest
from app.core.rate_limit import clear_all
from app.api.v1.scam import clear_duplicate_cache
from app.api.v1.charges import clear_charge_duplicate_cache


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """
    Clear all rate-limit and duplicate-detection state before each test.

    This prevents counters and hash caches from bleeding across tests,
    which would cause 429 (rate limit) or 409 (duplicate) errors in
    later tests that share the same in-memory state.
    """
    clear_all()
    clear_duplicate_cache()
    clear_charge_duplicate_cache()
    yield
    clear_all()
    clear_duplicate_cache()
    clear_charge_duplicate_cache()
