"""Run CHROMIUM_PATH=/path/to/chromium python tests/kaituo_lobby_browser.py OUTPUT."""
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import CFG
from drawguess_lobby_browser import login, until
from server import Hub, _game_tick_loop
from web import serve


def snapshot(page):
    return page.evaluate("state.gst.state")


def play(browser, url, out):
    errors, wire, history = [], [], []
    a = login(browser, url, "海岬", False, errors)
    b = login(browser, url, "星帆", True, errors)
    pages = (a, b)
    modes = ("plain", "anime")
    if "--reverse" in sys.argv:
        a.get_by_role("button", name="二次元入口").click()
        b.get_by_role("button", name="普通入口").tap()
        modes = modes[::-1]
    users = [p.evaluate("state.uid") for p in pages]

    def observe(req):
        if req.method == "POST" and req.url.endswith("/api/game"):
            body = req.post_data_json
            if body["op"] == "action":
                wire.append({k: v for k, v in body["action"].items() if k != "_kt_request"})

    for p in pages:
        p.on("request", observe)
    a.locator("#glQuery").fill("开拓")
    a.locator('[data-game="kaituo"]').get_by_role("button", name="创建房间").click()
    until(a, "state.gst?.room?.game==='kaituo'")
    rid = a.evaluate("state.groom")
    b.locator("#glRooms > div").filter(has_text="（"+rid+"）").get_by_role("button", name="加入", exact=True).tap()
    until(a, "state.gst?.room?.players?.length===2")
    a.locator("#ghead").get_by_role("button", name="开始对局").click()
    for p in pages:
        p.locator(".kt-table").wait_for()
        p.emulate_media(reduced_motion="reduce" if "--reverse" in sys.argv else "no-preference")
    assert b.evaluate("navigator.maxTouchPoints>0")
    a.locator(".kt-manual summary").click()
    assert a.locator(".kt-notes").is_visible()
    a.locator(".kt-manual summary").click()
    assert not a.locator(".kt-notes").is_visible()
    assert snapshot(a) == snapshot(b)

    geometry, comparisons = [], []

    def shot(p, name):
        p.locator("#gpanel > .card").screenshot(path=out/f"{name}.png", animations="disabled")
        assert p.evaluate("""() => {
            const m=document.querySelector('#gmain');
            return m.scrollWidth<=m.clientWidth+1 && m.scrollHeight<=m.clientHeight+1 &&
              document.documentElement.scrollWidth<=innerWidth &&
              !document.querySelector('#glog').offsetHeight &&
              [...m.querySelectorAll('button')].every(e=>e.getAttribute('aria-label'));
        }"""), p.evaluate("[gmain.scrollWidth,gmain.clientWidth,gmain.scrollHeight,gmain.clientHeight]")

        if p.viewport_size["width"] == 390 and p.locator(".kt-map").is_visible():
            metrics = p.evaluate("""() => {
              const bounds=e=>e.getBoundingClientRect();
              const targets=[...document.querySelectorAll('.kt-map button:enabled')];
              const numbers=[...document.querySelectorAll('.kt-number')];
              const covered=targets.filter(e=>{
                const r=bounds(e);
                return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)!==e;
              });
              const hidden=numbers.filter(e=>{
                const r=bounds(e);
                return [...document.querySelectorAll('.kt-building,.kt-bandit,.kt-drop')].some(token=>{
                  const b=bounds(token);
                  return r.left<b.right && r.right>b.left && r.top<b.bottom && r.bottom>b.top;
                });
              });
              return {targets:targets.length, covered:covered.length, numbers:numbers.length,
                obscured:hidden.length, tiles:hidden.map(e=>e.parentNode.dataset.tile), cell:bounds(document.querySelector('.kt-land')).width};
            }""")
            geometry.append(dict(name=name, **metrics))
            assert metrics["covered"] == 0 and metrics["numbers"] == 25, (name, metrics)
            if p.locator(".kt-anime").count():
                assert not metrics["obscured"], (name, metrics)

    def same_seat(p, name):
        # Leave the room open, go back through the lobby and re-enter as the
        # same member. No extra clients, state substitution or turn changes.
        uid, start, initial = p.evaluate("state.uid"), p.viewport_size, snapshot(p)
        mode = p.evaluate("document.body.dataset.gameAppearance")
        other = "plain" if mode == "anime" else "anime"
        for style in (mode, other, mode):
            if p.evaluate("document.body.dataset.gameAppearance") != style:
                p.locator('[data-window-action="close"]').click()
                rail = p.locator('#uxRail [data-ux-nav="game"]')
                if rail.is_visible():
                    rail.click()
                else:
                    if not p.locator('#side [title="游戏大厅"]').is_visible():
                        p.locator("#btnSide").click()
                    p.locator('#side [title="游戏大厅"]').click()
                p.locator(f'[data-game-appearance-choice="{style}"]').click()
                p.locator("#glRooms > div").filter(has_text="（"+rid+"）").get_by_role(
                    "button", name="进入", exact=True).click()
                p.locator(".kt-table").wait_for()
            assert p.evaluate("state.uid") == uid and p.evaluate("state.groom") == rid
            assert snapshot(a) == snapshot(b) == initial
            assert p.locator(".kt-plate").count() == (25 if style == "anime" else 0)
            key = dict(name=name, room=rid, uid=uid, seq=initial["action_seq"], style=style)
            if key in comparisons:
                break
            comparisons.append(key)
            for width, height in [(390, 844), (1280, 900)]:
                p.set_viewport_size(dict(width=width, height=height))
                shot(p, f"{name}-seat-{width}-{style}")
            p.set_viewport_size(start)

    def pair(name):
        for p, style in zip(pages, modes):
            start = p.viewport_size
            for width, height in [(1280, 900), (1366, 768), (390, 844)]:
                p.set_viewport_size(dict(width=width, height=height))
                assert snapshot(p) == snapshot(a)
                assert p.evaluate("document.body.dataset.gameAppearance") == style
                assert p.locator(".kt-scene img").count() == int(style == "anime")
                shot(p, f"{name}-{width}-{style}")
                if width == 390:
                    p.locator('[data-tab="harbour"]').click()
                    shot(p, f"{name}-port-{width}-{style}")
                    p.locator('[data-tab="map"]').click()
                p.screenshot(path=out/f"{name}-viewport-{width}-{style}.png")
            p.set_viewport_size(start)

    def press(p, selector, keyboard=False):
        obj = p.locator(selector)
        assert obj.is_enabled(), (selector, snapshot(p)["res"])
        if keyboard:
            obj.focus()
            p.keyboard.press("Enter")
        elif p == b:
            obj.tap()
        else:
            obj.click()

    def act(p, selector, op, keyboard=False):
        n = len(wire)
        before = snapshot(p)
        press(p, selector, keyboard)
        for client in pages:
            until(client, "seq=>state.gst.state.action_seq===seq", before["action_seq"]+1)
        after = snapshot(a)
        assert after == snapshot(b)
        assert len(wire) == n+1 and wire[-1]["op"] == op
        history.append(dict(seq=after["action_seq"], player=p.evaluate("state.uid"), action=wire[-1],
                            next_player=after["turn_uid"], inventory=after["res"], dice=after["last_dice"],
                            production=after["production"], trade=after["last_trade"], score=after["score"],
                            robber=after["robber"], robber_pending=after["robber_pending"],
                            board=after["board"], roads=after["roads"]))
        for client, style in zip(pages, modes):
            if style == "anime":
                local = str(client.evaluate("state.uid"))
                for kind, count in after["res"][local].items():
                    diff = count-before["res"][local][kind]
                    label = client.locator(f'[data-stock="{kind}"] em').all_text_contents()
                    assert label == ([f"{diff:+d}".replace("-", "−")] if diff else [])
                if op == "robber":
                    assert client.locator(".kt-from").get_attribute("data-tile") == ",".join(map(str, before["robber"]))
                if op == "roll":
                    for item in after["production"]:
                        if str(item["uid"]) == local:
                            tile = f"{item['r']},{item['c']}"
                            amount = sum(x["n"] for x in after["production"] if x["uid"]==item["uid"]
                                         and x["r"]==item["r"] and x["c"]==item["c"])
                            assert client.locator(f'[data-tile="{tile}"] .kt-drop').text_content() == f"+{amount}"
            for key, value in after["res"][str(client.evaluate("state.uid"))].items():
                assert client.locator(f'[data-stock="{key}"] b').text_content() == str(value)
        return after

    def blocked(p, selector):
        before, n = snapshot(p), len(wire)
        target = p.locator(selector)
        assert target.is_disabled()
        box = target.bounding_box()
        x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
        if p == b:
            p.touchscreen.tap(x, y)
        else:
            p.mouse.click(x, y)
        p.wait_for_timeout(100)
        assert len(wire) == n and snapshot(a) == snapshot(b) == before

    blocked(b, '[data-vertex="1,1"]')
    for index, (p, i, j) in enumerate([(a,3,1),(b,1,1),(b,4,2),(a,1,3)]):
        if index == 0:
            shot(a, "first-map")
        if index == 1:
            blocked(b, '[data-vertex="3,1"]')
            blocked(b, '[data-vertex="3,2"]')
            # An illegal adjacent settlement submitted through the actual game API.
            before = snapshot(b)
            b.evaluate("""() => gameAPI("action",{room_id:state.groom,
              action:{op:"setup",i:3,j:2,b_i:3,b_j:3}})""")
            until(b, "document.querySelector('#status').textContent.includes('不能相邻')")
            assert snapshot(a) == snapshot(b) == before
        press(p, f'[data-vertex="{i},{j}"]', index == 0)
        assert p.locator(".kt-edge").count() == 4
        if index == 0:
            assert p.evaluate("document.activeElement.matches('.kt-edge')")
        if index == 1:
            assert p.locator(".kt-edge").evaluate_all("""els=>els.every(el=>{
              const r=el.getBoundingClientRect();
              const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
              return hit===el && Math.min(r.width,r.height)>=29
            })""")
        if index < 2:
            shot(p, f"setup-{index}")
        result = act(p, f'[data-edge="{i},{j}>{i+1},{j}"]', "setup", index == 0)
        uid = p.evaluate("state.uid")
        assert result["board"][f"{i},{j}"]["owner"] == result["roads"][f"{i},{j}>{i+1},{j}"] == uid
    assert result["phase"] == "play" and result["turn_uid"] == users[0]
    # The first local room has a deterministic seed. No stock or dice fixtures.
    for turn in range(1, 9):
        p = a if turn % 2 else b
        old = snapshot(p)
        s = act(p, '[data-control="roll"]', "roll")
        assert sum(s["last_dice"]) == s["last_roll"]
        for client in pages:
            assert client.locator(".kt-die").evaluate_all("els=>els.map(d=>d.children.length)") == s["last_dice"]
            assert set(client.locator(".kt-produced").evaluate_all("els=>els.map(d=>d.dataset.tile)")) == {
                f"{t['r']},{t['c']}" for t in s["production"]}
        if s["robber_pending"]:
            assert p.locator(".kt-land-action").count() == 24
            blocked(p, ".kt-turn")
            if turn == 3:
                same_seat(a, "seven")
            c = 4 if s["robber"][1] == 0 else 0
            assert act(p, f'[data-land="2,{c}"]', "robber")["robber"] == [2,c]
            if turn == 3:
                same_seat(a, "moved")
        else:
            for owner, stock in s["res"].items():
                for kind, count in stock.items():
                    assert count == old["res"][owner][kind]+sum(t["n"] for t in s["production"]
                        if str(t["uid"]) == owner and t["res"] == kind)
        if turn == 7:
            press(a, '[data-mode="road"]')
            shot(a, "road")
            assert act(a, '[data-edge="3,0>3,1"]', "build")["roads"]["3,0>3,1"] == users[0]
        if turn == 8:
            break
        assert act(p, ".kt-turn", "skip")["turn_uid"] == users[turn % 2]
    same_seat(b, "production")
    pair("harvest")
    press(b, '[data-tab="harbour"]')
    press(b, '[data-give="wood"]')
    press(b, '[data-want="brick"]')
    blocked(b, ".kt-seal")
    press(b, '[data-give="ore"]')
    press(b, '[data-want="ore"]')
    blocked(b, ".kt-seal")
    press(b, '[data-want="brick"]')
    assert b.locator(".kt-cargo.kt-selected").count() == 2
    assert b.locator(".kt-cargo.kt-selected").first.evaluate(
        "e=>getComputedStyle(e).backgroundColor!==getComputedStyle(e.previousElementSibling).backgroundColor")
    shot(b, "seal-ready")
    result = act(b, ".kt-seal", "trade")
    assert result["last_trade"] == dict(uid=users[1], give="ore", want="brick", n=4)
    for kind, count in s["res"][str(users[1])].items():
        assert result["res"][str(users[1])][kind] == count+dict(ore=-4,brick=1).get(kind,0)
    for client in pages:
        assert client.locator(".kt-done").is_visible()
        assert "−4" in client.locator(".kt-done").inner_text()
    shot(b, "seal-done")
    press(b, '[data-tab="map"]')
    pair("trade")
    press(b, '[data-mode="road"]')
    shot(b, "mobile-road")
    assert act(b, '[data-edge="1,0>1,1"]', "build")["roads"]["1,0>1,1"] == users[1]
    assert act(b, ".kt-turn", "skip")["turn_uid"] == users[0]
    for turn in range(9, 17):
        p = a if turn % 2 else b
        s = act(p, ".kt-dice-tray", "roll")
        if s["robber_pending"]:
            c = 4 if s["robber"][1] == 0 else 0
            act(p, f'[data-land="2,{c}"]', "robber")
        if turn < 16:
            act(p, ".kt-turn", "skip")
    press(b, '[data-tab="harbour"]')
    press(b, '[data-give="lamb"]')
    press(b, '[data-want="wheat"]')
    before = act(b, ".kt-seal", "trade")
    press(b, '[data-tab="map"]')
    press(b, '[data-mode="settle"]')
    shot(b, "paid-village-sites")
    after = act(b, '[data-vertex="2,2"]', "build")
    owner = str(users[1])
    assert after["score"][owner] == 3
    for kind, count in before["res"][owner].items():
        assert count - after["res"][owner][kind] == int(kind != "ore")
    shot(b, "paid-village")
    act(b, ".kt-turn", "skip")
    for turn in range(17, 31):
        p = a if turn % 2 else b
        s = act(p, ".kt-dice-tray", "roll")
        if s["robber_pending"]:
            c = 4 if s["robber"][1] == 0 else 0
            if turn == 18:
                shot(b, "touch-seven")
            act(p, f'[data-land="2,{c}"]', "robber")
            if turn == 18:
                shot(b, "touch-moved")
        if turn < 30:
            act(p, ".kt-turn", "skip")
    press(b, '[data-tab="harbour"]')
    press(b, '[data-give="lamb"]')
    press(b, '[data-want="wheat"]')
    stocked = act(b, ".kt-seal", "trade")
    press(b, '[data-tab="map"]')
    assert stocked["res"][owner]["wheat"] == 2 and stocked["res"][owner]["ore"] == 3
    press(b, '[data-mode="city"]')
    assert b.locator(".kt-vertex:enabled").count() == 3
    blocked(b, '[data-vertex="1,3"]')
    shot(b, "upgrade-ready")
    upgraded = act(b, '[data-vertex="2,2"]', "build")
    assert upgraded["board"]["2,2"] == {"owner":users[1], "city":True}
    assert upgraded["score"][owner] == 4
    for kind, count in stocked["res"][owner].items():
        assert count-upgraded["res"][owner][kind] == {"wheat":2,"ore":3}.get(kind,0)
    same_seat(b, "upgrade")
    # The next roll of 8 pays two bricks to the new city, independently of
    # the other player's village on another brick tile.
    for p in (a, b):
        act(b if p == a else a, ".kt-turn", "skip")
        before = snapshot(p)
        paid = act(p, ".kt-dice-tray", "roll")
    assert paid["last_roll"] == 8
    assert {"uid":users[1], "r":2, "c":2, "res":"brick", "n":2} in paid["production"]
    assert paid["res"][owner]["brick"] - before["res"][owner]["brick"] == 2
    same_seat(b, "city-income")
    assert len(wire) == len(history)+1  # All successful actions plus the rejected request.
    assert not errors, errors
    return dict(room=rid, browser=browser.version, styles=modes, users=users, mobile_touch=True,
                geometry=geometry, comparisons=comparisons, rejected="定居点不能相邻", disabled=["out of turn", "occupied", "adjacent", "robber skip",
                "insufficient stock", "identical resources"], history=history, requests=wire, errors=errors)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg=replace(CFG,bind_host="127.0.0.1",audit_dir=tmp+"/audit",web_files_dir=tmp+"/files",discovery_enabled=False)
        hub=Hub(cfg=cfg,web_password="")
        try:
            httpd=serve(hub,port=0,https=False)
            hub._start_worker(_game_tick_loop,args=(hub,hub._service_stop),name="kaituo-test-ticker")
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or shutil.which("chromium"))
                try:
                    result=play(browser,"http://127.0.0.1:"+str(httpd.server_port),out)
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False,timeout=8)
    (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Kaituo lobby passed", len(result["history"]), "actions")
