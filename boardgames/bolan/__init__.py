"""Web presentation for the existing Bolan game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="bolan",
    label="波兰大选",
    rules="games_pkg.bolan:BolanGame",
    web_js="boardgames.bolan.web:WEB_JS",
    web_css="boardgames.bolan.web:WEB_CSS",
))
