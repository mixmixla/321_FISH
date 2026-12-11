"""From the checkout, run python tests/lovelove_lobby_browser.py OUTPUT with Playwright and Chromium."""
from dataclasses import replace
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

from drawguess_lobby_browser import login, until
from config import CFG
from server import Hub, _game_tick_loop
from web import serve


def lobby(page):
    rail = page.locator('#uxRail [data-ux-nav="game"]')
    if rail.is_visible():
        rail.click()
    else:
        page.locator("#btnSide").click()
        page.locator('#side [title="游戏大厅"]').click()


def room_button(page, room, label):
    page.locator("#glRooms > div").filter(has_text="（" + room + "）").get_by_role(
        "button", name=label, exact=True).click()


def refresh(page, room):
    page.reload(wait_until="domcontentloaded")
    until(page, "state.uid > 0")
    if not page.locator(".ll-table").count():
        lobby(page)
        room_button(page, room, "进入")
    page.locator(".ll-table").wait_for()


def privacy(page, guest=False):
    assert page.evaluate("""() => dgFrames.filter(f => f.t === 'game_state' && f.state).every(f =>
      ['hand','drawn','peek','deck','burned'].every(k => !(k in f.state)))""")
    assert not page.locator(".ll-envelope [data-value], .ll-stock [data-value]").count()
    if guest:
        assert not page.locator(".ct-love-private,.ct-love-peek,.ct-love-submit,.ll-envelope:enabled").count()
        assert not page.evaluate("dgFrames.some(f=>f.t==='game_private' && f.state && Object.keys(f.state).length)")


def shot(page, out, name):
    page.locator(".ll-table").evaluate("""async e => {
      const urls = new Set([...e.querySelectorAll('.ct-art'), e.querySelector('.ll-hero')].map(el =>
        getComputedStyle(el).backgroundImage.match(/url\\(["']?(.+?)["']?\\)/)?.[1]).filter(Boolean));
      for (const url of urls) { const im = new Image(); im.src = url; await im.decode(); }
      await document.fonts.ready;
      if (e.scrollWidth > e.clientWidth + 1 || document.documentElement.scrollWidth > innerWidth)
        throw Error('horizontal overflow');
    }""")
    page.locator("#gmain").evaluate("el => el.scrollTop = 0")
    page.locator("#gpanel .card").screenshot(path=out / (name + ".png"))
    page.screenshot(path=out / (name + "-viewport.png"))


