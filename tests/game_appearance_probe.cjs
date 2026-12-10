// Run against a loopback test server with disposable data; optionally write screenshots.
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = process.argv[2];
const output = process.argv[3];
if (new URL(url).hostname !== '127.0.0.1') throw new Error('A loopback test server is required');

(async () => {
  const browser = await chromium.launch({
    executablePath:process.env.CHROMIUM_PATH || undefined, headless:true,
    args:['--disable-background-networking','--disable-sync'],
  });
  const errors = [];
  try {
    const players = [];
    for (const [index,name] of ['阿棠','晴禾','紫苑','澄音'].entries()) {
      const context = await browser.newContext({viewport:index === 1 ? {width:390,height:844} : {width:1360,height:900}});
      const page = await context.newPage();
      page.on('pageerror',error=>errors.push(error.message));
      await page.goto(url);
      await page.locator('#nick').fill(name);
      await page.locator('#btnLogin').click();
      await page.waitForFunction(()=>state.uid>0);
      players.push(page);
    }
    const [host,mobile,third,fourth]=players;
    async function lobby(page) {
      const rail=page.locator('#uxRail [data-ux-nav="game"]');
      if(await rail.isVisible()) await rail.click();
      else {
        if(!(await page.locator('#side').evaluate(side=>side.classList.contains('open'))))
          await page.locator('#btnSide').click();
        await page.locator('#side [title="游戏大厅"]').click();
      }
      await page.locator('#globby').waitFor();
    }
    await lobby(host);
    assert.equal(await host.getByRole('button',{name:'普通入口'}).getAttribute('aria-pressed'),'true');
    await host.getByRole('button',{name:'二次元入口'}).click();
    await host.reload();
    await host.waitForFunction(()=>document.body.dataset.gameAppearance==='anime');
    // Some configurations require sign-in again after reload.
    if(await host.locator('#nick').isVisible()){
      await host.locator('#nick').fill('阿棠');
      await host.locator('#btnLogin').click();
    }
    await host.waitForFunction(()=>state.uid>0);
    await lobby(host);
    assert.equal(await host.getByRole('button',{name:'二次元入口'}).getAttribute('aria-pressed'),'true');
    await host.locator('#glGames [data-game="spy"]').getByRole('button',{name:'创建房间'}).click();
    await host.waitForFunction(()=>state.gst?.room?.game==='spy');
    const room=await host.evaluate(()=>state.groom);
    for(const page of [mobile,third,fourth]){
      await lobby(page);
      await page.locator('#glRooms > div').filter({hasText:'（'+room+'）'}).getByRole('button',{name:'加入',exact:true}).click();
      await page.waitForFunction(room=>state.groom===room && state.gst?.room?.players.includes(state.uid),room);
    }
    await host.locator('#ghead').getByRole('button',{name:/开始对局/}).click();
    for(const page of players) await page.locator('#gmain .spy-word-card').waitFor();
    assert.equal(await mobile.evaluate(()=>document.body.dataset.gameAppearance),'plain');
    assert.equal(await host.evaluate(()=>state.groom),await mobile.evaluate(()=>state.groom));
    assert.equal(await host.locator('.spy-portrait img').count(),0);
    assert.equal(await mobile.locator('.spy-dial').evaluate(x=>getComputedStyle(x).display),'none');
    assert.notEqual(await host.locator('.spy-dial').evaluate(x=>getComputedStyle(x).display),'none');
    if(output){
      await host.locator('#gpanel > .card').screenshot({path:path.join(output,'anime-desktop.png')});
      await mobile.locator('#gpanel > .card').screenshot({path:path.join(output,'plain-mobile.png')});
    }
    for(const page of players){
      await page.locator('.spy-compose:not([hidden]) .spy-input').fill('合成描述');
      await page.getByRole('button',{name:'发送描述'}).click();
    }
    await mobile.waitForFunction(()=>state.gst?.state?.status==='voting');
    await mobile.locator('.spy-seat:enabled').first().click();
    await mobile.waitForFunction(()=>state.gst?.state?.voted?.includes(state.uid));
    await host.locator('.spy-seat:enabled').first().click();
    await host.waitForFunction(()=>state.gst?.state?.voted?.includes(state.uid));
    assert.deepEqual(errors,[]);
    console.log('PASS: default, cross-reload persistence, same-room appearance isolation, description and voting in both skins');
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
