"""Shogi board and captured-piece stand. Only server moves are actionable."""
WEB_CSS = r"""
#gmain:has(.sj-table){max-height:calc(90dvh - 100px)}
#gmain:has(.sj-table)~#glog{height:min(9vh,78px)}
#gmain .sj-table[data-watch=true]+.gsec{display:none!important}
.sj-table{width:min(100%,max(315px,90dvh - 354px),540px);margin:auto;color:#46261d;padding:1px;--sj-stroke:#54332599;--sj-dot:#086658;--sj-halo:#fff5b8;--sj-hot:#fff0a2;--sj-box:#71402a}
.sj-table.sj-night{--sj-stroke:#ebe2ff70;--sj-dot:#ffdf68;--sj-halo:#592353;--sj-hot:#ae4b74;--sj-box:#4d306a}
.sj-seats{display:flex;gap:6px;margin-bottom:7px}
.sj-seats>span{background:#f4ebd7;color:#513124;border:1px solid #bd9866;display:flex;align-items:center;gap:5px;min-width:0;padding:3px 7px 3px 3px;border-radius:5px;flex:1;font-size:13px;font-weight:700;white-space:nowrap}
.sj-seats b{flex:1;overflow:hidden;text-overflow:ellipsis}
.sj-seats .sj-active{background:#593729;color:#fff4d2}
.sj-night .sj-seats>span{border-radius:18px 5px;border-color:#ab95ca;color:#52327a;background:#f5eaff}
.sj-night .sj-seats .sj-active{background:linear-gradient(125deg,#312457,#603476);color:#ffe5a5;border-color:#eab975}
.sj-stage{position:relative;aspect-ratio:1;border-radius:2%;background:repeating-linear-gradient(87deg,#995a2612 0 1px,transparent 1px 4px,#ffe89840 5px 6px),linear-gradient(116deg,#d29a58,#ffdea0 43%,#dea461);box-shadow:inset 0 0 0 2px #a66535,inset 0 0 0 4px #ffe4a6,0 4px 0 #703c1d}
.sj-night .sj-stage{background:radial-gradient(ellipse at 43% 68%,#79649c,#423766 52%,#21183f);box-shadow:inset 0 0 0 2px #412348,inset 0 0 0 4px #ffda80,0 4px 0 #3f2154}
.sj-board,.sj-screen{position:absolute;inset:2.5%;width:95%;height:95%}
.sj-screen{pointer-events:none}
.sj-board{display:grid;grid-template:repeat(9,minmax(0,1fr))/repeat(9,minmax(0,1fr));border-top:1px solid var(--sj-stroke);border-left:1px solid var(--sj-stroke)}
#gmain .sj-table button{min-width:0;min-height:0;position:relative;display:grid;place-items:center;border-radius:0;border:0;margin:0;padding:0;background:transparent;box-shadow:none;opacity:1;transform:none;touch-action:manipulation}
#gmain .sj-board button.sj-cell{border-bottom:1px solid var(--sj-stroke);border-right:1px solid var(--sj-stroke)}
#gmain .sj-table button:disabled{cursor:default}
@media(hover:hover){#gmain .sj-table button:enabled:hover{outline:2px solid var(--sj-dot);outline-offset:-2px}}
#gmain .sj-table button:focus-visible{outline:2px solid var(--sj-dot);outline-offset:-2px}
#gmain .sj-table .sj-last{box-shadow:inset 0 0 0 2px #e17938;background:#ffbd4a73}
#gmain .sj-table .sj-from:after{content:"";width:42%;height:42%;border:2px dotted var(--sj-dot);border-radius:50%}
#gmain .sj-table button[aria-pressed=true]{background:var(--sj-hot);box-shadow:inset 0 0 0 3px var(--sj-dot)}
.sj-table button[aria-pressed=true] .sj-piece{transform:translateY(-7%)}
.sj-piece{width:93%;height:98%;position:absolute;filter:drop-shadow(0 2px 1px #31150870)}
.sj-piece text{font:900 61px "Kaiti SC",KaiTi,"Noto Serif CJK SC",serif}
.sj-seats .sj-piece{position:relative;width:25px;height:26px;flex:none}
.sj-cell.sj-target:before{content:"";position:absolute;width:31%;aspect-ratio:1;border-radius:50%;background:var(--sj-dot);box-shadow:0 0 0 2px var(--sj-halo)}
.sj-cell.sj-drop-target:before{border-radius:15%;transform:rotate(45deg);width:24%}
#gmain .sj-cell.sj-capture{background:#ff786174;box-shadow:inset 0 0 0 3px var(--sj-dot)}
.sj-cell.sj-capture:before{display:none}
.sj-cell[data-promote]:after{content:"成";position:absolute;right:-1px;bottom:-1px;background:#a31633;color:#fff5ca;line-height:1.2;font-size:clamp(11px,3vw,14px);border-radius:3px;padding:1px;font-weight:bold;border:1px solid #ffce89}
.sj-rail{margin-top:10px;min-height:48px;padding:2px 6px;background:repeating-linear-gradient(3deg,#ffffff08 0 1px,transparent 2px 4px),var(--sj-box);border-radius:6px;display:flex;align-items:center;gap:3px;box-shadow:inset 0 2px 5px #36180abc;color:#fff0c4;font-size:13px}
.sj-rail b{flex:none;margin-right:3px}
.sj-night .sj-rail{border:1px solid #fce09e;border-radius:6px 20px;background:linear-gradient(110deg,#493066,#281d49)}
#gmain .sj-rail button{flex:0 1 45px;height:44px;border-radius:5px}
.sj-rail .sj-piece{width:88%;height:90%}
.sj-rail small{position:absolute;bottom:0;right:0;border-radius:8px;min-width:16px;background:#a32931;color:white;font-size:12px}
.sj-rail .sj-note{margin-left:auto;padding:0 6px;color:#fff5d8}
.sj-note{color:var(--txt);font-size:13px;text-align:center;font-weight:700;padding:5px 0 0;overflow-wrap:anywhere}
"""

