"""The printed and night-market web art ships separately from the Tk sets."""
import io

from PIL import Image

from boardgames.gallery import read_resource


def check_sheet(name, columns, rows, tile_size):
    payload, mime = read_resource(name)
    assert mime == "image/webp"
    assert len(payload) < 800_000
    width, height = tile_size
    with Image.open(io.BytesIO(payload)) as image:
        assert image.size == (columns * width, rows * height)
        cells = {
            image.crop((x * width, y * height, (x + 1) * width, (y + 1) * height)).tobytes()
            for x in range(columns) for y in range(rows)
        }
        assert len(cells) == columns * rows
    return payload


def test_web_illustration_editions_supply_distinct_atlases():
    editions = [
        check_sheet(f"gemcity-plain-v3-{tier}.webp", 4, 5, (288, 384))
        for tier in range(1, 4)
    ]
    editions.extend(
        check_sheet(f"gemcity-night-market-{tier}.webp", 4, 5, (256, 180))
        for tier in range(1, 4)
    )
    assert len(set(editions)) == 6
    check_sheet("gemcity-plain-ruby-shop.webp", 2, 1, (288, 384))
    check_sheet("gemcity-plain-v3-cover.webp", 1, 1, (768, 310))
    check_sheet("gemcity-night-market-cover.webp", 1, 1, (1280, 512))
