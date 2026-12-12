"""Web presentation for the existing coc room."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="coc",
    label="克苏鲁呼唤",
    rules="games_pkg.coc:CocGame",
    web_js="boardgames.coc.web:WEB_JS",
    web_css="boardgames.coc.web:WEB_CSS",
))
