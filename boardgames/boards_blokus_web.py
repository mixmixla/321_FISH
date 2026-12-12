"""Physical polyomino tray, real 20x20 anchors and seat characters for Blokus."""
WEB_JS = r"""
const BoardsBlokus=(()=>{
 const node=(tag,cls,value)=>{const e=document.createElement(tag);e.className=cls;if(value!=null)e.textContent=value;return e};
 const parse=shape=>(shape||[]).map(v=>v.split(',').map(Number));
 const active=s=>{const r=(state.gst||{}).room||{};return s.winner_uid==null&&s.turn_uid===state.uid&&(s.players||[]).includes(state.uid)&&
   (r.players||s.players||[]).includes(state.uid)&&!(r.spectators||[]).includes(state.uid)&&(!r.status||r.status==='playing')};
 function placement(s,uid,piece,oi,row,col){
  const source=((s.pieces||{})[piece]||[])[oi];if(!source)return {cells:[],ok:false};
  const cells=parse(source).map(([r,c])=>[r+row,c+col]),n=s.size||20,b=s.board;
  if(cells.some(([r,c])=>r<0||r>=n||c<0||c>=n||b[r][c]!=null))return {cells,ok:false,reason:'越界或重叠'};
  if(!((s.placed||{})[uid]))return {cells,reason:'须占角',ok:cells.some(([r,c])=>(r===0||r===n-1)&&(c===0||c===n-1))};
  const own=(r,c)=>r>=0&&r<n&&c>=0&&c<n&&b[r][c]===uid;
  const edge=cells.some(([r,c])=>[[1,0],[-1,0],[0,1],[0,-1]].some(([dr,dc])=>own(r+dr,c+dc)));
  const corner=cells.some(([r,c])=>[[1,1],[1,-1],[-1,1],[-1,-1]].some(([dr,dc])=>own(r+dr,c+dc)));
  return {cells,ok:corner&&!edge,reason:edge?'不可贴边':'须角接'};
 }
 function icon(path){
  const e=node('span','bk-icon');
  e.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'+path+'</svg>';
  return e;
 }
 function button(cls,label,path){
  const b=node('button',cls);
  b.type='button';b.title=label;b.setAttribute('aria-label',label);
  if(path)b.append(icon(path));
  return b;
 }
 function shape(cells){
  const e=node('span','bk-shape'),points=parse(cells);
  const rows=Math.max(...points.map(p=>p[0]))+1,cols=Math.max(...points.map(p=>p[1]))+1;
  const scale=100/Math.max(rows,cols,3);
  for(const [r,c] of points){
   const tile=node('i','bk-gem');
   Object.assign(tile.style,{width:scale+'%',height:scale+'%',left:50+(c-cols/2)*scale+'%',top:50+(r-rows/2)*scale+'%'});
   e.append(tile);
  }
  return e;
 }
 function paint(box,s){
  const room=(state.gst||{}).room||{},token=state.token,key=JSON.stringify([state.groom,room.round,state.uid]);
  if(state.boardsBlokus?.key!==key)state.boardsBlokus={key,piece:null,oi:0};
  const round=room.round,ui=state.boardsBlokus,me=state.uid,players=s.players||[],colors=s.colors||['#e05555','#3f6fe0','#3ba55d','#e8b93c'];
  const bag=s.has_piece?.[me]||[],cat=s.pieces||{},playing=active(s),watching=!players.includes(me),n=s.size||20;
  const current=()=>state.uid===me&&state.token===token&&state.boardsBlokus===ui&&state.groom===room.room_id&&
    state.gst?.room===room&&room.round===round&&state.gst.state===s&&active(s)&&root.isConnected&&box.isConnected;
  const root=node('section','bk-root');
  root.tabIndex=0;root.setAttribute('aria-label','角斗士棋，R 换向，左右键切换落点，勾选确认');
  root.style.setProperty('--chip',colors[players.indexOf(me)]||'#87978c');
  root.classList.toggle('bk-watch',watching);
  box.append(root);
  const seats=node('div','bk-seats');
  root.append(seats);
  players.forEach((u,i)=>{
   const won=u===s.winner_uid,on=u===s.turn_uid&&s.winner_uid==null;
   const seat=node('div','bk-seat'+(on||won?' bk-active':''));
   seat.style.setProperty('--chip',colors[i]);
   const portrait=node('div','bk-portrait');
   portrait.style.backgroundPosition=(i%2?'100%':'0%')+' '+(i<2?'0%':'100%');
   const stats=node('div','bk-stats');
   stats.append(node('b','bk-name',u===me?'你':gnick(u)),node('span','bk-count',s.placed[u]+'格 · 余'+s.has_piece[u].length+'块'));
   const motif=icon('<g stroke-width="1.2"><circle cx="5" cy="16" r="3"/><circle cx="13" cy="19" r="3"/><path d="M7 14L18 2Q19 6 12 12M12 16L8 2Q6 7 11 13"/></g>');
   motif.classList.add('bk-scissors');
   seat.append(portrait,motif,shape(['0,0','1,0','1,1']),stats);
   if(on||won)seat.append(node('strong','bk-mark',won?'胜出':'回合'));
   seats.append(seat);
  });
  const layout=node('div','bk-layout'),frame=node('div','bk-frame'),board=node('div','bk-board');
  root.append(layout);layout.append(frame);frame.append(board);
  const cells=[],tiles=[],last=new Set((s.last_move||[]).map(([r,c])=>r*n+c));
  for(let r=0;r<n;r++)for(let c=0;c<n;c++){
   const u=s.board[r][c],e=button('bk-cell',(r+1)+'行 '+(c+1)+'列'+(u!=null?' · '+gnick(u):''));
   e.dataset.row=r;e.dataset.col=c;e.disabled=!playing;
   if(u!=null){
    e.style.setProperty('--chip',colors[players.indexOf(u)]);
    e.classList.add('bk-occupied','bk-gem');
   }else if((!r||r===n-1)&&(!c||c===n-1))e.classList.add('bk-corner');
   if(last.has(r*n+c))e.classList.add('bk-last');
   e.onclick=()=>{
    if(!current()||!e.isConnected||sending)return;
    // A corner can be part of the polyomino without being its bounding-box origin.
    const corner=(!r||r===n-1)&&(!c||c===n-1);
    const at=corner&&!s.placed[me]?legal.find(k=>
     placement(s,me,ui.piece,ui.oi,Math.floor(k/n),k%n).cells.some(([y,x])=>y===r&&x===c)):null;
    preview(at??r*n+c);
   };
   board.append(e);cells.push(e);
  }
  if(watching){
   seats.prepend(node('span','bk-observer','观战'));
   return;
  }
  if(!bag.includes(ui.piece)){ui.piece=bag.includes('L4')?'L4':bag[0];ui.oi=0;ui.anchor=null}
  if(!playing)ui.anchor=null;
  const tray=node('div','bk-tray'),controls=node('div','bk-controls'),inventory=node('div','bk-inventory');
  layout.append(tray);tray.append(controls,inventory);
  const wheel=button('bk-rotate','换向（R）','<path d="M4 7a10 10 0 0 1 16 0m0-4v4h-4M20 17a10 10 0 0 1-16 0m0 4v-4h4"/>');
  const prev=button('bk-prev','上一个合法落点','<path d="M15 5l-7 7 7 7"/>');
  const next=button('bk-next','下一个合法落点','<path d="M9 5l7 7-7 7"/>');
  const check=button('bk-confirm','确认落子','<path d="M4 12l5 5L20 6" stroke-width="3.5"/>');
  const pass=button('bk-pass','跳过本回合','<path fill="currentColor" stroke="none" d="M2 5l8 7-8 7zM10 5l8 7-8 7z"/><path d="M21 5v14"/>');
  const hint=node('output','bk-status'),index=node('span','bk-index');
  hint.setAttribute('aria-live','polite');
  const help=node('details','bk-help'),summary=node('summary','','?');
  summary.setAttribute('aria-label','角斗士棋玩法');
  help.append(summary,node('p','','选拼块，拨轮换向（含镜像）。点圆标或用左右键切换预放，按 ✓ 落子。首块占任一角，之后同色只接角、不贴边。双箭头跳过，全员连续跳过时铺格最多者胜。'));
  controls.append(wheel,index,prev,next,hint,check,pass,help);
  pass.disabled=!playing;
  let legal=[],marked=[],sending=false;
  async function send(b,action){
   if(!current()||!b.isConnected||b.disabled||sending)return;
   // The other player's SSE update may arrive before ours. Never submit twice from this frame.
   sending=true;
   pass.disabled=check.disabled=true;
   try{
    const result=await gameAPI('action',{room_id:room.room_id,action});
    if(result.ok){
     // HTTP only acknowledges dispatch. Recover a missed frame without replaying the action.
     setTimeout(()=>{if(current())gameAPI('sync',{room_id:room.room_id},true).catch(()=>showStatus('同步失败'))},2000);
     return;
    }
   }catch{if(current())showStatus('提交失败，请重试')}
   if(current()){
    sending=false;pass.disabled=false;check.disabled=!legal.includes(ui.anchor);
   }
  }
  pass.onclick=()=>send(pass,{op:'pass'});
  check.onclick=()=>{
   if(current()&&ui.anchor!=null&&legal.includes(ui.anchor)){
    send(check,{op:'place',piece:ui.piece,oi:ui.oi,x:Math.floor(ui.anchor/n),y:ui.anchor%n});
   }
  };
  function preview(k){
   for(const e of marked)e.classList.remove('bk-preview','bk-blocked','bk-anchor');
   marked=[];ui.anchor=k;
   const ok=legal.includes(k);
   check.disabled=sending||!ok;
   if(k==null){
    hint.removeAttribute('aria-label');
    hint.textContent=s.winner_uid!=null?'已结束':!playing?'等待中':'无落点';
    return;
   }
   const row=Math.floor(k/n),col=k%n,p=placement(s,me,ui.piece,ui.oi,row,col);
   for(const [r,c] of p.cells){
    if(r<0||r>=n||c<0||c>=n)continue;
    const e=cells[r*n+c];marked.push(e);e.classList.add(ok?'bk-preview':'bk-blocked');
   }
   cells[k].classList.add('bk-anchor');marked.push(cells[k]);
   hint.textContent=ok?(legal.indexOf(k)+1)+' / '+legal.length:p.reason;
   hint.setAttribute('aria-label',(row+1)+'行 '+(col+1)+'列 '+(ok?'预放 '+ui.piece:p.reason));
  }
  function cycle(step){
   if(!current()||!legal.length)return;
   const i=legal.indexOf(ui.anchor);
   preview(legal[i<0?0:(i+step+legal.length)%legal.length]);
  }
  prev.onclick=()=>cycle(-1);next.onclick=()=>cycle(1);
  function update(){
   const orientations=cat[ui.piece]||[];
   for(const t of tiles){
    const picked=t.dataset.piece===ui.piece;
    t.classList.toggle('bk-picked',picked);
    t.setAttribute('aria-pressed',String(picked));
   }
   wheel.disabled=!playing||orientations.length<2;
   wheel.querySelector('.bk-shape')?.remove();
   if(orientations.length)wheel.append(shape(orientations[ui.oi]));
   index.textContent=orientations.length?(ui.oi+1)+' / '+orientations.length:'';
   wheel.setAttribute('aria-label','换向（R） '+(ui.piece||'')+' '+index.textContent);
   legal=[];
   for(const [k,e] of cells.entries()){
    const valid=playing&&placement(s,me,ui.piece,ui.oi,Math.floor(k/n),k%n).ok;
    if(valid)legal.push(k);
    e.classList.toggle('bk-legal',valid);e.tabIndex=valid?0:-1;
    e.setAttribute('aria-label',e.title+(valid?' 可预放':''));
   }
   prev.disabled=next.disabled=!legal.length;
   // Keep the preview near the user's previous anchor after turning or choosing another piece.
   const at=ui.anchor??0;
   const distance=k=>Math.abs(Math.floor(k/n)-Math.floor(at/n))+Math.abs(k%n-at%n);
   preview(legal.reduce((best,k)=>best==null||distance(k)<distance(best)?k:best,null));
  }
  function turn(){
   if(!current()||wheel.disabled)return;
   ui.oi=(ui.oi+1)%cat[ui.piece].length;update();
  }
  wheel.onclick=turn;
  root.onkeydown=e=>{
   if(!playing||e.ctrlKey||e.altKey||e.metaKey)return;
   if(e.key.toLowerCase()==='r')turn();
   else if(e.key==='ArrowLeft'||e.key==='ArrowRight')cycle(e.key==='ArrowLeft'?-1:1);
   else return;
   e.preventDefault();
  };
  // Keep each outline in a fixed pocket after use.
  for(const piece of Object.keys(cat).sort((a,b)=>cat[a][0].length-cat[b][0].length)){
   const used=!bag.includes(piece),b=button('bk-tile'+(used?' bk-used':''),(used?'已放置 ':'选择拼块 ')+piece);
   b.dataset.piece=piece;b.disabled=!playing||used;
   b.append(shape(cat[piece][0]));
   b.onclick=()=>{if(current()&&b.isConnected&&!b.disabled){ui.piece=piece;ui.oi=0;update()}};
   inventory.append(b);tiles.push(b);
  }
  update();
 }
 return {paint,placement};
})();
Object.assign(GRENDER,{blokus:BoardsBlokus.paint});
"""
WEB_CSS = r"""
#gpanel .card:has(.bk-root){width:min(886px,96vw,calc(111dvh - 60px));padding:10px}
#gpanel .card.full:has(.bk-root){width:98vw}
#gmain:has(.bk-root){max-height:calc(90dvh - 72px)}
#gmain:has(.bk-root)~#glog,#gmain:has(.bk-root)>.gsec{display:none}
#gmain .bk-root{
 --wood:repeating-linear-gradient(177deg,#f9d08a12 0 1px,transparent 2px 5px,#230f061c 6px 7px,transparent 8px 13px),
 radial-gradient(ellipse 80% 15% at 15% 22%,#4f211930,transparent),linear-gradient(115deg,#61321f,#b87343 36%,#7f4328 63%,#422015);
 --metal:linear-gradient(145deg,#fff4c2,#bd8a42 45%,#efd399 70%,#95632e);
 --ink:#2f251b;--accent:#00695d;--paper:#f7edd6;
 background:var(--wood);border-radius:16px;padding:12px;max-width:min(98%,calc(116dvh - 96px));margin:auto;
 box-shadow:inset 0 1px 1px #fff6cd,inset 0 -4px 5px #260e08;color:var(--ink);font-size:13px;
 font-variant-numeric:tabular-nums;touch-action:manipulation;
}
#gmain .bk-root button,#gmain .bk-help summary{
 display:grid;place-items:center;padding:0;border:none;border-radius:0;box-shadow:none;min-width:0;min-height:0;
 appearance:none;transition:none;background:none;opacity:1;transform:none;color:inherit;cursor:pointer;position:relative;
}
#gmain .bk-root button:disabled{cursor:default}
#gmain .bk-root :focus-visible{outline:3px solid #02a0ee;outline-offset:1px;z-index:3}
#gmain .bk-root .bk-gem{
 background:linear-gradient(150deg,#fff7,transparent 37%,#31140114 78%,#17090842),var(--chip);
 border-radius:16%;box-shadow:inset 1px 1px 1px #fff8,inset -1px -1px 1px #33170580;
}
#gmain .bk-shape{display:block;position:relative;width:40px;height:40px;pointer-events:none;filter:drop-shadow(0 1px 1px #210e0a50)}
#gmain .bk-shape i{position:absolute}
#gmain .bk-seats{display:flex;align-items:stretch;gap:10px;margin-bottom:10px}
#gmain .bk-seat{
 flex:1;min-width:0;position:relative;display:flex;gap:10px;align-items:center;overflow:hidden;
 padding:6px 12px;border:1px solid #c6a577;border-radius:8px;color:var(--paper);
 background:linear-gradient(#251c19,#493129);box-shadow:inset 0 2px 4px #170c06,0 1px #ffedc078;
}
#gmain .bk-seat .bk-shape{width:36px;height:36px;flex-shrink:0;transform:rotate(-12deg)}
#gmain .bk-stats{min-width:0;z-index:1}
#gmain .bk-name{display:block;font-size:15px;text-overflow:ellipsis;white-space:nowrap;overflow:hidden}
#gmain .bk-count{font-size:12px;white-space:nowrap}
#gmain .bk-active{background:linear-gradient(135deg,#155650,#082d2c);outline:2px solid #f7df9d;outline-offset:-2px}
#gmain .bk-mark{margin-left:auto;color:#402810;position:relative;background:var(--metal);border-radius:30px;padding:4px 12px;font-size:12px;flex-shrink:0}
#gmain .bk-layout{display:grid;grid-template-columns:minmax(0,2.18fr) minmax(234px,1fr);gap:14px}
#gmain .bk-watch .bk-layout{display:block;max-width:min(100%,65dvh);margin:auto}
#gmain .bk-observer{align-self:center;color:white}
#gmain .bk-frame{
 align-self:start;position:relative;aspect-ratio:1;padding:2.2%;border-radius:9px;
 background:radial-gradient(circle at 50% 0,#ffd39350,transparent 70%),var(--wood);
 box-shadow:0 2px 4px #271100,inset 0 0 0 1px #381803,inset 0 0 0 3px #d4a966;
}
#gmain .bk-board{
 position:relative;height:100%;display:grid;grid-template-columns:repeat(20,1fr);grid-template-rows:repeat(20,1fr);gap:1px;
 background:#879a8e;box-shadow:0 0 0 2px #64422b,0 0 0 3px #f2c88c;
}
#gmain .bk-root .bk-cell{background:linear-gradient(134deg,#fffdf0,#e1e8d8);box-shadow:inset 1px 1px #fff9,inset -1px -1px #7e775028}
#gmain .bk-board:after{
 content:"";inset:0;position:absolute;pointer-events:none;
 background:linear-gradient(90deg,#2c585539 1px,transparent 1px),linear-gradient(#2c585539 1px,transparent 1px);
 background-size:calc(25% + .25px) calc(25% + .25px);box-shadow:inset 0 1px 6px #31291854;
}
#gmain .bk-root .bk-corner:before{content:'';width:46%;aspect-ratio:1;transform:rotate(45deg);background:var(--metal);border:1px solid #b18a4f}
#gmain .bk-root .bk-cell.bk-occupied{border-radius:13%;background:linear-gradient(145deg,#fff7,transparent 36%,#35110033),var(--chip);box-shadow:inset 2px 2px 1px #fffc,inset -2px -2px 1px #31090466,0 1px 2px #16070170}
#gmain .bk-root .bk-cell.bk-last:before{content:'';position:absolute;inset:24%;border:1px solid #fffefdcc;border-radius:18%}
#gmain .bk-root .bk-cell.bk-preview{
 background:repeating-linear-gradient(135deg,#fffb 0 3px,#fff4 3px 6px),var(--chip);
 box-shadow:inset 0 0 0 2px var(--chip);
}
#gmain .bk-root .bk-cell.bk-blocked{box-shadow:inset 0 0 0 2px #bb2022;background-image:linear-gradient(45deg,transparent 43%,#bb2022 45% 55%,transparent 57%)}
#gmain .bk-legal:after,#gmain .bk-anchor:after{content:'';position:absolute;inset:24%;border-radius:100%;background:var(--accent);box-shadow:0 0 0 1px white,0 1px 3px #0b242480}
#gmain .bk-anchor:after{inset:12%;background:transparent;box-shadow:0 0 0 1px #fff,inset 0 0 0 3px #223544}
#gmain .bk-tray{display:flex;flex-direction:column;gap:10px;min-width:0}
#gmain .bk-controls,#gmain .bk-inventory{
 position:relative;background:linear-gradient(#513423,#30241b);
 box-shadow:inset 0 2px 4px #170902,0 1px 1px #ffc97c;border-radius:10px;display:grid;padding:8px;gap:6px;
}
#gmain .bk-controls{
 grid-template-areas:"wheel prev next ok" "wheel count pass help" "idx count pass help";
 grid-template-columns:1.55fr 1fr 1fr 1fr;grid-template-rows:46px 22px 18px;place-items:center;color:var(--paper);
}
#gmain .bk-icon{display:block;width:25px;height:25px;pointer-events:none}
#gmain .bk-controls button,#gmain .bk-help summary{width:44px;height:44px;border-radius:50%;background:linear-gradient(#fff9dc,#decbac);color:var(--ink);box-shadow:0 2px 1px #190d09,inset 0 0 0 2px #fffa}
#gmain .bk-controls button:disabled{opacity:.5;filter:saturate(.45)}
#gmain .bk-controls .bk-rotate{
 grid-area:wheel;width:72px;height:72px;
 background:radial-gradient(circle,var(--paper) 58%,transparent 60%),repeating-conic-gradient(#574123 0 2deg,transparent 3deg 10deg),var(--metal);
 box-shadow:inset 0 0 0 2px #fae4a5,0 3px 5px #201000;
}
#gmain .bk-rotate .bk-icon{position:absolute;width:84%;height:84%;color:#503a22}
#gmain .bk-rotate svg{stroke-width:1.1}
#gmain .bk-rotate .bk-shape{width:43%;height:43%;filter:none}
#gmain .bk-index{grid-area:idx;font-size:11px}
#gmain .bk-prev{grid-area:prev}#gmain .bk-next{grid-area:next}
#gmain .bk-status{grid-area:count;white-space:nowrap;font-size:11px;font-weight:700}
#gmain .bk-controls .bk-confirm{grid-area:ok;color:#fff;background:linear-gradient(#239379,#005c50)}
#gmain .bk-pass{grid-area:pass}
#gmain .bk-help{grid-area:help}
#gmain .bk-help summary{list-style:none;font:bold 20px Georgia,sans-serif;background:none;color:inherit;box-shadow:inset 0 0 0 1px}
#gmain .bk-help p{position:absolute;top:100%;right:0;width:100%;background:var(--paper);color:var(--ink);border:2px solid;border-radius:8px;line-height:1.7;padding:12px;z-index:5}
#gmain .bk-inventory{flex:1;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(7,1fr)}
#gmain .bk-root .bk-tile{background:linear-gradient(135deg,#e4d3ae,#fbf2dd);border-radius:6px;box-shadow:inset 1px 2px 2px #55250755,0 2px 2px #0e0803;min-height:39px}
#gmain .bk-tile .bk-shape{position:absolute;width:auto;aspect-ratio:1;height:79%;max-width:94%}
#gmain .bk-root .bk-picked{background:#ffe198;box-shadow:0 0 0 2px #ffcc63,inset 0 0 0 2px #8f591e}
#gmain .bk-used .bk-shape{filter:grayscale(1);opacity:.18}
#gmain .bk-root button:not(.bk-cell):enabled:active{transform:translateY(2px)}
#gmain .bk-scissors{display:none}
#gmain .bk-cell.bk-legal:hover:after{outline:2px solid #202b4a;outline-offset:1px}
#gmain .bk-root .bk-cell.bk-preview:before{display:none}
/* Inked panels, washi tape, squared paper and die-cut stickers. */
body[data-game-appearance="anime"] #gmain .bk-root{
 --ink:#261e40;--accent:#7416ad;--paper:#fffcf1;--metal:linear-gradient(115deg,#fff49a,#ffcb43);
 background:radial-gradient(#644fa943 1.2px,transparent 1.4px) 0 0/7px 7px,linear-gradient(120deg,#79e2ed 20%,#b4b8ff 60%,#ff9dbb);
 border:2px solid var(--ink);box-shadow:inset 0 0 0 4px white;border-radius:6px;
 .bk-seat{
  min-height:82px;color:var(--ink);border-radius:2px;border:2px solid;box-shadow:3px 3px var(--ink);
  background:radial-gradient(#fffc 1px,transparent 1.4px) 0 0/6px 6px,linear-gradient(125deg,white 16%,color-mix(in srgb,var(--chip) 43%,white));
 }
 .bk-portrait{
  position:absolute;width:58%;right:0;aspect-ratio:1;background-image:url('/game-art/blokus-artisans.webp');background-size:200% 200%;
  top:48%;transform:translateY(-32%);clip-path:polygon(22% 0,100% 0,100% 100%,0 100%);
 }
 .bk-seat:before{
  content:'✦';font-size:26px;position:absolute;right:45%;bottom:2px;
  color:#fff779;-webkit-text-stroke:1px var(--ink);z-index:1;transform:rotate(15deg);
 }
 .bk-scissors{display:block;position:absolute;left:36%;top:20%;transform:rotate(23deg);width:36px;height:36px;color:var(--ink);filter:drop-shadow(2px 2px 0 #fff)}
 .bk-seat:nth-of-type(even) .bk-scissors{transform:rotate(-20deg)}
 .bk-stats{max-width:24%}
 .bk-active{outline:3px solid #ffdf4b;outline-offset:-5px}
 .bk-mark{position:absolute;bottom:5px;right:5px;border:2px solid var(--ink);border-radius:3px;transform:rotate(-6deg);padding:2px 10px;box-shadow:2px 2px var(--ink)}
 .bk-frame{background:#fff7da;border:2px solid;border-radius:2px;box-shadow:4px 4px var(--ink)}
 .bk-frame:before, .bk-frame:after{
  content:'';width:20%;height:3.3%;position:absolute;left:10%;top:-1.3%;transform:rotate(-3deg);z-index:1;
  background:repeating-linear-gradient(60deg,#ff87aa 0 6px,#ffd8e5 6px 10px);box-shadow:0 1px 1px #30182e66;
 }
 .bk-frame:after{left:70%;top:98%;transform:rotate(3deg);background:repeating-linear-gradient(60deg,#49ccd2 0 6px,#d1fdf4 6px 10px)}
 .bk-board{background:#b8bad7;box-shadow:0 0 0 2px var(--ink)}
 .bk-board:after{box-shadow:none}
 .bk-cell:not(.bk-preview,.bk-blocked,.bk-occupied){background:#fffefa;box-shadow:none}
 .bk-cell.bk-occupied, .bk-gem{
  border-radius:14%;background:linear-gradient(130deg,#fff9 0 19%,transparent 20% 77%,#190d4236 78%),var(--chip);
  box-shadow:inset 0 0 0 1px var(--ink);
 }
 .bk-cell.bk-last:before{inset:17%;background:#fff8a1;border:0;clip-path:polygon(50% 0,62% 35%,100% 50%,62% 65%,50% 100%,38% 65%,0 50%,38% 35%)}
 .bk-tray{color:var(--ink)}
 .bk-controls, .bk-inventory{background:repeating-linear-gradient(0deg,transparent 0 20px,#99b1df50 20px 21px),var(--paper);color:var(--ink);border:2px solid;border-radius:3px;box-shadow:3px 3px var(--ink)}
 .bk-controls button, .bk-help summary{border:2px solid var(--ink);background:#ffde53;box-shadow:2px 2px var(--ink)}
 .bk-controls .bk-confirm{background:#08786e;color:white}
 .bk-controls .bk-pass{background:#ffa0ac}
 .bk-controls .bk-rotate{background:radial-gradient(circle,#fff 57%,transparent 58%),repeating-conic-gradient(var(--ink) 0 2deg,#ffdd4e 2deg 10deg)}
 .bk-tile{background:#fff;border:1px solid;border-radius:4px;box-shadow:1px 2px var(--ink)}
 .bk-picked{transform:rotate(-3deg);background:#ffdf53;box-shadow:2px 3px var(--ink)}
 .bk-picked:after{content:'✦';font-size:17px;position:absolute;color:#fff;right:1px;top:-5px;-webkit-text-stroke:1px var(--ink)}
 .bk-used{box-shadow:none;border:1px dashed #898096;background:transparent}
 .bk-observer{color:var(--ink)}
}
@media(min-width:741px){
 #gmain .bk-seats:has(.bk-seat:nth-of-type(3)) .bk-scissors{display:none}
 #gmain .bk-seats:has(.bk-seat:nth-of-type(3)) .bk-mark{padding:2px 5px}
 body[data-game-appearance="anime"] #gmain .bk-seats:has(.bk-seat:nth-of-type(3)) .bk-seat{padding:4px;gap:4px}
 body[data-game-appearance="anime"] #gmain .bk-seats:has(.bk-seat:nth-of-type(3)) .bk-stats{max-width:43%;font-size:10px}
 body[data-game-appearance="anime"] #gmain .bk-seats:has(.bk-seat:nth-of-type(3)) .bk-shape{display:none}
}
@media (max-width:740px),(max-height:675px){
 #gpanel .card:has(.bk-root){width:min(98vw,530px);padding:6px;max-height:96dvh}
 #gmain:has(.bk-root){max-height:calc(96dvh - 72px)}
 #gmain .bk-root{max-width:490px;padding:8px}
 #gmain .bk-layout{grid-template-columns:1fr;gap:9px}
 #gmain .bk-tray{gap:7px}
 #gmain .bk-controls{grid-template-areas:"wheel prev next ok pass help" "wheel count count ok pass help";grid-template-columns:1.36fr repeat(5,1fr);grid-template-rows:44px 14px;padding:4px;gap:2px}
 #gmain .bk-controls .bk-rotate{width:56px;height:56px}
 #gmain .bk-index{display:none}
 #gmain .bk-inventory{grid-template-columns:repeat(7,minmax(0,1fr));grid-template-rows:repeat(3,1fr);padding:5px;gap:4px}
 #gmain .bk-root .bk-tile{min-height:42px}
 #gmain .bk-seats{gap:5px;margin-bottom:8px}
 #gmain .bk-seat{gap:4px;padding:4px}
 #gmain .bk-seat .bk-shape{width:26px;height:26px}
 #gmain .bk-name{font-size:13px}#gmain .bk-count{font-size:10px}#gmain .bk-mark{padding:2px 6px;font-size:11px}
 body[data-game-appearance="anime"] #gmain .bk-root{
  .bk-seat{min-height:66px;padding:3px}
  .bk-seat .bk-shape,.bk-scissors{display:none}
  .bk-portrait{width:64%;transform:translateY(-41%)}
  .bk-stats{max-width:43%}
  .bk-seat:before{font-size:16px;right:47%}
  .bk-mark{padding:0 4px;bottom:3px;right:3px;font-size:10px}
 }
 #gmain .bk-seats:has(.bk-seat:nth-of-type(3)){display:grid;grid-template-columns:1fr 1fr}
 #gmain .bk-seats:has(.bk-seat:nth-of-type(3)) .bk-seat{min-height:46px}
}
@media(max-width:365px){
 #gmain .bk-controls button:not(.bk-rotate),#gmain .bk-help summary{width:36px;height:36px}
 #gmain .bk-root .bk-tile{min-height:36px}
}
"""
