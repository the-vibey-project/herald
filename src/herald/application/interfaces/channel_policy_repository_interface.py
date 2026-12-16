"""The port through which the application reads channel policies."""

from abc import ABC, abstractmethod

from herald.domain.channel_policy import ChannelPolicy


class ChannelPolicyRepositoryInterface(ABC):
    """Loads one policy per channel."""

    @abstractmethod
    def load(self) -> dict[str, ChannelPolicy]:
        """Return the policies by channel name; raise ``ValueError`` if one is malformed."""
