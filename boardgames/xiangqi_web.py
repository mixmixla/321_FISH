"""Self-contained web presentation for 中国象棋. Import to register the renderer."""
from boardgames.registry import GamePackage, register

register(GamePackage(
    name="xiangqi", label="中国象棋", rules="games_pkg.xiangqi:XiangQiGame",
    web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS",
))

WEB_JS = r"""
// Public SSE arrives before private legal moves. A previous turn's legal list may still be in state.
const xqFrames=new WeakMap();
Object.assign(GRENDER,{
 xiangqi(box,s){
  const room=state.gst.room,round=room.round,id=state.groom,uid=state.uid,token=state.token,priv=state.gpriv;
  const seat=s.players.indexOf(uid),anime=gameAppearance()==='anime',cols=9,rows=10;
  const make=(tag,cls,parent,text)=>{
    const el=document.createElement(tag);
    el.className='xq-'+cls;
    if(text!=null)el.textContent=text;
    parent.appendChild(el);
    return el;
  };
  const draw=(parent,tag,attrs)=>{
    const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);
    parent.appendChild(el);
    return el;
  };
  const root=make('section','table',box);
  if(anime)root.classList.add('xq-anime');
  if(priv && Array.isArray(priv.legal) && !xqFrames.has(priv))xqFrames.set(priv,s);
  const active=()=>xqFrames.get(priv)===s && root.isConnected && state.gst?.state===s && state.gst.room===room && state.gpriv===priv &&
    state.uid===uid && state.token===token && state.groom===id && id===room.room_id && room.round===round &&
    room.status==='playing' && seat>=0 && room.players.includes(uid) && !room.spectators?.includes(uid) &&
    uid===s.turn_uid && s.winner_uid==null && !s.common?.ended;
  root.dataset.ready=String(active());
  const side=code=>code>10?1:0, names=['','帅','仕','相','马','车','炮','兵','','','','将','士','象','马','车','炮','卒'], sides=['红','黑'];
  const status=make('div','status',root);
  status.setAttribute('role','status');
  const result=s.winner_uid!=null?gnick(s.winner_uid)+' 胜':room.status==='ended'?'已结束':
    (seat<0?'观战 · ':'')+(s.turn_uid===uid?'轮到你':gnick(s.turn_uid)+' 行棋')+(s.check?' · 将军':'');
  make('span','turn',status,result);
  if(seat>=0)make('span','seat',status,sides[seat]+'方').dataset.side=seat;
  const board=make('div','board',root);
  board.setAttribute('role','group');
  board.setAttribute('aria-label','中国象棋，方向键移动，回车选子或落子，Esc 取消');
  const paper=draw(board,'svg',{viewBox:'0 0 900 1000',class:'xq-map','aria-hidden':true});
  const ink=anime?'#f4c993':'#78502c';
  const line=(d,stroke=ink,width=3)=>draw(paper,'path',{d,stroke,fill:'none','stroke-width':width});
  // Ranks 4 and 5 frame the river. Files only cross it at the edges.
  for(let i=0;i<10;i++)line('M50 '+(50+100*i)+'h800');
  for(let i=0;i<9;i++)line('M'+(50+100*i)+' 50'+(i%8?'v400m0 100v400':'v900'));
  for(const y of [50,750]){
    line('M350 '+y+'l200 200m-200 0l200 -200');
    if(anime){
      const crest=draw(paper,'g',{transform:'translate(450 '+(y+100)+')'});
      draw(crest,'path',{d:'M0 -73L17 -16L63 0L17 16L0 73L-17 16L-63 0L-17 -16Z',fill:'#f6c98e',opacity:.6});
      draw(crest,'circle',{r:26,stroke:ink,fill:'#483061','stroke-width':4});
      draw(crest,'path',{d:'M0 -16L10 0L0 16L-10 0Z',fill:'#ffe9b3'});
    }
  }
  for(const y of [2,3,6,7])for(const x of (y===2||y===7?[1,7]:[0,2,4,6,8])){
    for(const dx of [-1,1])for(const dy of [-1,1]){
      if(x+dx<0||x+dx>8)continue;
      line('M'+(50+x*100+dx*24)+' '+(50+y*100+dy*8)+'h'+(-dx*16)+'v'+(dy*16),ink,4);
    }
  }
  const water=draw(paper,'g',{transform:'translate(52 452)'});
  draw(water,'rect',{width:796,height:96,fill:anime?'#242348':'#e4bd81',opacity:anime?1:.5});
  if(anime){
    draw(water,'circle',{cx:394,cy:39,r:32,fill:'#ffdf8d'});
    draw(water,'circle',{cx:408,cy:30,r:30,fill:'#242348'});
    for(let i=0;i<21;i++){
      const x=(i*97)%790,y=12+(i*17)%43;
      draw(water,'path',{d:'M'+x+' '+y+'l3 7 7 3-7 3-3 7-3 -7-7 -3 7 -3Z',fill:'#fff9c8',opacity:i%2 ? .8 : .45});
    }
  }
  draw(water,'path',{d:'M0 74L50 34L78 51L145 23L212 77L284 57L330 17L390 81L480 25L509 52L557 23L615 70L673 52L747 14L796 54V96H0Z',
    fill:anime?'#644c93':'#987343',opacity:anime ? .9 : .3});
  draw(water,'path',{d:'M0 55L37 70L66 63L132 90L244 73L305 89L356 66L421 81L492 52L604 90L676 74L726 84L796 40V96H0Z',
    fill:anime?'#427491':'#7d5838',opacity:anime?1:.25});
  for(const [i,label] of ['楚 河','汉 界'].entries()){
    const t=draw(water,'text',{x:198+i*400,y:68,'text-anchor':'middle',fill:anime?'#fff4c8':'#67432e',
      'font-family':'KaiTi,STKaiti,serif','font-size':58,'font-weight':800,'letter-spacing':13,
      stroke:anime?'#35224e':'#edcb96','stroke-width':7,'paint-order':'stroke'});
    t.textContent=label;
  }
  function piece(b,code){
    const disc=make('span','piece',b);
    disc.setAttribute('aria-hidden','true');
    make('span','glyph',disc,names[code]);
  }
  const cells=[];
  let selected=null,busy=false;
  const matches=(pos,x,y)=>pos?.[0]===x&&pos[1]===y;
  function choose(square){
    selected=square;
    const targets=selected?gLegalTos(selected.x,selected.y):[];
    for(const c of cells){
      const {b,x,y,code}=c;
      const legal=targets.some(t=>matches(t,x,y));
      const capture=legal&&(!!code);
      b.dataset.legal=legal;
      b.dataset.capture=capture;
      b.setAttribute('aria-pressed',String(c===selected));
      b.setAttribute('aria-disabled',String(!active()||!(c.own||legal)));
      b.setAttribute('aria-label',c.label+(capture?'，可吃':legal?'，可走':''));
    }
  }
  function move(c){
    if(!active()||busy)return;
    if(c.own){choose(selected===c?null:c);return;}
    if(!selected)return;
    const {x:fx,y:fy}=selected;
    if(!gLegalTos(fx,fy).some(t=>matches(t,c.x,c.y)))return;
    busy=true;
    choose(null);
    const done=()=>{busy=false};
    gameAPI('action',{room_id:id,action:{fx,fy,tx:c.x,ty:c.y}}).then(done,done);
  }
  function focus(c){
    c.b.focus();
  }
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
    const code=s.board[y][x],team=side(code),own=!!code&&team===seat;
    const b=make('button','cell',board);
    b.type='button';
    b.tabIndex=-1;
    const from=matches(s.last_move?.[0],x,y),to=matches(s.last_move?.[1],x,y);
    Object.assign(b.dataset,{x,y,code,side:team,last:from?'from':to?'to':''});
    const check=!!s.check&&code%10===1&&s.players[team]===s.turn_uid;
    if(check)b.classList.add('xq-check');
    const coord=String.fromCharCode(65+x)+(9-y);
    const label=coord+' '+(code?sides[team]+names[code]:'空位')+
      (check?'，被将军':'')+(from?'，上步起点':to?'，上步落点':'');
    if(code)piece(b,code,team);
    const c={x,y,b,code,own,label};
    cells.push(c);
    b.onclick=()=>move(c);
    b.onfocus=()=>{for(const tile of cells)tile.b.tabIndex=tile===c?0:-1};
    b.onkeydown=e=>{
      if(e.key==='Escape'&&selected){e.preventDefault();choose(null);return;}
      const step={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
      if(!step)return;
      e.preventDefault();
      const nx=x+step[0],ny=y+step[1];
      if(nx>=0&&ny>=0&&nx<cols&&ny<rows)focus(cells[ny*cols+nx]);
    };
  }
  choose(null);
  (cells.find(c=>active()&&c.own&&gLegalTos(c.x,c.y).length)||cells[0]).b.tabIndex=0;
 }
});
"""

