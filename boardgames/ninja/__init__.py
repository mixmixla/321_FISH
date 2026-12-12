"""Web presentation for the existing NinjaNight game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="ninja",
    label="忍者之夜",
    rules="games_pkg.ninja:NinjaNightGame",
    web_js="boardgames.ninja.web:WEB_JS",
    web_css="boardgames.ninja.web:WEB_CSS",
))
