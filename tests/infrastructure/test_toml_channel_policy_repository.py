from pathlib import Path

import pytest

from herald.domain.channel_policy import ChannelMode
from herald.infrastructure.toml_channel_policy_repository import TomlChannelPolicyRepository

REAL = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "config" / "channels.toml"


def test_real_config_loads_and_x_is_forced_to_drafts() -> None:
    policies = TomlChannelPolicyRepository(REAL).load()
    assert len(policies) == 12
    assert policies["x"].requested_mode is ChannelMode.AUTO
    assert policies["x"].effective_mode() is ChannelMode.DRAFT_ONLY


def test_every_free_auto_channel_really_posts() -> None:
    policies = TomlChannelPolicyRepository(REAL).load()
    for policy in policies.values():
        if policy.cost_per_post_micros == 0 and policy.requested_mode is ChannelMode.AUTO:
            assert policy.allowed_today(0) >= 1, policy.name


def test_cap_above_platform_limit_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text(
        '[x]\nmode="auto"\ndaily_cap=9\nplatform_daily_limit=5\nmax_links=1\nmax_chars=10\n'
        "cost_per_post_micros=0\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="exceeds"):
        TomlChannelPolicyRepository(path).load()


def test_letter_and_min_gap_days_default_off_and_can_be_turned_on(tmp_path: Path) -> None:
    base = "mode='auto'\ndaily_cap=1\nplatform_daily_limit=5\nmax_links=1\nmax_chars=9\ncost_per_post_micros=0\n"
    path = tmp_path / "c.toml"
    path.write_text(f"[a]\n{base}\n[b]\n{base}letter=true\nmin_gap_days=7\n", encoding="utf-8")
    loaded = TomlChannelPolicyRepository(path).load()
    assert (loaded["a"].letter, loaded["a"].min_gap_days) == (False, 0)
    assert (loaded["b"].letter, loaded["b"].min_gap_days) == (True, 7)


def test_requires_media_defaults_to_false_and_can_be_turned_on(tmp_path: Path) -> None:
    base = "mode='auto'\ndaily_cap=1\nplatform_daily_limit=5\nmax_links=1\nmax_chars=9\ncost_per_post_micros=0\n"
    path = tmp_path / "c.toml"
    path.write_text(f"[a]\n{base}\n[b]\n{base}requires_media=true\n", encoding="utf-8")
    loaded = TomlChannelPolicyRepository(path).load()
    assert loaded["a"].requires_media is False and loaded["b"].requires_media is True


def test_dev_to_and_hashnode_are_long_form_and_the_rest_are_not() -> None:
    policies = TomlChannelPolicyRepository(REAL).load()
    assert policies["devto"].long_form and policies["hashnode"].long_form
    assert not policies["bluesky"].long_form


def test_the_newsletter_is_a_weekly_letter_and_no_other_channel_is() -> None:
    policies = TomlChannelPolicyRepository(REAL).load()
    assert policies["newsletter"].letter and policies["newsletter"].min_gap_days == 7
    assert not any(p.letter or p.min_gap_days for n, p in policies.items() if n != "newsletter")
