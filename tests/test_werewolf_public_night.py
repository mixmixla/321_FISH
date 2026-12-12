"""A patched game's night log reports transitions, not private choices."""
from games_pkg.werewolf import SEER, WEREWOLF, WITCH, WerewolfGame


def test_night_choices_stay_on_the_appropriate_private_view():
    seats = [3101, 3202, 3303, 3404, 3505, 3606]
    game = WerewolfGame(seats, seed=3)
    seer = next(uid for uid in seats if game.role[uid] == SEER)
    wolf = next(uid for uid in seats if game.role[uid] == WEREWOLF)
    witch = next(uid for uid in seats if game.role[uid] == WITCH)
    target = next(uid for uid in seats if uid not in (seer, wolf, witch))
    lines = game.act(seer, {"target": target})
    assert game.private(seer)["seer_view"]["target"] == target
    assert "seer_view" not in game.private(wolf)
    for uid in [uid for uid in seats if game.role[uid] == WEREWOLF]:
        lines += game.act(uid, {"target": target})
    assert game.private(witch)["witch_kill"] == target
    lines += game.act(witch, {"op": "save"})
    assert game.snapshot()["phase"] == "day"
    assert game.private(target)["saved_by_witch"] is True
    assert all(str(uid) not in "\n".join(lines) for uid in seats)
