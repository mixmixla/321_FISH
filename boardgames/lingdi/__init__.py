"""Web presentation for the existing Lingdi game."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="lingdi",
    label="领地",
    rules="games_pkg.lingdi:LingdiGame",
    web_js="boardgames.lingdi.web:WEB_JS",
    web_css="boardgames.lingdi.web:WEB_CSS",
))
