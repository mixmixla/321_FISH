"""Run CHROMIUM_PATH=/path/to/chromium python tests/kalah_lobby_browser.py OUTPUT."""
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


# Legal wire hole IDs. This natural game includes an extra turn, captures by
# both sides, empty pits on the moving side, and a sweep after the 14th sow.
MOVES = [3, 1, 10, 3, 13, 3, 9, 4, 9, 1, 10, 5, 9, 6]


def snapshot(page):
    return page.evaluate("state.gst.state")


def pit(page, index):
    return page.locator(f".kl-cell[data-cell='{index}']")


def assert_board(page, s):
    view = page.locator(".kl-cell").evaluate_all("""cells => cells.map(e => ({
        i:+e.dataset.cell,n:+e.querySelector('.kl-count').textContent,
        seeds:e.querySelectorAll('.kl-pile .kl-bean').length,
        playable:e.matches('button:enabled'), name:e.getAttribute('aria-label')
    }))""")
    assert len(view) == 14 and sum(s["cells"]) == 48
    uid = page.evaluate("state.uid")
    for item in view:
        i = item["i"]
        assert item["name"] and item["n"] == item["seeds"] == s["cells"][i]
        own = (i < 6 and uid == s["p0"]) or (i >= 8 and uid == s["p1"])
        assert item["playable"] == bool(own and s["turn"] == uid and s["cells"][i] and s["status"] == "playing")


def fit(page):
    assert page.evaluate("""() => {
        const b=document.querySelector('.kl-board').getBoundingClientRect();
        const m=document.querySelector('#gmain').getBoundingClientRect();
        return b.left>=m.left-1 && b.right<=m.right+1 && b.top>=m.top-1 && b.bottom<=m.bottom+1
          && document.documentElement.scrollWidth<=innerWidth;
    }""")
    assert page.locator(".kl-pit").evaluate_all("""cells=>cells.every(e=>
        getComputedStyle(e).backgroundColor==='rgba(0, 0, 0, 0)' &&
        getComputedStyle(e).backgroundImage==='none')""")
    for cell in page.locator(".kl-pit").all():
        r = cell.bounding_box()
        assert r["width"] >= 32 and r["height"] >= 38


def click_blocked(page, index, sent):
    button = pit(page, index)
    assert button.is_disabled()
    r = button.bounding_box()
    n = len(sent)
    page.mouse.click(r["x"] + r["width"]/2, r["y"] + r["height"]/2)
    page.wait_for_timeout(70)
    assert len(sent) == n


def observe(page, sent):
    def request(r):
        if r.url.endswith("/api/game") and r.method == "POST":
            body = r.post_data_json
            if body.get("op") == "action":
                sent.append(body["action"])
    page.on("request", request)
    page.evaluate("""() => {
      window.kalahRolls=[];
      new MutationObserver(records=>{
        for(const r of records) for (const e of r.addedNodes) {
          if (e.matches?.('.kl-rolling')) {
            const animation=e.getAnimations()[0];
            if(!animation) continue;
            const board=e.closest('.kl-board');
            const rect=board.getBoundingClientRect();
            // Resolve the actual animated keyframes to bowls by screen geometry.
            const centers=[...board.querySelectorAll('.kl-cell')].map(cell=>{
              const r=cell.getBoundingClientRect();
              return {i:+cell.dataset.cell,x:r.x+r.width/2,y:r.y+r.height/2};
            });
            kalahRolls.push(animation.effect.getKeyframes().map(k=>{
              const x=rect.x+parseFloat(k.left)*rect.width/100;
              const y=rect.y+parseFloat(k.top)*rect.height/100;
              return centers.find(p=>Math.hypot(p.x-x,p.y-y)<1)?.i;
            }));
          }
        }
      }).observe(document.body,{subtree:true,childList:true});
    }""")


