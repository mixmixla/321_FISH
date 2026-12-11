"""Web presentation for the existing Kalah game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="kalah",
    label="非洲播棋",
    rules="games_pkg.kalah:KalahGame",
    web_js="boardgames.kalah.web:WEB_JS",
    web_css="boardgames.kalah.web:WEB_CSS",
))
