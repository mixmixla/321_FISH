// Run with a disposable loopback-only Hub. Two independent seats; no mocked moves.
const assert=require('node:assert/strict');
const path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const [url,out]=process.argv.slice(2);
assert.equal(new URL(url).hostname,'127.0.0.1');
const colors=['o','d','r','e','s'];
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try{
  const errors=[],art=[[],[]];
  const [a,b]=await Promise.all(['岚舟','葵庭'].map(async(nick,i)=>{
   const context=await browser.newContext({viewport:{width:390,height:844},hasTouch:true});
   const p=await context.newPage();
   p.on('pageerror',e=>errors.push(e.message));
   p.on('request',req=>{if(req.url().includes('/game-art/'))art[i].push(req.url());});
   await p.goto(url);
   await p.locator('#nick').fill(nick);
   await p.locator('#btnLogin').click();
   await p.waitForFunction(()=>state.uid>0);
   await p.locator('#btnSide').click();
   await p.locator('#side [title="游戏大厅"]').click();
   await p.locator('#globby').waitFor();
   return p;
  }));
  await b.getByRole('button',{name:'二次元入口'}).click();
  await a.getByRole('button',{name:'普通入口'}).click();
  const capture=(p,selector,name)=>p.locator(selector).screenshot({path:path.join(out,name+'.png')});
  for(const p of [a,b]){
   await p.locator('#glQuery').fill('gemcity');
   const tile=p.locator('[data-game="gemcity"]');
   const cover=tile.locator(p===a?'img.gallery-fallback':'img[data-gallery-cover]');
   await cover.waitFor();
   const src=await cover.getAttribute('src');
   if(p===a){
    assert.match(src,/^data:image\/svg\+xml;utf8,/);
    assert.equal(src,await p.evaluate(()=>lobbyMiniature('gemcity','plain')));
    const svg=decodeURIComponent(src);
    assert.ok(svg.includes('<path ') && (svg.match(/<ellipse /g)||[]).length===3);
   }else assert.equal(src,'/game-art/gemcity-night-market-cover.webp');
   await cover.evaluate(e=>e.decode());
   if(out)await capture(p,'#globby',p===a?'lobby-plain-390':'lobby-anime-390');
  }
  await a.locator('[data-game="gemcity"]').getByRole('button',{name:'创建房间'}).click();
  await a.waitForFunction(()=>state.gst?.room?.game==='gemcity');
  const room=await a.evaluate(()=>state.groom);
  await b.locator('#glRooms > div').filter({hasText:'（'+room+'）'}).getByRole('button',{name:'加入',exact:true}).click();
  await b.waitForFunction(id=>state.gst?.room?.room_id===id&&state.gst.room.players.includes(state.uid),room);
  await a.locator('#ghead').getByRole('button',{name:/开始对局/}).click();
  const pages=[a,b],uids=await Promise.all(pages.map(p=>p.evaluate(()=>state.uid)));
  for(const p of pages){
   await p.locator('.ct-market-row').first().waitFor();
   await p.setViewportSize({width:390,height:820});
   assert.equal(await p.locator('.ct-market-row').count(),3);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   assert.equal(await p.locator('.ct-bank-chip[data-gem="g"]').evaluate(e=>e.tagName),'DIV');
  }
  const turn=()=>a.evaluate(()=>state.gst.state.turn_uid);
  async function submit(p,cls){
   const uid=await p.evaluate(()=>state.uid);
   await p.locator(cls).click();
   await Promise.all(pages.map(q=>q.waitForFunction(u=>state.gst.state.turn_uid!==u,uid)));
  }
  const first=uids.indexOf(await turn()),buyer=pages[first],other=pages[1-first],uid=uids[first];
  const target=await buyer.evaluate(()=>{
   const row=state.gst.state.market['1'];
   return row.map((c,idx)=>({...c,idx})).sort((a,b)=>
    Object.values(a.cost).reduce((s,n)=>s+n,0)-Object.values(b.cost).reduce((s,n)=>s+n,0))[0];
  });
  const market=buyer.locator('.ct-market-row[data-tier="1"] .ct-face').nth(target.idx);
  await market.click();
  assert.equal(await market.getAttribute('aria-pressed'),'true');
  assert.equal(await buyer.evaluate(()=>state.gpriv.reserved.length),0);
  if(out)await capture(buyer,'#gpanel > .card','select-reserve-390');
  await submit(buyer,'.ct-confirm-reserve');
  await buyer.waitForFunction(()=>state.gpriv.reserved.length===1);
  const tap=(p,c)=>p.locator('.ct-bank-chip[data-gem="'+c+'"]').click();
  async function otherTurn(){
   const c=await other.evaluate(cs=>cs.find(c=>state.gst.state.bank[c]>0),['s','r','e','d','o'].sort((x,y)=>Number(!!target.cost[x])-Number(!!target.cost[y])));
   assert.ok(c);
   await tap(other,c);
   await submit(other,'.ct-confirm-take');
  }
  await otherTurn();
  assert.ok(!art[0].some(u=>/gemcity-(tier|patrons)/.test(u)),JSON.stringify(art[0]));
  assert.ok(art[0].some(u=>/gemcity-plain-v3-1\.webp/.test(u)),JSON.stringify(art[0]));
  assert.ok(art[1].some(u=>/gemcity-night-market-1\.webp/.test(u)),JSON.stringify(art[1]));
  if(out){
   const table=buyer.locator('.ct-gemcity');
   const original=await buyer.evaluate(()=>gameAppearance());
   for(const width of [390, 1130]){
    await buyer.setViewportSize({width,height:width===390?1420:1320});
    for(const skin of ['plain','anime']){
     await buyer.evaluate(skin=>{setGameAppearance(skin);renderGamePanel();},skin);
     await table.locator('.ct-face').first().waitFor();
     const overflow=await table.evaluate(e=>({scroll:e.scrollWidth,visible:e.clientWidth}));
     assert.ok(overflow.scroll<=overflow.visible+1,JSON.stringify({...overflow,skin,width}));
     await table.screenshot({path:path.join(out,'splendor-'+width+'-'+skin+'.png')});
     await buyer.setViewportSize({width:width===390?390:1360,height:width===390?844:900});
     await buyer.locator('#gmain').evaluate(e=>{e.scrollTop=0;});
     await capture(buyer,'#gpanel > .card','viewport-'+width+'-'+skin);
     await buyer.setViewportSize({width,height:width===390?1420:1320});
    }
   }
   await buyer.setViewportSize({width:390,height:820});
   await buyer.evaluate(skin=>{setGameAppearance(skin);renderGamePanel();},original);
  }
  if(out){
   await buyer.evaluate(()=>{setGameAppearance('anime');renderGamePanel();});
   await buyer.locator('.ct-gem-anime').waitFor();
  }
  for(let round=0;round<7;round++){
   const wallet=await buyer.evaluate(u=>state.gst.state.tokens[u],uid);
   const missing=colors.filter(c=>(target.cost[c]||0)>wallet[c]);
   const gap=missing.reduce((s,c)=>s+target.cost[c]-wallet[c],0);
   if(gap<=wallet.g){
    await buyer.locator('.ct-reserved-grid .ct-face').first().click();
    if(out)await capture(buyer,'#gpanel > .card','night-buy-confirm-390');
    await submit(buyer,'.ct-confirm-buy');
    await buyer.waitForFunction(()=>state.gpriv.cards===1&&state.gpriv.reserved.length===0);
    if(out){
     await buyer.locator('.ct-album summary').click();
     await capture(buyer,'#gpanel > .card','night-purchase-390');
    }
    assert.deepEqual(errors,[]);
    console.log('PASS: plain/anime in one room, selected then reserved, bank take, bought reserved card, no JS errors');
    return;
   }
   const next=missing.slice(0,3);
   for(const c of next) await tap(buyer,c);
   if(out)await capture(buyer,'#gpanel > .card','night-take-confirm-390');
   await submit(buyer,'.ct-confirm-take');
   await otherTurn();
  }
  throw Error('could not collect enough for chosen development card');
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
