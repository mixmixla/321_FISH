"""Two skins for the same public, face-up Junqi position and private legal moves."""
WEB_CSS = r"""
#gmain:has(.jq-table){max-height:calc(90dvh - 100px)}
#gmain:has(.jq-table)~#glog{height:min(9vh,78px)}
#gmain .jq-table[data-watch=true]+.gsec{display:none!important}
.jq-table{width:min(100%,max(301px,90dvh - 351px),524px);margin:auto;--jq-field:#436456;--jq-line:#adbf95;--jq-deep:#243f35;--jq-edge:#966c44;--jq-active:#ffec6d;padding:2px}
.jq-table.jq-academy{--jq-field:#343650;--jq-line:#737ca4;--jq-deep:#171831;--jq-edge:#343450;--jq-active:#ffec72}
.jq-seats{display:flex;gap:6px;margin-bottom:6px}
.jq-seats>div{flex:1;min-width:0;display:flex;gap:6px;align-items:center;border:1px solid var(--jq-side);border-radius:5px;padding:4px 7px;font-size:13px;font-weight:bold;background:#fff9e8;color:var(--jq-side)}
.jq-seats b{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;flex:1}
.jq-seats .jq-now{color:white;background:var(--jq-side);box-shadow:inset 0 -3px 0 #f5bf52}
.jq-seats i{width:18px;height:20px;clip-path:polygon(2% 0,98% 0,98% 70%,50% 100%,2% 70%);background:currentColor;display:grid;place-items:center}
.jq-seats i:before{content:"";width:11px;height:11px;background:#f7bc4e;clip-path:polygon(50% 0,65% 34%,100% 38%,74% 62%,80% 100%,50% 81%,20% 100%,26% 62%,0 38%,35% 34%)}
.jq-academy .jq-seats>div{border-radius:18px 3px 18px 3px}
.jq-cols{margin:0 8px;display:grid;grid-template-columns:repeat(5,1fr);color:var(--dim);text-align:center;font:bold 11px/15px sans-serif}
.jq-board{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));padding:4px;border:4px solid var(--jq-edge);border-radius:8px;position:relative;background:linear-gradient(180deg,var(--jq-field),var(--jq-deep));box-shadow:inset 0 0 0 1px #ecc58e,0 3px 0 var(--jq-deep)}
.jq-board:before{content:"";position:absolute;left:1%;width:98%;height:3px;top:calc(50% - 1.5px);background:repeating-linear-gradient(90deg,#e8d2a5 0 12px,transparent 12px 16px)}
.jq-academy .jq-board:before{background:repeating-linear-gradient(120deg,#cf9a61 0 6px,#ffe797 6px 10px,#34314a 10px 14px)}
#gmain .jq-board button.jq-cell{position:relative;aspect-ratio:2.07;width:100%;min-height:36px;min-width:0;border:0;border-radius:3px;padding:0;background:linear-gradient(transparent 48%,var(--jq-line) 48% 52%,transparent 52%),linear-gradient(90deg,transparent 49%,var(--jq-line) 49% 51%,transparent 51%);box-shadow:none;opacity:1;transform:none;touch-action:manipulation}
#gmain .jq-board button.jq-cell:nth-child(n+21):nth-child(-n+25){margin-bottom:6px}
#gmain .jq-board .jq-cell[aria-disabled=true]{cursor:default}
.jq-counter{position:absolute;inset:4% 3% 9%;display:flex;align-items:center;border:1px solid #f9e4b8;border-radius:10%/18%;background:linear-gradient(158deg,#fff9df 25%,#e9c999);box-shadow:0 2px #946946,0 3px 3px #130b0a92,inset 0 0 0 1px #b88c56;color:var(--jq-side)}
.jq-rank{flex:1;text-align:center;font:900 clamp(16px,4.4vw,23px) "Noto Serif CJK SC",serif;white-space:nowrap}
.jq-table:not(.jq-academy) .jq-counter:before,.jq-table:not(.jq-academy) .jq-counter:after{content:"";width:3px;height:55%;border-radius:2px;background:var(--jq-side);margin:0 5%}
.jq-locked{position:absolute;bottom:-1px;right:1px;font-size:9px;line-height:1;color:var(--jq-side)}
.jq-academy .jq-counter{background:linear-gradient(110deg,#fff1d4 45%,var(--jq-side) 46%);color:#fff9ec;box-shadow:0 2px 1px #141326,0 0 0 1px #191b2d;border:1px solid #e5bea3;border-radius:8px 2px 8px 2px}
.jq-academy .jq-rank{font:bold clamp(12px,3.2vw,19px) sans-serif;text-shadow:0 1px #26072577}
.jq-academy .jq-locked{color:#ffeb84;font-size:8px}
.jq-art,.jq-preview{background-image:url('/game-art/junqi-officers.webp');background-size:400% 300%;background-repeat:no-repeat;flex:none}
.jq-art{width:47%;height:100%;clip-path:polygon(0 0,100% 0,85% 100%,0 100%);border-radius:7px 0 0 0}
.jq-preview{height:40px;width:40px;border:2px solid var(--jq-side);border-radius:50%;background-color:#fff6e3}
@media(hover:hover){#gmain .jq-board .jq-cell[aria-disabled=false]:hover{outline:2px dashed white;outline-offset:-1px;z-index:2}}
#gmain .jq-board .jq-cell:focus-visible{outline:2px dashed white;outline-offset:-1px;z-index:2}
#gmain .jq-board .jq-cell[data-last=true]{background:#eba53c;box-shadow:0 0 0 2px #f2a63a;z-index:1}
.jq-cell[data-origin=true]:after{content:"";position:absolute;inset:24% 33%;border-radius:4px;border:2px dashed #ffe17f;background:var(--jq-field)}
#gmain .jq-board .jq-cell[data-selected=true]{background:var(--jq-active);box-shadow:0 0 0 2px var(--jq-active);z-index:3}
.jq-cell[data-selected=true] .jq-counter{transform:translateY(-7%);box-shadow:0 3px 0 #eaa42e}
#gmain .jq-board .jq-cell[data-legal=true]{background:#28d9ba;outline:2px dashed #e4ffef;outline-offset:-1px;z-index:2}
.jq-cell[data-legal=true] .jq-counter{inset:10% 6%}
.jq-cell[data-legal=true]:empty:before{content:"";position:absolute;width:22%;aspect-ratio:1;top:30%;left:39%;background:#06564c;border-radius:50%;box-shadow:0 0 0 2px #daffee}
.jq-note{margin-top:7px;display:flex;align-items:center;justify-content:center;gap:6px;min-height:28px;line-height:1.3;color:var(--txt);font-weight:bold;font-size:13px;overflow-wrap:anywhere}
.jq-academy .jq-note{min-height:40px}
.jq-rules{font-size:12px;color:var(--txt);line-height:1.5;margin-top:3px}
.jq-rules summary{cursor:pointer}
"""

