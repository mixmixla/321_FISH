"""Run python tests/calc24_lobby_browser.py OUTPUT with Playwright and Chromium."""
import json
import os
import secrets
import shutil
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from playwright.sync_api import sync_playwright
from drawguess_lobby_browser import login, until
from lovelove_lobby_browser import lobby, room_button
from config import CFG
from games_pkg.calc24 import Calc24Game, _solve_seq
from server import Hub, _game_tick_loop
from web import serve


def state(page):
    return page.evaluate("state.gst.state")


def room(browser, url, errors, fixture=False):
    a = login(browser, url, "林青", False, errors)
    b = login(browser, url, "秋实", True, errors)
    a.locator("#glQuery").fill("24")
    a.locator('[data-game="calc24"]').get_by_role("button", name="创建房间").click()
    until(a, "state.gst?.room?.game==='calc24'")
    rid = a.evaluate("state.groom")
    room_button(b, rid, "加入")
    until(a, "state.gst.room.players.length===2")
    start = a.locator("#ghead").get_by_role("button", name="开始对局")
    if fixture:
        # Limit the override to dealing the opening hand in this separate test room.
        with patch.object(Calc24Game, "_deal", return_value=[3,3,8,8]):
            start.click()
            until(a, "state.gst?.state?.round===1")
    else:
        start.click()
    for page in (a,b):
        page.locator(".calc-card").first.wait_for()
    return a, b, rid


def press(page, attribute, value, touch=False):
    cls = "card" if attribute == "index" else "token"
    key = page.locator(f'.calc-{cls}[data-{attribute}="{value}"]')
    if touch:
        key.tap()
    else:
        key.press("Enter")


def shot(page, out, name):
    board = page.locator(".calc-table")
    report = board.evaluate("""async board => {
      const style=getComputedStyle(board.querySelector('.calc-hero'));
      const url=style.backgroundImage.match(/url\\(["']?([^"')]+)/)[1];
      const img=new Image(); img.src=url; await img.decode();
      const cards=[...board.querySelectorAll('.calc-card')];
      for(const e of [...cards,...board.querySelectorAll('.calc-token,.calc-seal,input')]){
        const r=e.getBoundingClientRect(), target=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
        if(!e.contains(target)) throw Error('unreachable '+e.outerHTML);
      }
      if (board.scrollWidth>board.clientWidth+1 || document.documentElement.scrollWidth>innerWidth)
        throw Error('horizontal overflow');
      return {theme:gameAppearance(), width:innerWidth,touch:navigator.maxTouchPoints,
        art:img.src.split('/').pop(),size:[img.naturalWidth,img.naturalHeight],
        values:cards.map(e=>Number(e.querySelector('.calc-value').textContent)),
        used:cards.filter(e=>e.classList.contains('used')).map(e=>Number(e.dataset.index)),
        expr:board.querySelector('input').value};
    }""")
    expected = 'calc24-club.webp' if report['theme']=='anime' else 'calc24-drafting.webp'
    assert report['art']==expected and report['values']==state(page)['cards']
    assert not page.locator('#glog').is_visible()
    page.screenshot(path=out / (name+'-viewport.png'))
    page.locator('#gpanel .card').screenshot(path=out / (name+'.png'))
    return report


def submit(page, touch=False):
    with page.expect_response(lambda r: r.url.endswith('/api/game') and
                              r.request.post_data_json.get('op')=='action') as result:
        if touch:
            page.locator('.calc-seal').tap()
        else:
            page.locator('.calc-writing input').press('Enter')
    return result.value.json()


