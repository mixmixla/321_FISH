"""Self-contained web presentation for 国际象棋. Import to register the renderer."""
from boardgames.registry import GamePackage, register

register(GamePackage(
    name="chess", label="国际象棋", rules="games_pkg.chess:ChessGame",
    web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS",
))

WEB_JS = r"""
// Public SSE arrives before private legal moves. A previous turn's legal list may still be in state.
const icFrames=new WeakMap();
Object.assign(GRENDER,{
 chess(box,s){
  const room=state.gst.room,round=room.round,id=state.groom,uid=state.uid,token=state.token,priv=state.gpriv;
  const seat=s.players.indexOf(uid),anime=gameAppearance()==='anime',cols=8,rows=8;
  const make=(tag,cls,parent,text)=>{
    const el=document.createElement(tag);
    el.className='ic-'+cls;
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
  if(anime)root.classList.add('ic-anime');
  if(priv && Array.isArray(priv.legal) && !icFrames.has(priv))icFrames.set(priv,s);
  const active=()=>icFrames.get(priv)===s && root.isConnected && state.gst?.state===s && state.gst.room===room && state.gpriv===priv &&
    state.uid===uid && state.token===token && state.groom===id && id===room.room_id && room.round===round &&
    room.status==='playing' && seat>=0 && room.players.includes(uid) && !room.spectators?.includes(uid) &&
    uid===s.turn_uid && s.winner_uid==null && !s.common?.ended;
  root.dataset.ready=String(active());
  const side=code=>code>10?1:0, names=['','王','后','车','象','马','兵','','','','','王','后','车','象','马','兵'], sides=['白','黑'];
  const status=make('div','status',root);
  status.setAttribute('role','status');
  const result=s.winner_uid!=null?gnick(s.winner_uid)+' 胜':room.status==='ended'?'已结束':
    (seat<0?'观战 · ':'')+(s.turn_uid===uid?'轮到你':gnick(s.turn_uid)+' 行棋')+(s.check?' · 将军':'');
  make('span','turn',status,result);
  if(seat>=0)make('span','seat',status,sides[seat]+'方').dataset.side=seat;
  const board=make('div','board',root);
  board.setAttribute('role','group');
  board.setAttribute('aria-label','国际象棋，方向键移动，回车选子或落子，Esc 取消');
  // King, queen, rook, bishop, knight, pawn. Use paths so font substitution cannot swap sides.
  const bodies=anime?[
    '',
    'M24 9H39V3H49V9H62V19H49V27L66 19L60 43L52 49L60 68H28L36 49L28 43L22 19L39 27V19H24Z',
    'M13 21L32 35L44 6L56 35L75 21L63 47L55 51L63 68H25L33 51L25 47Z',
    'M17 11H29V24L38 19V8H50V19L59 24V11H71L68 37L58 42L64 68H24L30 42L20 37Z',
    'M44 4L57 18L43 33L60 22L64 33L54 45L66 68H22L34 45L24 33L28 22Z',
    'M16 69L35 47L22 51L10 40L27 24L22 9L40 17L46 5L55 20L72 24L64 34L77 42L65 45L69 68Z',
    'M26 67L37 51A14 14 0 1 1 51 51L62 67Z'
  ]:[
    '',
    'M39 3H49V11H58V19H49V26Q76 12 70 35L56 50Q55 60 64 69H24Q33 60 32 50L18 35Q12 12 39 26V19H30V11H39Z',
    'M13 21L31 37L29 14L44 35L59 14L57 37L75 21L61 48Q56 58 65 69H23Q32 58 27 48Z',
    'M18 10H30V21H38V10H50V21H58V10H70V32L58 40L61 63L67 69H21L27 63L30 40L18 32Z',
    'M44 10Q10 34 36 49Q34 62 20 69H68Q54 62 52 49Q78 34 44 10Z',
    'M17 69Q21 57 40 40L29 44L21 51L11 44L16 33L29 19L27 7L42 14L51 6L53 17Q74 25 69 69Z',
    'M27 69Q37 56 37 47A16 16 0 1 1 51 47Q51 56 61 69Z'
  ];
  function piece(b,code,team){
    const kind=code%10;
    const icon=draw(b,'svg',{class:'ic-piece',viewBox:'0 0 88 88','aria-hidden':true});
    const fill=anime?(team?'#352058':'#fff4d5'):(team?'#25313a':'#fff7e0');
    const ink=team?(anime?'#ffc878':'#fce2b6'):(anime?'#342055':'#27221c');
    const edge=anime?(team?'#ff62ac':'#29cfe9'):ink;
    const base=draw(icon,'g',{stroke:ink,'stroke-width':3.3,fill,'stroke-linecap':'round','stroke-linejoin':'round'});
    if(anime&&kind!==6){
      // Separate teams by feathered and bat-wing silhouettes, even on a monochrome board.
      for(const flip of [false,true]){
        draw(base,'path',{transform:flip?'translate(88 0) scale(-1 1)':'',
          d:team?'M35 64L14 58L10 64L5 39L25 46Z':'M36 65Q5 61 6 35L30 47L13 45L31 58Z',
          fill:team?'#922657':'#86ebff','stroke-width':2.7});
      }
    }
    draw(base,'path',{d:bodies[kind]});
    const trim=d=>draw(base,'path',{d,stroke:edge,fill:'none','stroke-width':3.6});
    if(kind===1)trim('M29 36L44 45L59 36M44 30V44M33 51H55');
    if(kind===2){
      for(const [cx,cy] of (anime?[[13,20],[44,7],[75,20]]:[[13,20],[29,13],[59,13],[75,20]])){
        draw(base,'circle',{cx,cy,r:4,fill:anime?edge:fill});
      }
      trim('M29 46Q44 50 59 46M33 54H55');
    }
    if(kind===3)trim('M23 32H65M31 41H57M29 61H59');
    if(kind===4){
      if(!anime)draw(base,'circle',{cx:44,cy:9,r:5});
      trim(anime?'M32 43H56M31 54H57':'M55 21L41 35M34 43H54M31 55H57');
    }
    if(kind===5){
      draw(base,'circle',{cx:34,cy:28,r:3,stroke:'none',fill:ink});
      trim(anime?'M49 24L59 34L49 42L60 51L47 61':'M47 24Q67 35 56 60');
    }
    if(kind===6)trim('M35 49H53');
    if(anime){
      const y=kind===6?38:kind===5?53:kind===4?57:55;
      draw(base,'path',{d:'M0 -9L6 0L0 9L-6 0Z',transform:'translate('+(kind===5?37:44)+' '+y+')',
        fill:edge,stroke:team?'#ffefa4':'#311859','stroke-width':2});
    }
    draw(base,'path',{d:anime?'M23 66H65L74 74L65 80H23L14 74Z':'M23 68H65Q72 69 72 79H16Q16 69 23 68Z'});
    if(anime)trim('M26 73H62');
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
      const capture=legal&&(!!code||(s.board[selected.y][selected.x]%10===6&&selected.x!==x));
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
    Object.assign(b.dataset,{x,y,code,side:team,dark:(x+y)%2===1,last:from?'from':to?'to':''});
    const check=!!s.check&&code%10===1&&s.players[team]===s.turn_uid;
    if(check)b.classList.add('ic-check');
    const coord=String.fromCharCode(97+x)+(8-y);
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
#gmain:has(.ic-table){max-height:calc(90dvh - 98px)}
#gmain:has(.ic-table)~#glog,#gmain[inert] .ic-table+.gsec{display:none!important}
.ic-table{width:min(100%,590px,max(300px,calc(90dvh - 188px)));margin:auto;container-type:inline-size}
.ic-status{display:flex;justify-content:space-between;align-items:center;padding:4px 10px 5px;gap:8px;color:#f9e9c8;background:#4a332a;font:600 13px/1.45 system-ui;border-radius:9px 9px 0 0}
.ic-turn{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.ic-seat{display:flex;align-items:center;gap:5px;flex:none}
.ic-seat:before{content:'';height:12px;width:12px;border-radius:50%;border:1px solid #ffeda1;background:#fff4d9}
.ic-seat[data-side="1"]:before{background:#20222c}
.ic-board{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));position:relative;isolation:isolate;border:4px solid #613d26;box-shadow:0 3px 0 #311f15,inset 0 0 0 2px #f5d999}
#gmain .ic-board button.ic-cell{position:relative;display:grid;place-items:center;aspect-ratio:1;padding:0;border:none;min-width:0;min-height:0;box-shadow:none;border-radius:0;cursor:default;margin:0;touch-action:manipulation;-webkit-tap-highlight-color:transparent;opacity:1;transform:none;background:transparent;isolation:isolate}
#gmain .ic-board button[aria-disabled=false]{cursor:pointer}
#gmain .ic-board button:focus-visible{outline:3px solid #00b3c5;outline-offset:-3px;z-index:3}
.ic-cell:before,.ic-cell:after{position:absolute;content:'';pointer-events:none}
.ic-cell[data-last=to]:before{inset:2%;background:#ffcd3e99;box-shadow:inset 0 0 0 2px #94631c}
.ic-cell[data-last=from]:before{inset:27%;background:#f8df95;border:3px solid #945626;border-radius:100%;opacity:.8}
.ic-board .ic-cell[aria-pressed=true]:before{inset:0;background:#ffcf4b;box-shadow:inset 0 0 0 3px #075d60}
.ic-board .ic-cell[data-legal=true]:after{inset:32%;border-radius:50%;background:#075d60;border:2px solid #ffffdc;box-shadow:0 1px 2px #332613a6}
.ic-board .ic-cell[data-capture=true]:after{inset:1px;border:3px dashed #00f5cf;background:none;box-shadow:0 0 0 1px #004a45,inset 0 0 0 1px #004a45}
.ic-anime .ic-status{background:linear-gradient(110deg,#262042,#453265);color:#ffefbf;border-radius:0}
.ic-anime .ic-seat:before{border-radius:1px;transform:rotate(45deg)}
.ic-anime .ic-board{border-color:#30214d;box-shadow:0 3px 0 #20172f}
.ic-anime .ic-board .ic-cell[data-legal=true]:not([data-capture=true]):after{inset:22%;transform:rotate(45deg);border-radius:2px;border:2px solid #372352;background:radial-gradient(#fffde1 0 24%,#ffcc38 26% 52%,#e37842 54%);box-shadow:0 0 0 2px #fff5ac}
.ic-anime .ic-board .ic-cell[data-capture=true]:after{border-radius:4px;border:3px solid #fff253;box-shadow:0 0 0 1px #581c4e,inset 0 0 0 1px #581c4e;clip-path:polygon(0 0,28% 0,28% 15%,72% 15%,72% 0,100% 0,100% 28%,85% 28%,85% 72%,100% 72%,100% 100%,72% 100%,72% 85%,28% 85%,28% 100%,0 100%,0 72%,15% 72%,15% 28%,0 28%)}
.ic-anime .ic-board .ic-cell[aria-pressed=true]:before{background:repeating-conic-gradient(#ffc037 0 12deg,#fff6ad 12deg 24deg);box-shadow:inset 0 0 0 2px #ffc440}
.ic-board{background:#efe0c1;border-color:#593e31}
#gmain .ic-board button.ic-cell{background:linear-gradient(120deg,#f7e8c9,#ebd5aa)}
#gmain .ic-table .ic-board button.ic-cell[data-dark=true]{background:var(--ic-dark,linear-gradient(130deg,#976447,#88583a))}
.ic-piece{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;filter:drop-shadow(0 1px 1px #4531198a)}
.ic-board .ic-cell[aria-pressed=true] .ic-piece{transform:translateY(-4%);filter:drop-shadow(0 3px 1px #43271999)}
.ic-anime .ic-board{--ic-dark:linear-gradient(145deg,#372453 15%,#513773 15% 48%,#412c69 48% 74%,#35215d 74%);outline:1px solid #d9b676;outline-offset:-3px}
#gmain .ic-anime .ic-board button.ic-cell{background:linear-gradient(35deg,#97c6e4 20%,#b3e1f5 20% 61%,#95c3e6 61%);box-shadow:inset 0 0 0 1px #2e1c5236}
.ic-anime .ic-piece{filter:drop-shadow(0 2px 0 #281646)}
.ic-anime .ic-cell[data-last=to]:before{background:#ce77ad;border:2px solid #ffeda5}
.ic-anime .ic-cell[data-last=from]:before{background:#ffc658;border-color:#ffefab}
.ic-anime .ic-seat[data-side="1"]:before{background:#5c155c}
.ic-anime .ic-cell[data-code="6"] .ic-piece,.ic-anime .ic-cell[data-code="16"] .ic-piece{inset:8% 4% 0;width:92%;height:92%}
"""
