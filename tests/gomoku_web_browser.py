"""Run from repo root: CHROMIUM_PATH=/path/to/chromium python tests/gomoku_web_browser.py OUTPUT."""
import json
import os
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import CFG
from drawguess_lobby_browser import login, until
from server import Hub, _game_tick_loop
from web import serve

OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(exist_ok=True, parents=True)


def create(page, game, query="五子棋"):
    page.locator('#glQuery').fill(query)
    page.locator(f'[data-game="{game}"]').get_by_role('button', name='创建房间').click()
    until(page, 'game => state.gst?.room?.game === game', game)
    return page.evaluate('state.groom')


def start(page):
    page.locator('#ghead').get_by_role('button', name='开始对局').click()
    page.locator('.gmk-point').first.wait_for()


def state(page):
    return page.evaluate('state.gst.state')


def point(page, x, y):
    return page.locator(f'.gmk-point[data-x="{x}"][data-y="{y}"]')


def land(page, x, y, approach=0):
    # Exercise the actual pointer surface, including points on either side of
    # the half-cell boundary. No synthetic element clicks or game API calls.
    box = point(page,x,y).bounding_box()
    location = (box['x'] + (.5 + approach)*box['width'], box['y'] + .5*box['height'])
    if page.evaluate('navigator.maxTouchPoints'):
        page.touchscreen.tap(*location)
    else:
        page.mouse.click(*location)


def shot(page, name):
    page.locator('#gpanel > .card').screenshot(path=OUT/(name+'.png'))


def settled(page, count):
    until(page, 'n=>state.gst?.state?.board.flat().filter(Boolean).length===n', count)
    assert page.locator('.gmk-point .gmk-stone').count() == count


def assert_board(page):
    assert not page.locator('#glog').is_visible()
    assert page.locator('[data-op="journal"]').get_attribute('aria-expanded')=='false'
    assert page.locator('#gmain .gbtn').count()==0
    assert not page.locator('.gmk-rail').inner_text().strip()
    assert page.locator('.gmk-point').count() == 225
    assert point(page,4,4).evaluate("e=>getComputedStyle(e).backgroundColor==='rgba(0, 0, 0, 0)'")
    assert page.locator('.gmk-field').evaluate("e=>getComputedStyle(e,'::before').backgroundImage.includes('gradient')")
    assert page.locator('.gmk-help').get_attribute('open') is None
    assert not page.locator('.gmk-help p').is_visible()
    assert page.evaluate("""() => {
        const g=document.querySelector('#gmain').getBoundingClientRect();
        const b=document.querySelector('.gmk-board').getBoundingClientRect();
        return b.top>=g.top-1 && b.left>=g.left-1 && b.bottom<=g.bottom+1 &&
          b.right<=g.right+1 && document.documentElement.scrollWidth<=innerWidth;
    }""")
    assert page.locator('.gmk-point[tabindex="0"]').count() == 1


def tool(page, op):
    return page.locator(f'.gmk-rail button[data-op="{op}"]')


def rail_actions(a,b):
    # Undo is immediate under the original rules. A draw is bilateral.
    assert not tool(a,'undo').is_visible()
    land(a,7,7)
    settled(b,1)
    tool(b,'undo').tap()
    for p in (a,b):
        settled(p,0)
        assert state(p)['turn_uid']==state(p)['players'][0]
    for _ in range(5):
        tool(a,'draw').click()
        tool(b,'draw_reject').tap()
        until(a,'state.gst.state.common.draw_offer==null')
    tool(b,'journal').tap()
    log=b.locator('#glog')
    assert log.is_visible() and '回退一步' in log.inner_text()
    log.focus()
    # Hold a selection at the head of a genuinely scrollable report.
    log.evaluate("""el=>{
        if(el.scrollHeight<=el.clientHeight)throw Error("report did not overflow");
        el.scrollTop=13;const range=document.createRange();
        range.selectNodeContents(el.firstElementChild);
        const sel=getSelection();sel.removeAllRanges();sel.addRange(range);
    }""")
    reading=b.evaluate("[document.querySelector('#glog').scrollTop,getSelection().toString()]")
    assert reading[0]>0 and reading[1]
    tool(a,'draw').click()
    tool(b,'draw_accept').wait_for()
    assert tool(a,'pending').is_visible() and tool(a,'pending').is_disabled()
    assert b.evaluate("[document.querySelector('#glog').scrollTop,getSelection().toString()]")==reading
    assert log.evaluate('el=>el===document.activeElement')
    assert log.locator('.glogl').all_text_contents()==b.evaluate('state.glog')
    shot(b,'reading-and-draw-reply')
    saved_lines=log.locator('.glogl').all_text_contents()
    rid=b.evaluate('state.groom')
    b.reload()
    until(b,'state.uid>0')
    if not b.locator('.gmk-table').is_visible():
        b.locator('#btnSide').click()
        b.locator('#side [title="游戏大厅"]').click()
        b.locator('#glRooms > div').filter(has_text='（'+rid+'）').get_by_role('button',name='进入',exact=True).click()
    tool(b,'draw_reject').wait_for()
    assert b.locator('#glog').is_visible(), b.evaluate("[state.groom,state.uid,state.gst.room.round,performance.getEntriesByType('navigation')[0]?.type,document.querySelector('#glog').gomokuRail.prior.length]")
    assert b.locator('#glog .glogl').all_text_contents()[:len(saved_lines)]==saved_lines
    assert b.locator('#glog').evaluate('el=>el.scrollTop')==reading[0]
    tool(b,'draw_reject').tap()
    until(a,'state.gst.state.common.draw_offer==null')
    tool(b,'journal').tap()
    assert not log.is_visible()
    # Cancel surrender without ending the round.
    a.once('dialog',lambda d:d.dismiss())
    tool(a,'resign').click()
    assert state(a)['common']['ended'] is False


