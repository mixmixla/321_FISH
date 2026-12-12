"""Shared web board for Go and its nine-line practice game."""
from boardgames.registry import GamePackage, register

# One script paints both rooms. Load it only once in the self-contained page.
register(GamePackage(name="go", label="围棋", rules="games_pkg.go:GoGame",
                     web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS"))
register(GamePackage(name="go_solo", label="围棋·单人", rules="games_pkg.go:GoSoloGame"))

WEB_JS = r"""
(()=>{
 const at=(x,y,n)=>'ABCDEFGHJKLMNOPQRST'[x]+(n-y);
 const make=(p,tag,cls,text)=>{
   const e=document.createElement(tag);
   e.className='wei-'+cls;
   if(text!=null)e.textContent=text;
   p.appendChild(e);
   return e;
 };
 function button(p,cls,label){
   const b=make(p,'button',cls);
   b.type='button';b.title=label;b.setAttribute('aria-label',label);
   return b;
 }
 function shape(p,tag,attrs){
   const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
   for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
   p.appendChild(e);return e;
 }
 function icon(parent,path){
   const g=shape(parent,'svg',{viewBox:'0 0 40 40','aria-hidden':true});
   shape(g,'path',{d:path,fill:'none',stroke:'currentColor','stroke-width':3.4,
     'stroke-linecap':'round','stroke-linejoin':'round'});
 }
 function stone(p,color){
   const e=make(p,'span','stone');e.dataset.color=color;
   e.setAttribute('aria-hidden','true');return e;
 }
 function drawLines(grid,n,anime){
   const size=n*100,end=size-50;
   const layer=shape(grid,'svg',{viewBox:'0 0 '+size+' '+size,class:'wei-paper','aria-hidden':true});
   if(anime){
     // The landscape is behind all intersections, with no interactive foreground art.
     const art=shape(layer,'g',{transform:'scale('+(size/1000)+')'});
     shape(art,'circle',{cx:755,cy:210,r:137,fill:'#ffe4a8',opacity:.22});
     shape(art,'circle',{cx:785,cy:190,r:125,fill:'#565397',opacity:.75});
     shape(art,'path',{d:'M0 615L135 490L214 520L350 329L459 478L535 415L656 557L812 432L1000 584V1000H0Z',fill:'#9584cf',opacity:.25});
     shape(art,'path',{d:'M0 700L170 654L290 691L402 578L523 635L688 532L780 573L919 472L1000 520V1000H0Z',fill:'#252557',opacity:.48});
     shape(art,'path',{d:'M0 750Q130 657 313 728T680 760T1000 690V1000H0Z',fill:'#261d53',opacity:.52});
     for(let i=0;i<20;i++){
       const x=(57+i*193)%991,y=27+(67*i)%372;
       shape(art,'path',{d:'M'+x+' '+y+'l2 6 7 3-7 2-2 7-3 -7-6 -2 6 -3Z',fill:'#ffeac1',opacity:.35});
     }
   }
   let d='';
   for(let i=0;i<n;i++){
     const v=i*100+50;
     d+='M50 '+v+'H'+end+'M'+v+' 50V'+end;
   }
   shape(layer,'path',{d,stroke:'currentColor',fill:'none','vector-effect':'non-scaling-stroke','stroke-width':1});
   shape(layer,'rect',{x:50,y:50,width:end-50,height:end-50,stroke:'currentColor',fill:'none',
     'stroke-width':1.6,'vector-effect':'non-scaling-stroke'});
   const k=n===9?2:3,mid=(n-1)/2;
   for(const x of [k,mid,n-1-k])for(const y of [k,mid,n-1-k]){
     if(n===9 && (x===mid)!==(y===mid))continue;
     const g=shape(layer,'g',{transform:'translate('+(x*100+50)+' '+(y*100+50)+')',class:'wei-hoshi'});
     if(anime)shape(g,'path',{d:'M0 -21L8 -8L21 0L8 8L0 21L-8 8L-21 0L-8 -8Z',fill:'#ffdc75'});
     else shape(g,'circle',{r:n===19?14:10,fill:'currentColor'});
   }
 }
 // Remember just one previous public frame for the same mounted round.
 const previous=new WeakMap();
 function paint(box,s){
   const uid=state.uid,id=state.groom,room=state.gst.room,round=room.round,token=state.token;
   const n=s.size,anime=gameAppearance()==='anime',seat=s.players.indexOf(uid);
   const seats=[s.players[0],s.solo?s.ai_uid:s.players[1]];
   const turn=seats.indexOf(s.turn_uid);
   const ended=s.over||s.winner_uid!=null||s.common?.ended||room.status==='ended';
   const root=make(box,'section','table');
   root.classList.toggle('wei-night',anime);
   root.dataset.size=n;
   const live=()=>root.isConnected&&state.uid===uid&&state.token===token&&state.groom===id&&
     state.gst?.room===room&&room.room_id===id&&room.round===round&&state.gst.state===s;
   const active=()=>live()&&!ended&&room.status==='playing'&&uid===s.turn_uid&&seat>=0&&
     room.players.includes(uid)&&!room.spectators?.includes(uid);
   const prior=previous.get(box);
   const old=prior?.id===id&&prior.round===round&&prior.uid===uid?prior.s:null;
   const gain=s.captured.map((v,i)=>old?v-old.captured[i]:0);
   previous.set(box,{id,round,uid,s});
   const header=make(root,'div','head');
   const owner=make(header,'span','owner');
   if(seat>=0)stone(owner,seat+1);
   make(owner,'span','name',seat<0?'观战':seat?'执白':'执黑');
   const status=make(header,'span','status');
   status.setAttribute('role','status');
   const result=s.winner_uid!=null?gnick(s.winner_uid)+' 胜':s.common?.detail||'终局';
   const next=ended?result:uid===s.turn_uid?'轮到你':gnick(s.turn_uid)+' 行棋';
   const passed=!s.last_move&&!ended&&((s.board.some(row=>row.some(Boolean)))||turn===1);
   const title=passed?(turn===1?'黑停着':'白停着')+' · '+next:next;
   status.textContent=title;
   const last=make(header,'span','last');
   if(s.last_move){
     const [x,y]=s.last_move;
     stone(last,s.board[y][x]);
     make(last,'span','coord',at(x,y,n));
     last.setAttribute('aria-label','上一手 '+at(x,y,n));
   }else make(last,'span','coord',n+' 路');
   const grid=make(root,'div','grid');
   grid.style.setProperty('--wei-n',n);
   grid.setAttribute('role','group');
   grid.setAttribute('aria-label',n+'路围棋，方向键移动，回车落子');
   drawLines(grid,n,anime);
   const dock=make(root,'div','dock'),cells=[];
   const dense=()=>grid.getBoundingClientRect().width/n<32;
   let selected=null,busy=false,pass=null;
   const point=(x,y)=>cells[y*n+x];
   function clear(){
     if(selected)selected.classList.remove('wei-target');
     selected=null;
     dock.replaceChildren();
     dock.classList.remove('wei-zoom','wei-confirm');
     status.textContent=title;
   }
   function cancel(){
     const ref=selected;
     reset();
     if(ref)ref.focus({preventScroll:true});
     else pass?.focus({preventScroll:true});
   }
   function reset(){
     clear();
     for(const i of [0,1]){
       const cup=make(dock,'div','cup');
       cup.dataset.side=i;
       const count=s.captured[i];
       cup.setAttribute('aria-label',(i?'白':'黑')+'方提子 '+count);
       const bowl=make(cup,'div','bowl');
       for(const [x,y] of [[25,42],[48,29],[69,39],[36,63],[60,61],[50,50]]){
         const v=stone(bowl,i+1);
         v.style.left=x+'%';v.style.top=y+'%';
       }
       const score=make(cup,'span','count');
       if(s.scores)score.textContent=s.scores[i+1]+' 目';
       else{
         stone(score,2-i);
         make(score,'span','total','×'+count);
         if(gain[i]>0)make(score,'b','gain','+'+gain[i]);
       }
       if(i===0){
         if(ended)make(dock,'span','end','终局');
         else{
           pass=button(dock,'pass','停着');
           pass.disabled=!active();
           icon(pass,'M4 27Q7 12 26 16V8L36 19L26 30V22Q14 20 4 27Z');
           make(pass,'span','skip','停着');
           pass.onclick=e=>{if(e.currentTarget.isConnected&&active()&&!busy)confirmPass()};
         }
       }
     }
   }
   // The game rejects illegal moves over SSE even when HTTP returns 200.
   function submit(action){
     if(!active()||busy)return;
     busy=true;
     reset();pass.disabled=true;status.textContent=s.solo?'电脑应手…':'等待落子…';
     const es=state.es;
     function release(error){
       es?.removeEventListener('message',receive);
       clearTimeout(timeout);
       if(!live())return;
       busy=false;
       if(pass)pass.disabled=!active();
       status.textContent=error||title;
     }
     function receive(event){
       const f=JSON.parse(event.data);
       if(f.t==='game_state'&&f.room_id===id)release();
       else if(f.t==='error'&&f.code==='game')release(f.text);
     }
     const timeout=setTimeout(()=>release('未收到回执'),8000);
     es?.addEventListener('message',receive);
     gameAPI('action',{room_id:id,action}).then(r=>{
       if(!r?.ok)release(r?.error||'提交失败');
     },()=>release('连接中断'));
   }
   function closeButton(){
     const close=button(dock,'cancel','取消');
     icon(close,'M10 10L30 30M30 10L10 30');
     close.onclick=()=>{if(close.isConnected&&live())cancel()};
   }
   function confirmPass(){
     clear();dock.classList.add('wei-confirm');
     status.textContent='停着？';
     closeButton();
     const yes=button(dock,'accept','确认停着');
     icon(yes,'M6 20L16 30L34 10');
     yes.onclick=()=>{if(yes.isConnected)submit({pass:true})};
     yes.focus({preventScroll:true});
   }
   function magnify(cx,cy){
     clear();dock.classList.add('wei-zoom');
     selected=point(cx,cy);
     selected.classList.add('wei-target');
     const coord=at(cx,cy,n);
     status.textContent='点放大区落子';
     make(dock,'strong','focus-coord',coord);
     const zoom=make(dock,'div','lens');
     zoom.setAttribute('role','group');zoom.setAttribute('aria-label','落点放大区');
     for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
       const x=cx+dx,y=cy+dy;
       if(x<0||y<0||x>=n||y>=n){make(zoom,'span','void');continue;}
       const v=s.board[y][x];
       const tile=button(zoom,'fine',at(x,y,n)+(v?' 已占用':' 落子'));
       tile.dataset.x=x;tile.dataset.y=y;
       tile.disabled=!!v;
       tile.style.setProperty('--wei-l',x?'0%':'50%');
       tile.style.setProperty('--wei-r',x<n-1?'0%':'50%');
       tile.style.setProperty('--wei-t',y?'0%':'50%');
       tile.style.setProperty('--wei-b',y<n-1?'0%':'50%');
       if(v)stone(tile,v);
       if(!dx&&!dy)tile.classList.add('wei-target');
       tile.onclick=()=>{if(tile.isConnected&&!v)submit({x,y})};
     }
     closeButton();
   }
   for(let y=0;y<n;y++)for(let x=0;x<n;x++){
     const v=s.board[y][x],isLast=s.last_move?.[0]===x&&s.last_move[1]===y;
     const label=at(x,y,n)+' '+(['空位','黑子','白子'][v])+(isLast?'，上一手':'');
     const b=button(grid,'point',label);
     b.dataset.x=x;b.dataset.y=y;b.dataset.value=v;
     b.tabIndex=-1;
     b.setAttribute('aria-disabled',String(!active()||!!v));
     if(v)stone(b,v);
     if(isLast)b.classList.add('wei-recent');
     if(!v&&old?.board[y]?.[x]&&gain[2-old.board[y][x]]>0){
       b.classList.add('wei-taken');
       b.setAttribute('aria-label',label+'，刚被提取');
     }
     b.onfocus=()=>{for(const p of cells)p.tabIndex=p===b?0:-1};
     b.onkeydown=e=>{
       const dir={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
       if(!dir)return;
       e.preventDefault();
       const a=x+dir[0],d=y+dir[1];
       if(a>=0&&a<n&&d>=0&&d<n)point(a,d).focus();
     };
     b.onclick=e=>{
       if(v||busy||!active())return;
       if(e.detail&&dense()&&(e.pointerType==='touch'||matchMedia('(pointer:coarse)').matches))magnify(x,y);
       else submit({x,y});
     };
     cells.push(b);
   }
   const mid=(n-1)/2;
   point(...(s.last_move||[mid,mid])).tabIndex=0;
   reset();
   root.onkeydown=e=>{if(e.key==='Escape'&&live()&&!busy&&(selected||dock.classList.contains('wei-confirm')))cancel()};
 }
 Object.assign(GRENDER,{go:paint,go_solo:paint});
})();
"""

WEB_CSS = r"""
#gmain:has(.wei-table){max-height:calc(90dvh - 100px);min-height:0}
#gmain:has(.wei-table)~#glog,#gmain[inert] .wei-table+.gsec{display:none!important}
.wei-table{--rim:#74452b;--paper:#edc181;--ink:#4e301b;--mark:#bc351d;--shine:#ffeec7;
  width:min(100%,620px,max(288px,calc(90dvh - 282px)));margin:auto;
  border-radius:11px;overflow:hidden;background:#432c20;color:#fff0cf;font:600 14px/1.2 system-ui,sans-serif;
  container-type:inline-size}
.wei-table *{box-sizing:border-box}
.wei-head,.wei-owner,.wei-last,.wei-count,.wei-cup{display:flex;align-items:center;justify-content:center;gap:6px}
.wei-head{justify-content:space-between;padding:7px 11px;min-height:36px;font-size:13px}
.wei-status{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wei-owner,.wei-last{flex:none}
.wei-grid,.wei-lens{position:relative;display:grid;isolation:isolate;color:var(--ink);background:var(--paper) url('/game-art/gomoku-board.webp') center/cover;
  border:3px solid var(--rim);grid-template-columns:repeat(var(--wei-n),minmax(0,1fr))}
.wei-paper{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#gmain .wei-table button{cursor:pointer;position:relative;display:grid;place-items:center;flex:none;min-width:0;min-height:0;border:none;
  color:inherit;padding:0;margin:0;box-shadow:none;opacity:1;transform:none;touch-action:manipulation;-webkit-tap-highlight-color:transparent}
#gmain .wei-table button:disabled,#gmain .wei-table button[aria-disabled=true]{cursor:default}
#gmain .wei-table button:focus-visible{outline:3px solid #00c4cf;outline-offset:-2px;z-index:3}
#gmain .wei-table button.wei-point,#gmain .wei-table button.wei-fine{background:none;aspect-ratio:1;border-radius:0;isolation:isolate}
.wei-stone{position:relative;display:block;width:20px;height:20px;flex:none;border-radius:50%;background-color:#181511;
  background-image:radial-gradient(ellipse at 32% 22%,#626264,transparent 38%),linear-gradient(115deg,#343337,#08080d 73%);
  box-shadow:0 1px 2px #30150996;pointer-events:none}
.wei-stone[data-color="2"]{background:#fff9ea radial-gradient(circle at 36% 24%,white 16%,#ebeae8 73%,#b7b3b6)}
.wei-table:not(.wei-night) .wei-stone:before{content:'';position:absolute;inset:-7%;background:url('/game-art/gomoku-stones.png') left center/200% 100%}
.wei-table:not(.wei-night) .wei-stone[data-color="2"]:before{background-position:right center}
.wei-point .wei-stone,.wei-fine .wei-stone{width:91%;height:91%;position:absolute}
.wei-point:after,.wei-fine:after{content:'';position:absolute;pointer-events:none}
.wei-recent:after{inset:32%;background:#ff5031;border:1px solid #fff2bb;border-radius:50%;box-shadow:0 0 0 1px #5b211a}
.wei-point.wei-taken:after{inset:13%;border:2px dashed #923325;border-radius:50%;background:#ffedbb6b;box-shadow:0 0 0 1px #ffe7a4}
.wei-table .wei-target:after{inset:-6%;border-radius:50%;border:3px solid var(--mark);box-shadow:0 0 0 2px var(--shine),inset 0 0 0 1px var(--shine)}
.wei-table .wei-fine.wei-target:after{inset:11%}
@media(hover:hover){.wei-point[aria-disabled=false]:hover:after,.wei-fine:enabled:hover:after{inset:8%;border:2px solid var(--mark);box-shadow:0 0 0 1px var(--shine);border-radius:50%}}
.wei-dock{min-height:94px;display:flex;align-items:center;justify-content:space-evenly;gap:5px;padding:5px 8px;
  background:repeating-linear-gradient(6deg,#e7bc8711 0 1px,transparent 1px 6px),linear-gradient(120deg,#43281b,#835536,#442b20)}
.wei-cup{width:37%;gap:8px}
.wei-cup[data-side="1"]{flex-direction:row-reverse}
.wei-bowl{position:relative;flex:none;width:clamp(56px,16cqw,76px);aspect-ratio:1;border-radius:50%;
  background:radial-gradient(circle,#62381a 35%,#3f2110 58%,#d59251 61%,#89542f 68%,#ffcc80 69%,#45291e 72%);
  box-shadow:inset 1px 2px 2px #ffd798,0 4px 0 #381e14,1px 6px 6px #21150c88}
.wei-bowl .wei-stone{position:absolute;transform:translate(-50%,-50%);width:36%;height:36%}
.wei-count{position:relative;gap:2px;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
.wei-count .wei-stone{width:15px;height:15px}
.wei-gain{position:absolute;top:-19px;color:#ffda75;font-size:13px}
#gmain .wei-table .wei-dock button:not(.wei-fine){min-width:48px;width:52px;aspect-ratio:1;background:#f7deb1;
  color:#4a311d;border:2px solid #f9edcf;border-radius:50%;box-shadow:0 3px 0 #a97445,0 5px 4px #281b14aa}
#gmain .wei-table .wei-dock button.wei-pass:disabled{opacity:.45;box-shadow:none}
.wei-dock button svg{width:75%;height:75%}
#gmain .wei-table button.wei-pass{align-content:center}
.wei-dock .wei-pass svg{height:24px;width:29px;margin-top:-3px}
.wei-skip{font:700 12px/1 system-ui,sans-serif}
#gmain .wei-table .wei-dock button.wei-accept{background:#08705f;color:white}
.wei-lens{--wei-n:3;width:138px;border-radius:6px;overflow:hidden;color:var(--ink)}
.wei-lens .wei-fine:before,.wei-lens .wei-fine .wei-stone{pointer-events:none}
.wei-lens .wei-fine:before{content:'';position:absolute;left:var(--wei-l);right:var(--wei-r);top:0;bottom:0;
  background:linear-gradient(currentColor,currentColor) center/100% 1.5px no-repeat}
#gmain .wei-table button.wei-fine{background:linear-gradient(currentColor,currentColor) 50% calc(var(--wei-t) * 2)/1.5px calc(100% - var(--wei-t) - var(--wei-b)) no-repeat}
.wei-void{background:#271c3080}
.wei-focus-coord{width:52px;text-align:center;font-size:22px}
.wei-night{--rim:#372453;--paper:#464378;--ink:#e1deffb3;--mark:#ffdc64;--shine:#612f65;background:#261d47;color:#fff1c4;border-radius:6px}
.wei-night .wei-grid,.wei-night .wei-lens{background:linear-gradient(160deg,#24235e,#716199 56%,#98517a)}
.wei-night .wei-stone{background:radial-gradient(circle at 38% 35%,#393173,#14152e 68%);box-shadow:inset 0 0 0 1.3px #72f3ec,0 1px 2px #130f29}
.wei-night .wei-stone[data-color="2"]{background:radial-gradient(circle at 42% 32%,#fffdf1,#ffebca 60%,#eda3ba);box-shadow:inset 0 0 0 1px #fff9bf,0 1px 2px #1e123d}
.wei-night .wei-stone:before{content:'';position:absolute;inset:24% 21% 29% 30%;border-radius:50%;box-shadow:-.17em .12em 0 #87f4ec;transform:rotate(-24deg)}
.wei-night .wei-stone[data-color="2"]:before{inset:20%;background:#cc5279;box-shadow:none;transform:none;clip-path:polygon(50% 0,63% 36%,100% 50%,63% 64%,50% 100%,37% 64%,0 50%,37% 36%)}
.wei-night .wei-recent:after{inset:3%;border-radius:50%;background:transparent;border:2px solid #ffcc35;box-shadow:0 0 0 1.5px #64294f,0 0 5px 2px #ffce69}
.wei-night .wei-taken:after{border-color:#ffbd55;background:#361c503f;box-shadow:none;border-radius:3px;transform:rotate(45deg)}
.wei-night .wei-dock{background:repeating-linear-gradient(120deg,#281d49 0 8px,#2d2250 8px 11px);border-top:2px solid #d7a56e}
.wei-night .wei-bowl{border-radius:25%;background:radial-gradient(#342249 55%,#4d3771 60%,#211b40 82%);box-shadow:inset 0 0 0 2px #f2cc7f,inset 0 0 0 5px #67498f,0 4px 0 #161028;transform:rotate(-8deg)}
.wei-night .wei-cup[data-side="1"] .wei-bowl{transform:rotate(8deg)}
#gmain .wei-night .wei-dock button:not(.wei-fine){border-radius:18% 45%;background:linear-gradient(135deg,#9e4b8c,#56387e);border-color:#ffd983;color:#fff1ae;box-shadow:0 3px 0 #191133}
@media(pointer:coarse) and (max-width:650px){
 .wei-table:not([data-size="9"]) .wei-dock{min-height:150px}
 .wei-table:not([data-size="9"]) .wei-cup{flex-direction:column;gap:10px}
 .wei-table:not([data-size="9"]) .wei-bowl{width:82px}
 .wei-table:not([data-size="9"]) .wei-gain{position:static;margin-left:5px}
}
@media(max-width:540px){#gpanel .card:has(.wei-table){padding-inline:9px}}
"""
