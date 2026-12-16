from herald.domain.bandit import AngleBandit, ArmStats
from herald.domain.engagement import Engagement
from herald.domain.ledger import EventKind, LedgerEvent, LedgerView
from herald.domain.reward_rules import FULL_SCORE, RewardRules


def test_engagement_survives_a_round_trip_through_a_ledger_detail() -> None:
    e = Engagement(likes=3, reposts=1, replies=2, clicks=4, views=90)
    assert Engagement.from_detail(e.to_detail()) == e
    assert Engagement(likes=1).to_detail() == Engagement(likes=1).to_detail()


def test_reward_is_weighted_points_over_the_full_score_and_capped() -> None:
    rules = RewardRules()
    assert rules.reward(Engagement()) == 0.0
    assert rules.reward(Engagement(likes=1)) == 1 / FULL_SCORE
    assert rules.reward(Engagement(replies=1)) > rules.reward(Engagement(likes=1))
    assert rules.reward(Engagement(clicks=1000, views=5)) == 1.0
    assert rules.reward(Engagement(views=10_000)) == 0.0  # views alone earn nothing by default


def test_bandit_gives_winners_more_weight_and_nobody_less_than_one() -> None:
    draws: list[tuple[float, float]] = []

    def mean(a: float, b: float) -> float:
        draws.append((a, b))
        return a / (a + b)

    weights = AngleBandit(mean).weights(
        {"winner": ArmStats(10, 9.0), "loser": ArmStats(10, 0.0), "new": ArmStats()}
    )
    assert weights == {"winner": 4, "loser": 1, "new": 3}
    assert draws == [(10.0, 2.0), (1.0, 11.0), (1.0, 1.0)]  # Beta(1+reward, 1+trials-reward)


def test_bandit_weights_stay_between_one_and_the_maximum() -> None:
    bandit = AngleBandit(lambda a, b: 1.0, max_weight=7)
    assert bandit.weights({"x": ArmStats(3, 3.0)}) == {"x": 7}
    assert AngleBandit(lambda a, b: 0.0).weights({"x": ArmStats()}) == {"x": 1}


def test_a_metrics_event_does_not_close_an_attempt_that_has_no_result() -> None:
    def event(seq: int, kind: EventKind) -> LedgerEvent:
        return LedgerEvent(seq, kind, "p1", "bluesky", seq, None, "")

    view = LedgerView([event(1, EventKind.ATTEMPT), event(2, EventKind.METRICS)])
    assert view.is_dangling("p1")
    assert not LedgerView([event(1, EventKind.ATTEMPT), event(2, EventKind.PUBLISHED)]).is_dangling(
        "p1"
    )
