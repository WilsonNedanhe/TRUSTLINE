"""
In-process observability metrics for TrustLine ZW.

Lightweight counters and summaries with no external dependencies.

What is recorded:
- Successful live AI analysis count
- Fallback response count
- Rate-limited request count
- API error categories (type only, no message content)
- Token usage totals
- Latency summaries

What is NOT recorded:
- Customer message content
- Redacted values
- API credentials or keys
"""

import threading
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class _Metrics:
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    analyses_live: int = 0
    analyses_fallback: int = 0
    rate_limited: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    latency_samples: list[int] = field(default_factory=list)
    error_counts: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def record_live_analysis(
        self,
        latency_ms: int,
        prompt_tokens: int | None,
        completion_tokens: int | None,
    ) -> None:
        with self._lock:
            self.analyses_live += 1
            self.latency_samples.append(latency_ms)
            if prompt_tokens:
                self.total_prompt_tokens += prompt_tokens
            if completion_tokens:
                self.total_completion_tokens += completion_tokens
            self.total_tokens = self.total_prompt_tokens + self.total_completion_tokens
            # Keep only last 1000 samples to avoid unbounded growth
            if len(self.latency_samples) > 1000:
                self.latency_samples = self.latency_samples[-1000:]

    def record_fallback(self) -> None:
        with self._lock:
            self.analyses_fallback += 1

    def record_rate_limited(self) -> None:
        with self._lock:
            self.rate_limited += 1

    def record_error(self, error_type: str) -> None:
        with self._lock:
            self.error_counts[error_type] += 1

    def snapshot(self) -> dict:
        with self._lock:
            samples = self.latency_samples.copy()
        avg_latency = int(sum(samples) / len(samples)) if samples else None
        p95_latency = None
        if samples:
            sorted_samples = sorted(samples)
            p95_index = int(len(sorted_samples) * 0.95)
            p95_latency = sorted_samples[p95_index]
        return {
            "analyses_live": self.analyses_live,
            "analyses_fallback": self.analyses_fallback,
            "rate_limited_requests": self.rate_limited,
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_prompt_tokens + self.total_completion_tokens,
            "latency_avg_ms": avg_latency,
            "latency_p95_ms": p95_latency,
            "error_counts": dict(self.error_counts),
        }


# Module-level singleton
metrics = _Metrics()
