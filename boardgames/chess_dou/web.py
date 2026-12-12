"""The public grid uses the same ranks in both styles. Only the active seat gets legal targets."""
WEB_CSS = r"""
#gmain:has(.dou-table){max-height:calc(95dvh - 140px)}
#gpanel .card:has(.dou-table){max-height:96dvh}
#gmain:has(.dou-table)~#glog,#gmain[inert] .dou-table+.gsec{display:none!important}
.dou-table{width:min(100%,490px,max(300px,calc(73dvh - 218px)));margin:auto;color:#26473d}
.dou-table .dou-heading{display:flex;align-items:center;gap:8px;padding:5px 8px;background:#f6f4e8;border:1px solid #baad88;border-radius:9px 9px 0 0;font:bold 13px/1.45 system-ui}
.dou-identity{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dou-vs{display:flex;align-items:center;gap:4px}
.dou-vs i{display:block;width:17px;aspect-ratio:1;background:var(--dou-side);border-radius:50%;border:2px solid #fff8e1;box-shadow:0 0 0 1px #463930}
.dou-vs i.current{box-shadow:0 0 0 2px #fcad12,0 0 0 3px #463930}
.dou-board{position:relative;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));border:3px solid #7c5a38;background:#c9c495;box-shadow:0 3px 0 #4c3929;isolation:isolate}
.dou-board:before,.dou-river,.dou-ground{content:"";position:absolute;inset:0;background-image:url('/game-art/dou-terrain.webp');background-size:200% 200%;pointer-events:none}
.dou-board:before{opacity:.36;filter:saturate(.65)}
.dou-river{inset:auto;background-position:100% 0;border-radius:12% / 9%;box-shadow:inset 0 0 0 3px #f9e6a5,inset 0 0 10px 4px #086877,0 0 0 2px #8d723c}
.dou-table .dou-board button.dou-cell{position:relative;display:grid;place-items:center;z-index:1;aspect-ratio:1;border:0;box-shadow:inset 0 0 0 .65px #63532c87;background:transparent;padding:0;min-width:0;min-height:0;border-radius:0;cursor:default;touch-action:manipulation;margin:0;transform:none;opacity:1}
.dou-table .dou-board button.water{box-shadow:inset 0 0 0 .55px #fffad380}
.dou-table .dou-board button:is([data-own=true],[data-legal=true])[aria-disabled=false]{cursor:pointer}
.dou-table .dou-board button.dou-cell:focus-visible{z-index:3;outline:3px solid #17205f;outline-offset:-3px}
.dou-portrait{position:absolute;inset:4% 5% 7%;display:grid;place-items:center;border-radius:50%;background:radial-gradient(ellipse at top,#fffcef 30%,#f5d498);box-shadow:0 2px 0 #372411,0 3px 3px #42301888,inset 0 0 0 2px var(--dou-side),inset 0 0 0 3px #fff7d6;pointer-events:none}
.dou-portrait svg{width:86%;height:86%;transform:translateY(-7%)}
.dou-piece-label{position:absolute;bottom:0;left:50%;transform:translateX(-50%);background:var(--dou-side);color:white;white-space:nowrap;border-radius:8px;border:1px solid #fff7df;padding:0 4px;font:bold clamp(11px,2.8vw,13px)/1.12 system-ui;pointer-events:none;box-shadow:0 1px 1px #342515}
.dou-ground{inset:3%;border-radius:50%;outline:2px dashed var(--dou-side);outline-offset:-2px}
.dou-cell.den .dou-ground{border-radius:40% 40% 6% 6%;outline-style:solid}
.dou-terrain{position:absolute;top:1px;left:1px;padding:1px 2px;background:var(--dou-side);color:white;border-radius:3px;font:bold 10px/1.15 system-ui}
.dou-cell[data-last=true]{background-color:#ffc352a1!important}
.dou-cell[data-last=true]:after{content:'';position:absolute;inset:1px;border:2px solid #fc9b18;pointer-events:none}
.dou-cell[data-selected=true] .dou-portrait{outline:3px solid #ffdf30;transform:translateY(-5%);filter:drop-shadow(0 2px 2px #382b20)}
.dou-table .dou-board .dou-cell[data-selected=true]{z-index:2;background:#6e542a}
.dou-cell[data-legal=true]:after{content:'';position:absolute;inset:33%;border:2px solid #1e4536;border-radius:100%;background:#ffdf39;box-shadow:0 0 0 2px #fff9cf;pointer-events:none}
.dou-cell.has-piece[data-legal=true]:after{inset:2px;background:none;border:3px dashed #ffe949;box-shadow:0 0 0 2px #332027;border-radius:12%}
.dou-rule{margin-top:6px;font:12px/1.5 system-ui;color:var(--txt)}
.dou-rule summary{cursor:pointer;width:fit-content;margin:auto}
.dou-rule p{margin:4px 0}
.dou-jump{position:absolute;inset:0;width:100%;height:100%;z-index:2;pointer-events:none}
.dou-comic .dou-board{border:3px solid #312346;box-shadow:0 3px 0 #312346,0 0 0 2px #ffca68;background:#a2c76e}
.dou-comic .dou-board:before{opacity:.89;filter:none}
.dou-comic .dou-heading{background:repeating-linear-gradient(120deg,#302042 0 8px,#382950 8px 10px);color:#fff0af;border-color:#302042;font-style:italic}
.dou-comic .dou-vs i{border-radius:0;transform:skew(-12deg)}
.dou-comic .dou-portrait{inset:3% 3% 6%;background:#fff4d6 url('/game-art/dou-beastgirls.webp') 0 0/400% 200%;border:2px solid var(--dou-side);border-radius:23% 6% 23% 6%;box-shadow:0 0 0 1px #241839,1px 2px 0 #241839}
.dou-comic .dou-piece-label{font-style:italic;border-radius:1px 1px 7px 1px;transform:skew(-8deg);left:auto;right:2%;border-color:#ffeaba}
.dou-comic .dou-cell[data-legal=true]:not(.has-piece):after{inset:16%;clip-path:polygon(50% 0,64% 35%,100% 50%,64% 65%,50% 100%,36% 65%,0 50%,36% 35%);border:none;background:#fff887;border-radius:0}
.dou-comic .dou-cell[data-legal=true]:not(.has-piece):before{content:'';position:absolute;inset:20%;background:#463062;transform:rotate(45deg);border:2px solid #ffcd32}
.dou-comic .dou-cell[data-selected=true] .dou-portrait{transform:translateY(-6%) rotate(-7deg);outline:3px solid #ffe74a}
.dou-comic .dou-cell[data-selected=true]{background:repeating-conic-gradient(#f84c78 0 10deg,#ffe74a 10deg 20deg)!important}
.dou-comic .dou-river{box-shadow:inset 0 0 0 3px #a6fcff,inset 0 0 10px 4px #0072be,0 0 0 2px #252143}
@media(max-width:540px){.dou-table{width:min(100%,max(274px,calc(74dvh - 180px)))}}
"""