def normal(browser, url, out, errors):
    a,b,rid = room(browser, url, errors)
    opening = state(a)
    cards = opening['cards']
    assert len(cards)==4 and all(isinstance(n,int) and 1<=n<=9 for n in cards)
    uid = a.evaluate('String(state.uid)')
    photos = []
    for page, mobile in ((a,False),(b,True)):
        press(page,'index',0,mobile)
        press(page,'token','+',mobile)
    for cycle in range(2):
        for page, mobile in ((a,False),(b,True)):
            if cycle:
                page.locator('[data-window-action="close"]').click()
                if page.locator("#side.open").is_visible() and mobile:
                    page.locator('#side [title="游戏大厅"]').click()
                else:
                    lobby(page)
                page.get_by_role('button', name='普通入口' if mobile else '二次元入口').click()
                room_button(page,rid,'进入')
                page.locator('.calc-card').first.wait_for()
            mode=page.evaluate('gameAppearance()')
            photo=shot(page,out,mode+'-'+str(390 if mobile else 1280))
            assert photo['used']==[0] and photo['expr']==str(cards[0])+'+'
            assert bool(photo['touch'])==mobile
            photos.append(photo)
    field = a.locator('.calc-writing input')
    wrong = '-'.join(map(str,cards))
    field.fill(wrong)
    wrong_reply=submit(a)
    until(a,"document.querySelector('#status').textContent.includes('不是 24')")
    wrong_reply = dict(http=wrong_reply, rule_error=a.locator('#status').inner_text())
    repeated='('+_solve_seq(cards)['expr']+')+'+str(cards[0])+'-'+str(cards[0])
    field.fill(repeated)
    repeat_reply=submit(a)
    until(a,"document.querySelector('#status').textContent.includes('每一张牌')")
    repeat_reply = dict(http=repeat_reply, rule_error=a.locator('#status').inner_text())
    assert all(state(page)['scores']==opening['scores'] for page in (a,b))
    solution=_solve_seq(cards)['expr']
    field.fill('')
    field.press_sequentially(solution)
    # Delay the peer's genuine UI request until the host's correct answer lands.
    # Both players submit while the round is open, the server resolves arrival order.
    pending = []
    def hold_action(route):
        if route.request.post_data_json.get('op')=='action':
            pending.append(route)
        else:
            route.continue_()
    b.route('**/api/game', hold_action)
    b.locator('.calc-writing input').fill(solution)
    b.locator('.calc-seal').tap()
    assert pending
    assert submit(a)['ok']
    with b.expect_response(lambda r: r.url.endswith('/api/game') and
                           r.request.post_data_json.get('op')=='action') as second:
        pending[0].continue_()
    second_reply = second.value.json()
    until(b,"document.querySelector('#status').textContent.includes('作答阶段')")
    second_reply = dict(http=second_reply, rule_error=b.locator('#status').inner_text())
    b.unroute('**/api/game',hold_action)
    for page in (a,b):
        until(page,"state.gst.state.solved_uid!=null")
        assert state(page)['scores'][uid]==1 and sum(state(page)['scores'].values())==1
        assert page.locator('.calc-seal').is_disabled()
    solved=state(a)
    shot(a,out,'random-first-solver')
    until(b,"state.gst.state.round===2")
    start=time.monotonic()
    until(b,"state.gst.state.status==='revealed'",timeout=35)
    elapsed=time.monotonic()-start
    assert elapsed>=23
    timeout=state(b)
    assert timeout['solved_uid'] is None and timeout['scores']==solved['scores']
    assert '时间到' in b.locator('.calc-caption').inner_text()
    shot(b,out,'random-natural-timeout')
    until(a,"state.gst.state.round===3")
    for p in (a,b):
        p.context.close()
    return dict(room=rid,deal='production random',opening=opening,photos=photos,
                wrong=[wrong,wrong_reply],overused=[repeated,repeat_reply],
                winner=solved,second_correct_reply=second_reply,timeout=timeout,elapsed_seconds=round(elapsed,2))


def fixture(browser, url, out, errors):
    a,b,rid=room(browser,url,errors,True)
    assert state(b)['cards']==[3,3,8,8]
    field=b.locator('.calc-writing input')
    def tap(attr,val):
        press(b,attr,val,True)
    def used():
        return b.locator('.calc-card.used').evaluate_all("els=>els.map(e=>+e.dataset.index)")
    for operator in '+-*/()':
        tap('token',operator)
    assert field.input_value()=='+-*/()'
    tap('token','C')
    tap('index',3)
    assert used()==[3]
    field.focus()
    field.press('End')
    field.press('/')
    assert used()==[3]
    tap('index',1)
    assert used()==[1,3]
    tap('token','⌫')
    assert used()==[3]
    tap('index',0)
    assert used()==[0,3]
    tap('token','C')
    assert used()==[] and field.input_value()==''
    steps=[('index',3),('token','/'),('token','('),('index',1),('token','-'),
           ('index',2),('token','/'),('index',0),('token',')')]
    for attr,val in steps:
        tap(attr,val)
    assert field.input_value()=='8/(3-8/3)' and used()==[0,1,2,3]
    shot(b,out,'fixture-3388-before-submit')
    assert submit(b,True)['ok']
    for p in (a,b):
        until(p,"state.gst.state.status==='revealed'")
    result=state(a)
    assert result['solved_uid']==b.evaluate('state.uid') and result['win_expr']=='8/(3-8/3)'
    assert sorted(result['scores'].values())==[0,1]
    shot(b,out,'fixture-3388-result')
    for p in (a,b):
        p.context.close()
    return dict(room=rid,deal='explicit [3,3,8,8] fixture',taps=steps,result=result)


def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    errors=[]
    with tempfile.TemporaryDirectory() as tmp:
        cfg=replace(CFG,bind_host='127.0.0.1',audit_dir=tmp+'/audit',web_files_dir=tmp+'/files',
                    discovery_enabled=False,admin_pwd=secrets.token_urlsafe(24))
        hub=Hub(cfg=cfg,web_password='')
        try:
            listener=serve(hub,port=0,https=False)
            hub._start_worker(_game_tick_loop,args=(hub,hub._service_stop),name='game-ticker')
            url=f'http://127.0.0.1:{listener.server_port}'
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'))
                try:
                    fresh=browser.new_page()
                    fresh.goto(url)
                    assert fresh.evaluate('gameAppearance()')=='plain'
                    fresh.context.close()
                    report=dict(chromium=browser.version,fresh_default='plain',random=normal(browser,url,out,errors),
                                fixture=fixture(browser,url,out,errors),page_errors=errors)
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False,timeout=8)
    assert not errors,errors
    for width in (1280,390):
        pair=[Image.open(out/f'{theme}-{width}.png').convert('RGB') for theme in ('plain','anime')]
        combo=Image.new('RGB',(pair[0].width+pair[1].width+8,max(im.height for im in pair)),'#ddd6ca')
        combo.paste(pair[0]);combo.paste(pair[1],(pair[0].width+8,0))
        combo.save(out/f'compare-{width}.png')
    (out/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS: random two-player lobby, natural timeout and independent 3388 fixture')


if __name__=='__main__':
    main()
