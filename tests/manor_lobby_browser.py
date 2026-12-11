"""Run from the checkout with Python Playwright and Chromium: python tests/manor_lobby_browser.py OUTPUT"""
from dataclasses import replace
import heapq
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

from drawguess_lobby_browser import login, until
from config import CFG
from server import Hub
from web import serve


def route_to_exit(scene,uid):
    """Prefer mapped terrain and open only as many new tiles as the route requires."""
    start=tuple(map(int,scene["pos"][str(uid)].split(",")))
    goal=tuple(map(int,scene["haunt"]["exit"].split(",")))
    known={tuple(map(int,pos.split(","))) for pos in scene["rooms"]}
    queue=[(0,0,start,[])];visited=set()
    while queue:
        cost,steps,point,path=heapq.heappop(queue)
        if point==goal:
            return path
        if point in visited:
            continue
        visited.add(point)
        for direction,dx,dy in (("up",0,-1),("down",0,1),("left",-1,0),("right",1,0)):
            dest=(point[0]+dx,point[1]+dy)
            if dest not in visited and (dest in known or (scene["tiles_left"] and max(map(abs,dest))<=10)):
                heapq.heappush(queue,(cost+(1 if dest in known else 50),steps+1,dest,path+[(direction,dest)]))
    raise AssertionError("No route to exit")


def load_art(page):
    return page.evaluate("""async()=>{
      const cells=[...document.querySelectorAll('.mn-tile .mn-room-inspect .mn-art,.mn-receipt-card .mn-art,.mn-seat .mn-object')];
      const records=cells.map(el=>({label:el.getAttribute('aria-label'),file:el.dataset.sheet,cell:+el.dataset.cell}));
      const backing=getComputedStyle(document.querySelector('.mn-mast'),'::before').backgroundImage;
      const fileName=backing.match(/betrayal-[a-z-]+[.]webp/)[0];
      const anime=document.body.dataset.gameAppearance==='anime';
      if(fileName!==(anime?'betrayal-ink-chapters.webp':'betrayal-night-scenes.webp'))throw Error(backing);
      const key=document.querySelector('.mn-end .mn-object').dataset;
      if(key.sheet!==(anime?'betrayal-comic-objects.webp':'betrayal-estate-objects.webp'))throw Error(key.sheet);
      for(const file of new Set([...records.map(r=>r.file),fileName,key.sheet])){
        const im=new Image();im.src='/game-art/'+file;await im.decode();
        if(!im.naturalWidth)throw Error(file);
      }
      return records;
    }""")


