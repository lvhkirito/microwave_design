"""
Watchdog Timeout & Numerical Singularity Guard for Core RF Nodes.
"""

import time
import functools
from typing import Callable, Any


class WatchdogTimeoutError(TimeoutError):
    """Ngoại lệ khi một node tính toán vượt quá ngân sách thời gian."""


def watchdog_guard(max_seconds: float = 3.0):
    """Decorator kiểm soát thời gian thực thi của một compute node."""
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            t0 = time.perf_counter()
            res = func(*args, **kwargs)
            elapsed = time.perf_counter() - t0
            if elapsed > max_seconds:
                raise WatchdogTimeoutError(
                    f"Node '{func.__name__}' vượt ngưỡng {max_seconds:.2f}s (thực tế {elapsed:.2f}s)."
                )
            return res
        return wrapper
    return decorator
