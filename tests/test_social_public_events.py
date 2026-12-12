"""Defensive contracts for the sanitized public log, independent of the UI."""
from games_pkg.avalon import AvalonGame
from games_pkg.onewolf import OneNightWolfGame


def test_night_outcomes_stay_private_and_role_reveal_is_delayed():
    seats = [1101, 1202, 1303, 1404, 1505]
    game = next(g for i in range(40)
                if (g := OneNightWolfGame(seats, seed=i)).need_act)
    assert game.snapshot()["reveal"] is None
    # Role-appropriate actions should only produce a public phase transition.
    while game.phase == "night":
        actor = next(uid for uid in seats if game.private(uid)["can_act"])
        before = game.private(actor)
        action = ({"look_center": [0, 1]} if before["origin"] == "预言家"
                  else {"rob": next(uid for uid in seats if uid != actor)})
        lines = game.act(actor, action)
        assert not lines if game.phase == "night" else lines == [
            "夜晚结束，全体投票：选出要处决的玩家（target）"]
        assert game.private(actor)["acted"]
    for uid in seats[:-1]:
        assert game.act(uid, {"op": "vote", "target": seats[-1]}) == []
        assert game.snapshot()["reveal"] is None
    assert game.act(seats[-1], {"op": "vote", "target": seats[-1]})
    assert game.snapshot()["reveal"] is not None


def test_avalon_public_vote_progress_and_quest_totals():
    seats = [2101, 2202, 2303, 2404, 2505]
    game = AvalonGame(seats, seed=5)
    non_evil = next(uid for uid in seats if uid not in game.evil_uids)
    evil = next(iter(game.evil_uids))
    assert game.act(game.snapshot()["leader"], {"team": [evil, non_evil]})
    for uid in seats[:-1]:
        assert not game.act(uid, {"approve": True})
        assert uid in game.snapshot()["voted"]
    assert game.act(seats[-1], {"approve": True}) == ["✅ 团队通过（5 赞成），成员进入任务"]
    assert not game.act(non_evil, {"success": True})
    assert game.snapshot()["quest_done"] == [non_evil]
    assert game.act(evil, {"success": False}) == ["💥 任务失败！"]
    assert game.snapshot()["results"] == [False]
