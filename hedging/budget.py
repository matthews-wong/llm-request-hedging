"""Cap on speculative calls: hedges may not exceed a ratio of requests."""

DEFAULT_MAX_RATIO = 0.1


class HedgeBudget:
    def __init__(self, max_ratio: float = DEFAULT_MAX_RATIO) -> None:
        if not 0 <= max_ratio <= 1:
            raise ValueError(f"max_ratio must be in [0, 1], got {max_ratio}")
        self._max_ratio = max_ratio
        self._requests = 0
        self._hedges = 0

    def record_request(self) -> None:
        self._requests += 1

    def record_hedge(self) -> None:
        self._hedges += 1

    def allows_hedge(self) -> bool:
        # Counts the hedge being asked for, so a ratio of 0.1 never overshoots.
        return self._hedges + 1 <= self._max_ratio * self._requests

    @property
    def ratio(self) -> float:
        return self._hedges / self._requests if self._requests else 0.0
