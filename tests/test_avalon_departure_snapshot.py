"""阿瓦隆离席后仍须生成终局快照，供房间广播、退房确认与复位。"""
import pytest

from games_pkg.avalon import AvalonGame, QUESTS
from games_pkg.rooms import RoomManager


@pytest.mark.parametrize("leaver", [1, 4])
@pytest.mark.parametrize("disconnect", [False, True])
def test_four_seat_departure_keeps_abort_snapshot(leaver, disconnect):
    rooms = RoomManager({"avalon": AvalonGame})
    room = rooms.create(1, "avalon")
    for uid in (2, 3, 4):
        rooms.join(uid, room.room_id)
    rooms.start(1, room.room_id)
    if disconnect:
        (detail,) = rooms.on_disconnect_detail(leaver)
    else:
        detail = rooms.leave_detail(leaver, room.room_id)

    assert detail["ended"]["winner_uid"] is None
    assert "中止" in detail["ended"]["detail"]
    state = room.gs.snapshot()
    assert state["players"] == room.players
    assert leaver not in state["players"]
    assert state["winner"] is None
    assert state["need_size"] == 0


def test_departure_above_minimum_uses_remaining_quest_table():
    game = AvalonGame([1, 2, 3, 4, 5, 6], seed=42)
    game.quest = 2
    assert game.snapshot()["need_size"] == QUESTS[6][2]
    game.player_left(1)
    assert game.snapshot()["need_size"] == QUESTS[5][2]
    assert game.ended() is None


def test_empty_seats_have_no_leader_or_team_requirement():
    game = AvalonGame([1, 2, 3, 4], seed=42)
    for uid in (1, 2, 3, 4):
        game.player_left(uid)
    state = game.snapshot()
    assert state["leader"] is None
    assert state["need_size"] == 0
