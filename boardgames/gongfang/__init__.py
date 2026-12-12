"""Web presentation for the existing Gongfang game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="gongfang",
    label="工坊",
    rules="games_pkg.gongfang:GongfangGame",
    web_js="boardgames.gongfang.web:WEB_JS",
    web_css="boardgames.gongfang.web:WEB_CSS",
))