def trial(browser, url, out):
    errors, actions = [], []
    a, b, c, watcher = [login(browser, url, name, mobile, errors) for name, mobile in (
        ("青禾", False), ("栗子", True), ("小雪", False), ("纸鸢", True))]
    pages = (a, b, c, watcher)
    for page in pages:
        def record(req):
            if req.method == "POST" and req.url.endswith("/api/game"):
                payload = req.post_data_json
                if payload["op"] == "action":
                    actions.append(payload["action"])
        page.on("request", record)
    a.locator("#glQuery").fill("情书")
    a.locator('[data-game="lovelove"]').get_by_role("button", name="创建房间").click()
    until(a, "state.gst?.room?.game==='lovelove'")
    rid = a.evaluate("state.groom")
    for page in (b, c):
        room_button(page, rid, "加入")
    until(a, "state.gst.room.players.length===3")
    a.locator("#ghead").get_by_role("button", name="开始对局").click()
    a.locator(".ct-love-hand button").first.wait_for()
    room_button(watcher, rid, "观战")
    watcher.locator(".ll-table").wait_for()
    privacy(watcher, True)
    refresh(watcher, rid)
    privacy(watcher, True)
    ids = [p.evaluate("state.uid") for p in (a, b, c)]
    hand = ".ct-love-hand button"
    guest_frames = watcher.evaluate("dgFrames.length")
    assert a.get_by_role("button", name="翻开新摸牌").count() == 1
    a.locator(".ll-help summary").click()
    assert a.locator(".ll-rules").is_visible()
    a.locator(".ll-help summary").click()
    assert not a.locator(".ll-rules").is_visible()
    opening = a.evaluate("({priv:state.gpriv, public:state.gst.state, round:state.gst.room.round})")

    def pick(page, value, target=None, guess=None, touch=False):
        card = page.locator(hand + f'[data-value="{value}"]').first
        if touch:
            card.tap()
        else:
            card.press("Enter")
        if target is not None:
            env = page.locator(f'.ct-love-player[data-uid="{ids[target]}"]')
            assert env.is_enabled()
            if touch:
                env.tap()
            else:
                env.press("Space")
        if guess is not None:
            assert page.locator(".ct-love-submit").is_disabled()
            stamp = page.locator(f'.ct-love-guess-card[data-value="{guess}"]')
            if touch:
                stamp.tap()
            else:
                stamp.press("Enter")
        assert page.locator(".ct-love-submit").is_enabled()

    # The same player, room, two cards and recipient in four real browser captures.
    cdp = a.context.new_cdp_session(a)
    for mode in ("plain", "anime"):
        if mode == "anime":
            a.locator('[data-window-action="close"]').click()
            lobby(a)
            a.get_by_role("button", name="二次元入口").click()
            room_button(a, rid, "进入")
            until(a, "state.gpriv?.drawn===2")
        pick(a, 2, 1)
        files = a.locator(".ct-art").evaluate_all("els=>els.map(el=>el.dataset.artFile)")
        expected = "lovelove-exlibris.webp" if mode == "plain" else "lovelove-court.webp?v=anime-court-v1"
        assert files and set(files) == {expected}
        assert a.locator(".ct-love-hand .ll-folded").count() == 0
        assert a.evaluate("({priv:state.gpriv, public:state.gst.state, round:state.gst.room.round})") == opening
        for width, height in ((1280, 900), (390, 844)):
            a.set_viewport_size(dict(width=width, height=height))
            cdp.send("Emulation.setDeviceMetricsOverride", dict(width=width, height=height, deviceScaleFactor=1, mobile=width==390))
            cdp.send("Emulation.setTouchEmulationEnabled", dict(enabled=width==390))
            assert a.evaluate("innerWidth") == width
            shot(a, out, f"{mode}-{width}")
            for obj in (hand + '[aria-pressed="true"]', ".ll-envelope.ll-picked", ".ct-love-submit"):
                assert a.locator(obj).evaluate("""el => {
                  const r=el.getBoundingClientRect();
                  return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                }""")
        cdp.send("Emulation.clearDeviceMetricsOverride")
        cdp.send("Emulation.setTouchEmulationEnabled", dict(enabled=False))
        a.set_viewport_size(dict(width=1280, height=900))
    assert not actions
    # A normal seeded shuffle. Only interactions below can change the room.
    moves = [(0,2,1,None), (1,4,None,None), (2,3,1,None), (0,3,1,None),
             (1,7,None,None), (2,8,None,None), (0,1,1,3), (1,1,0,3),
             (0,1,1,3), (1,5,0,None), (0,5,1,None)]
    for index, (owner, value, target, guess) in enumerate(moves):
        actor = pages[owner]
        until(actor, "state.gst.state.cur===state.uid && !!state.gpriv?.drawn")
        pick(actor, value, target, guess, touch=owner==1)
        if index == 7:
            shot(actor, out, "guard-390")
        actor.locator(".ct-love-submit").press("Enter")
        for page in pages:
            until(page, f"state.gst?.state?.discard?.length==={index+1}")
            privacy(page, page is watcher)
        if index == 0:
            a.locator(".ct-love-peek summary").click()
            assert "当时查看" in a.locator(".ct-love-peek").inner_text()
            refresh(a, rid)
            a.locator(".ct-love-peek summary").click()
            assert "侍女" in a.locator(".ct-love-peek").inner_text()
            for other in pages[1:]:
                assert not other.locator(".ct-love-peek").count()
                assert other.evaluate("dgFrames.every(f=>!f.state?.peek)")
        if index == 1:
            until(a, "!document.querySelector('.ct-love-peek')")
            refresh(watcher, rid)
            assert watcher.locator(f'.ll-envelope[data-uid="{ids[1]}"]').get_attribute("data-status") == "protected"
            privacy(watcher, True)
        if index == 2:
            b.locator(".ll-log summary").tap()
            assert b.locator("#glog").is_visible()
            b.locator(".ll-log summary").tap()
            assert not b.locator("#glog").is_visible()
            assert any("免疫" in msg for msg in a.evaluate("state.glog"))
        if index == 3:
            assert a.locator(f'.ll-envelope[data-uid="{ids[1]}"]').get_attribute("data-status") == "alive"
        if index == 5:
            assert c.locator(".ll-envelope[data-status=out]").count() == 1
            assert not c.locator(".ct-love-hand,.ct-love-submit").count()
        assert len(actions) == index + 1
    final = a.evaluate("state.gst.state")
    assert final["status"] == "ended" and final["winner_uid"] == ids[0]
    assert all(not p.locator(".ct-love-submit,.ct-love-peek").count() for p in pages)
    a.locator("#gpanel .card").screenshot(path=out / "ending.png")
    until(a, "state.gst.room.status==='created'", timeout=12)
    a.locator("#ghead").get_by_role("button", name="开始对局").click()
    until(a, "state.gst.room.round===2 && !!state.gpriv?.drawn")
    until(watcher, "state.gst.room.round===2 && state.gst.state?.status==='playing'")
    assert not a.evaluate("state.gst.state.discard.length")
    privacy(watcher, True)
    encore = [(0,5,0,None), (1,1,2,8), (2,1,0,6), (0,1,1,4), (1,2,2,None),
              (2,5,2,None), (0,3,1,None), (2,6,0,None), (0,7,None,None), (2,1,0,8)]
    for index, (owner, value, target, guess) in enumerate(encore):
        actor = pages[owner]
        until(actor, "state.gst.state.cur===state.uid && !!state.gpriv?.drawn")
        if index == 8:
            assert actor.locator(hand + '[data-value="8"]').is_disabled()
        pick(actor, value, target, guess, touch=owner==1)
        actor.locator(".ct-love-submit").click()
        for page in pages:
            until(page, f"state.gst?.state?.discard?.length==={index+1}")
            privacy(page, page is watcher)
        if index == 7:
            until(a, "state.gpriv?.hand===7 && state.gpriv?.drawn===8")
            assert any("交换手牌" in msg for msg in actor.evaluate("state.glog"))
    second_final = c.evaluate("state.gst.state")
    assert second_final["status"] == "ended" and second_final["alive"] == [ids[2]]
    assert second_final["winner_uid"] == ids[2] and len(actions) == len(moves) + len(encore)
    assert not errors, errors
    return dict(chromium=browser.version, room=rid, players=ids, seeds=[3,70], opening=opening, final=final, second_final=second_final,
                moves=actions, rounds=[1,2], spectator_frames_after_first_refresh=guest_frames, page_errors=errors)


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg = replace(CFG, bind_host="127.0.0.1", audit_dir=tmp+"/audit", web_files_dir=tmp+"/files",
                      discovery_enabled=False, admin_pwd=secrets.token_urlsafe(24))
        hub = Hub(cfg=cfg, web_password="")
        hub.rooms._seed_for = lambda room: 3 if room.round_no == 0 else 70
        try:
            listener = serve(hub, port=0, https=False)
            hub._start_worker(_game_tick_loop, args=(hub, hub._service_stop), name="game-ticker")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or shutil.which("chromium"))
                try:
                    report = trial(browser, f"http://127.0.0.1:{listener.server_port}", out)
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False, timeout=8)
    for size in (1280, 390):
        pair = [Image.open(out / f"{mode}-{size}.png").convert("RGB") for mode in ("plain", "anime")]
        combo = Image.new("RGB", (sum(im.width for im in pair)+8, max(im.height for im in pair)), "#ebe5dc")
        combo.paste(pair[0], (0, 0))
        combo.paste(pair[1], (pair[0].width+8, 0))
        combo.save(out / f"compare-{size}.png")
    (out / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Passed {len(report['moves'])} moves, two rounds, four browser contexts.")


if __name__ == "__main__":
    main()