WEB_CSS = r"""
#gmain:has(.xq-table){max-height:calc(90dvh - 98px)}
#gmain:has(.xq-table)~#glog,#gmain[inert] .xq-table+.gsec{display:none!important}
.xq-table{width:min(100%,570px,max(310px,calc(81dvh - 167px)));margin:auto;container-type:inline-size}
.xq-status{display:flex;justify-content:space-between;align-items:center;padding:4px 10px 5px;gap:8px;color:#f9e9c8;background:#4a332a;font:600 13px/1.45 system-ui;border-radius:9px 9px 0 0}
.xq-turn{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.xq-seat{display:flex;align-items:center;gap:5px;flex:none}
.xq-seat:before{content:'';height:12px;width:12px;border-radius:50%;border:1px solid #ffeda1;background:#bc3133}
.xq-seat[data-side="1"]:before{background:#20222c}
.xq-board{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));position:relative;isolation:isolate;border:4px solid #613d26;box-shadow:0 3px 0 #311f15,inset 0 0 0 2px #f5d999}
#gmain .xq-board button.xq-cell{position:relative;display:grid;place-items:center;aspect-ratio:1;padding:0;border:none;min-width:0;min-height:0;box-shadow:none;border-radius:0;cursor:default;margin:0;touch-action:manipulation;-webkit-tap-highlight-color:transparent;opacity:1;transform:none;background:transparent;isolation:isolate}
#gmain .xq-board button[aria-disabled=false]{cursor:pointer}
#gmain .xq-board button:focus-visible{outline:3px solid #00b3c5;outline-offset:-3px;z-index:3}
.xq-cell:before,.xq-cell:after{position:absolute;content:'';pointer-events:none}
.xq-cell[data-last=to]:before{inset:2%;background:#ffcd3e99;box-shadow:inset 0 0 0 2px #94631c}
.xq-cell[data-last=from]:before{inset:27%;background:#f8df95;border:3px solid #945626;border-radius:100%;opacity:.8}
.xq-board .xq-cell[aria-pressed=true]:before{inset:0;background:#ffcf4b;box-shadow:inset 0 0 0 3px #075d60}
.xq-board .xq-cell[data-legal=true]:after{inset:32%;border-radius:50%;background:#075d60;border:2px solid #ffffdc;box-shadow:0 1px 2px #332613a6}
.xq-board .xq-cell[data-capture=true]:after{inset:1px;border:3px dashed #00f5cf;background:none;box-shadow:0 0 0 1px #004a45,inset 0 0 0 1px #004a45}
.xq-anime .xq-status{background:linear-gradient(110deg,#262042,#453265);color:#ffefbf;border-radius:0}
.xq-anime .xq-seat:before{border-radius:1px;transform:rotate(45deg)}
.xq-anime .xq-board{border-color:#30214d;box-shadow:0 3px 0 #20172f}
.xq-anime .xq-board .xq-cell[data-legal=true]:not([data-capture=true]):after{inset:22%;transform:rotate(45deg);border-radius:2px;border:2px solid #372352;background:radial-gradient(#fffde1 0 24%,#ffcc38 26% 52%,#e37842 54%);box-shadow:0 0 0 2px #fff5ac}
.xq-anime .xq-board .xq-cell[data-capture=true]:after{border-radius:4px;border:3px solid #fff253;box-shadow:0 0 0 1px #581c4e,inset 0 0 0 1px #581c4e;clip-path:polygon(0 0,28% 0,28% 15%,72% 15%,72% 0,100% 0,100% 28%,85% 28%,85% 72%,100% 72%,100% 100%,72% 100%,72% 85%,28% 85%,28% 100%,0 100%,0 72%,15% 72%,15% 28%,0 28%)}
.xq-anime .xq-board .xq-cell[aria-pressed=true]:before{background:repeating-conic-gradient(#ffc037 0 12deg,#fff6ad 12deg 24deg);box-shadow:inset 0 0 0 2px #ffc440}
.xq-board{background:repeating-linear-gradient(3deg,#9f59110d 0 1px,transparent 2px 7px),linear-gradient(113deg,#f4d49c,#e3b678 42%,#fbe3b5 85%,#e1ae66)}
.xq-map{width:100%;height:100%;position:absolute;inset:0;pointer-events:none}
.xq-piece{position:absolute;inset:5% 5% 8%;display:grid;place-items:center;pointer-events:none;border-radius:50%;color:#b82e21;background:radial-gradient(circle at 36% 25%,#fff4d9,#f3cd8f 75%);box-shadow:inset 0 0 0 1px #704119,0 2px 0 #884e20,1px 3px 3px #52311a96}
.xq-cell[data-side="1"] .xq-piece{color:#23231e}
.xq-glyph{display:grid;place-items:center;position:absolute;inset:8%;border-radius:50%;border:1px solid currentColor;font:900 6.15cqw/1 KaiTi,STKaiti,"Noto Serif CJK SC",serif;text-shadow:0 1px #fff3cd}
.xq-cell[aria-pressed=true] .xq-piece{transform:translateY(-5%);filter:drop-shadow(0 2px 2px #42362580)}
.xq-cell.xq-check .xq-piece{outline:3px solid #fe3c26;box-shadow:0 0 10px 4px #ffb220}
.xq-anime .xq-board{background:radial-gradient(ellipse at 0 0,#32768c,transparent 58%),radial-gradient(ellipse at 100% 100%,#b94e7a,transparent 55%),repeating-conic-gradient(from 30deg at 50% 50%,#453164 0deg 6deg,#412e62 6deg 12deg)}
.xq-anime .xq-piece,.xq-anime .xq-cell[data-side="1"] .xq-piece{inset:4%;background:linear-gradient(120deg,#fff8b4,#d9973a 65%,#ffefbb);color:#fff6c8;border-radius:0;box-shadow:none;clip-path:polygon(50% 0,85% 12%,100% 49%,88% 83%,50% 100%,12% 83%,0 49%,15% 12%)}
.xq-anime .xq-piece:before{content:'';position:absolute;inset:7%;clip-path:inherit;background:linear-gradient(150deg,#ff6675,#ae163e 56%,#661138)}
.xq-anime .xq-cell[data-side="1"] .xq-piece:before{background:linear-gradient(145deg,#2787a1,#162859 55%,#121534)}
.xq-anime .xq-glyph{border:0;text-shadow:0 2px #3d1c47;font-family:system-ui;font-size:6cqw;font-weight:900}
.xq-anime .xq-piece:after{content:'';position:absolute;top:1%;width:15%;aspect-ratio:1;background:#ffecb2;transform:rotate(45deg);border:1px solid #9f672f}
.xq-anime .xq-check:before{inset:0;background:#ff584b}
.xq-anime .xq-cell[data-last=to]:before{background:#ffbd4b;border:2px solid #ffefa3}
.xq-anime .xq-cell[data-last=from]:before{background:#ffc658;border-color:#ffefab}
"""
