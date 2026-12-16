"""The real clock."""

import time

from herald.application.interfaces.clock_interface import ClockInterface


class SystemClock(ClockInterface):
    """Seconds since the epoch, from the operating system."""

    def now(self) -> int:
        """Return the current time."""
        return int(time.time())
