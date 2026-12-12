"""Opt-in rules regression, two real sessions via the lobby. Run from repository root:
python tests/chess_rules_browser.py OUTPUT
"""
from dataclasses import replace
import os
from pathlib import Path
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CFG
from drawguess_lobby_browser import until
from server import Hub
from web import serve


def login(browser, url, name, mobile, errors):
    size = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}
    context = browser.new_context(viewport=size, has_touch=mobile, is_mobile=mobile)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url, wait_until="domcontentloaded", timeout=90000)
    page.locator("#nick").fill(name)
    page.locator("#btnLogin").click()
    until(page, "state.uid > 0", timeout=30)
    rail = page.locator('#uxRail [data-ux-nav="game"]')
    if rail.is_visible():
        rail.click()
    else:
        page.locator("#btnSide").click()
        page.locator('#side [title="游戏大厅"]').click()
    page.get_by_role("button", name="二次元入口" if mobile else "普通入口").click()
    return page


def start(browser, url, game, label, case, errors):
    a = login(browser, url, case + "甲", False, errors)
    b = login(browser, url, case + "乙", True, errors)
    a.locator("#glQuery").fill(label)
    a.locator(f'[data-game="{game}"]').get_by_role("button", name="创建房间").click()
    until(a, "name => state.gst?.room?.game === name", game)
    rid = a.evaluate("state.groom")
    b.locator("#glRooms > div").filter(has_text="（" + rid + "）").get_by_role(
        "button", name="加入", exact=True).click()
    until(a, "state.gst?.room?.players?.length===2")
    a.locator("#ghead").get_by_role("button", name="开始对局").click()
    for page in (a, b):
        until(page, "state.gst?.room?.status==='playing'")
    return a, b


def verify(pages, case, out):
    for page, name in zip(pages, ("desktop", "mobile")):
        page.locator("#gpanel > .card").screenshot(path=out / f"{case}-{name}.png")
    for page in pages:
        page.context.close()


def chess(browser, url, errors, out):
    lines = {
        "ep": "e2e4 a7a6 e4e5 d7d5 e5d6",
        "castle": "d2d4 e7e5 b1c3 g8f6 c1f4 f8e7 d1d2 e8g8 e1c1",
        "mate": "f2f3 e7e5 g2g4 d8h4",
    }
    for case, line in lines.items():
        pages = start(browser, url, "chess", "国际象棋", case, errors)
        for i, step in enumerate(line.split()):
            player = pages[i % 2]
            source, dest = step[:2], step[2:]
            player.locator(f'.ic-table[data-ready=true] [aria-label^="{source} "]').click()
            target = player.locator(f'.ic-cell[aria-label^="{dest} "][data-legal=true]')
            if step == "e5d6":
                assert target.get_attribute("data-capture") == "true"
            target.click()
            for page in pages:
                page.locator(f'.ic-cell[aria-label^="{dest} "][data-last=to]').wait_for()
        for page in pages:
            if case == "mate":
                until(page, "state.gst.room.status==='ended'")
                assert page.locator(".ic-cell[aria-disabled=false]").count() == 0
                assert page.evaluate("state.gst.state.winner_uid===state.gst.room.players[1]")
            else:
                cells = ({"d5": 0, "e5": 0, "d6": 6} if case == "ep" else
                         {"a1": 0, "c1": 1, "d1": 3, "f8": 13, "g8": 11, "h8": 0})
                for pos, code in cells.items():
                    assert page.locator(f'.ic-cell[aria-label^="{pos} "]').get_attribute("data-code") == str(code)
        verify(pages, case, out)
        print(case, line, "OK", flush=True)


if __name__ == "__main__":
    output = Path(sys.argv[1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg = replace(CFG, bind_host="127.0.0.1", audit_dir=tmp + "/audit",
                      web_files_dir=tmp + "/files", discovery_enabled=False)
        hub = Hub(cfg=cfg, web_password="")
        try:
            httpd = serve(hub, port=0, https=False)
            url = f"http://127.0.0.1:{httpd.server_port}"
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or shutil.which("chromium"))
                try:
                    errors = []
                    print(browser.version, url, flush=True)
                    chess(browser, url, errors, output)
                    assert not errors, errors
                finally:
                    browser.close()
        finally:
            hub.shutdown(normal=False, timeout=8)
