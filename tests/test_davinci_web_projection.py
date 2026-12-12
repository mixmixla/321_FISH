from games_pkg.davinci import DaVinCiGame


def test_private_draw_sorts_but_penalty_tracks_drawn_object():
    game = DaVinCiGame([31, 42], seed=1)
    game.draw.append(-1)
    game.act(31, {"op": "draw", "open": False})
    public = game.snapshot()
    own = game.private(31)
    assert public["drawn"] and own["owner_uid"] == 31
    assert own["row"][0] == {"v": -1, "open": False}
    assert all(t["v"] is None for row in public["hands"].values() for t in row if not t["open"])
    assert game.private(99) is None
    target = game.private(42)["row"][0]["v"]
    game.act(31, {"op": "guess", "target": 42, "pos": 0, "val": (target+1) % 12})
    after = game.snapshot()
    assert after["last_guess"]["penalty"]
    assert not after["drawn"] and after["turn"] == 42
    assert after["hands"]["31"][0] == {"v": -1, "open": True}
    assert after["hands"]["31"][1:] == public["hands"]["31"][1:]
