"""Builds a publisher for every channel whose credentials are set."""

import time
from collections.abc import Callable

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.media_host_interface import MediaHostInterface
from herald.application.interfaces.secrets_interface import SecretsInterface
from herald.infrastructure.channels.bluesky_publisher import BlueskyPublisher
from herald.infrastructure.channels.brevo_publisher import BrevoPublisher
from herald.infrastructure.channels.devto_publisher import DevtoPublisher
from herald.infrastructure.channels.discord_publisher import DiscordPublisher
from herald.infrastructure.channels.facebook_page_publisher import FacebookPagePublisher
from herald.infrastructure.channels.hashnode_publisher import HashnodePublisher
from herald.infrastructure.channels.instagram_publisher import InstagramPublisher
from herald.infrastructure.channels.linkedin_publisher import LinkedInPublisher
from herald.infrastructure.channels.mastodon_publisher import MastodonPublisher
from herald.infrastructure.channels.threads_publisher import ThreadsPublisher
from herald.infrastructure.quote_card_renderer import QuoteCardRenderer
from herald.infrastructure.r2_media_host import R2MediaHost
from herald.infrastructure.requester import Requester

#: What the R2 media host needs; Instagram posts and TikTok audiograms both use it.
R2_SECRETS = (
    "R2_ACCOUNT_ID",
    "R2_BUCKET",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_PUBLIC_URL",
)

#: The secrets each channel needs, as ``HERALD_<NAME>`` variables.
REQUIRED: dict[str, tuple[str, ...]] = {
    "discord": ("DISCORD_WEBHOOK",),
    "bluesky": ("BLUESKY_HANDLE", "BLUESKY_APP_PASSWORD"),
    "mastodon": ("MASTODON_INSTANCE", "MASTODON_TOKEN"),
    "devto": ("DEVTO_API_KEY",),
    "hashnode": ("HASHNODE_TOKEN", "HASHNODE_PUBLICATION_ID"),
    "linkedin": ("LINKEDIN_TOKEN", "LINKEDIN_AUTHOR"),
    "newsletter": ("BREVO_API_KEY", "BREVO_LIST_ID", "BREVO_SENDER_EMAIL"),
    "threads": ("THREADS_TOKEN", "THREADS_USER_ID"),
    "facebook_page": ("FACEBOOK_PAGE_TOKEN", "FACEBOOK_PAGE_ID"),
    "instagram": ("INSTAGRAM_TOKEN", "INSTAGRAM_USER_ID", *R2_SECRETS),
}
#: Used when neither ``BREVO_SENDER_NAME`` nor ``OPERATOR_NAME`` is set.
DEFAULT_SENDER_NAME = "herald"


class PublisherFactory:
    """The composition of channel adapters; a channel with a missing secret is simply absent."""

    def __init__(
        self,
        secrets: SecretsInterface,
        requester: Requester,
        clock: ClockInterface,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Take what every adapter may need; ``sleep`` is how the Meta adapters wait."""
        self._secrets = secrets
        self._requester = requester
        self._clock = clock
        self._sleep = sleep

    def missing(self, channel: str) -> list[str]:
        """Return the secrets ``channel`` still needs; unknown channels need none we know of."""
        return [n for n in REQUIRED.get(channel, ()) if self._secrets.get(n) is None]

    @staticmethod
    def _list_id(raw: str) -> int:
        if not raw.isdigit():
            raise ValueError("HERALD_BREVO_LIST_ID must be the list's number in Brevo, not a name")
        return int(raw)

    def media_host(self) -> MediaHostInterface | None:
        """Return the R2 host if all five of its secrets are set, else ``None``."""
        if any(self._secrets.get(name) is None for name in R2_SECRETS):
            return None
        get = self._secrets.get
        return R2MediaHost(
            str(get("R2_ACCOUNT_ID")),
            str(get("R2_BUCKET")),
            str(get("R2_ACCESS_KEY_ID")),
            str(get("R2_SECRET_ACCESS_KEY")),
            str(get("R2_PUBLIC_URL")),
            self._requester,
            self._clock,
        )

    def build(self) -> dict[str, ChannelPublisherInterface]:
        """Return a publisher for each fully configured channel."""
        get = self._secrets.get
        r = self._requester
        publishers: dict[str, ChannelPublisherInterface] = {}
        if not self.missing("discord"):
            publishers["discord"] = DiscordPublisher(str(get("DISCORD_WEBHOOK")), r)
        if not self.missing("bluesky"):
            publishers["bluesky"] = BlueskyPublisher(
                str(get("BLUESKY_HANDLE")), str(get("BLUESKY_APP_PASSWORD")), r, self._clock
            )
        if not self.missing("mastodon"):
            publishers["mastodon"] = MastodonPublisher(
                str(get("MASTODON_INSTANCE")), str(get("MASTODON_TOKEN")), r
            )
        if not self.missing("devto"):
            publishers["devto"] = DevtoPublisher(str(get("DEVTO_API_KEY")), r)
        if not self.missing("hashnode"):
            publishers["hashnode"] = HashnodePublisher(
                str(get("HASHNODE_TOKEN")), str(get("HASHNODE_PUBLICATION_ID")), r
            )
        if not self.missing("linkedin"):
            publishers["linkedin"] = LinkedInPublisher(
                str(get("LINKEDIN_TOKEN")), str(get("LINKEDIN_AUTHOR")), r
            )
        if not self.missing("newsletter"):
            publishers["newsletter"] = BrevoPublisher(
                str(get("BREVO_API_KEY")),
                self._list_id(str(get("BREVO_LIST_ID"))),
                str(get("BREVO_SENDER_EMAIL")),
                get("BREVO_SENDER_NAME") or get("OPERATOR_NAME") or DEFAULT_SENDER_NAME,
                r,
            )
        if not self.missing("threads"):
            publishers["threads"] = ThreadsPublisher(
                str(get("THREADS_TOKEN")), str(get("THREADS_USER_ID")), r, self._sleep
            )
        if not self.missing("facebook_page"):
            publishers["facebook_page"] = FacebookPagePublisher(
                str(get("FACEBOOK_PAGE_TOKEN")), str(get("FACEBOOK_PAGE_ID")), r
            )
        host = self.media_host()
        if host is not None and not self.missing("instagram"):
            publishers["instagram"] = InstagramPublisher(
                str(get("INSTAGRAM_TOKEN")),
                str(get("INSTAGRAM_USER_ID")),
                r,
                QuoteCardRenderer(),
                host,
                self._sleep,
                footer=get("OPERATOR_NAME") or DEFAULT_SENDER_NAME,
            )
        return publishers
