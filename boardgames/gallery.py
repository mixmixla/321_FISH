"""Shared gallery art: strict HTTP names and canvas-owned Tk image lifetime.

Only optimized bitmaps live in assets; no base64 is injected into the chat page.
Pillow/Tk remain lazy so the server and headless callers can import this module.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path


ART_ROOT = Path(__file__).resolve().parents[1] / "assets" / "boardgame" / "gallery"
COVERS = {
    "tielu": "cover-tielu.webp",
    "azul": "cover-azul.webp",
    "tile2048": "cover-tile2048.webp",
    "gomoku": "cover-gomoku.webp",
    "gomoku_solo": "cover-gomoku.webp",
    "gemcity": "cover-gemcity.webp",
    "betrayal": "cover-betrayal.webp",
    "lovelove": "cover-lovelove.webp",
    "rps": "cover-rps.webp",
    "dou": "cover-dou-lobby.webp",
    "junqi": "cover-junqi-lobby.webp",
    "balatro": "cover-balatro.webp",
}
FEATURED = ("tile2048", "gomoku_solo", "tielu", "azul", "gemcity")
ART_FILES = frozenset(COVERS.values()) | {
    "cover-junqi.webp",
    "tile2048-walnut-cut.webp", "tile2048-ink-chronicle.webp",
    "tile2048-atlas.webp", "gomoku-board.webp", "gomoku-stones.png",
    "gemcity-plain-v3-1.webp", "gemcity-plain-v3-2.webp", "gemcity-plain-v3-3.webp",
    "gemcity-plain-v3-cover.webp", "gemcity-plain-ruby-shop.webp", "gemcity-night-market-cover.webp",
    "gemcity-night-market-1.webp", "gemcity-night-market-2.webp", "gemcity-night-market-3.webp",
    "gemcity-tier1.webp", "gemcity-tier2.webp", "gemcity-tier3.webp",
    "gemcity-patrons.webp", "lovelove-court.webp",
    "lovelove-desk.webp", "lovelove-campus.webp", "lovelove-exlibris.webp",
    "betrayal-rooms.webp", "betrayal-items.webp",
    "betrayal-night-scenes.webp", "betrayal-ink-chapters.webp", "betrayal-comic-rooms.webp", "betrayal-comic-objects.webp", "betrayal-estate-objects.webp",
    "betrayal-events.webp", "betrayal-omens.webp",
    "gemcity-jewels.webp", "rps-hands.webp",
    "tielu-coach-cards.webp", "tielu-stations.webp",
    "cover-dou.webp",
    "dou-beastgirls.webp",
    "dou-terrain.webp",
    "junqi-officers.webp",
    "nimmt-stall.webp",
    "ludo-aviators.webp",
    "ludo-cloud-airports.webp",
    "davinci-bureau.webp",
    "blokus-artisans.webp",
    "arcade-orchard.webp",
    "halloween-ring.webp", "halloween-gong.webp", "halloween-fruits.webp",
    "arcade-bell.png",
    "connect4-matsuri.webp",
    "arcade-yacht.webp",
    "yahtzee-lab.webp", "yahtzee-wood.webp",
    "arcade-atelier.webp",
    "azul-harbor.webp", "azul-carp-kiln.webp",
    "drawguess-paper.webp", "drawguess-inkrush.webp",
    "othello-printmaker.webp",
    "liar-still.webp", "liar-watch.webp", "liar-bluff.webp", "liar-truth.webp",
    "arcade-math.webp", "calc24-drafting.webp", "calc24-club.webp",
    "arcade-numbers.webp",
    "balatro-jokers-core.webp",
    "cards-uno-dealer.webp", "uno-manga-club.webp", "uno-manga-emblems.webp",
    "cards-blackjack-dealer.webp", "blackjack-walnut-arc.webp", "blackjack-brass-shoe.webp",
    "blackjack-scarlet-duel.webp", "blackjack-atelier-courts.webp", "blackjack-nocturne-courts.webp",
    "cards-matchpairs-hostess.webp", "matchpairs-rooftops.webp",
    "spy-roundtable.webp", "spy-word-cards.webp",
    "spy-seat-1.webp", "spy-seat-2.webp", "spy-seat-3.webp",
    "spy-seat-4.webp", "spy-seat-5.webp", "spy-seat-6.webp",
    "economy-kaituo-terrain-v2.webp", "kaituo-merchant.webp",
    "kaituo-goods.webp", "kaituo-models.webp",
}
MIME_TYPES = {".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
              ".png": "image/png"}


def resource_path(name):
    """Resolve one exact allowlisted filename; reject traversal and outside links."""
    if not isinstance(name, str) or name not in ART_FILES:
        raise FileNotFoundError("Unknown game art")
    root = ART_ROOT.resolve()
    path = (root / name).resolve()
    if path.parent != root or not path.is_file():
        raise FileNotFoundError("Missing game art")
    return path


def read_resource(name):
    """Return bytes + MIME, without needing Pillow or importing a game renderer."""
    path = resource_path(name)
    return path.read_bytes(), MIME_TYPES[path.suffix.lower()]


@lru_cache(maxsize=len(set(COVERS.values())))
def _cover_version(name):
    return sha256(resource_path(name).read_bytes()).hexdigest()[:12]


def cover_url(game):
    """Known cover URL or an empty string for the existing gradient fallback."""
    name = COVERS.get(game)
    if not name:
        return ""
    try:
        return f"/game-art/{name}?v={_cover_version(name)}"
    except OSError:
        return ""


def prioritise(names):
    """Move a short curated list first; preserve all remaining relative order."""
    ranks = {name: index for index, name in enumerate(FEATURED)}
    return sorted(names, key=lambda name: ranks.get(name, len(ranks)))


@lru_cache(maxsize=len(set(COVERS.values())))
def _cover_source(name):
    from PIL import Image
    with Image.open(resource_path(name)) as image:
        return image.convert("RGB")


def paint_cover(canvas, game, width, height):
    """Paint a crop-fit cover; one PhotoImage per canvas, created on its Tk thread."""
    name = COVERS.get(game)
    if not name or not isinstance(getattr(canvas, "_w", None), str):
        return False
    try:
        from PIL import Image, ImageOps, ImageTk
        size = max(1, round(width)), max(1, round(height))
        key = name, size
        cached = getattr(canvas, "_gallery_cover", None)
        if not cached or cached[0] != key:
            pixels = ImageOps.fit(_cover_source(name), size, Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(pixels, master=canvas)
            canvas._gallery_cover = key, photo
        canvas.create_image(0, 0, anchor="nw", image=canvas._gallery_cover[1],
                            tags="gallery-cover")
        return True
    except (ImportError, OSError, ValueError):
        return False
