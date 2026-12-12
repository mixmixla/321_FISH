"""Web presentation for the existing Shogi game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="shogi",
    label="将棋",
    rules="games_pkg.shogi:ShogiGame",
    web_js="boardgames.shogi.web:WEB_JS",
    web_css="boardgames.shogi.web:WEB_CSS",
))
