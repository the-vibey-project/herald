"""Reads channel policies from ``config/channels.toml``."""

import tomllib
from pathlib import Path

from herald.application.interfaces.channel_policy_repository_interface import (
    ChannelPolicyRepositoryInterface,
)
from herald.domain.channel_policy import ChannelMode, ChannelPolicy


class TomlChannelPolicyRepository(ChannelPolicyRepositoryInterface):
    """Channel policies kept in one TOML file, one table per channel."""

    def __init__(self, path: Path) -> None:
        """Remember where the file is."""
        self._path = path

    def load(self) -> dict[str, ChannelPolicy]:
        """Parse the file; a daily cap above the platform's limit is an error, not a clamp."""
        data = tomllib.loads(self._path.read_text(encoding="utf-8"))
        policies: dict[str, ChannelPolicy] = {}
        for name, table in data.items():
            policy = ChannelPolicy(
                name=name,
                requested_mode=ChannelMode(table["mode"]),
                daily_cap=table["daily_cap"],
                platform_daily_limit=table["platform_daily_limit"],
                max_links=table["max_links"],
                max_chars=table["max_chars"],
                cost_per_post_micros=table["cost_per_post_micros"],
                requires_media=table.get("requires_media", False),
                long_form=table.get("long_form", False),
                letter=table.get("letter", False),
                min_gap_days=table.get("min_gap_days", 0),
            )
            if policy.daily_cap > policy.platform_daily_limit:
                raise ValueError(f"{name}: daily_cap exceeds the platform's limit")
            policies[name] = policy
        return policies
