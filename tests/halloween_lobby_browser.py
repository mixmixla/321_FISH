"""Opt-in two-seat Web proof. Run with Python Playwright and a Chromium executable."""

import argparse
import ast
import asyncio
import json
import secrets
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import CFG
from server import Hub
from web import serve


async def wait_for(page, expression, arg=None):
    async with asyncio.timeout(10):
        while not await page.evaluate(expression, arg):
            await asyncio.sleep(0.025)


async def hit(page, point, twice, touch):
    x, y = point
    if touch:
        await page.touchscreen.tap(x, y)
        if twice:
            await page.touchscreen.tap(x, y)
    else:
        await page.mouse.click(x, y, click_count=2 if twice else 1)


async def lobby(page):
    rail = page.locator('#uxRail [data-ux-nav="game"]')
    if await rail.is_visible():
        await rail.click()
    else:
        if not await page.locator("#side").evaluate("e=>e.classList.contains('open')"):
            await page.locator("#btnSide").click()
        await page.locator('#side [title="游戏大厅"]').click()
    await page.locator("#globby").wait_for()


async def run(browser, url, output, audit):
    errors = []
    requests = []

    def record(request):
        if request.method == "POST" and request.url.endswith("/api/game"):
            body = request.post_data_json
            if body.get("op") == "action":
                requests.append(body["action"]["op"])

    pages = []
    ids = []
    for i, (width, height) in enumerate([(1360, 900), (390, 844)]):
        context = await browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=bool(i),
            has_touch=bool(i),
        )
        page = await context.new_page()
        page.on("request", record)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(10000)
        await page.goto(url, wait_until="domcontentloaded")
        await page.locator("#nick").fill(["青禾", "小满"][i])
        await page.locator("#btnLogin").click()
        await wait_for(page, "state.uid>0")
        await lobby(page)
        await page.get_by_role("button", name=["普通入口", "二次元入口"][i]).click()
        ids.append(await page.evaluate("state.uid"))
        pages.append(page)
    a, b = pages
    await a.locator("#glQuery").fill("halloween")
    await (
        a.locator('#glGames [data-game="halloween"]')
        .get_by_role("button", name="创建房间")
        .click()
    )
    await wait_for(a, "state.gst?.room?.game==='halloween'")
    rid = await a.evaluate("state.groom")
    await (
        b.locator("#glRooms > div")
        .filter(has_text="（" + rid + "）")
        .get_by_role("button", name="加入", exact=True)
        .click()
    )
    await wait_for(b, "state.gst?.room?.players.includes(state.uid)")
    await a.locator("#ghead").get_by_role("button", name="开始对局").click()
    for page in pages:
        await page.locator(".orch-table").wait_for()
    history = []
    shots = []

    async def snapshot(page):
        return await page.evaluate("state.gst.state")

    async def capture(page, name):
        size = page.viewport_size
        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert await page.locator(".orch-table").evaluate(
            "e=>e.scrollWidth<=e.clientWidth+1"
        )
        await page.screenshot(path=output / (name + ".png"))
        shots.append(
            {
                "name": name,
                "viewport": size,
                "turn": state["turn"],
                "area": state["area"],
                "score": state["score"],
                "room": rid,
                "appearance": await page.evaluate(
                    "document.body.dataset.gameAppearance"
                ),
            }
        )

    state = await snapshot(a)
    winners, misses = set(), set()
    saw_ok = saw_bad = False
    while state["status"] != "ended":
        before = state
        idx = ids.index(state["turn"])
        actor, peer = pages[idx], pages[1 - idx]
        actor_id = str(ids[idx])
        assert state == await snapshot(peer)
        op = "flip"
        if state["flipped"]:
            needs_win = ids[idx] not in winners or len(winners) == len(ids)
            needs_miss = ids[idx] not in misses or (
                before["score"][actor_id] > 0
                and not any(h.get("penalty") for h in history)
            )
            if (state["can_slap"] and needs_win) or (
                not state["can_slap"] and needs_miss
            ):
                op = "slap"
            else:
                op = "pass"
        target = actor.locator('.orch-action[data-op="' + op + '"]')
        assert await target.is_enabled()
        assert await peer.locator(".orch-bell").is_disabled()
        if op in ("slap", "flip"):
            box = await target.bounding_box()
            assert min(box["width"], box["height"]) >= 44
        if op == "slap" and state["can_slap"] and not saw_ok:
            for page in pages:
                assert "可拍铃收牌" not in await page.locator("#glog").inner_text()
                assert (
                    await page.locator(".orch-bell").get_attribute("aria-label")
                    == "拍中央桌铃"
                )
            for page, name in zip(
                pages, ["halloween-plain-desktop", "halloween-manga-mobile"]
            ):
                await capture(page, name)
            # Same room, identical public frame at both viewport sizes.
            await a.set_viewport_size({"width": 390, "height": 844})
            await b.set_viewport_size({"width": 1360, "height": 900})
            await capture(a, "halloween-plain-mobile")
            await capture(b, "halloween-manga-desktop")
            await a.set_viewport_size({"width": 1360, "height": 900})
            await b.set_viewport_size({"width": 390, "height": 844})
        if op == "slap" and (not saw_bad or (state["can_slap"] and not saw_ok)):
            # Two physical presses on the active bell, simultaneous tap on the other seat's bell.
            centers = {}
            for page in pages:
                centers[page] = await page.locator(".orch-bell").evaluate(
                    "e=>{e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}"
                )

            # Also submit the inactive player's ordinary action via HTTP,
            # so the disabled peer control is not the only gate exercised.
            ring = "()=>gameAPI('action',{room_id:state.groom,action:{op:'slap'}},true)"
            await asyncio.gather(
                hit(actor, centers[actor], True, actor is b),
                hit(peer, centers[peer], False, peer is b),
                peer.evaluate(ring),
            )
            await actor.evaluate(ring)
        elif actor is b:
            await target.tap()
        else:
            await target.click()
        for page in pages:
            await wait_for(
                page,
                "old=>JSON.stringify(state.gst.state)!==JSON.stringify(old)",
                arg=before,
            )
        state = await snapshot(a)
        assert state == await snapshot(b)
        last = state["last_action"]
        if op == "flip":
            assert (
                len(state["area"]) == len(before["area"]) + 1
                and state["left"][actor_id] == before["left"][actor_id] - 1
            )
            assert state["area_cards"][-1]["uid"] == ids[idx] and state["flipped"]
        elif op == "slap":
            correct = 5 in before["counts"].values()
            assert last["op"] == ("slap_ok" if correct else "slap_bad")
            assert state["score"][actor_id] == (
                before["score"][actor_id] + len(before["area"])
                if correct
                else max(0, before["score"][actor_id] - 1)
            )
            if correct:
                assert not state["area"] and state["turn"] == ids[idx]
                winners.add(ids[idx])
                saw_ok = True
            else:
                assert state["area"] == before["area"] and (
                    state["turn"] != ids[idx] or state["status"] == "ended"
                )
                misses.add(ids[idx])
                saw_bad = True
            for page in pages:
                assert await page.locator(".orch-feedback").is_visible()
        history.append(
            {
                "uid": ids[idx],
                "op": op,
                "result": last,
                "score": state["score"],
                "penalty": op == "slap"
                and before["score"][actor_id] > state["score"][actor_id],
            }
        )
        assert len(history) <= 80
    for page in pages:
        assert not await page.locator(".orch-action:enabled").count()
        assert await page.evaluate("state.gst.room.status==='ended'")
    await capture(a, "halloween-ended")
    assert winners == misses == set(ids) and not errors
    accepted = [
        (row["uid"], ast.literal_eval(row["action"])["op"])
        for row in audit.recent(200, "game_action")
        if row.get("room_id") == rid
    ]
    assert accepted == [(h["uid"], h["op"]) for h in history]
    assert requests.count("slap") >= sum(op == "slap" for _, op in accepted) + 4
    report = {
        "room": rid,
        "shots": shots,
        "history": history,
        "requests": len(requests),
        "accepted": len(accepted),
        "slap_requests": requests.count("slap"),
        "accepted_slaps": sum(op == "slap" for _, op in accepted),
        "winner": state["winner_uid"],
        "score": state["score"],
        "page_errors": errors,
    }
    (output / "halloween-run.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"{len(history)} actions, final score {state['score']}, winner {state['winner_uid']}"
    )


async def main(args):
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg = replace(
            CFG,
            admin_pwd=secrets.token_urlsafe(24),
            bind_host="127.0.0.1",
            audit_dir=str(Path(tmp) / "audit"),
            web_files_dir=str(Path(tmp) / "files"),
            discovery_enabled=False,
            tray_enabled=False,
        )
        hub = Hub(cfg=cfg, store_dir=None, web_password="")
        server = serve(hub, port=0, https=False)
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(executable_path=args.chromium)
                try:
                    await run(
                        browser,
                        f"http://127.0.0.1:{server.server_address[1]}",
                        args.output,
                        hub.audit,
                    )
                finally:
                    await browser.close()
        finally:
            hub.shutdown(normal=False, timeout=8)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(main(parser.parse_args()))
