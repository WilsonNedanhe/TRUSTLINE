"""
Rate limiting for TrustLine ZW.

Uses slowapi (a FastAPI wrapper for flask-limiter) for in-memory rate limiting.

LIMITATIONS:
- In-memory state is NOT shared across multiple workers or servers.
- Restarting the server resets all rate-limit counters.
- For production multi-instance deployments, use Redis or another shared backend.
- IP-based limits can be bypassed by rotating IPs or proxies.

Security considerations:
- Uses request.client.host (direct client IP) by default.
- Never trusts X-Forwarded-For without validating trusted proxies.
- Configurable per-endpoint and global limits.
"""

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory rate-limit tracking
# ---------------------------------------------------------------------------

_request_counts: dict[str, dict[str, list[datetime]]] = defaultdict(lambda: defaultdict(list))
_concurrent_inferences: dict[str, int] = defaultdict(int)


def _cleanup_old_entries(key: str, endpoint: str, window_seconds: int) -> None:
    """Remove timestamps older than the rate-limit window."""
    cutoff = datetime.now() - timedelta(seconds=window_seconds)
    _request_counts[key][endpoint] = [
        ts for ts in _request_counts[key][endpoint] if ts > cutoff
    ]


def check_rate_limit(
    client_id: str,
    endpoint: str,
    limit: int,
    window_seconds: int = 60,
) -> tuple[bool, Optional[int]]:
    """
    Check whether *client_id* has exceeded the rate limit for *endpoint*.

    Args:
        client_id: Unique identifier (e.g. IP address or session token)
        endpoint: Endpoint identifier (e.g. "/api/v1/scam/analyze")
        limit: Maximum requests allowed in the window
        window_seconds: Time window in seconds (default 60 = 1 minute)

    Returns:
        (allowed, retry_after_seconds)
        - allowed: True if the request is permitted
        - retry_after_seconds: seconds until the limit resets (None if allowed)
    """
    _cleanup_old_entries(client_id, endpoint, window_seconds)

    timestamps = _request_counts[client_id][endpoint]

    if len(timestamps) >= limit:
        oldest = min(timestamps)
        retry_after = int((oldest + timedelta(seconds=window_seconds) - datetime.now()).total_seconds())
        return False, max(1, retry_after)

    timestamps.append(datetime.now())
    return True, None


def increment_concurrent(client_id: str) -> int:
    """Increment and return the current concurrent inference count for *client_id*."""
    _concurrent_inferences[client_id] += 1
    return _concurrent_inferences[client_id]


def decrement_concurrent(client_id: str) -> None:
    """Decrement the concurrent inference count for *client_id*."""
    if _concurrent_inferences[client_id] > 0:
        _concurrent_inferences[client_id] -= 1


def get_concurrent(client_id: str) -> int:
    """Return the current concurrent inference count for *client_id*."""
    return _concurrent_inferences.get(client_id, 0)


def clear_all() -> None:
    """Clear all rate-limit state. For testing only."""
    _request_counts.clear()
    _concurrent_inferences.clear()
