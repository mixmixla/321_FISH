"""Ship the table in the existing self-contained Web page."""
from base64 import b64encode
from pathlib import Path


HERE = Path(__file__).parent
WEB_JS = (HERE / "table.js").read_text(encoding="utf-8")
WEB_CSS = (HERE / "table.css").read_text(encoding="utf-8")
for asset in ("walnut", "lantern-market"):
    data = b64encode((HERE / f"{asset}.webp").read_bytes()).decode("ascii")
    WEB_CSS = WEB_CSS.replace(f"@kalah-{asset}@", "data:image/webp;base64," + data)
