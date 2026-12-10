"""Real two-client lobby regression. Run: python tests/drawguess_lobby_browser.py OUTPUT"""
from argparse import ArgumentParser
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
from server import Hub, _game_tick_loop
from web import serve


def until(page, expression, arg=None, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if page.evaluate(expression, arg):
            return
        page.wait_for_timeout(35)
    raise AssertionError("Timed out waiting for " + expression)


def login(browser, url, name, mobile, errors):
    size = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}
    context = browser.new_context(viewport=size, has_touch=mobile, is_mobile=mobile)
    page = context.new_page()
    page.set_default_timeout(10000)
    page.on("pageerror", lambda err: errors.append(str(err)))
    # Observe incoming production SSE frames, including private delivery before rendering.
    page.add_init_script("""window.dgFrames = [];
        window.EventSource = class extends EventSource {
            constructor(...args) {
                super(...args);
                this.addEventListener('message', event => {
                    const f = JSON.parse(event.data);
                    if(f.t === 'game_state' || f.t === 'game_private') dgFrames.push(f);
                });
            }
        };""")
    page.goto(url)
    page.locator("#nick").fill(name)
    page.locator("#btnLogin").click()
    until(page, "state.uid > 0")
    rail = page.locator('#uxRail [data-ux-nav="game"]')
    if rail.is_visible():
        rail.click()
    else:
        page.locator("#btnSide").click()
        page.locator('#side [title="游戏大厅"]').click()
    page.get_by_role("button", name="二次元入口" if mobile else "普通入口").click()
    return page


def private_only(drawer, guesser):
    until(drawer, "state.gpriv?.word && state.gst?.state?.drawer_uid === state.uid")
    word = drawer.evaluate("state.gpriv.word")
    round_no = drawer.evaluate("state.gst.state.round")
    assert guesser.evaluate("""([word,round]) => {
        const start = dgFrames.findIndex(f => f.t === 'game_state' && f.state?.round === round
            && f.state?.status === 'drawing');
        return start >= 0 && dgFrames.slice(start).every(f =>
            !(f.t === 'game_private' && f.state?.word) &&
            !(f.t === 'game_state' && (f.state?.word || f.state?.word_len ||
                JSON.stringify(f).includes(word)))) && !document.querySelector('.atelier-table').innerText.includes(word);
    }""", [word, round_no])
    return word


def stroke(page, points, touch=False):
    canvas = page.locator(".atelier-canvas")
    canvas.scroll_into_view_if_needed()
    rect = canvas.bounding_box()
    path = [{"x":rect["x"] + x * rect["width"], "y":rect["y"] + y * rect["height"]} for x, y in points]
    if touch:
        session = page.context.new_cdp_session(page)
        for i, point in enumerate(path):
            session.send("Input.dispatchTouchEvent", {"type":"touchMove" if i else "touchStart", "touchPoints":[point]})
        session.send("Input.dispatchTouchEvent", {"type":"touchEnd", "touchPoints":[]})
        session.detach()
    else:
        page.mouse.move(**path[0])
        page.mouse.down()
        for point in path[1:]:
            page.mouse.move(**point)
        page.mouse.up()


def watermelon(page):
    """A freehand watermelon slice, using the same palette and pointer input as a player."""
    green, red, black, gold = "#34805a", "#c93649", "#222222", "#e4b52c"
    count = 0
    def brush(color, width):
        page.locator(f'.atelier-color[data-color="{color}"]').click()
        page.locator(f'.atelier-width[data-width="{width}"]').click()
    def mark(points):
        nonlocal count
        stroke(page, points)
        count += len(points)-1
    brush(green,10)
    mark([(.18,.48),(.20,.53),(.25,.60),(.31,.66),(.39,.71),(.48,.74),(.58,.74),
          (.66,.71),(.72,.67),(.77,.61),(.81,.54),(.84,.44)])
    brush(red,5)
    mark([(.19,.445),(.47,.20),(.50,.18),(.53,.19),(.83,.41),(.79,.50),(.74,.57),
          (.68,.63),(.59,.67),(.50,.68),(.42,.66),(.34,.62),(.27,.56),(.19,.445)])
    brush(black,5)
    for x,y in [(.36,.43),(.45,.34),(.52,.44),(.62,.39),(.69,.47),(.41,.54),(.55,.57)]:
        mark([(x,y),(x+.008,y+.022)])
    brush(gold,2)
    for x,y,r in [(.19,.25,.038),(.83,.70,.029)]:
        mark([(x-r,y),(x-.008,y-.008),(x,y-r*1.4),(x+.008,y-.008),(x+r,y),
              (x+.008,y+.008),(x,y+r*1.4),(x-.008,y+.008),(x-r,y)])
    return count