WEB_JS = r"""
Object.assign(GRENDER,{
junqi(box,s){
 const names=['军旗','地雷','炸弹','工兵','排长','连长','营长','团长','旅长','师长','军长','司令'],colours=['#aa313c','#234f85'];
 const owner=v=>v>=40?1:0,rank=v=>v>=40?v-40:v-10;
 const uid=state.uid,rid=state.groom,room=state.gst.room,seat=s.players.indexOf(uid),token=state.token,privateFrame=state.gpriv;
 const anime=gameAppearance()==='anime',watch=seat<0||!room.players.includes(uid)||(room.spectators||[]).includes(uid);
 const done=room.status!=='playing'||s.winner_uid!=null||s.common?.ended;
 const active=()=>state.token===token&&state.gpriv===privateFrame&&state.uid===uid&&state.groom===rid
   &&state.gst?.room===room&&state.gst.state===s&&room.room_id===rid&&room.status==='playing'
   &&!done&&!watch&&s.turn_uid===uid;
 const key=JSON.stringify([rid,room.round,uid]);
 const view=box.junqiView?.key===key?box.junqiView:(box.junqiView={key});
 if(!active())view.used=privateFrame;
 const moves=active()&&view.used!==privateFrame?gLegal():[];
 const canPick=(x,y)=>moves.some(m=>m.from?.[0]===x&&m.from[1]===y);
 if(view.frame!==s||!active())state.gsel=null;
 view.frame=s;
 const sel=state.gsel,legal=sel&&canPick(...sel)?gLegalTos(...sel):[];
 const el=(tag,cls,text)=>{const e=document.createElement(tag);e.className=cls;if(text!=null)e.textContent=text;return e;};
 const root=el('section','jq-table'+(anime?' jq-academy':''));
 root.dataset.watch=watch;box.appendChild(root);
 const header=el('div','jq-seats');root.appendChild(header);
 const pieces=s.board.flat();
 s.players.forEach((u,i)=>{
   const row=el('div',u===(done?s.winner_uid:s.turn_uid)?'jq-now':'');
   row.dataset.seat=i;row.style.setProperty('--jq-side',colours[i]);
   row.append(el('i',''),el('b','',gnick(u)+(u===uid?' · 我':'')),el('span','',(i?'蓝 ':'红 ')+pieces.filter(v=>v&&owner(v)===i).length));
   header.appendChild(row);
 });
 const cols=el('div','jq-cols');cols.setAttribute('aria-hidden','true');
 for(const c of 'ABCDE')cols.appendChild(el('span','',c));
 root.appendChild(cols);
 const grid=el('div','jq-board');grid.setAttribute('role','group');grid.setAttribute('aria-label','军棋五列十行明棋棋盘');
 root.appendChild(grid);const buttons=[];
 const coord=(x,y)=>String.fromCharCode(65+x)+(y+1);
 function officer(r,cls){
   const art=el('span',cls);
   art.style.backgroundPosition=(r%4/3*100)+'% '+(Math.floor(r/4)/2*100)+'%';
   art.setAttribute('aria-hidden','true');return art;
 }
 for(let y=0;y<10;y++)for(let x=0;x<5;x++){
   const code=s.board[y][x],side=owner(code),r=rank(code);
   const target=legal.some(p=>p[0]===x&&p[1]===y),selectable=code&&side===seat&&r>=2&&canPick(x,y);
   const b=el('button','jq-cell');b.type='button';b.dataset.x=x;b.dataset.y=y;
   b.setAttribute('aria-disabled',String(!(target||selectable)));b.disabled=watch||done;
   b.dataset.selected=!!(sel&&sel[0]===x&&sel[1]===y);b.dataset.legal=target;
   b.dataset.last=!!(s.last_move&&s.last_move[1][0]===x&&s.last_move[1][1]===y);
   b.dataset.origin=!!(s.last_move&&s.last_move[0][0]===x&&s.last_move[0][1]===y);
   b.setAttribute('aria-pressed',b.dataset.selected);
   const label=coord(x,y)+' '+(code?(side===0?'红方':'蓝方')+names[r]+(r<2?' 不可移动':''):'空位')+(target?' 可落子':'');
   b.setAttribute('aria-label',label);b.title=label;
   if(code){
     const counter=el('span','jq-counter');counter.style.setProperty('--jq-side',colours[side]);
     if(anime)counter.appendChild(officer(r,'jq-art'));
     counter.appendChild(el('span','jq-rank',names[r]));
     if(r<2)counter.appendChild(el('span','jq-locked','◆'));
     b.appendChild(counter);
   }
   b.onclick=()=>{
     if(!b.isConnected||root.inert||!active())return;
     if(selectable){
       state.gsel=sel&&sel[0]===x&&sel[1]===y?null:[x,y];
       renderGamePanel();
       box.querySelectorAll('.jq-cell')[y*5+x]?.focus({preventScroll:true});
       return;
     }
     if(!sel||!target)return;
     const action={fx:sel[0],fy:sel[1],tx:x,ty:y};
     root.inert=true;
     gameAPI('action',{room_id:rid,action}).then(d=>{if(!d.ok)root.inert=false;})
       .catch(()=>{root.inert=false;if(root.isConnected&&active())showStatus('未能提交，请重试');});
   };
   b.onkeydown=e=>{
     if(e.key==='Escape'&&sel){state.gsel=null;renderGamePanel();return;}
     const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
     if(!d)return;
     const nx=x+d[0],ny=y+d[1];
     if(nx>=0&&nx<5&&ny>=0&&ny<10){e.preventDefault();buttons[ny*5+nx].focus();}
   };
   grid.appendChild(b);buttons.push(b);
 }
 const events={eat:'吃子',beaten:'进攻方阵亡',trade:'双方兑子',mine_clear:'工兵挖雷',win:'扛旗',move:'移棋'};
 const last=s.last_move,kind=s.last_event?.kind;
 const note=el('div','jq-note');note.setAttribute('role','status');root.appendChild(note);
 const event=last&&events[kind]?coord(...last[0])+' → '+coord(...last[1])+' '+events[kind]:'明棋';
 const turn=done?(s.winner_uid!=null?gnick(s.winner_uid)+' 获胜':'本局结束'):active()?'轮到你':'轮到 '+gnick(s.turn_uid);
 const at=sel||last?.[1],chosen=at&&s.board[at[1]][at[0]];
 if(anime&&chosen){
   const portrait=officer(rank(chosen),'jq-preview');
   portrait.style.setProperty('--jq-side',colours[owner(chosen)]);note.appendChild(portrait);
 }
 note.appendChild(el('span','jq-identity',sel?coord(...sel)+' '+names[rank(chosen)]+'  →  '+legal.map(p=>coord(...p)).join(' / ')
   :(watch?'观战 · ':'')+event+' · '+turn));
 const rules=el('details','jq-rules');rules.append(el('summary','','行棋规则'),el('p','','本版为休闲明棋：相邻一步，无铁路与行营。双方各25子，军衔司令至工兵依次降低；同级兑子，炸弹双方同归，只有工兵可挖地雷。进攻更高军衔会阵亡，扛起对方军旗获胜。'));root.appendChild(rules);
}
});
"""
