import pytest

from herald.domain.channel_policy import ChannelMode, ChannelPolicy


def policy(mode: ChannelMode, cost: int = 0, cap: int = 5, limit: int = 250) -> ChannelPolicy:
    return ChannelPolicy("threads", mode, cap, limit, 5, 500, cost)


def test_free_auto_channel_stays_auto() -> None:
    assert policy(ChannelMode.AUTO).effective_mode() is ChannelMode.AUTO


def test_paid_auto_channel_is_downgraded_to_drafts() -> None:
    assert policy(ChannelMode.AUTO, cost=15_000).effective_mode() is ChannelMode.DRAFT_ONLY


@pytest.mark.parametrize("mode", [ChannelMode.DRAFT_ONLY, ChannelMode.DISABLED])
def test_non_auto_modes_are_kept(mode: ChannelMode) -> None:
    assert policy(mode, cost=15_000).effective_mode() is mode


def test_allowed_today_uses_our_cap_when_lower() -> None:
    assert policy(ChannelMode.AUTO, cap=5, limit=250).allowed_today(2) == 3


def test_allowed_today_uses_platform_limit_when_lower() -> None:
    assert policy(ChannelMode.AUTO, cap=500, limit=250).allowed_today(200) == 50


def test_allowed_today_is_never_negative() -> None:
    assert policy(ChannelMode.AUTO, cap=5).allowed_today(9) == 0


def test_draft_only_channel_allows_no_automatic_posts() -> None:
    assert policy(ChannelMode.DRAFT_ONLY).allowed_today(0) == 0


def test_the_gap_is_open_when_never_posted_or_enough_days_have_passed() -> None:
    weekly = ChannelPolicy("n", ChannelMode.AUTO, 1, 300, 5, 5000, 0, min_gap_days=7)
    day = 86_400
    assert weekly.gap_open(None, 100)
    assert not weekly.gap_open(100, 100 + 6 * day)
    assert weekly.gap_open(100, 100 + 7 * day)
    assert policy(ChannelMode.AUTO).gap_open(100, 100)