def snapshot(page, out, name):
    page.locator("#gmain").evaluate("(e) => e.scrollTop = 0")
    page.locator("#gpanel > .card").screenshot(path=out / (name + ".png"))


def guess(page, word, submit_button=False):
    entry = page.locator(".atelier-guess input")
    entry.fill(word)
    if submit_button:
        page.locator(".atelier-guess button").tap()
    else:
        entry.press("Enter")


def exercise(browser, url, out, baseline):
    errors = []
    plain = login(browser, url, "青禾", False, errors)
    anime = login(browser, url, "橘子", True, errors)
    plain.locator("#glQuery").fill("你画我猜")
    plain.locator('[data-game="drawguess"]').get_by_role("button", name="创建房间").click()
    until(plain, "state.groom && state.gst?.room?.game === 'drawguess'")
    room_id = plain.evaluate("state.groom")
    anime.locator("#glRooms > div").filter(has_text="（" + room_id + "）").get_by_role("button", name="加入", exact=True).click()
    until(plain, "state.gst?.room?.players?.length === 2")
    plain.locator("#ghead").get_by_role("button", name="开始对局", exact=False).click()
    anime.locator(".atelier-guess input").wait_for()
    word = private_only(plain, anime)
    plain.locator('.atelier-color[data-color="#3979bf"]').click()
    plain.locator('.atelier-width[data-width="5"]').click()
    stroke(plain, [(0.18,0.7),(0.23,0.65),(0.28,0.59)])
    until(anime, "state.gst.state.strokes.length === 2")
    assert anime.evaluate("state.gst.state.strokes.every(s=>s.color==='#3979bf' && s.width===5)")
    plain.locator(".atelier-clear").click()
    until(anime, "!state.gst.state.strokes.length")
    if baseline:
        plain.wait_for_timeout(200)  # Old renderer replaces its canvas on receipt of the private frame.
    if not baseline:
        # A wrong guess arrives while the drawer holds the pointer down.
        canvas = plain.locator(".atelier-canvas")
        canvas.scroll_into_view_if_needed()
        rect = canvas.bounding_box()
        x, y = rect["x"]+rect["width"]*.2, rect["y"]+rect["height"]*.4
        plain.mouse.move(x,y)
        plain.mouse.down()
        plain.mouse.move(x+18,y+10)
        guess(anime, "一个圈")
        until(plain, "state.gst.state.guess_log.at(-1)?.text === '一个圈'")
        plain.mouse.move(x+35,y+21)
        plain.mouse.up()
        until(anime, "state.gst.state.strokes.length===2")
        plain.locator(".atelier-clear").click()
        until(anime, "!state.gst.state.strokes.length")
        entry = anime.locator(".atelier-guess input")
        entry.fill("三角")
        entry.evaluate("e=>{window.dgActiveEntry=e;e.setSelectionRange(1,1)}")
    if not baseline and word == "西瓜":
        count = watermelon(plain)
    else:
        plane = [(.17,.50),(.80,.22),(.63,.76),(.43,.59),(.35,.72),(.34,.56),(.17,.50)]
        stroke(plain, plane)
        until(anime, "state.gst.state.strokes.length === 6")
        stroke(plain, [(.34,.56),(.80,.22),(.43,.59),(.35,.72)])
        count = 9
    for page in (plain, anime):
        until(page, "n=>state.gst.state.strokes.length === n", arg=count)
    assert plain.evaluate("state.gst.state.strokes") == anime.evaluate("state.gst.state.strokes")
    if not baseline:
        assert anime.evaluate("""dgActiveEntry.isConnected && document.activeElement===dgActiveEntry &&
            dgActiveEntry.value==='三角' && dgActiveEntry.selectionStart===1 && dgActiveEntry.selectionEnd===1""")
    guess(anime, "三角饼干" if not baseline else "纸飞机", submit_button=not baseline)
    for page in (plain, anime):
        until(page, "state.gst.state.guess_log.at(-1)?.ok === false")
    if not baseline:
        broadcast = anime.get_by_role("button", name="回合广播")
        broadcast.click()
        assert anime.locator("#glog").is_visible() and "三角饼干" in anime.locator("#glog").inner_text()
        broadcast.click()
        assert not anime.locator("#glog").is_visible()
    snapshot(plain, out, "01-普通-桌面-画手")
    snapshot(anime, out, "02-放课后-390-猜手")
    if not baseline:
        for page, width, name in [(anime,1280,"03-放课后-桌面-猜手"),(plain,390,"04-普通-390-画手")]:
            page.set_viewport_size({"width":width,"height":844 if width==390 else 900})
            snapshot(page, out, name)
        plain.set_viewport_size({"width":1280,"height":900})
        anime.set_viewport_size({"width":390,"height":844})
    assert private_only(plain, anime) == word
    guess(anime, word)
    for page in (plain, anime):
        until(page, "w=>state.gst.state.status==='round_end' && state.gst.state.word===w && state.gst.state.scores[state.gst.state.guessed_by]===1", arg=word)
        assert word in page.locator(".atelier-table").inner_text()
    snapshot(anime, out, "05-放课后-390-揭晓")
    plain.locator(".atelier-guess input").wait_for()
    until(anime, "state.gst.state.round===2 && state.gst.state.drawer_uid===state.uid")
    second = private_only(anime, plain)
    anime.locator('.atelier-color[data-color="#c93649"]').click()
    anime.locator('.atelier-width[data-width="10"]').click()
    if not baseline and second == "插座":
        stroke(anime, [(.29,.21),(.68,.21),(.71,.25),(.71,.75),(.68,.79),
                       (.30,.79),(.27,.76),(.27,.25),(.29,.21)], touch=True)
    else:
        stroke(anime, [(.22,.56),(.44,.32),(.64,.60)], touch=True)
    until(plain, "state.gst.state.strokes.length>0 && state.gst.state.strokes.every(k=>k.color==='#c93649' && k.width===10)")
    if not baseline and second == "插座":
        until(plain, "state.gst.state.strokes.length===8")
        anime.locator('.atelier-color[data-color="#222222"]').tap()
        for x,y in [(.41,.40), (.58,.40), (.50,.58)]:
            stroke(anime, [(x,y),(x,y+.09)], touch=True)
        for page in (plain, anime):
            until(page, "state.gst.state.strokes.length===11")
        assert plain.evaluate("state.gst.state.strokes") == anime.evaluate("state.gst.state.strokes")
    assert private_only(anime, plain) == second
    snapshot(anime, out, "06-放课后-390-接笔")
    if not baseline:
        # Inspect actual targets, not just CSS media-query values.
        for control in anime.locator(".atelier-tools button").all():
            r = control.bounding_box()
            assert r["width"] >= 44 and r["height"] >= 44, r
        for page in (plain, anime):
            until(page, "state.gst.state.status==='round_end' && state.gst.state.guessed_by===null", timeout=70)
        assert second in plain.locator(".atelier-table").inner_text()
        assert "无人猜中" in anime.locator(".atelier-table").inner_text()
        snapshot(plain, out, "07-普通-桌面-超时揭晓")
    assert anime.locator(".atelier-table").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    for page, appearance in [(plain,"plain"), (anime,"anime")]:
        assert page.evaluate("document.body.dataset.gameAppearance") == appearance
        if not baseline:
            assert page.locator(".atelier-print").evaluate("img=>img.complete && img.naturalWidth===400")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    return {"room":room_id, "rounds":[1,2], "appearances":["plain","anime"], "viewports":[1280,390],
            "first_prompt":word,"second_prompt":second,"identical_synced_segments":count,
            "two_way_private_frame_checks":True,"mouse_color_width_clear":True,"touch_color_width":True,
            "draft_focus_selection_survived":not baseline,"drawing_survived_guess":not baseline,
            "broadcast_toggle":not baseline,"natural_timeout_reveal":not baseline,"wrong_guess":True,"correct_reveal_score":1,"automatic_handoff":True,"page_errors":errors}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        cfg = replace(CFG, bind_host="127.0.0.1", admin_pwd=secrets.token_urlsafe(24),
                      audit_dir=str(tmp/"audit"), web_files_dir=str(tmp/"files"), discovery_enabled=False)
        hub = Hub(cfg=cfg, web_password="")
        try:
            httpd = serve(hub, port=0, https=False)
            hub._start_worker(_game_tick_loop, args=(hub,hub._service_stop), name="game-ticker")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=args.chromium)
                try:
                    result = exercise(browser, "http://127.0.0.1:" + str(httpd.server_port), args.output, args.baseline)
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False, timeout=8)
    data = json.dumps(result, ensure_ascii=False, indent=2)
    (args.output/"browser-results.json").write_text(data+"\n", encoding="utf-8")
    print(data)


if __name__ == "__main__":
    main()