def play(browser, url, out):
    errors = []
    a = login(browser, url, "松石", False, errors)
    b = login(browser, url, "琥珀", True, errors)
    sent = []
    for page in (a, b):
        observe(page, sent)
    a.locator("#glQuery").fill("播棋")
    a.locator('[data-game="kalah"]').get_by_role("button",name="创建房间").click()
    until(a, "state.gst?.room?.game === 'kalah'")
    rid = a.evaluate("state.groom")
    b.locator("#glRooms > div").filter(has_text="（"+rid+"）").get_by_role("button",name="加入",exact=True).click()
    until(a,"state.gst?.room?.players?.length===2")
    a.locator("#ghead").get_by_role("button",name="开始对局").click()
    for page in (a,b):
        page.locator(".kl-table").wait_for()
        fit(page)
        h = page.locator(".kl-help")
        assert not h.locator("p").is_visible()
        h.locator("summary").click()
        assert h.locator("p").is_visible()
        h.locator("summary").click()
        assert_board(page, snapshot(page))
    click_blocked(a,8,sent)
    click_blocked(b,13,sent)
    turns = []
    checked_empty = False
    for k, hole in enumerate(MOVES,1):
        before = snapshot(a)
        player = a if before["turn"] == before["p0"] else b
        if not checked_empty:
            for i in (range(6) if player == a else range(8,14)):
                if not before["cells"][i]:
                    click_blocked(player, i, sent)
                    checked_empty = True
                    break
        button = pit(player,hole-1)
        assert button.is_enabled()
        if k == 1:
            old_button = button.element_handle()
            button.focus()
            player.keyboard.press("Enter")
        elif player == b:
            button.tap()
        else:
            button.click()
        for page in (a,b):
            until(page,"old => JSON.stringify(state.gst?.state?.cells)!==JSON.stringify(old)",before["cells"])
            assert_board(page,snapshot(page))
        s = snapshot(a)
        assert s == snapshot(b) and sent == [dict(hole=n) for n in MOVES[:k]]
        assert s["last"][:2] == [before["turn"],hole-1]
        assert s["last"][3] == (k==1)
        assert s["last"][4] == {7:7,10:2}.get(k,0)
        if k < len(MOVES):
            assert (s["turn"] == before["turn"]) == s["last"][3]
        route = [hole-1]
        skip = 7 if player == a else 6
        for _ in range(before["cells"][hole-1]):
            target = (route[-1]+1)%14
            route.append((target+1)%14 if target==skip else target)
        for page in (a,b):
            paths = page.evaluate("kalahRolls")
            assert len(paths)==k and paths[-1]==route, (k,paths[-1],route)
            assert paths[-1][-1] == s["last"][2]
        if k==1:
            assert a.locator(".kl-pit:enabled").first.evaluate("e=>document.activeElement===e")
            old_button.evaluate("e=>e.click()")
            a.wait_for_timeout(70)
            assert len(sent) == 1
            old_button.dispose()
        turns.append(s)
        if k == 7:
            for width,height in [(1280,900),(390,844)]:
                for page,style in [(a,"plain"),(b,"anime")]:
                    page.set_viewport_size(dict(width=width,height=height))
                    session = page.context.new_cdp_session(page)
                    session.send("Emulation.setTouchEmulationEnabled",{"enabled":width==390})
                    assert bool(page.evaluate("navigator.maxTouchPoints")) == (width==390)
                    until(page,"!document.querySelector('.kl-rolling')")
                    fit(page)
                    assert snapshot(page) == s
                    assert page.evaluate("document.body.dataset.gameAppearance") == style
                    page.locator("#gpanel > .card").screenshot(path=out/f"pair-{width}-{style}.png")
                    page.screenshot(path=out/f"viewport-{width}-{style}.png")
                    session.detach()
            a.set_viewport_size(dict(width=1280,height=900))
            b.set_viewport_size(dict(width=390,height=844))
    assert checked_empty and s["status"]=="ended" and s["winner_uid"]==s["p1"]
    assert s["cells"] == [0]*6+[6,42]+[0]*6 and before["cells"][8:] != [0]*6
    for page,style in [(a,"plain"),(b,"anime")]:
        assert page.locator(".kl-pit:enabled").count() == 0
        page.locator("#gpanel > .card").screenshot(path=out/f"ending-{style}.png")
    assert not errors, errors
    return dict(browser=browser.version,room=rid,paired_after_move=7,wire_holes=MOVES,
                blocked=["opponent pit","out of turn","empty own pit","ended"],
                keyboard="Enter",input_devices=["mouse","emulated touch"],
                rolls_per_player=len(MOVES),states=turns,page_errors=errors)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg=replace(CFG,bind_host="127.0.0.1",audit_dir=tmp+"/audit",web_files_dir=tmp+"/files",discovery_enabled=False)
        hub=Hub(cfg=cfg,web_password="")
        try:
            httpd=serve(hub,port=0,https=False)
            hub._start_worker(_game_tick_loop,args=(hub,hub._service_stop),name="kalah-test-ticker")
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or shutil.which("chromium"))
                try:
                    result=play(browser,"http://127.0.0.1:"+str(httpd.server_port),out)
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False,timeout=8)
    (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Passed 14 moves in two browser sessions; 7-seed and 2-seed captures; final stores 6 and 42.")
