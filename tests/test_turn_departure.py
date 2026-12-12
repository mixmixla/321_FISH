"""Changing the seats must not allow undo to restore a departed player."""

import pytest

from games_pkg import GAME_TYPES
from games_pkg.base import GameRuleError
from games_pkg.rooms import RoomManager


def started(game, seats):
    mgr = RoomManager(GAME_TYPES)
    room = mgr.create(1, game)
    for player in range(2, seats + 1):
        mgr.join(player, room.room_id)
    mgr.start(1, room.room_id)
    return mgr, room


def play(mgr, room, uid):
    if room.game_name == "ludo":
        action = {"op": "skip"}
    else:
        move = room.gs.legal_moves(uid)[0]
        fx, fy = move["from"]
        tx, ty = move["to"]
        action = dict(fx=fx, fy=fy, tx=tx, ty=ty)
    mgr.handle_action(uid, room.room_id, action)


@pytest.mark.parametrize("game", ["halma", "ludo"])
@pytest.mark.parametrize("disconnect", [False, True])
def test_departure_starts_new_undo_history(game, disconnect):
    mgr, room = started(game, 3)
    rid = room.room_id
    play(mgr, room, 1)
    assert room.gs.snapshot()["turn_uid"] == 2
    mgr.spectate(4, rid)
    mgr.leave(4, rid)
    assert room.gs.snapshot()["common"]["can_undo"]
    if disconnect:
        assert mgr.on_disconnect(2) == [rid]
    else:
        assert mgr.leave_detail(2, rid)["ended"] is None
    current = room.gs.snapshot()
    assert current["players"] == room.players == [1, 3]
    assert current["turn_uid"] == 3
    assert not current["common"]["can_undo"]
    with pytest.raises(GameRuleError, match="暂无可悔"):
        mgr.handle_action(1, rid, {"op": "undo"})
    play(mgr, room, 3)
    assert room.gs.snapshot()["turn_uid"] == 1
    mgr.handle_action(1, rid, {"op": "undo"})
    assert room.gs.snapshot() == current


def test_ludo_departure_preserves_positions_and_pending_roll_of_survivor():
    mgr, room = started("ludo", 4)
    game = room.gs
    game.turn = 2
    game.miles[3][0] = 2
    game.miles[4][0] = 35
    game.dice, game.need_roll = 3, False
    before = game.snapshot()
    mgr.leave(1, room.room_id)
    after = game.snapshot()
    for key in ("starts", "positions"):
        assert after[key] == {u: v for u, v in before[key].items() if u != "1"}
    assert after["turn_uid"] == 3 and after["dice"] == 3
    mgr.handle_action(3, room.room_id, {"op": "move", "idx": 0})
    assert game.snapshot()["positions"]["3"][0] == 25
    assert game.miles[4][0] == -1
    assert game.snapshot()["turn_uid"] == 4


def test_ludo_wraps_turn_without_transferring_roll_or_awarding_win():
    mgr, room = started("ludo", 3)
    game = room.gs
    game.turn = 2
    game.dice, game.need_roll = 6, False
    assert mgr.leave_detail(3, room.room_id)["ended"] is None
    state = game.snapshot()
    assert state["turn_uid"] == 1 and state["dice"] is None and state["need_roll"]
    assert mgr.leave_detail(1, room.room_id)["ended"]["winner_uid"] is None
    assert game.snapshot()["turn_uid"] is None
    assert mgr.leave(2, room.room_id)
    assert game.snapshot()["players"] == []