def paired_views(a,b,public):
    # The same two player sessions supply all four views, including their own
    # enabled controls. Keep the turn, board and room fixed while resizing.
    for page,theme in ((a,'plain'),(b,'anime')):
        mobile=(theme=='anime')
        cdp=page.context.new_cdp_session(page)
        for width,height in ((1280,900),(390,844)):
            page.set_viewport_size(dict(width=width,height=height))
            cdp.send('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,
                     deviceScaleFactor=1,mobile=width==390))
            cdp.send('Emulation.setTouchEmulationEnabled',dict(enabled=width==390))
            assert page.evaluate('innerWidth')==width
            assert bool(page.evaluate('navigator.maxTouchPoints'))==(width==390)
            assert state(page)==public
            assert page.locator('.gmk-table').get_attribute('data-style')==theme
            assert_board(page)
            for op in ('resign','undo','draw','journal'):
                assert tool(page,op).is_visible() and tool(page,op).inner_text()==''
            shot(page,f'pair-{width}-{theme}')
        cdp.send('Emulation.clearDeviceMetricsOverride')
        cdp.send('Emulation.setTouchEmulationEnabled',dict(enabled=mobile))
        cdp.detach()
        page.set_viewport_size(dict(width=390 if mobile else 1280,height=844 if mobile else 900))


