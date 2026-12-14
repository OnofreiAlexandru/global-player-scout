from app.models import Player, PlayerAttributes, Tactic, Team
from app.analytics import compute_zscore_similarity, compute_tactical_fit, analyze_squad_gaps
from app.seed import SUBATTRIBUTE_KEYS


def make_dummy_player(pid: int, name: str, pos: str, stats: list[int]) -> Player:
    team = Team(id=1, name="Test FC", league="Test League", country="Test")
    attr = PlayerAttributes(**dict(zip(SUBATTRIBUTE_KEYS, stats)))
    return Player(id=pid, name=name, age=24, nationality="Test", position=pos, market_value_eur_m=50.0, team=team, attributes=attr)


def test_tactical_fit_calculation():
    tactic = Tactic(
        id=1,
        name="Gegenpressing",
        description="High press",
        weights={k: 1.0 for k in SUBATTRIBUTE_KEYS},
    )
    player = make_dummy_player(1, "Pressing Machine", "CM", [80] * 18)
    assert compute_tactical_fit(player, tactic) == 80.0


def test_zscore_similarity_ranking():
    p_ref = make_dummy_player(1, "Striker A", "ST", [90, 90, 85, 92, 88, 85, 70, 75, 65, 85, 85, 85, 30, 30, 30, 80, 85, 80])
    p_sim = make_dummy_player(2, "Striker B", "ST", [88, 89, 84, 90, 87, 84, 72, 76, 66, 84, 84, 84, 32, 31, 31, 79, 84, 79])
    p_def = make_dummy_player(3, "Defender C", "CB", [65, 68, 60, 40, 50, 42, 60, 72, 70, 65, 60, 78, 92, 93, 92, 85, 92, 88])

    matches = compute_zscore_similarity(p_ref, [p_sim, p_def], [p_ref, p_sim, p_def])
    assert matches[0]["player"].name == "Striker B"
    assert matches[0]["similarity_percent"] > matches[1]["similarity_percent"]


def test_squad_gap_analysis():
    tactic = Tactic(
        id=1,
        name="Possession",
        description="Short passing",
        weights={k: (1.0 if k == "short_passing" else 0.2) for k in SUBATTRIBUTE_KEYS},
    )
    p1 = make_dummy_player(1, "P1", "CB", [60] * 18)
    p2 = make_dummy_player(2, "P2", "ST", [65] * 18)
    p3 = make_dummy_player(3, "Pass Master", "CM", [95] * 18)

    report = analyze_squad_gaps([p1, p2], [p1, p2, p3], tactic)
    assert report["weaknesses"][0]["key"] == "short_passing"
    assert report["recommended_signings"][0]["player"].name == "Pass Master"