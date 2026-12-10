"""Run against a disposable production Hub: python tests/azul_lobby_browser.py OUTPUT."""
import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CFG
from games_pkg.azul import AzulGame
from server import Hub
from web import serve


def wait(page, expression, arg=None):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if page.evaluate(expression, arg):
            return
        page.wait_for_timeout(40)
    raise AssertionError(expression)


def enter(browser, url, name, mobile):
    size = {"width": 390 if mobile else 1360, "height": 844 if mobile else 900}
    context = browser.new_context(viewport=size, is_mobile=mobile, has_touch=mobile)
    page = context.new_page()
    page.goto(url)
    page.locator("#nick").fill(name)
    page.locator("#btnLogin").click()
    rail = page.locator('#uxRail [data-ux-nav="game"]')
    wait(page, "state.uid > 0")
    if rail.is_visible():
        rail.click()
    else:
        page.locator("#btnSide").click()
        page.locator('#side [title="游戏大厅"]').click()
    page.get_by_role("button", name="二次元入口" if mobile else "普通入口").click()
    return page


def capture(page, out, name):
    page.locator("#gmain").evaluate("e=>e.scrollTop=0")
    page.locator("#gpanel > .card").screenshot(path=out / (name + ".png"))


def exercise(browser, url, out):
    host = enter(browser, url, "青瓷", False)
    guest = enter(browser, url, "朱砂", True)
    errors = []
    requests = []

    def observe(request):
        if request.method == "POST" and request.url.endswith("/api/game"):
            body = request.post_data_json
            if body.get("op") == "action":
                requests.append(body["action"])

    for p in (host, guest):
        p.on("request", observe)
        p.on("pageerror", lambda e: errors.append(str(e)))
    host.locator("#glQuery").fill("花砖")
    host.locator('[data-game="azul"]').get_by_role("button", name="创建房间").click()
    wait(host, "state.groom && state.gst?.room?.game==='azul'")
    room = host.evaluate("state.groom")
    guest.locator("#glRooms > div").filter(has_text="（" + room + "）").get_by_role("button", name="加入", exact=True).click()
    wait(host, "state.gst.room.players.length===2")
    host.locator("#ghead").get_by_role("button", name="开始对局").click()
    for p, style in [(host, "plain"), (guest, "anime")]:
        p.locator(".azgrid").wait_for()
        assert p.evaluate("document.body.dataset.gameAppearance") == style
    pages = {p.evaluate("state.uid"): p for p in (host, guest)}
    state = host.evaluate("state.gst.state")
    model = AzulGame(state["players"], seed=0)
    model.offers = [[t["c"] for t in plate] for plate in state["offers"]]
    for p in (host, guest):
        assert p.locator(".azfactory .azpick").count() == sum(map(len, state["offers"]))
        assert p.locator(".azpenalty").count() == 7 * len(pages)
        assert p.locator(".azpool .azfirst-marker").count() == 1
    moves = []
    for turn in range(20):
        uid = state["turn_uid"]
        page = pages[uid]
        source = page.locator(".azpick")
        options = [(str(i), Counter(t["c"] for t in plate)) for i, plate in enumerate(state["offers"])]
        options.append(("center", Counter(t["c"] for t in state["center"])))
        choices = [(src, c, n) for src, counts in options for c, n in counts.items()]
        if turn == 1 and state["center"]:
            choices = [v for v in choices if v[0] == "center"]
        src, color, n = max(choices, key=lambda v: v[2])
        pick = source.and_(page.locator(f'[data-azsrc="{src}"][data-azcol="{color}"]')).first
        if turn == 0:
            source.first.click()
            source.last.click()
            source.last.press("Escape")
            assert page.locator(".azchosen").count() == 0
            assert page.evaluate("state.gst.state") == state
        if page is guest:
            pick.tap()
        else:
            pick.click()
        allowed = page.locator(".azrow.azok")
        bad = page.locator(".azrow.azbad")
        if bad.count():
            assert bad.first.get_attribute("aria-disabled") == "true"
            bad.first.click(force=True)
            assert page.evaluate("state.gst.state") == state
        # Fill the smallest legal row, exercising partial batches and floor overflow.
        dest = allowed.first if allowed.count() else page.locator(".azfloor.azok")
        row = int(dest.get_attribute("data-azdrop"))
        if turn == 3:
            # Same room and same public state. Capture each skin at both viewport sizes.
            for p, style in ((host, "plain"), (guest, "manga")):
                for width in (1360, 390):
                    p.set_viewport_size({"width": width, "height": 844 if width == 390 else 900})
                    assert p.locator(".azgrid").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
                    capture(p, out, f"azul-{style}-{width}")
                    if width == 390:
                        p.locator(".azboard.me").screenshot(path=out / f"azul-{style}-390-board.png")
                p.set_viewport_size({"width": 1360 if p is host else 390, "height": 900 if p is host else 844})
        if turn == 0:
            pick.drag_to(dest)
        elif page is guest:
            dest.tap()
        else:
            dest.press("Enter")
        take = {"op": "take", "src": src, "col": color}
        place = {"op": "place", "row": row} if row >= 0 else {"op": "floor"}
        model.act(uid, take)
        model.act(uid, place)
        expected = model.snapshot()
        for p in pages.values():
            wait(p, "([u,r])=>state.gst.state.turn_uid===u && state.gst.state.round===r && !state.gst.state.pending",
                                arg=[expected["turn_uid"], expected["round"]])
            state = p.evaluate("state.gst.state")
            for key in ("turn_uid", "start_uid", "marker_uid", "rows", "floor", "floor_tiles", "wall", "score", "center"):
                assert state[key] == expected[key], (turn, key, state[key], expected[key])
            if state["round"] == 1:
                assert state["offers"] == expected["offers"]
        assert requests[2*turn:] == [take, place]
        moves.append([uid, src, color, n, row, state["floor"]])
        if state["round"] > 1:
            break
    assert state["round"] == 2 and any(v for wall in state["wall"].values() for v in wall.values())
    for p in pages.values():
        assert p.locator(".azpool .azfirst-marker").count() == 1
        assert p.locator(".azwcell.azfilled").count() == sum(bool(v) for w in state["wall"].values() for v in w.values())
    capture(host, out, "azul-round-two")
    assert not errors, errors
    return {"room": room, "moves": moves, "action_requests": len(requests), "new_round": state["round"], "score": state["score"],
            "next_starter": state["start_uid"], "page_errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg = replace(CFG, bind_host="127.0.0.1", admin_pwd=secrets.token_urlsafe(24),
                      audit_dir=tmp+"/audit", web_files_dir=tmp+"/files", discovery_enabled=False)
        hub = Hub(cfg=cfg, web_password="")
        try:
            httpd = serve(hub, port=0, https=False)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=args.chromium)
                result = exercise(browser, f"http://127.0.0.1:{httpd.server_port}", args.output)
                browser.close()
        finally:
            hub.shutdown(normal=False, timeout=8)
    (args.output/"azul-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
