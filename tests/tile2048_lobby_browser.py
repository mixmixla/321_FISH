"""Run with Playwright and the repository requirements installed.

python tests/tile2048_lobby_browser.py OUTPUT [--chromium /path/to/chromium]
The first normal Hub room seeds round one with 1000, round two with 1001.
Chromium's touch emulation dispatches actual touch events through the browser.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import random
import secrets
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import CFG
from games_pkg.tile2048 import Tile2048Game
from server import Hub
from web import serve


def wait(page, expression, arg=None):
    end=time.monotonic()+8
    while time.monotonic()<end:
        if page.evaluate(expression,arg):
            return
        page.wait_for_timeout(30)
    raise AssertionError(expression)


def lobby(page):
    rail = page.locator('#uxRail [data-ux-nav="game"]')
    if rail.is_visible():
        rail.click()
    else:
        if not page.locator("#side").evaluate("e=>e.classList.contains('open')"):
            page.locator("#btnSide").click()
        page.locator('#side [title="游戏大厅"]').click()


def resize(page, cdp, mobile):
    width, height = (390, 844) if mobile else (1360, 900)
    page.set_viewport_size(dict(width=width,height=height))
    cdp.send("Emulation.setDeviceMetricsOverride", dict(
        width=width, height=height, deviceScaleFactor=1, mobile=mobile))
    cdp.send("Emulation.setTouchEmulationEnabled", dict(enabled=mobile,
                                                        maxTouchPoints=1))


def swipe(cdp, grid, direction):
    box = grid.bounding_box()
    x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
    dx, dy = dict(up=(0,-75), down=(0,75), left=(-75,0), right=(75,0))[direction]
    for kind, step in (("touchStart", 0), ("touchMove", .4), ("touchMove", 1), ("touchEnd", 1)):
        points = [] if kind == "touchEnd" else [dict(x=x+step*dx, y=y+step*dy)]
        cdp.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=points))


def verify(page, model):
    expected = model.snapshot()
    wait(page, """v=>JSON.stringify(state.gst?.state?.board)===JSON.stringify(v.board)
            &&state.gst.state.score===v.score""", expected)
    assert page.locator(".t2048-cell").evaluate_all(
        "cells=>cells.map(c=>Number(c.dataset.value)||0)") == sum(model.board, [])
    assert int(page.locator('[data-meter="score"] b').inner_text()) == model.score


def check_panels(page):
    """Check the actual CSS source rectangle and numeric band for every live tile."""
    panel_data=page.locator(".t2048-cell.has-tile").evaluate_all("""cells=>cells.map(c=>{
        const face=c.querySelector(".t2048-face"),label=c.querySelector(".t2048-number");
        const style=getComputedStyle(face), art=face.getBoundingClientRect(),text=label.getBoundingClientRect();
        return [Number(c.dataset.value),Number(c.dataset.stage),label.textContent,
                style.backgroundImage,parseFloat(style.backgroundPositionX),parseFloat(style.backgroundPositionY),
                art.bottom<=text.top+1,text.width>=label.scrollWidth-1];
    })""")
    for n,stage,label,url,x,y,clear,fits in panel_data:
        assert 2**(stage+1)==n and label==str(n)
        assert "tile2048-ink-chronicle.webp" in url and clear and fits, (n,clear,fits)
        assert abs(x-(stage%4)*100/3)<.01 and abs(y-(stage//4)*50)<.01
    return sorted({row[0] for row in panel_data})


def high_tiles(page,hub,rid,uid,cdp,out,requests):
    """Test-only authoritative room fixture, then one real swipe through production."""
    def set_board(board, round_no=2):
        with hub.rooms.lock:
            room=hub.rooms.room_for(rid)
            assert room.round_no==round_no and room.gs.status=="playing"
            room.gs.board=[row[:] for row in board]
        hub._send_room_state(room)
        wait(page,"b=>JSON.stringify(state.gst.state.board)===JSON.stringify(b)",board)

    # An atlas proof, never presented as a naturally played game.
    values=[2**i for i in range(1,11)]+[4,4,0,0,0,0]
    set_board([values[i:i+4] for i in range(0,16,4)])
    assert check_panels(page)==[2**i for i in range(1,11)]
    four=page.locator('.t2048-cell[data-value="4"] .t2048-face')
    assert four.count()==3
    assert len(set(four.evaluate_all("els=>els.map(e=>getComputedStyle(e).background)")))==1
    capture_values={}
    for n in sorted(set(values)-{0}):
        capture_values[n]=page.locator(f'.t2048-cell[data-value="{n}"]').first.evaluate("e=>e.outerHTML")
    page.emulate_media(reduced_motion="reduce")
    assert page.evaluate("matchMedia('(prefers-reduced-motion:reduce)').matches")
    # Row two ends at the left edge after the winning swipe.
    board=[[0]*4 for _ in range(4)]
    board[1]=[0,1024,1024,0]
    set_board(board)
    page.screenshot(path=out/"fixture-1024-pair-390.png")
    before=len(requests)
    grid=page.locator(".t2048-grid")
    swipe(cdp,grid,"left")
    wait(page,"state.gst.state.status==='won' && state.gst.room.status==='ended'")
    final=page.evaluate("state.gst.state")
    assert final["winner_uid"]==uid and final["score"]==2048 and final["board"][1][0]==2048
    assert sorted(v for row in final["board"] for v in row if v) in ([2,2048],[4,2048])
    assert page.locator(".t2048-btn:enabled").count()==0
    assert len(requests)==before+1 and requests[-1]=={"op":"move","dir":"left"}
    assert 2048 in check_panels(page)
    tile=page.locator('.t2048-cell[data-value="2048"]')
    # The settled production board is inert. Compare painted rectangles instead of hit-testing.
    assert tile.evaluate("""e=>{const r=e.getBoundingClientRect(),seal=document.querySelector('.t2048-seal').getBoundingClientRect();
        return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth
            &&(seal.top>=r.bottom||seal.bottom<=r.top||seal.left>=r.right||seal.right<=r.left)
            &&!e.getAnimations({subtree:true}).some(a=>a.playState==='running')}""")
    capture_values[2048]=tile.evaluate("e=>e.outerHTML")
    page.screenshot(path=out/"fixture-won-2048-390.png")
    swipe(cdp,grid,"right")
    page.keyboard.press("ArrowDown")
    assert len(requests)==before+1 and page.evaluate("state.gst.state")==final
    # A second near-win fixture creates all four late panels on the same row
    # with a real upward swipe. The server closes this round through its normal rules.
    page.get_by_role("button",name="再开一局").click()
    wait(page,"state.gst.room.round===3 && state.gst.room.status==='playing'")
    set_board([[256,512,1024,1024],[0,0,0,1024],[0]*4,[0]*4], round_no=3)
    count=len(requests)
    swipe(cdp,grid,"up")
    wait(page,"state.gst.state.status==='won' && state.gst.room.status==='ended'")
    four_up=page.evaluate("state.gst.state")
    assert four_up["board"][0]==[256,512,1024,2048] and four_up["score"]==2048
    assert len(requests)==count+1 and requests[-1]=={"op":"move","dir":"up"}
    assert set(check_panels(page)) >= {256,512,1024,2048}
    row=page.locator(".t2048-row").first
    bounds=row.locator(".t2048-cell").evaluate_all("""cells=>cells.map(c=>{
        const rect=c.getBoundingClientRect(),face=c.querySelector(".t2048-face").getBoundingClientRect();
        return {value:Number(c.dataset.value),cellWidth:rect.width,cellHeight:rect.height,
          face:[face.x,face.y,face.right,face.bottom]};
    })""")
    assert page.evaluate("innerWidth")==390 and all(65<=c["cellWidth"]<=70 for c in bounds)
    assert row.locator(".t2048-number").all_inner_texts()==["256","512","1024","2048"]
    assert row.locator(".t2048-cell").evaluate_all("""cells=>{
        const seal=document.querySelector(".t2048-seal").getBoundingClientRect();
        return cells.every(c=>{
            const r=c.getBoundingClientRect(),a=c.querySelector(".t2048-face").getBoundingClientRect(),
                  n=c.querySelector(".t2048-number").getBoundingClientRect();
            return r.top>=0 && r.bottom<=innerHeight && r.left>=0 && r.right<=innerWidth
              && a.bottom<=n.top+1 && a.top>=r.top && n.bottom<=r.bottom
              && (seal.top>=r.bottom || seal.bottom<=r.top || seal.left>=r.right || seal.right<=r.left);
        });
    }""")
    page.screenshot(path=out/"fixture-four-high-390.png")
    # Export a one-to-one crop of the actual screen without resampling.
    from PIL import Image
    with Image.open(out/"fixture-four-high-390.png") as frame:
        crops=[frame.crop(tuple(round(v) for v in panel["face"])) for panel in bounds]
        strip=Image.new("RGB",(sum(c.width for c in crops)+3*4,max(c.height for c in crops)),"#28242c")
        x=0
        for crop in crops:
            strip.paste(crop,(x,0))
            x+=crop.width+4
        strip.save(out/"four-high-native-no-numbers.png")
    # Lay out the eleven original rendered cell nodes for a print-size strip.
    # Each artwork and number comes from the production DOM captured above.
    sheet=page.evaluate_handle("""cells=>{
        const sheet=document.createElement('div');
        sheet.className='t2048-root';
        Object.assign(sheet.style,{position:'fixed',left:0,top:0,zIndex:99999,maxWidth:'none',
            margin:0,width:'max-content',display:'block',background:'#fff5dd',padding:'8px'});
        const board=document.createElement('div');board.className='t2048-grid';
        Object.assign(board.style,{display:'grid',gridTemplateColumns:'repeat(11,138px)',gap:'5px',
            padding:'4px',width:'max-content',aspectRatio:'auto',containerType:'normal'});
        for(const html of cells){board.insertAdjacentHTML('beforeend',html);
          const cell=board.lastElementChild;cell.style.height='138px';
          cell.querySelector('.t2048-number').style.fontSize='26px';cell.querySelector('.t2048-strike')?.remove();}
        sheet.append(board);document.body.append(sheet);return sheet;
    }""",[capture_values[n] for n in sorted(capture_values)])
    page.set_viewport_size({"width":1680,"height":480})
    sheet.as_element().screenshot(path=out/"evolution-2-to-2048.png",animations="disabled")
    return dict(steps=1,input="left",final=final,source="server board fixture",
                reduced_motion=True,post_win_action_requests=0,panels=sorted(capture_values),
                four_high_fixture={"round":3,"direction":"up","state":four_up,"geometry":bounds})


def exercise(browser, url, out, hub, mobile_run):
    page = browser.new_page(viewport={"width":1360,"height":900})
    page.set_default_timeout(7500)
    cdp = page.context.new_cdp_session(page)
    resize(page,cdp,mobile_run)
    errors, requests, art = [], [], set()
    page.on("pageerror", lambda error: errors.append(str(error)))
    def record(request):
        if request.url.endswith("/api/game") and request.method == "POST":
            data = request.post_data_json
            if data.get("op") == "action":
                requests.append(data["action"])
    page.on("request", record)
    def record_art(response):
        name=response.url.rsplit("/",1)[-1].split("?")[0]
        if name in {"tile2048-walnut-cut.webp","tile2048-ink-chronicle.webp"}:
            assert response.ok and response.headers["content-type"].startswith("image/webp")
            art.add(name)
    page.on("response",record_art)
    page.goto(url)
    page.locator("#nick").fill("拼板玩家")
    page.locator("#btnLogin").click()
    wait(page, "state.uid>0")
    lobby(page)
    page.get_by_role("button", name="二次元入口" if mobile_run else "普通入口").click()
    page.locator("#glQuery").fill("tile2048")
    page.locator('[data-game="tile2048"]').get_by_role("button", name="创建房间").click()
    page.locator("#ghead").get_by_role("button", name="开始对局").click()
    grid = page.locator(".t2048-grid")
    grid.wait_for()
    rid, uid = page.evaluate("[state.groom,state.uid]")
    assert rid == "g1"
    model = Tile2048Game([uid],seed=1000)
    verify(page, model)
    rng = random.Random(512)
    moves, touch_dirs, invalid, chain, settled_spawn = [], set(), None, [], []
    captured = None
    plain_bounds = None
    board_bounds = None
    merge_shot = False

    def shot(name):
        page.screenshot(path=out/(name+".png"),animations="disabled")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert grid.evaluate("""g=>{let r=g.getBoundingClientRect();return r.x>=0&&r.y>=0&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1}""")
        assert page.locator(".t2048-root").evaluate("e=>e.scrollWidth<=e.clientWidth+1")

    def switch(mode):
        page.locator('[data-window-action="close"]').click()
        lobby(page)
        page.get_by_role("button",name="普通入口" if mode=="plain" else "二次元入口").click()
        page.locator("#glRooms > div").filter(has_text="（"+rid+"）").get_by_role("button",name="进入").click()
        grid.wait_for()
        verify(page, model)
        assert page.evaluate("document.body.dataset.gameAppearance") == mode

    # Preserve a callback from the initial frame to exercise the stale-event gate.
    stale=page.locator('.t2048-btn[data-dir="left"]').evaluate_handle("b=>b.onclick")
    while not model.over:
        i = len(moves)
        legal = model.legal_moves(uid)
        legal_dirs = [m["dir"] for m in legal]
        if invalid is None and len(legal_dirs)<4:
            bad = next(d for d in model.DIRECTIONS if d not in legal_dirs)
            old = page.evaluate("JSON.stringify(state.gst.state)")
            with page.expect_response(lambda r: r.url.endswith("/api/game") and
                                      r.request.post_data_json.get("op")=="action") as resp:
                if mobile_run:
                    swipe(cdp,grid,bad)
                else:
                    grid.press("Arrow"+bad.title())
            assert resp.value.ok  # Dispatch acknowledged. The board and score must stay unchanged.
            assert page.evaluate("JSON.stringify(state.gst.state)")==old
            verify(page,model)
            invalid = {"move":i,"direction":bad}
        if i==32:
            captured = model.snapshot()
            for mode in ("plain","anime"):
                if page.evaluate("document.body.dataset.gameAppearance")!=mode:
                    switch(mode)
                verify(page,model)
                shot(f"{mode}-{'390' if mobile_run else '1360'}")
                if mode=="plain":
                    plain_bounds=page.locator(".t2048-root").bounding_box()
                    board_bounds=grid.bounding_box()
                    if not mobile_run:
                        # Repeat R1's keyboard-to-phone resize at the identical board for pixel comparison.
                        resize(page,cdp,True)
                        shot("plain-390-r1-path")
                        resize(page,cdp,False)
                else:
                    check_panels(page)
            help_button=page.get_by_label("玩法帮助")
            help_button.click()
            assert page.locator(".t2048-help-text").is_visible()
            help_button.click()
        move = rng.choice(legal)
        direction = move["dir"]
        before = [row[:] for row in model.board]
        compact, _, gain = model._move_board(before,direction)
        before_score = model.score
        if not mobile_run:
            if i in (0,32):
                grid.focus()
            assert grid.evaluate("e=>e===document.activeElement"), ("lost keyboard focus",i)
            page.keyboard.press("Arrow"+direction.title())
        else:
            swipe(cdp,grid,direction)
            touch_dirs.add(direction)

        model.act(uid,move)
        verify(page,model)
        assert model.score-before_score==gain
        # The only difference after all merges is one 2 or 4 in an empty slot.
        born=[(y,x) for y in range(4) for x in range(4) if compact[y][x]!=model.board[y][x]]
        assert len(born)==1
        y,x=born[0]
        assert compact[y][x]==0 and model.board[y][x] in (2,4)
        if any(0<=a<4 and 0<=b<4 and model.board[a][b]==model.board[y][x]
               for a,b in ((y-1,x),(y+1,x),(y,x-1),(y,x+1))):
            settled_spawn.append(i)
        for line_index in range(4):
            line=list(before[line_index]) if direction in ("left","right") else [row[line_index] for row in before]
            result=list(compact[line_index]) if direction in ("left","right") else [row[line_index] for row in compact]
            if direction in ("right","down"):
                line.reverse()
                result.reverse()
            packed=[n for n in line if n]
            if len(packed)>=3 and packed[0]==packed[1] and packed[2]==2*packed[0]:
                assert result[0]==2*packed[0] and result[1]>=packed[2]
                chain.append(i)
        if i==0:
            stale.evaluate("callback=>callback()")
        moves.append({"dir":direction,"score":model.score,"spawn":[y,x,model.board[y][x]]})
        if i>=32 and gain and not merge_shot:
            strike=page.locator(".t2048-strike")
            assert strike.count()
            assert strike.evaluate_all("els=>els.every(e=>getComputedStyle(e.parentElement.querySelector('.t2048-face')).animationName==='t2048-unfold')")
            # Freeze this real CSS animation near its beginning for the evidence frame.
            strike.evaluate_all("els=>els.forEach(e=>e.getAnimations().forEach(a=>{a.pause();a.currentTime=90}))")
            assert strike.evaluate_all("els=>els.every(s=>s.parentElement.dataset.value===s.parentElement.querySelector('b').textContent)")
            page.screenshot(path=out/("merge-390.png" if mobile_run else "merge-1360.png"))
            if mobile_run:
                page.wait_for_timeout(520)
                check_panels(page)
                shot("after-swipe-390")
            merge_shot=True
        assert len(moves)<300
    assert model.status=="lost" and merge_shot and captured and invalid and chain and settled_spawn
    assert len(requests)==len(moves)+1 and len(moves)==51 and model.score==268
    if mobile_run:
        assert touch_dirs==set(model.DIRECTIONS)
    wait(page,"state.gst.room.status==='ended'")
    shot("end-390" if mobile_run else "end-1360")
    again=page.get_by_role("button",name="再开一局")
    again.wait_for()
    shot("replay-control-390" if mobile_run else "replay-control-1360")
    again.click()
    wait(page,"state.gst.room.round===2 && state.gst.room.status==='playing'")
    verify(page,Tile2048Game([uid],seed=1001))
    assert int(page.locator('[data-meter="best"] b').inner_text())==model.score
    shot("restart-390" if mobile_run else "restart-1360")
    fixture=high_tiles(page,hub,rid,uid,cdp,out,requests) if mobile_run else None
    assert len(art)==2, art
    assert not errors, errors
    return dict(win_fixture=fixture,plain_bounds=plain_bounds,board_bounds=board_bounds,room=rid,seed=1000,round=1,same_stage=captured,moves=moves,
                blocked=invalid,single_merge_witnesses=chain,settled_spawn_witnesses=settled_spawn,
                assets=sorted(art), touch_directions=sorted(touch_dirs),page_errors=errors,restart_seed=1001)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--chromium")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    results={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.chromium)
        try:
            for name,mobile in (("desktop",False),("touch",True)):
                with tempfile.TemporaryDirectory() as tmp:
                    cfg=replace(CFG,bind_host="127.0.0.1",admin_pwd=secrets.token_urlsafe(24),
                                audit_dir=tmp+"/audit",web_files_dir=tmp+"/files",discovery_enabled=False)
                    hub=Hub(cfg=cfg,web_password="")
                    try:
                        srv=serve(hub,port=0,https=False)
                        results[name]=exercise(browser,f"http://127.0.0.1:{srv.server_port}",args.output,hub,mobile)
                    finally:
                        hub.shutdown(normal=False,timeout=8)
        finally:
            browser.close()
    assert results["desktop"]["moves"]==results["touch"]["moves"]
    (args.output/"result.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
