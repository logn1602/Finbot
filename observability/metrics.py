import threading
import time
from collections import defaultdict, deque


class MetricsCollector:
    _instance: "MetricsCollector | None" = None
    _lock = threading.Lock()
    MAX_SAMPLES = 1000

    def __new__(cls) -> "MetricsCollector":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._counters: dict[str, int] = defaultdict(int)
                    inst._latencies: dict[str, deque] = defaultdict(
                        lambda: deque(maxlen=cls.MAX_SAMPLES)
                    )
                    inst._counter_lock = threading.Lock()
                    inst._started_at = time.time()
                    cls._instance = inst
        return cls._instance

    def inc(self, name: str, value: int = 1) -> None:
        with self._counter_lock:
            self._counters[name] += value

    def record_latency(self, name: str, ms: float) -> None:
        self._latencies[name].append(ms)

    def get_counter(self, name: str) -> int:
        return self._counters.get(name, 0)

    def get_latency_stats(self, name: str) -> dict:
        samples = list(self._latencies.get(name, []))
        if not samples:
            return {"count": 0, "mean_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0}
        samples.sort()
        n = len(samples)
        return {
            "count": n,
            "mean_ms": round(sum(samples) / n, 2),
            "p50_ms": round(samples[n // 2], 2),
            "p95_ms": round(samples[int(n * 0.95)], 2),
            "p99_ms": round(samples[min(int(n * 0.99), n - 1)], 2),
        }

    def snapshot(self) -> dict:
        return {
            "uptime_s": round(time.time() - self._started_at, 1),
            "counters": dict(self._counters),
            "latencies": {
                name: self.get_latency_stats(name) for name in self._latencies
            },
        }

    @classmethod
    def reset(cls) -> None:
        cls._instance = None