def exercise(browser, url, out):
    errors = []
    actor = login(browser, url, "雾灯", True, errors)
    reader = login(browser, url, "青禾", True, errors)
    reader.get_by_role("button",name="普通入口").tap()
    reader.set_viewport_size({"width":1280,"height":900})
    third = login(browser, url, "小秋", False, errors)
    guest = login(browser, url, "路人", False, errors)
    actor.locator("#glQuery").fill("山屋惊魂")
    actor.locator('[data-game="betrayal"]').get_by_role("button", name="创建房间").tap()
    until(actor, "state.groom && state.gst?.room?.game==='betrayal'")
    room = actor.evaluate("state.groom")

    def join(page, label):
        page.locator("#glRooms > div").filter(has_text=room).get_by_role("button",name=label,exact=True).click()

    for page in (reader, third):
        join(page, "加入")
    until(actor, "state.gst.room.players.length===3")
    actor.locator("#ghead").get_by_role("button",name="开始对局",exact=False).tap()
    join(guest,"观战")
    guest.locator(".mn-shell").wait_for()
    assert guest.locator(".mn-action:enabled").count()==0
    assert actor.locator("details[open]").count()==0
    def first_targets():
        return actor.locator(".mn-door,.mn-end,.mn-turn>.mn-beats").evaluate_all("""els=>els.map(el=>{
      const r=el.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
      return {name:el.getAttribute('aria-label'),hit:el.contains(document.elementFromPoint(x,y)),
              enabled:!el.disabled,center:[x,y]};
    })""")
    initial=first_targets()
    actor.set_viewport_size({"width":1280,"height":900})
    until(actor,"document.querySelector('.mn-stage').style.getPropertyValue('--mn-tile')==='156px'")
    initial_desktop=first_targets()
    assert len(initial_desktop)==6 and all(r["hit"] and r["enabled"] for r in initial_desktop)
    actor.set_viewport_size({"width":390,"height":844})
    until(actor,"document.querySelector('.mn-stage').style.getPropertyValue('--mn-tile')==='140px'")
    assert len(initial)==6 and all(row["hit"] and row["enabled"] for row in initial),initial
    assert set(r["name"] for r in initial)=={"向北开门","向东开门","向南开门","向西开门","传递钥匙 · 结束回合","剩余 3 步"}
    assert actor.locator(".mn-turn").get_attribute("aria-label")=="当前回合 · 1号 雾灯"
    actor.screenshot(path=out/"00-first-turn.png")
    geometry=actor.locator(".mn-current").evaluate("""e=>{
      const tile=e.getBoundingClientRect();
      return [...e.querySelectorAll('[data-door]')].map(d=>{
        const r=d.getBoundingClientRect();
        return [d.dataset.door,(r.x+r.width/2-tile.x)/tile.width,(r.y+r.height/2-tile.y)/tile.height];
      });
    }""")
    assert geometry==[["up",.5,0],["right",1,.5],["down",.5,1],["left",0,.5]],geometry
    actor.locator('[data-door=up]').tap()
    until(reader, "state.gst.state.discoveries.length===1")
    reader.locator(".mn-kit > summary").click()
    reader.locator(".mn-history summary").click()
    reader.locator(".mn-history-entry").click()
    reader.locator('[data-card-name="古老医书"]').wait_for()
    reader.wait_for_timeout(120)
    old_scroll = reader.locator("#gmain").evaluate("e=>e.scrollTop")
    actor.locator('[data-door=right]').tap()
    until(reader, "state.gst.state.discoveries.length===2")
    until(actor, "document.querySelector('.mn-receipt')?.textContent.includes('光之水晶')")
    assert reader.locator(".mn-findings").get_attribute("data-review-pos")=="0,-1"
    new_scroll = reader.locator("#gmain").evaluate("e=>e.scrollTop")
    assert abs(new_scroll-old_scroll)<=1,(old_scroll,new_scroll)
    bounds = actor.locator(".mn-receipt").evaluate("""e=>{
      const r=e.getBoundingClientRect(), h=document.querySelector('#gmain').getBoundingClientRect();
      const x=r.x+r.width/2,y=r.y+r.height/2;
      return {top:r.top,bottom:r.bottom,hostTop:h.top,hostBottom:h.bottom,
        visible:r.top>=h.top&&r.bottom<=h.bottom&&r.bottom<=innerHeight&&e.contains(document.elementFromPoint(x,y))};
    }""")
    assert bounds["visible"],bounds
    assert not actor.locator(".mn-findings").is_visible() and not actor.locator("#glog").is_visible()
    assert actor.locator(".mn-receipt-card").all_text_contents()==["意外的馈赠","光之水晶"]
    manga_art=load_art(actor)
    required={"门厅":("comic-rooms",0),"主卧":("comic-rooms",16),"储物间":("comic-rooms",5),
              "意外的馈赠":("comic-objects",2),"光之水晶":("comic-objects",7)}
    for name,(family,index) in required.items():
        assert {"label":name,"file":"betrayal-"+family+".webp","cell":index} in manga_art
    actor.screenshot(path=out/"01-manga-390-door.png")
    reader.screenshot(path=out/"02-archive-reader.png")
    actor.locator(".mn-receipt").tap()
    names = actor.locator(".mn-card-name").all_text_contents()
    assert names==["意外的馈赠","光之水晶"]
    assert actor.locator(".mn-card .mn-art").evaluate_all("els=>els.map(e=>[e.dataset.artKind,e.dataset.artIndex])")==[["event","6"],["item","3"]]
    actor.screenshot(path=out/"03-manga-390-cards.png")
    reader.locator('[data-discovery-pos="1,-1"]').click()
    reader.locator(".mn-finding-head button").click()
    reader.locator("#gmain").evaluate("e=>e.scrollTop=0")
    reader.locator(".mn-history summary").click()
    reader.locator(".mn-kit > summary").click()
    reader.locator("#gmain").evaluate("e=>e.scrollTop=0")
    reader.locator("#gpanel > .card").screenshot(path=out/"04-archive-desktop.png")
    reader.set_viewport_size({"width":390,"height":844})
    plain_art=load_art(reader)
    for name,index in (("意外的馈赠",6),("光之水晶",11)):
        assert {"label":name,"file":"betrayal-estate-objects.webp","cell":index} in plain_art
    reader.screenshot(path=out/"07-archive-390-same-discovery.png")
    actor.locator(".mn-finding-head button").tap()
    actor.set_viewport_size({"width":1280,"height":900})
    actor.locator("#gmain").evaluate("e=>e.scrollTop=0")
    actor.locator("#gpanel > .card").screenshot(path=out/"05-manga-desktop.png")
    actor.set_viewport_size({"width":390,"height":844})
    assert not actor.locator(".mn-extra").get_attribute("open")
    assert actor.get_by_role("button",name="使用 光之水晶").is_visible()
    actor.get_by_role("button",name="使用 光之水晶").press("Enter")
    until(actor,"state.gst.state.stats[state.uid].speed===4 && !state.gst.state.items[state.uid].length")
    assert actor.get_by_role("img",name="已用 光之水晶",exact=True).is_visible()
    actor.locator(".mn-kit > summary").tap()
    actor.locator(".mn-journal summary").tap()
    assert actor.locator("#glog").is_visible()
    actor.locator(".mn-journal summary").tap()
    actor.locator(".mn-kit > summary").tap()
    before = actor.evaluate("state.gst.state.discoveries")
    actor.get_by_role('button',name='走入 主卧 0,-1').tap()
    until(actor,"state.gst.state.pos[state.uid]==='0,-1'")
    assert actor.evaluate("state.gst.state.discoveries")==before
    assert actor.locator(".mn-receipt").count()==0
    assert reader.evaluate("state.gst.state.discoveries")==before
    assert [p.evaluate("document.body.dataset.gameAppearance") for p in (actor,reader)]==["anime","plain"]
    reader.set_viewport_size({"width":390,"height":844})
    until(reader,"state.gst.state.turn_uid===state.uid")
    reader.locator('.mn-kit > summary').tap()
    reader.locator('.mn-navigation button').first.tap()
    reader.locator('.mn-kit > summary').tap()
    reader.locator('[data-door=down]').tap()
    until(reader,"state.gst.state.discoveries.length===3 && document.querySelector('.mn-receipt')")
    assert reader.locator('.mn-receipt').evaluate("""e=>{
      const r=e.getBoundingClientRect();
      return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
    }""")
    reader.screenshot(path=out/"06-archive-390-door.png")
    # Continue from the same public position, opening doors until the real omen roll triggers.
    clients={p.evaluate("state.uid"):p for p in (actor,reader,third)}
    for _ in range(60):
        scene=guest.evaluate("state.gst.state")
        if scene["haunt"]:
            break
        uid=scene["turn_uid"]
        player=clients[uid]
        x,y=map(int,scene["pos"][str(uid)].split(","))
        options=[("right",x+1,y),("up",x,y-1),("left",x-1,y),("down",x,y+1)]
        direction,nx,ny=next((row for row in options if f"{row[1]},{row[2]}" not in scene["rooms"]),options[0])
        player.locator(f'[data-door="{direction}"]').click()
        until(guest,"([uid,pos])=>state.gst.state.pos[uid]===pos",[uid,f"{nx},{ny}"])
    assert scene["phase"]=="haunt" and scene["haunt"]
    until(actor,"document.querySelector('.mn-haunted')")
    assert scene["haunt"]["scenario"] in actor.locator(".mn-haunt").inner_text()
    guest.locator(".mn-kit > summary").click()
    guest.get_by_role("button",name="定位出口").press("Enter")
    assert guest.locator(".mn-selected").get_attribute("data-pos")==scene["haunt"]["exit"]
    assert guest.locator(".mn-action:enabled").count()==0
    for page,title in ((actor,"08-manga-haunt"),(reader,"09-archive-haunt")):
        page.locator(".mn-kit > summary").click()
        page.get_by_role("button",name="定位出口").click()
        page.locator(".mn-kit > summary").click()
        page.locator("#gmain").evaluate("e=>e.scrollTop=0")
        load_art(page)
        if page==actor:
            assert page.locator(".mn-mast").evaluate("el=>getComputedStyle(el,'::before').backgroundPositionY")=="100%"
        page.screenshot(path=out/(title+".png"))
        page.locator(".mn-kit > summary").click()
        page.get_by_role("button",name="当前位置").click()
        page.locator(".mn-kit > summary").click()
    ending=None
    for _ in range(70):
        scene=guest.evaluate("state.gst.state")
        uid=scene["turn_uid"];player=clients[uid]
        survivors=[u for u in scene["alive"] if u!=scene["haunt"]["traitor"]]
        exit_pos=scene["haunt"]["exit"]
        if uid in survivors and all(scene["pos"][str(u)]==exit_pos for u in survivors):
            player.locator("[data-escape]").click()
            until(guest,"state.gst.room.status==='ended'")
            ending=guest.locator(".mn-outcome").inner_text()
            assert "幸存者" in ending and "逃出" in ending,ending
            guest.screenshot(path=out/"10-escape.png")
            break
        if uid not in survivors or scene["pos"][str(uid)]==exit_pos:
            player.locator(".mn-end").click()
            until(guest,"uid=>state.gst.state.turn_uid!==uid",uid)
        else:
            direction,(nx,ny)=route_to_exit(scene,uid)[0]
            player.locator(f'[data-door="{direction}"]').click()
            until(guest,"([uid,pos])=>state.gst.state.pos[uid]===pos",[uid,f"{nx},{ny}"])
    assert ending
    assert not errors, errors
    return dict(room=room,seed=18,receipt=bounds,reader_scroll=[old_scroll,new_scroll],discoveries=before,
                initial_hit_tests=initial,desktop_hit_tests=initial_desktop,ending=ending,manga_art=manga_art,plain_art=plain_art,haunt=scene["haunt"],keyboard_item_speed=4,log_toggle=True,door_centers=geometry,plain_390_receipt_visible=True,spectator_read_only=True,revisit_preserved=True,page_errors=errors)


def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        cfg=replace(CFG,bind_host="127.0.0.1",admin_pwd=secrets.token_urlsafe(24),
                    audit_dir=str(tmp/"audit"),web_files_dir=str(tmp/"files"),discovery_enabled=False)
        hub=Hub(cfg=cfg,web_password="")
        hub.rooms._seed_for=lambda room:18
        try:
            listener=serve(hub,port=0,https=False)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
                try:
                    result=exercise(browser,f"http://127.0.0.1:{listener.server_port}",out)
                    result["chromium"]=browser.version
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False,timeout=8)
    for label, files in (("desktop",("04-archive-desktop.png","05-manga-desktop.png")),
                         ("390",("07-archive-390-same-discovery.png","01-manga-390-door.png")),
                         ("haunt",("09-archive-haunt.png","08-manga-haunt.png"))):
        left,right=[Image.open(out/name).convert("RGB") for name in files]
        comparison=Image.new("RGB",(left.width+right.width+8,max(left.height,right.height)),"#d3d0c5")
        comparison.paste(left,(0,0))
        comparison.paste(right,(left.width+8,0))
        comparison.save(out/f"compare-{label}.png")
    (out/"browser.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
