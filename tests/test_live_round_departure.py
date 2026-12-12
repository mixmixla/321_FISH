"""A live round may continue after a seat leaves, but never wait for that seat."""
import pytest

from games_pkg.base import GameRuleError
from games_pkg.guess_number import GuessNumberGame
from games_pkg.rooms import RoomManager
from games_pkg.rps import RpsGame


def table(cls, count=4):
    rooms = RoomManager({cls.name: cls})
    room = rooms.create(1, cls.name)
    for uid in range(2, count + 1):
        rooms.join(uid, room.room_id)
    rooms.start(1, room.room_id)
    return rooms, room, room.gs


@pytest.mark.parametrize("disconnect", [True, False])
def test_ready_guess_owner_hands_off_immediately(disconnect, monkeypatch):
    rooms, room, game = table(GuessNumberGame)
    clock = game.await_since + 19
    monkeypatch.setattr('games_pkg.guess_number.time.time', lambda: clock)
    if disconnect:
        rooms.on_disconnect_detail(1)
    else:
        rooms.leave_detail(1, room.room_id)
    assert game.snapshot()["owner_uid"] == 2
    assert set(game.scores) == set(room.players)
    assert game.tick(clock + 2) == []
    assert game.status == "await_secret"
    game.tick(clock + 21)
    assert game.status == "playing"


def test_guess_active_owner_does_not_skip_a_turn_or_replace_the_number():
    rooms, room, game = table(GuessNumberGame)
    game.act(1, {"secret": 22})
    game.act(2, {"guess": 12})
    rooms.leave_detail(1, room.room_id)
    state = game.snapshot()
    assert state["owner_uid"] is None and state["secret"] is None
    assert state["low"] == 13 and state["status"] == "playing"
    game.act(3, {"guess": 22})
    assert game.scores[3] == 1 and game.snapshot()["owner_uid"] == 2
    rooms.leave_detail(2, room.room_id)
    game.tick(game.round_end_at)
    assert game.snapshot()["owner_uid"] == 3 and game.round_no == 2
    game.act(3, {"secret": 16})


def test_guess_owner_wraparound_and_multiple_departures():
    rooms, room, game = table(GuessNumberGame, 5)
    for i in (1, 2, 3, 4):
        game.act(i, {"secret": i})
        game.act(5, {"guess": i})
        game.tick(game.round_end_at)
    rooms.leave_detail(3, room.room_id)
    assert game.snapshot()["owner_uid"] == 5
    game.act(5, {"secret": 17})
    for uid in (5, 1):
        rooms.leave_detail(uid, room.room_id)
    game.act(2, {"guess": 17})
    assert game.snapshot()["owner_uid"] == 2
    assert game.round_no == 6


def test_rps_last_unsubmitted_player_leaves():
    rooms, room, game = table(RpsGame)
    for uid in (1, 2, 3):
        game.act(uid, {"choice": uid % 3})
    rooms.leave_detail(4, room.room_id)
    assert game.round == 1 and game.submitted == {}
    assert game.snapshot()["players"] == room.players == [1, 2, 3]
    assert game.byes == [3] and game.scores == {1: 0, 2: 1, 3: 0}
    assert game.tick(game.round_end_at + 1) == [] and game.round == 1


def test_rps_locked_seat_disconnects_before_timeout():
    rooms, room, game = table(RpsGame)
    for uid in (1, 2):
        game.act(uid, {"choice": 1})
    deadline = game.round_end_at
    rooms.on_disconnect_detail(1)
    assert game.private(1) is None
    assert game.private(2)["choice"] == 1
    assert game.round_end_at == deadline
    assert game.tick(deadline)
    assert game.scores == {2: 1, 3: 0, 4: 0} and game.byes == [4]
    assert game.matches[0]["a"] == 2 and game.matches[0]["b"] == 3


def test_rps_too_few_players_aborts_without_resolving():
    rooms, room, game = table(RpsGame, 3)
    game.act(1, {"choice": 0})
    game.act(2, {"choice": 2})
    result = rooms.leave_detail(3, room.room_id)
    assert result["ended"]["winner_uid"] is None
    assert not game.tick(game.round_end_at + 1)
    assert game.scores == {1: 0, 2: 0} and not game.matches
    assert not game.submitted


@pytest.mark.parametrize("game_cls", [GuessNumberGame, RpsGame])
def test_no_late_action_between_abort_and_room_reset(game_cls):
    rooms, room, game = table(game_cls, game_cls.min_players)
    if game_cls is GuessNumberGame:
        game.act(1, {"secret": 23})
        action = {"guess": 23}
    else:
        action = {"choice": 1}
    assert rooms.leave_detail(game_cls.min_players, room.room_id)["ended"]
    before = game.snapshot()
    with pytest.raises(GameRuleError, match="人数不足"):
        rooms.handle_action(1, room.room_id, action)
    assert game.snapshot() == before
