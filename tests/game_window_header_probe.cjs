// Exercise the common game-window actions in two real sessions per game.
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const [url, output, ...games] = process.argv.slice(2);
assert.equal(new URL(url).hostname, '127.0.0.1');

async function run(browser, game) {
  const errors = [];
  const sessions = await Promise.all(['房主', '来客'].map(async (name, index) => {
    const context = await browser.newContext({viewport: {width: 390, height: 844}, hasTouch: true});
    const page = await context.newPage();
    const ops = [];
    page.on('request', r => {
      if (r.method() === 'POST' && new URL(r.url()).pathname === '/api/game') ops.push(r.postDataJSON().op);
    });
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(url);
    await page.locator('#nick').fill(name + game + String(index));
    await page.locator('#btnLogin').click();
    await page.waitForFunction(() => state.uid > 0);
    return {context, page, ops};
  }));
  const [host, guest] = sessions.map(s => s.page);
  const openLobby = async page => {
    const side = page.locator('#side [title="游戏大厅"]');
    if (!(await page.locator('#side.open').count())) await page.locator('#btnSide').click();
    await side.click();
    await page.locator('#globby').waitFor();
  };
  try {
    await openLobby(host);
    await host.getByRole('button', {name: '普通入口'}).click();
    await host.locator('#glQuery').fill(game);
    await host.locator('[data-game="' + game + '"]').getByRole('button', {name: '创建房间'}).click();
    await host.waitForFunction(g => state.gst?.room?.game === g && state.gst.room.room_id === state.groom, game);
    const id = await host.evaluate(() => state.groom);
    const row = page => page.locator('#glRooms > div').filter({hasText: '（' + id + '）'});
    await openLobby(guest);
    await guest.getByRole('button', {name: '二次元入口'}).click();
    await row(guest).getByRole('button', {name: '加入', exact: true}).click();
    await host.waitForFunction(() => state.gst?.room?.players.length === 2);
    await host.getByRole('button', {name: /开始对局/}).click();
    await Promise.all([host, guest].map(p => p.waitForFunction(() => state.gst?.room?.status === 'playing')));
    const actions = page => page.getByRole('group', {name: '对局窗口操作'});
    const palettes = new Set();
    for (const [page, mode] of [[host, 'plain'], [guest, 'anime']]) {
      await actions(page).waitFor();
      assert.equal(await page.evaluate(() => gameAppearance()), mode);
      palettes.add(await actions(page).evaluate(e => getComputedStyle(e).backgroundColor));
      const fit = await actions(page).evaluate(group => {
        const head = group.parentElement.getBoundingClientRect();
        const buttons = [...group.querySelectorAll('button')];
        const boxes = buttons.map(button => button.getBoundingClientRect());
        return buttons.length === 3 && buttons.every(b => b.title === b.getAttribute('aria-label'))
          && boxes.every(box => box.width >= 44 && box.height >= 44 && box.left >= head.left && box.right <= head.right)
          && boxes.every(box => box.top === boxes[0].top)
          && buttons.every(b => getComputedStyle(b).backgroundColor === 'rgba(0, 0, 0, 0)'
            && getComputedStyle(b).boxShadow === 'none');
      });
      assert.equal(fit, true, game + ' ' + mode + ' must have three single-row touch targets');
      if (output) await page.locator('#ghead').screenshot({path: path.join(output, 'header-' + game + '-' + mode + '.png')});
    }
    assert.equal(palettes.size, 2, 'the plain and anime control groups use different themes');

    const expand = actions(host).getByRole('button', {name: '放大对局窗口'});
    await expand.focus();
    await expand.press('Enter');
    await host.locator('#gpanel .card.full').waitFor();
    const restore = actions(host).getByRole('button', {name: '还原对局窗口'});
    assert.equal(await restore.evaluate(e => e === document.activeElement), true);
    await restore.press('Space');
    await host.locator('#gpanel .card:not(.full)').waitFor();
    assert.equal(await actions(host).getByRole('button', {name: '放大对局窗口'}).evaluate(e => e === document.activeElement), true);

    const hostId = await host.evaluate(() => state.uid);
    await actions(host).getByRole('button', {name: /关闭窗口/}).tap();
    await host.locator('#gpanel').waitFor({state: 'detached'});
    assert.ok((await guest.evaluate(() => state.gst.room.players)).includes(hostId));
    assert.equal(sessions[0].ops.includes('leave'), false);
    await openLobby(host);
    await row(host).getByRole('button', {name: '进入', exact: true}).tap();
    await host.waitForFunction(id => state.gst?.room?.room_id === id && state.gst.room.status === 'playing', id);

    const guestId = await guest.evaluate(() => state.uid);
    const response = guest.waitForResponse(r => r.request().method() === 'POST' &&
      new URL(r.url()).pathname === '/api/game' && r.request().postDataJSON().op === 'leave');
    await actions(guest).getByRole('button', {name: '离开房间'}).tap();
    assert.equal((await (await response).json()).ok, true);
    await host.waitForFunction(({id, guestId}) => {
      const room = (state.grooms || []).find(r => r.room_id === id);
      return !room || !room.players.includes(guestId);
    }, {id, guestId});
    assert.deepEqual(errors, []);
    console.log('PASS ' + game + ': both entrances, 44px targets, keyboard expand and restore, local close and re-entry, server leave');
  } finally {
    await Promise.all(sessions.map(s => s.context.close()));
  }
}

(async () => {
  const browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_PATH || undefined});
  try {
    for (const game of games.length ? games : ['gemcity', 'uno']) await run(browser, game);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
