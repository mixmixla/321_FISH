"""Web presentation for the existing werewolf room."""
from boardgames.registry import GamePackage, register


register(GamePackage(
    name="werewolf",
    label="狼人杀",
    rules="games_pkg.werewolf:WerewolfGame",
    web_js="boardgames.werewolf.web:WEB_JS",
    web_css="boardgames.werewolf.web:WEB_CSS",
))
