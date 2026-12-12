from games_pkg.nimmt import NimmtGame


def test_sealed_choice_stays_private_until_all_seats_commit():
    game = NimmtGame([31, 42], seed=5)
    first, second = (game.private(u)["hand"][0] for u in game.players)
    initial = game.snapshot()
    game.act(31, {"card": first})
    waiting = game.snapshot()
    assert "hands" not in waiting and "choices" not in waiting
    assert waiting["table"] == initial["table"] and waiting["revealed"] == []
    assert waiting["chosen"] == {"31": 1}
    assert waiting["hand_counts"] == {"31": 9, "42": 10}
    assert first not in game.private(31)["hand"] and first not in game.private(42)["hand"]
    assert game.private(99) is None
    game.act(42, {"card": second})
    assert [entry["card"] for entry in game.snapshot()["revealed"]] == sorted([first, second])
    assert waiting["table"] == initial["table"] and waiting["revealed"] == []


def test_desktop_hotzones_consume_only_the_seats_private_hand():
    from client_gameui import _p_nimmt
    from test_desktop_card_values import Canvas

    game = NimmtGame([31, 42], seed=5)
    game.act(31, {"card": min(game.hands[31])})
    for uid in [31, 42, 99]:
        ui = {}
        private = game.private(uid)
        _p_nimmt(Canvas(), game.snapshot(), uid, str, lambda a: None,
                 lambda: None, ui, private, 800, 560)
        assert [spot[-1] for spot in ui["nm_hand"]] == (private or {}).get("hand", [])
