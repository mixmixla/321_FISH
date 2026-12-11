"""Run from the patched checkout: python tests/yahtzee_lobby_browser.py OUTPUT."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import CFG
from server import Hub
from web import serve


def until(page, expression):
    end = time.monotonic() + 10
    while time.monotonic() < end:
        if page.evaluate(expression):
            return
        page.wait_for_timeout(30)
    raise AssertionError(expression)


def enter(browser, url, name, mobile, errors, actions):
    width, height = (390, 844) if mobile else (1280, 900)
    ctx = browser.new_context(viewport=dict(width=width, height=height), is_mobile=mobile, has_touch=True)
    page = ctx.new_page()
    page.set_default_timeout(9000)
    page.on("pageerror", lambda e: errors.append(str(e)))

    def record(req):
        if req.url.endswith("/api/game") and req.method == "POST":
            data = req.post_data_json
            if data.get("op") == "action":
                actions.append(data["action"])

    page.on("request", record)
    page.goto(url)
    page.locator("#nick").fill(name)
    page.locator("#btnLogin").click()
    until(page, "state.uid > 0")
    nav = page.locator('#uxRail [data-ux-nav="game"]')
    if nav.is_visible():
        nav.click()
    else:
        page.locator("#btnSide").tap()
        page.locator('#side [title="游戏大厅"]').tap()
    page.get_by_role("button", name="二次元入口" if mobile else "普通入口").click()
    return page


def exercise(browser, url, out):
    errors, actions = [], []
    a = enter(browser, url, "松木", False, errors, actions)
    b = enter(browser, url, "薄荷", True, errors, actions)
    a.locator("#glQuery").fill("快艇")
    a.locator('[data-game="yahtzee"]').get_by_role("button", name="创建房间").click()
    until(a, "state.groom && state.gst?.room?.game==='yahtzee'")
    room = a.evaluate("state.groom")
    b.locator("#glRooms > div").filter(has_text="（"+room+"）").get_by_role("button",name="加入",exact=True).tap()
    until(a, "state.gst.room.players.length===2")
    a.locator("#ghead").get_by_role("button",name="开始对局").click()
    a.locator(".yacht-cup:enabled").wait_for()
    b.locator(".yacht-lab").wait_for()
    pages = (a, b)

    def wait_both(expr):
        for page in pages:
            until(page, "state.gst?.state && (" + expr + ")")

    def die(page, index):
        return page.locator(f'.yacht-die[data-index="{index}"]')

    def shot(page, name):
        panel = page.locator("#gpanel .card")
        page.locator("#gmain").evaluate("(e)=>e.scrollTop=0")
        panel.screenshot(path=out/(name+".png"), animations="disabled")
        if name.startswith(("02-", "05-", "07-", "09-")):
            assert page.viewport_size=={"width":390,"height":844}
            page.screenshot(path=out/(name+"-390x844.png"), animations="disabled")
        assert page.locator(".yacht-table").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.locator(".yacht-cell").evaluate_all("""cards=>cards.every(c=>{
            const outer=c.getBoundingClientRect(),coin=c.querySelector("b").getBoundingClientRect();
            return coin.x>=outer.x-1 && coin.right<=outer.right+1;
        })""")
        assert page.locator(".yacht-table").evaluate("""e=>!/[保留重掷组合点数记分记录说明]/.test(e.innerText)""")

    assert "首掷" in a.locator(".yacht-cup").get_attribute("aria-label")
    assert a.locator(".yacht-meter .lit").count()==3
    for p in pages:
        assert p.locator(".yacht-cell").count()==13
        assert not p.locator(".yacht-legend").is_visible()
        p.locator(".yacht-help summary").click()
        assert p.locator(".yacht-legend").is_visible()
        assert p.locator(".yacht-key").count()==7
        p.locator(".yacht-help summary").click()
    assert not b.locator(".yacht-cup:enabled,.yacht-die:enabled,.yacht-cell:enabled").count()
    a.locator(".yacht-cup").click()
    wait_both("state.gst.state.rolls_left===2")
    before = a.evaluate("state.gst.state.dice.slice()")
    # Keyboard and pointer both operate the actual dice.
    die(a,1).press("Space")
    die(a,2).click()
    die(a,2).click()
    die(a,4).click()
    assert die(a,2).get_attribute("aria-pressed") == "false"
    a.locator(".yacht-cup").evaluate("e=>{window.oldCup=e; e.click(); e.onclick();}")
    wait_both("state.gst.state.rolls_left===1")
    after = a.evaluate("state.gst.state.dice.slice()")
    assert b.evaluate("state.gst.state.dice") == after
    assert [before[i] for i in (1,4)] == [after[i] for i in (1,4)]
    a.evaluate("oldCup.onclick()")
    assert actions == [{"op":"roll"},{"op":"reroll","keep":[1,4]}], actions
    assert a.locator(".yacht-meter .lit").count()==1
    assert a.locator(".yacht-cell.single .yacht-face").count()==6
    for cat,values in {"three":[3,3,3],"four":[4]*4,"house":[3,3,3,2,2],"small":[1,2,3,4],
                       "large":[1,2,3,4,5],"yahtzee":[5]*5,"chance":[2,6,1,3,5]}.items():
        faces=a.locator(f'.yacht-cell[data-cat="{cat}"] .yacht-face')
        assert faces.evaluate_all("els=>els.map(e=>e.children.length)")==values
    # Both clients see the same authoritative roll and score board.
    b.locator(".yacht-seat").first.tap()
    shot(a,"01-wood-desktop")
    a.set_viewport_size(dict(width=390, height=844))
    shot(a,"05-wood-narrow-same-roll")
    shot(b,"02-lab-touch-same-roll")
    assert b.evaluate("state.gst.state.dice")==a.evaluate("state.gst.state.dice")==after
    for page in pages:
        history=page.locator(".yacht-history summary")
        assert not page.locator("#glog").is_visible()
        history.tap()
        assert page.locator(".yacht-history").evaluate("e=>e.open")
        assert page.locator("#glog").is_visible()
        assert page.locator("#glog .glogl").all_text_contents()==page.evaluate("state.glog")
        history.tap()
        assert not page.locator("#glog").is_visible()
    b.set_viewport_size(dict(width=1280, height=900))
    shot(b,"06-lab-wide-same-roll")
    a.set_viewport_size(dict(width=1280, height=900))
    b.set_viewport_size(dict(width=390, height=844))
    b.locator(".yacht-seat").nth(1).tap()
    a.locator(".yacht-cup").click()
    wait_both("state.gst.state.rolls_left===0")
    assert a.locator(".yacht-meter .lit").count()==0
    assert not a.locator(".yacht-cup:enabled,.yacht-die:enabled").count()
    a.locator(".yacht-seat").nth(1).click()
    assert not a.locator(".yacht-cell:enabled").count()
    a.locator(".yacht-seat").first.click()
    assert a.locator(".yacht-cell:enabled").count() == 13
    points = a.evaluate("state.gst.state.dice.reduce((a,b)=>a+b,0)")
    a.locator('[data-cat="chance"]').evaluate("e=>{window.oldScore=e; e.click(); e.onclick();}")
    wait_both("state.gst.state.round===2")
    a.evaluate("oldScore.onclick(); oldCup.onclick()")
    assert a.evaluate("state.gst.state.scores[state.uid].chance") == points
    b.locator(".yacht-cup").tap()
    wait_both("state.gst.state.rolls_left===2")
    die(b,0).tap()
    assert die(b,0).get_attribute("aria-pressed") == "true"
    shot(b,"03-lab-touch-held")
    b.locator(".yacht-cup").tap()
    wait_both("state.gst.state.rolls_left===1")
    assert actions[-1] == {"op":"reroll","keep":[0]}
    die(b,0).tap()
    zero = b.evaluate("Object.keys(state.gst.state.preview).find(c=>state.gst.state.preview[c]===0)")
    target = b.locator(f'[data-cat="{zero}"]')
    assert target.is_enabled() and target.locator("b").inner_text()=="0"
    # Keep a die through scoring so the handoff check exercises a nonempty selection.
    die(b,3).tap()
    assert die(b,3).get_attribute("aria-pressed")=="true"
    target.tap()
    wait_both("state.gst.state.round===3")
    assert b.evaluate("state.gst.state.scores[state.uid]")[zero] == 0
    assert target.is_disabled() and target.locator("b").inner_text()=="0" and "已记 0" in target.get_attribute("aria-label")
    assert b.locator('.yacht-cell:disabled:not(.inked) b').first.inner_text()=="—"
    assert not any(p.locator(".yacht-die.held").count() for p in pages)
    a.set_viewport_size(dict(width=390, height=844))
    a.locator(".yacht-seat").nth(1).tap()
    shot(a,"07-wood-touch-booked-zero")
    shot(b,"07-lab-touch-booked-zero")
    a.locator(".yacht-seat").first.tap()
    a.locator(".yacht-cup").click()
    wait_both("state.gst.state.rolls_left===2")
    assert not a.locator(".yacht-die.held").count()
    assert a.locator('[data-cat="chance"]').is_disabled()
    assert a.locator(".yacht-cell:enabled").count()==12
    shot(a,"04-wood-scored")
    assert [act["op"] for act in actions] == ["roll","reroll","reroll","score","roll","reroll","score","roll"]
    # Finish all 26 turns naturally from this same lobby session.
    for turn_no in range(3, 27):
        actor = a if turn_no % 2 else b
        if turn_no != 3:
            actor.locator(".yacht-cup").click()
            wait_both("state.gst.state.rolled")
        if turn_no == 4:
            assert target.is_disabled() and target.locator("b").inner_text()=="0" and "已记 0" in target.get_attribute("aria-label")
            assert "0" in b.locator(".yacht-cell:enabled b").all_inner_texts()
            shot(b,"08-lab-touch-booked-vs-preview-zero")
        actor.locator(".yacht-cell:enabled").first.click()
        wait_both(f"state.gst.state.round==={turn_no+1}")
    wait_both("state.gst.state.status==='ended'")
    assert all(p.locator(".yacht-cell:enabled,.yacht-cup:enabled").count()==0 for p in pages)
    for p in pages:
        assert not p.locator("#glog").is_visible()
        assert p.locator(".yacht-seat.winner").count()==1
        assert p.locator(".yacht-podium b").inner_text()==str(p.evaluate("state.gst.state.totals[state.gst.state.winner_uid]"))
    shot(a,"09-wood-touch-final")
    shot(b,"09-lab-touch-final")
    final=a.evaluate("state.gst.state")
    for uid, row in final["scores"].items():
        assert all(v is not None for v in row.values())
        upper=sum(row[str(n)] for n in range(1,7))
        assert final["totals"][uid]==sum(row.values())+(35 if upper>=63 else 0)
    assert len(actions)==55
    assert not errors, errors
    return dict(chromium=browser.version, room=room, before=before, after=after, score=points,
                history_open_and_close=True, zero_category=zero, final_totals=final["totals"], actions=actions, page_errors=errors)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as folder:
        cfg=replace(CFG, bind_host="127.0.0.1", admin_pwd=secrets.token_urlsafe(24),
                    audit_dir=folder+"/audit", web_files_dir=folder+"/files", discovery_enabled=False)
        hub=Hub(cfg=cfg,web_password="")
        try:
            httpd=serve(hub,port=0,https=False)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=args.chromium)
                try:
                    result=exercise(browser,"http://127.0.0.1:"+str(httpd.server_port),args.output)
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False,timeout=8)
    report=json.dumps(result,ensure_ascii=False,indent=2)
    (args.output/"browser-results.json").write_text(report+"\n", encoding="utf-8")
    print(report)


if __name__=="__main__":
    main()
