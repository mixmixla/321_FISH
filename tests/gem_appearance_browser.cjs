// Two browser contexts using the real HTML, SSE events and Hub actions.
// Run against a disposable, loopback-only Hub. First argument: HTTP base URL.
const assert=require('node:assert/strict'),path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const [url,output]=process.argv.slice(2);
if(new URL(url).hostname!=='127.0.0.1')throw Error('A loopback test server is required');
const colors=['o','d','r','e','s'];
const desktopMoves=process.env.GEM_MOVE_VIEWPORT==='desktop';
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try {
  const errors=[],requests=[[],[]],brokenArt=[];
  const pages=await Promise.all(['松月','阿棠'].map(async(name,i)=>{
   const context=await browser.newContext({viewport:{width:1280,height:880}});
   const page=await context.newPage();
   page.on('pageerror',e=>errors.push(e.message));
   page.on('response',r=>{if(r.status()>=400&&r.url().includes('/game-art/gemcity-'))brokenArt.push(r.url());});
   page.on('request',r=>{if(r.url().includes('/game-art/'))requests[i].push(new URL(r.url()).pathname);});
   await page.goto(url);
   await page.locator('#nick').fill(name);
   await page.locator('#btnLogin').click();
   await page.waitForFunction(()=>state.uid>0);
   return page;
  }));
  const [plain,anime]=pages;
  const [host,guest]=process.env.GEM_FIRST_SKIN==='anime'?[anime,plain]:pages;
  async function lobby(page){await page.locator('#uxRail [data-ux-nav="game"]').click();await page.locator('#globby').waitFor();}
  async function entry(p){await lobby(p);await p.getByRole('button',{name:p===anime?'二次元入口':'普通入口'}).click();}
  await entry(host);
  await host.locator('#glQuery').fill('gemcity');
  await host.locator('[data-game="gemcity"]').getByRole('button',{name:'创建房间'}).click();
  await host.waitForFunction(()=>state.gst?.room?.game==='gemcity'&&state.gst.room.room_id===state.groom);
  const id=await host.evaluate(()=>state.groom);
  await entry(guest);
  await guest.locator('#glRooms > div').filter({hasText:'（'+id+'）'}).getByRole('button',{name:'加入',exact:true}).click();
  await guest.waitForFunction(id=>state.gst?.room?.room_id===id&&state.gst.room.players.includes(state.uid),id);
  await host.locator('#ghead').getByRole('button',{name:/开始对局/}).click();
  await Promise.all(pages.map(p=>p.locator('.ct-market-row .ct-face').first().waitFor()));
  assert.equal(await plain.locator('.ct-gemcity').getAttribute('data-gem-appearance'),'plain');
  assert.equal(await anime.locator('.ct-gemcity').getAttribute('data-gem-appearance'),'anime');
  assert.equal(await plain.locator('.ct-market-row .ct-illustrated-card').count(),12);
  assert.equal(await anime.locator('.ct-market-row .ct-art[data-art-file]').count(),12);
  assert.ok(requests[1].some(x=>/gemcity-night-market-1\.webp$/.test(x)),JSON.stringify(requests[1]));
  assert.deepEqual(requests[0].filter(x=>/gemcity-(tier|patrons|jewels)/.test(x)),[]);
  assert.ok(requests[0].some(x=>/gemcity-plain-v3-1\.webp$/.test(x)),JSON.stringify(requests[0]));
  assert.deepEqual(requests[0].filter(x=>/gemcity-night-market/.test(x)),[]);
  assert.deepEqual(requests[1].filter(x=>/gemcity-plain-(?:v3-[123]|ruby-shop)\.webp/.test(x)),[]);
  assert.deepEqual(requests[1].filter(x=>/gemcity-patrons/.test(x)),[]);
  assert.deepEqual(await plain.locator('.ct-market-row .ct-development').evaluateAll(els=>els.map(e=>e.dataset.cardId)),
                  await anime.locator('.ct-market-row .ct-development').evaluateAll(els=>els.map(e=>e.dataset.cardId)));
  if(output)await Promise.all(pages.map((p,i)=>p.locator('#gpanel > .card').screenshot({path:path.join(output,['01-Cabinet-desktop.png','02-Exchange-desktop.png'][i])})));
  await Promise.all(pages.map(p=>p.setViewportSize({width:390,height:844})));
  for(const p of pages){
   const fit=await p.locator('.ct-gemcity').evaluate(e=>({panel:e.scrollWidth<=e.clientWidth,doc:document.documentElement.scrollWidth<=innerWidth,
    content:[...e.querySelectorAll('.ct-market-row,.ct-bank-row')].every(r=>r.scrollWidth<=r.clientWidth)}));
   assert.deepEqual(fit,{panel:true,doc:true,content:true});
  }
  if(output)await Promise.all(pages.map((p,i)=>p.locator('#gpanel > .card').screenshot({path:path.join(output,['03-Cabinet-mobile.png','04-Exchange-mobile.png'][i])})));
  if(desktopMoves)await Promise.all(pages.map(p=>p.setViewportSize({width:1360,height:900})));
  const game=p=>p.evaluate(()=>state.gst.state);
  const plainUid=await plain.evaluate(()=>state.uid),animeUid=await anime.evaluate(()=>state.uid);
  const side=uid=>uid===plainUid?plain:anime;
  const aUid=(await game(plain)).turn_uid,bUid=aUid===plainUid?animeUid:plainUid;
  const [a,b]=[side(aUid),side(bUid)];
  const round=async(p,selector,next)=>{
   const response=p.waitForResponse(r=>r.url().endsWith('/api/game')&&r.request().method()==='POST');
   await p.locator(selector).click();
   const res=await response;
   assert.equal(res.status(),200);
   assert.notEqual((await res.json()).ok,false);
   await Promise.all(pages.map(p=>p.waitForFunction(uid=>state.gst?.state?.turn_uid===uid,next)));
  };
  const take=async(p,selection,next)=>{
   for(const color of selection)await p.locator('button.ct-bank-chip[data-gem="'+color+'"]').click();
   await round(p,'.ct-confirm-take',next);
  };
  const snapshot=await game(a);
  const cards=snapshot.market[1];
  const cost=card=>colors.reduce((n,k)=>n+(card.cost[k]||0),0);
  const idx=cards.reduce((best,c,i)=>cost(c)<cost(cards[best])?i:best,0);
  const target=cards[idx];
  const start=colors.filter(color=>target.cost[color]>0).slice(0,3);
  if(!start.length)start.push('o');
  await take(a,start,bUid);
  const opponentPass=async(protectedCost=target.cost)=>{
   const st=await game(b);
   let choices=colors.filter(c=>st.bank[c]>0&&!(protectedCost[c]>0)).slice(0,2);
   if(!choices.length)choices=colors.filter(c=>st.bank[c]>0).slice(0,1);
   await take(b,choices,aUid);
  };
  await opponentPass();
  const marketCard=a.locator('.ct-market-row[data-tier="1"] .ct-development').nth(idx);
  const display=await marketCard.getAttribute('data-title');
  if(a===anime)assert.notEqual(display,target.title);
  const artFile=await marketCard.locator('.ct-art').getAttribute('data-art-file');
  const face=marketCard.locator('.ct-face');
  await face.click();
  assert.equal(await face.getAttribute('aria-pressed'),'true');
  assert.ok((await a.locator('.ct-gem-notice').textContent()).includes(display));
  await a.locator('.ct-view-card').click();
  assert.equal(await a.locator('.ct-inspect-card .ct-development').getAttribute('data-title'),display);
  assert.equal(await a.locator('.ct-inspect-card .ct-art').getAttribute('data-art-file'),artFile);
  await a.locator('.ct-inspect-close').click();
  await round(a,'.ct-confirm-reserve',bUid);
  await a.waitForFunction(t=>state.gpriv?.reserved?.[0]?.title===t,target.title);
  assert.equal(await a.locator('.ct-reserved-grid .ct-face').count(),1);
  assert.equal(await a.locator('.ct-reserved-grid .ct-development').getAttribute('data-title'),display);
  assert.ok(!(await b.evaluate(()=>state.gpriv?.reserved||[])).some(c=>c.title===target.title));
  await opponentPass();
  for(let i=0;i<5;i++){
   const st=await game(a),toks=st.tokens[aUid],gold=toks.g||0;
   const missing=colors.filter(c=>(target.cost[c]||0)>(toks[c]||0));
   const gap=missing.reduce((n,c)=>n+((target.cost[c]||0)-(toks[c]||0)),0);
   if(gap<=gold)break;
   const select=missing.filter(c=>st.bank[c]>0).slice(0,3);
   assert.ok(select.length,'there must be funds in the bank');
   await take(a,select,bUid);await opponentPass();
  }
  await a.locator('.ct-reserved-grid .ct-face').click();
  assert.equal(await a.locator('.ct-confirm-buy').isEnabled(),true);
  const ready=await a.locator('.ct-confirm-buy').evaluate(e=>{
   const rect=e.getBoundingClientRect(),pane=document.querySelector('#gmain').getBoundingClientRect();
   return rect.top>=pane.top&&rect.bottom<=pane.bottom+1;
  });
  assert.equal(ready,true,'explicit buy action is visible when tapping the reserved card');
  if(output)await a.locator('#gpanel > .card').screenshot({path:path.join(output,desktopMoves?'05-Buy-reserved-desktop.png':'05-Buy-reserved-mobile.png')});
  await round(a,'.ct-confirm-buy',bUid);
  await a.waitForFunction(t=>state.gpriv?.collection?.some(c=>c.title===t),target.title);
  assert.equal(await a.locator('.ct-reserved-grid .ct-face').count(),0);
  assert.equal((await game(a)).discount[aUid][target.disc],1);
  await a.locator('.ct-album summary').click();
  const collected=a.locator('.ct-album-grid .ct-development[data-card-id="1-'+target.art+'"]');
  assert.equal(await collected.getAttribute('data-title'),display);
  assert.equal(await collected.locator('.ct-art').getAttribute('data-art-file'),artFile);

  const secondOptions=Object.values((await game(a)).market).flat()
   .filter(card=>card.cost[target.disc]>0)
   .sort((first,second)=>cost(first)-cost(second));
  assert.ok(secondOptions.length,'the market must offer a card that uses the earned discount');
  const second=secondOptions[0];
  const need=Object.fromEntries(colors.map(c=>[c,Math.max(0,second.cost[c]-Number(c===target.disc))]));
  await opponentPass(second.cost);
  for(let i=0;i<5;i++){
   const st=await game(a),wallet=st.tokens[aUid];
   const missing=colors.filter(c=>wallet[c]<need[c]);
   if(!missing.length)break;
   const select=missing.filter(c=>st.bank[c]>0).slice(0,3);
   assert.ok(select.length,'there must be funds to pay the discounted amount without gold');
   await take(a,select,bUid);await opponentPass(second.cost);
  }
  const beforePay=(await game(a)).tokens[aUid];
  assert.ok(colors.every(c=>beforePay[c]>=need[c]));
  await a.locator('.ct-market-row [data-card-id="'+second.tier+'-'+second.art+'"] .ct-face').click();
  await round(a,'.ct-confirm-buy',bUid);
  await a.waitForFunction(t=>state.gpriv?.collection?.some(c=>c.title===t),second.title);
  const afterPay=(await game(a)).tokens[aUid];
  assert.deepEqual(colors.map(c=>beforePay[c]-afterPay[c]),colors.map(c=>need[c]));
  assert.equal(beforePay.g,afterPay.g);
  console.log('Discount receipt',JSON.stringify({discount:target.disc,second:second.title,printed:second.cost,paid:need}));
  assert.deepEqual(errors,[]);
  assert.deepEqual(brokenArt,[]);
  console.log('PASS: two live clients with both skins; took gems, reserved privately and purchased the reserved card at '+(desktopMoves?'1360px desktop.':'390px.'));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
