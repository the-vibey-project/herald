"""Thompson sampling over subjects: learn what works without ever starving anything."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ArmStats:
    """How a subject has done: posts measured, and the total reward they earned (each 0 to 1)."""

    trials: int = 0
    reward: float = 0.0


class AngleBandit:
    """Draws a plausible success rate for each arm and turns it into a rotation weight."""

    def __init__(self, sample: Callable[[float, float], float], max_weight: int = 5) -> None:
        """Take the random source (a Beta sampler, injected so the domain stays pure)."""
        self._sample = sample
        self._max = max_weight

    def weights(self, arms: Mapping[str, ArmStats]) -> dict[str, int]:
        """Return a weight from 1 to ``max_weight`` for every arm.

        Each arm's belief is Beta(1 + reward, 1 + trials - reward): a wide, uncertain spread
        with little data (so new arms still get explored) that narrows as evidence arrives.
        The floor of 1 means no subject is ever dropped, only heard from less often.
        """
        return {
            name: 1
            + round(
                (self._max - 1) * self._sample(1 + stats.reward, 1 + stats.trials - stats.reward)
            )
            for name, stats in arms.items()
        }
