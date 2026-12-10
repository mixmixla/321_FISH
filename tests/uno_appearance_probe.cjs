// Exercise both appearances via the real lobby with two independent browsers.
// Run against a disposable, loopback-only Hub with stock settings.
const assert=require('node:assert/strict');
const path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const [url,output]=process.argv.slice(2);
if(new URL(url).hostname!=='127.0.0.1') throw Error('A loopback test server is required');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try {
  const errors=[],pictures=[[],[]];
  const players=await Promise.all(['松月','阿棠'].map(async(name,i)=>{
   const ctx=await browser.newContext({viewport:{width:1280,height:850}});
   const page=await ctx.newPage();
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(r.url().includes('/game-art/'))pictures[i].push(new URL(r.url()).pathname);});
   await page.goto(url);
   await page.locator('#nick').fill(name);
   await page.locator('#btnLogin').click();
   await page.waitForFunction(()=>state.uid>0);
   return page;
  }));
  const [plain,anime]=players;
  async function lobby(page){
   await page.locator('#uxRail [data-ux-nav="game"]').click();
   await page.locator('#globby').waitFor();
  }
  await lobby(plain);
  assert.equal(await plain.getByRole('button',{name:'普通入口'}).getAttribute('aria-pressed'),'true');
  await plain.locator('#glQuery').fill('uno');
  const tile=plain.locator('[data-game="uno"]');
  assert.equal(await tile.locator('[data-gallery-cover]').count(),0);
  await tile.getByRole('button',{name:'创建房间'}).click();
  await plain.waitForFunction(()=>state.gst?.room?.game==='uno'&&state.gst.room.room_id===state.groom);
  const roomId=await plain.evaluate(()=>state.groom);
  await lobby(anime);
  await anime.getByRole('button',{name:'二次元入口'}).click();
  await anime.locator('#glRooms > div').filter({hasText:'（'+roomId+'）'}).getByRole('button',{name:'加入',exact:true}).click();
  await anime.waitForFunction(id=>state.gst?.room?.room_id===id&&state.gst.room.players.includes(state.uid),roomId);
  await plain.locator('#ghead').getByRole('button',{name:/开始对局/}).click();
  for (const p of players) await p.locator('.cu-hand [data-card-id]').first().waitFor();
  assert.equal(await plain.evaluate(()=>document.body.dataset.gameAppearance),'plain');
  assert.equal(await anime.evaluate(()=>document.body.dataset.gameAppearance),'anime');
  assert.equal(await plain.locator('.cu-print').evaluate(e=>getComputedStyle(e).display),'none');
  assert.equal(await anime.locator('.cu-print').evaluate(e=>getComputedStyle(e).display),'block');
  for(const p of players) assert.equal(await p.locator('.cu-dealer').count(),0);
  assert.deepEqual(pictures[0].filter(x=>/cover-uno|cards-uno-dealer|uno-manga/.test(x)),[]);
  for(const art of ['uno-manga-club.webp','uno-manga-emblems.webp']) assert.ok(pictures[1].includes('/game-art/'+art));
  assert.deepEqual(pictures[1].filter(x=>/cards-uno-dealer/.test(x)),[]);
  if(output){
   await plain.locator('#gpanel > .card').screenshot({path:path.join(output,'01-UNO-普通入口.png')});
   await anime.locator('#gpanel > .card').screenshot({path:path.join(output,'02-UNO-二次元版.png')});
  }
  await plain.setViewportSize({width:390,height:820});
  await anime.setViewportSize({width:390,height:820});
  for(const p of players) assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  if(output){
   await plain.screenshot({path:path.join(output,'03-UNO-普通-390px.png')});
   await anime.screenshot({path:path.join(output,'04-UNO-二次元版-390px.png')});
  }
  const plainUid=await plain.evaluate(()=>state.uid);
  const acted=new Set();
  for(let i=0;i<18&&acted.size<2;i++){
   const active=(await plain.evaluate(()=>state.gst.state.current_uid))===plainUid?plain:anime;
   const before=await plain.evaluate(()=>state.gst.state.deck_remaining);
   const response=active.waitForResponse(r=>r.url().endsWith('/api/game')&&r.request().method()==='POST');
   await active.locator('[data-action="draw"]').click();
   await response;
   await Promise.all(players.map(p=>p.waitForFunction(n=>state.gst.state.deck_remaining===n-1,before)));
   acted.add(active);
  }
  assert.equal(acted.size,2);
  assert.deepEqual(errors,[]);
  console.log('PASS: lobby default, no dealer art request, two skins in same room, draw from both, mobile no horizontal overflow');
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