WEB_JS = r"""
Object.assign(GRENDER,{
dou(box,s){
  const names=['鼠','猫','狗','狼','豹','虎','狮','象'], colours=['#bc454b','#256f99'];
  const comic=gameAppearance()==='anime';
  // Flat carved faces at 32px. Ranks and ownership still come from the public piece code.
  function animal(rank){
    const art=document.createElementNS('http://www.w3.org/2000/svg','svg');
    art.setAttribute('viewBox','0 0 64 64');art.setAttribute('aria-hidden','true');
    const fur=['','#bbb6b7','#f6be70','#c88548','#929696','#ffcd66','#f79737','#eeb24a','#9baebb'][rank];
    const ear=['',
      'M26 20A12 12 0 1 1 12 8A12 12 0 0 1 26 20',
      'M12 32 10 6 30 18',
      'M26 16Q7 4 3 33T19 39',
      'M13 34 7 4 30 20',
      'M11 25A9 9 0 1 1 25 16',
      'M12 27A9 9 0 1 1 26 16',
      'M12 27A9 9 0 1 1 26 16',
      'M20 16C-3 -5 -3 54 19 46Z'][rank];
    const detail=['',
      '<circle cx="32" cy="43" r="4" fill="#e67a80"/>',
      '<path d="M5 35l13 2M5 42l13 -2M59 35l-13 2M59 42l-13 -2"/>',
      '<ellipse cx="22" cy="28" rx="8" ry="10" fill="#884721" stroke="none"/>',
      '<path d="M15 23L29 32L32 43L35 32L49 23L44 43L32 50L20 43Z" fill="#fcf1db" stroke="none"/>',
      '<path d="M19 22h1m10 -3h2m10 3h1M15 34h1m31 0h1M16 41h1m29 0h1" stroke-width="5"/>',
      '<path d="M32 15v10M23 17l3 6m15 -6l-3 6M14 30l5 3m31 -3l-5 3M14 38l6 1m30 -1l-6 1" stroke-width="4"/>',
      '<path d="M21 35Q22 28 32 33Q42 28 43 35L40 45L32 47L24 45Z" fill="#fff3c1" stroke="none"/>',
      '<path d="M24 35Q20 40 16 40Q19 48 27 43M40 35Q44 40 48 40Q45 48 37 43" fill="ivory"/><path d="M26 35Q24 57 43 48L41 42Q36 46 37 35" fill="#9baebb"/>'][rank];
    // Static paths only. Never interpolate user strings in SVG markup.
    art.innerHTML='<g stroke="#42291c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="'+fur+'">'+
      (rank===7?'<path fill="#a55326" d="M32 1L41 7L52 6L55 16L62 24L59 34L61 44L51 49L45 57L32 55L19 57L13 49L3 44L5 34L2 24L9 16L12 6L23 7Z"/>':'')+
      '<path d="'+ear+'"/><path transform="translate(64) scale(-1 1)" d="'+ear+'"/>'+
      '<path d="M13 31Q13 13 32 13Q51 13 51 31Q53 44 32 51Q11 44 13 31Z"/>'+
      (rank===8?'':'<ellipse cx="32" cy="40" rx="12" ry="8" fill="#fff1cf" stroke="none"/><path fill="#42291c" d="M28 36h8l-4 4Z"/>')+
      detail+'<path stroke-width="5" d="M23 29v2M41 29v2"/></g>';
    return art;
  }
  const players=s.players||[], seat=players.indexOf(state.uid);
  const sideOf=v=>v>=11?1:0, rankOf=v=>v>=11?v-10:v;
  const room=state.gst&&state.gst.room;
  const renderedUid=state.uid, renderedRoom=state.groom, renderedRound=room&&room.round, renderedToken=state.token, renderedPrivate=state.gpriv;
  const active=()=>state.token===renderedToken&&state.gpriv===renderedPrivate&&state.uid===renderedUid&&state.groom===renderedRoom&&state.gst&&state.gst.room===room&&state.gst.room.round===renderedRound
    &&state.gst.state===s&&state.groom&&room&&room.status==='playing'
    &&(room.players||[]).includes(state.uid)&&!(room.spectators||[]).includes(state.uid)
    &&seat>=0&&s.turn_uid===state.uid&&s.winner_uid==null;
  const key=String(state.groom)+':'+String(room&&room.round)+':dou';
  if(state.douContext!==key){state.gsel=null;state.douContext=key;}
  if(!active())state.gsel=null;
  const root=document.createElement('div');root.className='dou-table'+(comic?' dou-comic':'');box.appendChild(root);
  const heading=document.createElement('div');heading.className='dou-heading';
  const teams=document.createElement('div');teams.className='dou-vs';heading.appendChild(teams);
  players.forEach((u,i)=>{
    const bead=document.createElement('i');bead.style.setProperty('--dou-side',colours[i]);
    if(u===s.turn_uid)bead.className='current';teams.appendChild(bead);
  });
  const info=document.createElement('span');info.className='dou-identity';
  info.textContent=(seat<0?'旁观者 · 只读':(seat===0?'你执红方':'你执蓝方'))+' · '+
    (s.winner_uid!=null?gnick(s.winner_uid)+' 获胜':active()?'轮到你':'等待 '+gnick(s.turn_uid));
  heading.appendChild(info);root.appendChild(heading);
  const layout=document.createElement('div');layout.className='dou-layout';root.appendChild(layout);
  const wrap=document.createElement('div');wrap.className='dou-board-wrap';layout.appendChild(wrap);
  const grid=document.createElement('div');grid.className='dou-board';grid.setAttribute('role','group');grid.setAttribute('aria-label','斗兽棋七列九行棋盘');wrap.appendChild(grid);
  const rivers=[];let previous=new Map();
  for(let y=0;y<9;y++){
    const current=new Map();let x=0;
    while(x<7){if(!(s.water&&s.water[y]&&s.water[y][x])){x++;continue;}
      const start=x;while(x<7&&s.water[y][x])x++;const key=start+','+(x-start);
      let r=previous.get(key);if(r)r.h++;else{r={x:start,y,w:x-start,h:1};rivers.push(r);}current.set(key,r);}
    previous=current;
  }
  for(const r of rivers){const river=document.createElement('span');river.className='dou-river';
    river.style.cssText='left:'+r.x/7*100+'%;top:'+r.y/9*100+'%;width:'+r.w/7*100+'%;height:'+r.h/9*100+'%';grid.appendChild(river);}
  const dens=new Map(Object.entries(s.dens||{'0':[3,0],'1':[3,8]}).map(([side,pos])=>[pos.join(','),+side]));
  const traps=new Map();for(const [side,squares] of Object.entries(s.traps||{}))for(const pos of squares)traps.set(pos.join(','),+side);
  const sel=state.gsel, legal=sel?gLegalTos(sel[0],sel[1]):[];
  if(sel){
    for(const [x,y] of legal){
      const [fx,fy]=sel;
      if(Math.abs(x-fx)+Math.abs(y-fy)<=1)continue;
      const ns='http://www.w3.org/2000/svg',arc=document.createElementNS(ns,'svg');
      arc.setAttribute('viewBox','0 0 700 900');arc.setAttribute('class','dou-jump');
      arc.setAttribute('aria-hidden','true');
      const dx=Math.sign(x-fx),dy=Math.sign(y-fy);
      for(const [stroke,width] of [['#393246',14],['#ffe14a',8]]){
        const path=document.createElementNS(ns,'path');
        path.setAttribute('d','M'+(100*fx+50+dx*48)+' '+(100*fy+50+dy*48)+
          ' Q'+(50*(fx+x+1)-dy*75)+' '+(50*(fy+y+1)-dx*75)+' '+(100*x+50-dx*44)+' '+(100*y+50-dy*44));
        path.setAttribute('fill','none');path.setAttribute('stroke',stroke);path.setAttribute('stroke-width',width);
        path.setAttribute('stroke-dasharray','16 10');arc.appendChild(path);
      }
      grid.appendChild(arc);
    }
  }
  const buttons=[];
  for(let y=0;y<9;y++)for(let x=0;x<7;x++){
    const pos=x+','+y, code=s.board[y][x], rank=rankOf(code), side=sideOf(code), water=!!(s.water&&s.water[y]&&s.water[y][x]);
    const den=dens.get(pos), trap=traps.get(pos), terrainSide=den!=null?den:trap;
    const b=document.createElement('button');b.type='button';b.className='dou-cell'+(water?' water':'')+(trap!=null?' trap':'')+(den!=null?' den':'')+(code?' has-piece':'');
    b.dataset.own=!!code&&side===seat;b.dataset.x=x;b.dataset.y=y;b.style.setProperty('--dou-side',colours[terrainSide==null?side:terrainSide]);
    b.dataset.selected=!!(sel&&sel[0]===x&&sel[1]===y);b.dataset.legal=legal.some(p=>p[0]===x&&p[1]===y);
    b.dataset.last=!!(s.last_move&&s.last_move[1][0]===x&&s.last_move[1][1]===y);
    const terrain=den!=null?'营':trap!=null?'陷':'';
    const strength=trap!=null&&trap!==side?0:rank;
    const label=String.fromCharCode(65+x)+(y+1)+' '+(code?((side===0?'红方':'蓝方')+' '+names[rank-1]+' 等级'+strength+(water?' 河流':'')):water?'河流':'空地')+(terrain?' '+(terrainSide===0?'红方':'蓝方')+terrain:'');
    b.setAttribute('aria-label',label);b.title=label;b.setAttribute('aria-disabled',String(!active()));
    if(den!=null||trap!=null){const ground=document.createElement('span');ground.className='dou-ground';
      const tile=den!=null?3:2;ground.style.backgroundPosition=(tile%2*100)+'% '+(Math.floor(tile/2)*100)+'%';b.appendChild(ground);}
    if(code){
      const art=document.createElement('span');art.className='dou-portrait';art.style.setProperty('--dou-side',colours[side]);
      if(!comic)art.appendChild(animal(rank));
      else art.style.backgroundPosition=(((rank-1)%4)/3*100)+'% '+(Math.floor((rank-1)/4)*100)+'%';
      b.appendChild(art);
      const caption=document.createElement('span');caption.className='dou-piece-label';caption.style.setProperty('--dou-side',colours[side]);caption.textContent=names[rank-1]+' '+strength;b.appendChild(caption);
    }
    if(terrain){const t=document.createElement('span');t.className='dou-terrain';t.textContent=terrain;b.appendChild(t);}
    function redraw(){
      const focused=document.activeElement===b;
      renderGamePanel();
      if(focused)box.querySelector('.dou-cell[data-x="'+x+'"][data-y="'+y+'"]')?.focus({preventScroll:true});
    }
    b.onclick=()=>{
      if(!b.isConnected||!active())return;
      if(code&&side===seat){state.gsel=sel&&sel[0]===x&&sel[1]===y?null:[x,y];redraw();return;}
      if(!sel)return;
      if(!gLegalTos(sel[0],sel[1]).some(p=>p[0]===x&&p[1]===y))return;
      const action={fx:sel[0],fy:sel[1],tx:x,ty:y};state.gsel=null;
      gameAPI('action',{room_id:state.groom,action});
    };
    b.onkeydown=e=>{const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
      if(e.key==='Escape'&&b.isConnected&&active()){state.gsel=null;redraw();return;}
      if(!delta)return;const nx=x+delta[0],ny=y+delta[1];if(nx>=0&&nx<7&&ny>=0&&ny<9){e.preventDefault();buttons[ny*7+nx].focus();}};
    grid.appendChild(b);buttons.push(b);
  }
  const rules=document.createElement('details');rules.className='dou-rule';
  const summary=document.createElement('summary');summary.textContent='行棋规则';rules.appendChild(summary);
  const ruleText=document.createElement('p');ruleText.textContent=(s.rules_variant||'双河 / 狮虎横纵跳河 / 同级可吃')+'。仅鼠入河，鼠能吃象，象不能吃鼠，水陆不能互吃。河中有鼠挡路不能跳。敌兽在我方陷阱内等级归零，离开后恢复。红营 D1、蓝营 D9，占敌营获胜。';rules.appendChild(ruleText);root.appendChild(rules);
}
});
"""