def run(browser, url):
    errors=[]
    a=login(browser,url,'松月',False,errors)
    b=login(browser,url,'星野',True,errors)
    requests=[]
    desktop_watch=login(browser,url,'观棋甲',False,errors)
    mobile_watch=login(browser,url,'观棋乙',True,errors)
    desktop_watch.get_by_role('button',name='二次元入口').click()
    mobile_watch.get_by_role('button',name='普通入口').click()
    for p in (a,b):
        p.on('request',lambda r: requests.append('action') if r.url.endswith('/api/game')
             and r.method=='POST' and r.post_data_json.get('op')=='action' else None)
    rid=create(a,'gomoku')
    b.locator('#glRooms > div').filter(has_text='（'+rid+'）').get_by_role('button',name='加入',exact=True).click()
    until(a,'state.gst?.room?.players?.length===2')
    start(a)
    for watcher in (desktop_watch,mobile_watch):
        watcher.locator('#glRooms > div').filter(has_text='（'+rid+'）').get_by_role('button',name='观战',exact=True).click()
        watcher.locator('.gmk-point').first.wait_for()
        assert watcher.locator('.gmk-point[aria-disabled=false]').count()==0
        assert watcher.locator('.gmk-tool:visible').count()==1 and tool(watcher,'journal').is_visible()
    for p in (a,b):
        p.locator('.gmk-table').wait_for()
        assert_board(p)
        p.locator('.gmk-help summary').click()
        assert p.locator('.gmk-help p').is_visible()
        p.locator('.gmk-help summary').click()
        assert_board(p)
    assert not a.locator('.gmk-scene').count()
    assert b.locator('.gmk-scene').is_visible()
    def blocked(p,x,y):
        assert point(p,x,y).get_attribute('aria-disabled')=='true'
        before=len(requests)
        land(p,x,y)
        p.wait_for_timeout(110)
        assert len(requests)==before
    blocked(b,7,7)
    rail_actions(a,b)
    # Both edge pairs are neighbours. Later moves build an exact five at F8:J8.
    sequence=[(0,0),(1,0),(14,14),(13,14),(0,14),(14,0),
              (5,7),(5,8),(6,7),(7,8),(7,7),(8,8),(8,7),(8,6),(9,7)]
    for i,(x,y) in enumerate(sequence):
        p=(a,b)[i%2]
        if i==1: blocked(p,0,0)
        if i==len(sequence)-1:
            common=state(a)
            assert common==state(b)
            paired_views(a,b,common)
        if i==10:
            point(p,x-1,y).focus()
            p.keyboard.press('ArrowRight')
            assert point(p,x,y).evaluate('e=>document.activeElement===e')
            p.keyboard.press('Enter')
        else:
            land(p,x,y,{0:.43,1:-.43,2:-.43,3:.43}.get(i,0))
        for other in (a,b):
            settled(other,i+1)
            frame=state(other)
            assert frame['board'][y][x]==i%2+1 and frame['last_move']==[x,y]
            assert point(other,x,y).get_attribute('aria-label').find('最近落子')>=0
            if i<len(sequence)-1:
                assert frame['turn_uid']==frame['players'][(i+1)%2]
            assert other.locator('.gmk-wins').count()==(5 if i==len(sequence)-1 else 0)
    ending=state(a)
    assert ending==state(b) and ending['winner_uid']==ending['players'][0]
    for p,style in [(a,'plain'),(b,'anime')]:
        assert not p.locator('#gmain').evaluate('e=>e.inert')
        assert p.locator('.gmk-seat[data-winner]').count()==1
        assert p.locator('.gmk-winpath line').count()==1
        shot(p,'win-'+style)
    # Exercise both remaining terminal choices in newly started rounds.
    until(a,"state.gst?.room.status==='created'")
    start(a)
    tool(a,'draw').click()
    tool(b,'draw_accept').tap()
    for p in (a,b):
        until(p,"state.gst?.room.status==='ended'")
        assert state(p)['common']['ended'] and state(p)['winner_uid'] is None
        assert not p.locator('#glog').is_visible()
    tool(b,'journal').tap()
    assert '和局' in b.locator('#glog').inner_text()
    until(b,"state.gst?.room.status==='created'")
    assert b.locator('#glog').is_visible() and '和局' in b.locator('#glog').inner_text()
    until(a,"state.gst?.room.status==='created'")
    start(a)
    a.once('dialog',lambda d:d.accept())
    tool(a,'resign').click()
    for p in (a,b):
        until(p,"state.gst?.room.status==='ended'")
        assert state(p)['winner_uid']==state(p)['players'][1]
    # Fresh login follows the actual single-player entrance.
    solo=login(browser,url,'望舒',True,errors)
    solo_room=create(solo,'gomoku_solo')
    start(solo)
    assert_board(solo)
    point(solo,7,7).focus()
    solo.keyboard.press('Space')
    settled(solo,2)
    practice=state(solo)
    sx,sy=practice['last_move']
    assert practice['board'][7][7]==1 and practice['board'][sy][sx]==2
    assert practice['last_move_uid']==practice['ai_uid'] and practice['turn_uid']==solo.evaluate('state.uid')
    assert point(solo,sx,sy).get_attribute('aria-label').endswith('白子，最近落子')
    assert point(solo,7,7).evaluate('e=>document.activeElement===e')
    assert solo.locator('.gmk-tool:visible').count()==1
    shot(solo,'solo-ai')
    tool(solo,'journal').tap()
    assert '电脑落子' in solo.locator('#glog').inner_text()
    shot(solo,'solo-journal')
    # The shared shell in another two-player game still has its original bar.
    c=login(browser,url,'四连甲',False,errors)
    d=login(browser,url,'四连乙',False,errors)
    control=create(c,'connect4','connect4')
    d.locator('#glRooms > div').filter(has_text='（'+control+'）').get_by_role('button',name='加入',exact=True).click()
    until(c,'state.gst?.room?.players.length===2')
    c.locator('#ghead').get_by_role('button',name='开始对局').click()
    c.locator('#gmain .gbtn').filter(has_text='认输').wait_for()
    assert c.locator('#glog').is_visible() and not c.locator('.gmk-rail').count()
    assert not errors,errors
    return dict(other_game='connect4 shared bar and visible journal verified',chromium=browser.version,room=rid,solo_room=solo_room,
                tools_checked=['undo','draw offer','draw refused','draw accepted','surrender cancelled','surrender confirmed','duo and solo journals','journal selection + focus + scroll preserved during SSE','open report restored after browser reload'],
                moves=sequence,paired_board=common,final_board=ending,solo_after_reply=practice,
                adjacent_boundary_offsets=[.43,-.43],blocked=['waiting player','occupied point'],
                input=['mouse','emulated touch','ArrowRight+Enter','Space'],
                viewports=[[1280,900],[390,844]],page_errors=errors)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        cfg=replace(CFG,bind_host='127.0.0.1',audit_dir=tmp+'/audit',web_files_dir=tmp+'/files',discovery_enabled=False)
        hub=Hub(cfg=cfg,web_password='')
        try:
            httpd=serve(hub,port=0,https=False)
            hub._start_worker(_game_tick_loop,args=(hub,hub._service_stop),name='gomoku-test-ticker')
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'))
                try:
                    result=run(browser,'http://127.0.0.1:'+str(httpd.server_port))
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False,timeout=8)
    (OUT/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('Passed: 15 shared moves, exact five, solo AI response, four paired views, 0 page errors.')
