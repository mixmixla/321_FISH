"""Defensive contract for the staging boundary, using synthetic seats."""
from games_pkg.rummikub import RummikubGame


def test_staging_status_is_public_but_tiles_stay_with_owner():
    game = RummikubGame([9101, 9102], seed=7)
    synthetic_run = [0, 2, 4]
    game.rack[9101] = synthetic_run + [8]
    assert game.act(9101, {"op": "meld", "tiles": synthetic_run}) == ["📥 玩家9101 暂存了一组牌"]
    assert game.snapshot()["table"] == []
    assert len(game.private(9101)["staged"][0]) == 3
    assert game.private(9102)["staged"] == []
