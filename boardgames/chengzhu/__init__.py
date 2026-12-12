"""Web presentation for the existing ChengZhu game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="chengzhu",
    label="我是城主",
    rules="games_pkg.chengzhu:ChengZhuGame",
    web_js="boardgames.chengzhu.web:WEB_JS",
    web_css="boardgames.chengzhu.web:WEB_CSS",
))