WEB_JS = r"""
GRENDER.shogi=function(box,s){
 const room=state.gst.room,uid=state.uid,token=state.token,priv=state.gpriv,night=gameAppearance()==="anime";
 const side=s.players.indexOf(uid),watch=side<0||!room.players.includes(uid)||room.spectators?.includes(uid);
 const done=room.status!=="playing"||s.winner_uid!=null||s.common?.ended;
 const mine=!watch&&!done&&s.turn_uid===uid;
 const key=JSON.stringify([room.room_id,room.round,uid]);
 const view=box.shogiView?.key===key?box.shogiView:(box.shogiView={key});
 const face=["","玉","飛","角","金","銀","桂","香","歩","龍","馬"];
 const kind=v=>v>10?v-10:v, owner=v=>v>10?1:0, idx=(x,y)=>9*y+x;
 const board=s.board.flat(),from=s.last_move?.[0],to=s.last_move?.[1];
 const dest=to?idx(...to):-1,source=from&&from[0]>=0?idx(...from):-1;
 // A promoted pawn, lance, knight or silver is encoded as gold by this game.
 // Only annotate a conversion seen in the immediately preceding position.
 if(view.frame!==s){
   if(view.board?.join()!==board.join()){
     const old=view.board?.[source],now=board[dest];
     view.change=old&&now&&owner(old)===owner(now)&&kind(old)!==kind(now)&&!board[source]
       ?face[kind(old)]+" → "+face[kind(now)]:"";
     view.pick=null;
   }
   view.board=board;view.frame=s;
 }
 // The private frame can lag one public update. Ignore this player's old list.
 if(!mine){view.used=priv;view.pick=null;}
 const moves=mine&&priv!==view.used?gLegal():[];
 const stand=watch?[]:s.hand[String(side)]||[];
 const normal=new Map(),drops=new Map();
 for(const m of moves){
   if(m.drop!=null){
     if(!stand.includes(m.drop)||board[idx(m.x,m.y)])continue;
     if(!drops.has(m.drop))drops.set(m.drop,new Set());
     drops.get(m.drop).add(idx(m.x,m.y));
   }else if(m.from&&m.to){
     const k=idx(...m.from);
     if(!board[k]||owner(board[k])!==side)continue;
     if(!normal.has(k))normal.set(k,new Set());
     normal.get(k).add(idx(...m.to));
   }
 }
 const root=document.createElement("section");
 root.className="sj-table"+(night?" sj-night":"");root.dataset.watch=!!watch;
 const live=()=>mine&&root.isConnected&&!root.inert&&state.groom===room.room_id&&state.uid===uid&&state.token===token
   &&state.gst?.room===room&&state.gst?.state===s&&state.gpriv===priv&&room.status==="playing";
 function piece(t,pl){
   const dark=pl===0;
   const ink=night?(dark?"#342054":"#761846"):(dark?"#241a19":"#951b16");
   const edge=night?"#ffcf78":"#774327",wood=night?(dark?"#bdfafa":"#ffd7ee"):(dark?"#ffe6a4":"#fff3cb");
   const motif=dark?'<path fill="#553e89" d="M54 6A8 8 0 1 0 59 17Q47 16 54 6"/>'
    :'<path fill="#cc3872" d="M50 5 54 10 61 10 56 15 57 21 50 18 43 21 44 15 39 10 46 10Z"/>';
   return '<svg class="sj-piece" viewBox="0 0 100 108" aria-hidden="true"><g transform="'+(dark?'':'rotate(180 50 54)')+'">'
    +'<path d="M50 2 88 18 98 104H2L12 18Z" stroke="'+edge+'" stroke-width="3" fill="'+(night?ink:"#be8148")+'"/>'
    +'<path d="M50 4 85 20 94 97H6L15 20Z" fill="'+wood+'"/>'
    +(night?motif+'<path d="M10 87 18 29 33 18 M90 87 82 29 67 18" stroke="'+ink+'" stroke-width="3" fill="none"/><path fill="'+ink+'" d="M6 97 9 77 25 97M94 97 91 77 75 97"/>'
      :'<path d="M13 92 20 23 50 10 81 23" stroke="#fffadb" stroke-width="4" fill="none"/>')
    +'</g><text x="50" y="'+(dark?82:71)+'" text-anchor="middle" fill="'+ink+'">'+face[t]+'</text></svg>';
 }
 const screen=night?'<svg class="sj-screen" viewBox="0 0 360 360" aria-hidden="true"><g fill="#ffe3a8" opacity=".34"><path d="M196 91A86 86 0 1 0 261 218A94 94 0 0 1 196 91Z"/><path d="M227 110 232 134 253 140 232 145 227 167 221 145 200 140 221 134Z"/></g>'
   +[0,180].map(r=>'<g transform="rotate('+r+' 180 180)" opacity=".73"><path d="M-2 112Q28 155 70 173L96 194M31 153L40 202M52 169L98 161" stroke="#241634" stroke-width="5" fill="none"/>'
    +[[9,128,1],[22,157,.8],[41,188,1.2],[52,166,.7],[74,160,1.2],[93,190,.75],[105,210,.5]].map(([x,y,z])=>'<g transform="translate('+x+' '+y+') scale('+z+')">'+[0,72,144,216,288].map(a=>'<path transform="rotate('+a+')" d="M0 0Q-9 -9 -3 -15L0 -12 3 -15Q9 -9 0 0" fill="#ffb1d8"/>').join("")+'<circle r="3" fill="#ffe478"/></g>').join("")+'</g>').join("")+'</svg>'
   :'<svg class="sj-screen" viewBox="0 0 360 360" aria-hidden="true"><g fill="#573726"><circle cx="120" cy="120" r="3"/><circle cx="240" cy="120" r="3"/><circle cx="120" cy="240" r="3"/><circle cx="240" cy="240" r="3"/></g></svg>';
 function draw(){
   const p=view.pick,drop=p?.drop,src=p?.src,targets=(drop?drops.get(drop):normal.get(src))||new Set();
   const seats=s.players.map((u,k)=>'<span data-seat="'+k+'" class="'+(u===(done?s.winner_uid:s.turn_uid)?"sj-active":"")+'">'+piece(1,k)
     +'<b>'+esc(gnick(u))+(uid===u?" · 我":"")+'</b>'+(k?"↓":"↑")+' 持 '+s.hand[k].length+'</span>').join("");
   let gain="";
   const grid=board.map((v,i)=>{
     const y=Math.floor(i/9),x=i%9,target=targets.has(i),t=kind(board[src]);
     const promotion=target&&src!=null&&(side===0?y<=2:y>=6)&&kind(v)!==1&&[2,3,5,6,7,8].includes(t)
       ?face[t===2?9:t===3?10:4]:"";
     if(promotion)gain=promotion;
     const label=(y+1)+"行"+(x+1)+"列 "+(v?(owner(v)?"白":"黑")+face[kind(v)]:"空位")
       +(target?(drop?" 可打入":v?" 可吃":" 可走"):"")+(promotion?" 升"+promotion:"");
     const cls=[!p&&i===dest?"sj-last":"",!p&&i===source?"sj-from":"",target?"sj-target":"",target&&drop?"sj-drop-target":"",target&&v?"sj-capture":""];
     return '<button type="button" data-pos="'+i+'" class="sj-cell '+cls.join(" ")+'" aria-pressed="'+(src===i)+'" aria-label="'+label+'"'
       +(promotion?' data-promote="'+promotion+'"':"")+(target||normal.has(i)?"":" disabled")+'>'+(v?piece(kind(v),owner(v)):"")+'</button>';
   }).join("");
   let rail="";
   if(!watch){
     const pieces=[...new Set(stand)].sort().map(t=>{
       const qty=stand.filter(v=>v===t).length;
       return '<button type="button" data-drop="'+t+'" aria-pressed="'+(drop===t)+'" aria-label="打入'+face[t]+' '+qty+'枚"'+(drops.has(t)?"":" disabled")+'>'+piece(t,side)+(qty>1?'<small>'+qty+'</small>':"")+'</button>';
     }).join("");
     rail='<div class="sj-rail"><b>持驹</b>'+(pieces||"—");
   }
   const last=view.change?"升变 "+view.change+"　":to&&source<0?"打入 "+face[kind(board[dest])]+"　":"";
   const note=done?(s.winner_uid!=null?esc(gnick(s.winner_uid))+" 获胜":"本局结束")
     :drop?"打入 "+face[drop]+" · 选菱形落点":src!=null?face[kind(board[src])]+(gain?" · 标「成」处升"+gain:" · 选落点或再点取消")
     :last+(mine?"轮到你":(watch?"观战 · ":"")+"轮到 "+esc(gnick(s.turn_uid)));
   const status='<div class="sj-note" role="status">'+note+'</div>';
   const footer=watch?status:rail+(new Set(stand).size<=2?status+'</div>':'</div>'+status);
   root.innerHTML='<div class="sj-seats">'+seats+'</div><div class="sj-stage">'+screen+'<div class="sj-board">'+grid+'</div></div>'+footer;
 }
 root.onclick=e=>{
   const b=e.target.closest("button");
   if(!live()||!b||b.disabled)return;
   const i=+b.dataset.pos,t=+b.dataset.drop,p=view.pick;
   if(t||normal.has(i)){
     view.pick=t?(p?.drop===t?null:{drop:t}):(p?.src===i?null:{src:i});
     draw();root.querySelector(t?'[data-drop="'+t+'"]':'[data-pos="'+i+'"]').focus({preventScroll:true});return;
   }
   if(!(p?.drop?drops.get(p.drop):normal.get(p?.src))?.has(i))return;
   const x=i%9,y=Math.floor(i/9);
   const action=p.drop?{op:"drop",t:p.drop,x,y}:{fx:p.src%9,fy:Math.floor(p.src/9),tx:x,ty:y};
   root.inert=true;
   gameAPI("action",{room_id:room.room_id,action}).then(d=>{if(!d.ok)root.inert=false;})
     .catch(()=>{root.inert=false;if(live())showStatus("未能提交，请重试");});
 };
 root.onkeydown=e=>{if(e.key==="Escape"&&view.pick){view.pick=null;draw();}};
 draw();box.append(root);
};
"""
