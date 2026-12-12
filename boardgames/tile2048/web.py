# -*- coding: utf-8 -*-
"""2048 的胡桃木拼板与漫画社分镜台。仅呈现服务端公开棋盘。"""

WEB_JS = r"""
(() => {
  const tables = new WeakMap();
  const dirs = {up:"上", left:"左", down:"下", right:"右"};
  const arrows = {up:"↑",left:"←",down:"↓",right:"→"};
  const icons = {
    score:'<path d="m4 16 5-5 4 3 7-9m-5 0h5v5"/>',
    best:'<path d="M8 4h8v5c0 6-8 6-8 0zm0 2H4v2q0 4 5 4m7-6h4v2q0 4-5 4m-3 2v4m-4 2h8"/>',
    restart:'<path d="M5 9a8 8 0 1 1-1 6M5 4v5h5"/>',
    stop:'<path d="m8 3-5 5v8l5 5h8l5-5V8l-5-5zm0 9h8"/>',
    help:'<path d="M6 18 4 3l8 3 8-3-2 15-6 3zm6-12v15"/>'
  };
  const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+icons[k]+'</svg>';
  function element(tag, cls, parent) {
    const node=document.createElement(tag);
    node.className="t2048-"+cls;
    if(parent)parent.appendChild(node);
    return node;
  }
  // Identify the animation targets of an acknowledged slide. Values, points and
  // legal moves always come from the production server.
  function changes(before, after, dir) {
    const merged=new Set(),fresh=new Set();
    for(let line=0;line<4;line++){
      const ids=Array.from({length:4},(_,i)=>dir==="left"||dir==="right"?4*line+i:4*i+line);
      if(dir==="right"||dir==="down")ids.reverse();
      const tiles=ids.map(id=>before[id]).filter(Boolean);
      let pos=0;
      for(let i=0;i<tiles.length;i++,pos++){
        const id=ids[pos];
        let n=tiles[i];
        if(n===tiles[i+1]){i++;n*=2;merged.add(id);}
        if(after[id]!==n)return {};
      }
      for(const id of ids.slice(pos))if(after[id])fresh.add(id);
    }
    return fresh.size===1?{merged,fresh}:{};
  }
  GRENDER.tile2048=function(box,s){
    const room=state.gst.room, rid=room.room_id, round=room.round, uid=state.uid, token=state.token;
    let table=tables.get(box);
    if(!table||table.rid!==rid||table.round!==round||table.token!==token){
      table?.observer?.disconnect();
      table={rid,round,token};tables.set(box,table);
    }
    const owner=(s.players||[]).includes(uid);
    const done=s.status==="won"||s.status==="lost"||s.winner_uid!=null;
    const active=owner&&!done&&room.status==="playing"&&(s.turn_uid==null||s.turn_uid===uid);
    const sameRoom=()=>box.isConnected&&state.uid===uid&&state.token===token&&state.groom===rid
      &&state.gst?.room?.game==="tile2048"&&state.gst.room.round===round;
    const current=()=>active&&sameRoom()&&state.gst.room===room&&state.gst.state===s&&state.gst.room.status==="playing";
    if(table.snapshot===s&&table.room===room&&table.roomStatus===room.status){
      box.appendChild(table.root);
      if(table.restore&&document.activeElement===document.body)table.restore.focus({preventScroll:true});
      return;
    }
    const board=s.board.flat(),key=board.join(),pending=table.pending;
    const motion=pending&&key!==pending.key?changes(pending.board,board,pending.dir):{};
    const restoreFocus=pending&&key!==pending.key?pending.focus:
      table.restore?.classList.contains("t2048-grid")?"grid":table.restore?.dataset.dir;
    if(pending&&key!==pending.key)table.pending=null;
    const root=element("section","root",box);
    root.setAttribute("aria-label","2048 数字拼板");
    table.root=root;table.snapshot=s;table.room=room;table.roomStatus=room.status;
    root.addEventListener("focusin",e=>{table.restore=e.target;});
    root.addEventListener("focusout",e=>{if(e.relatedTarget&&!root.contains(e.relatedTarget))table.restore=null;});
    const grid=element("div","grid",root);
    grid.setAttribute("role","grid");grid.setAttribute("aria-label","2048 棋盘");grid.tabIndex=0;
    for(let y=0;y<4;y++){
      const row=element("div","row",grid);row.setAttribute("role","row");
      for(let x=0;x<4;x++){
        const i=4*y+x,n=board[i],cell=element("div","cell",row);
        cell.setAttribute("role","gridcell");
        cell.setAttribute("aria-label",(n?n+" 方块":"空格")+"，第 "+(y+1)+" 行第 "+(x+1)+" 列");
        if(!n)continue;
        const stage=Math.log2(n)-1;
        cell.dataset.value=String(n);cell.dataset.stage=String(stage);
        cell.classList.add("has-tile");
        cell.style.setProperty("--panel-x",(stage%4)*100/3+"%");
        cell.style.setProperty("--panel-y",Math.floor(stage/4)*50+"%");
        cell.style.setProperty("--grain-pos",(x*23+y*19)+"% "+(stage*13)+"%");
        element("span","face",cell).ariaHidden="true";
        element("b","number",cell).textContent=String(n);
        if(motion.merged?.has(i))element("i","strike",cell).ariaHidden="true";
        if(motion.fresh?.has(i))cell.classList.add("t2048-new");
      }
    }
    const tray=element("div","tray",root);
    const scores=element("div","scores",tray);
    let best=Number(s.score)||0;
    try{
      const storageKey="fish.tile2048.best";
      best=Math.max(best,Number(localStorage.getItem(storageKey))||0);
      if(owner&&best>0)localStorage.setItem(storageKey,String(best));
    }catch(e){}
    for(const [id,name,value] of [["score","分数",s.score],["best","本机最佳分",best]]){
      const meter=element("div","meter",scores);
      meter.dataset.meter=id;meter.title=name;meter.setAttribute("role","img");
      meter.setAttribute("aria-label",name+" "+value);
      meter.innerHTML=icon(id);element("b","digits",meter).textContent=String(value);
    }
    const send=(dir,focus)=>{
      if(!current()||table.pending?.busy)return;
      const action={board,key,dir,focus,busy:true};
      table.pending=action;
      gameAPI("action",{room_id:rid,action:{op:"move",dir}}).then(result=>{
        action.busy=false;
        if(!result?.ok&&table.pending===action)table.pending=null;
      },()=>{if(table.pending===action)table.pending=null;});
    };
    const controls=element("div","controls",tray);controls.setAttribute("role","group");
    controls.setAttribute("aria-label","移动方向");
    for(const [dir,label] of Object.entries(dirs)){
      const b=element("button","btn",controls);b.type="button";b.dataset.dir=dir;
      b.setAttribute("aria-label","向"+label+"移动");b.textContent=arrows[dir];
      b.disabled=!active;b.onclick=()=>send(dir,b.matches(":focus-visible")?dir:null);
    }
    const help=element("details","help",tray);help.open=!!table.help;
    const summary=element("summary","help-key",help);summary.innerHTML=icon("help");
    summary.setAttribute("aria-label","玩法帮助");summary.title="玩法帮助";
    element("span","help-text",help).textContent="方向键或滑动拼板。相同数字相遇时合并，每块每步只合并一次。拼出 2048 获胜。";
    help.ontoggle=()=>{if(help.isConnected)table.help=help.open;};
    if(done){
      // Keep every tile readable at settlement. Scores stay on their meters.
      const seal=element("div","seal");
      controls.replaceWith(seal);
      const outcome=element("strong","outcome",seal);
      outcome.setAttribute("role","status");
      outcome.innerHTML=icon(s.status==="won"?"best":"stop");
      outcome.append(s.status==="won"?"达成 2048":"无路可走");
      // The room returns to 'created' after settlement. Keep the final puzzle
      // on the desk and use the ordinary start API for the owner's next round.
      table.observer?.disconnect();
      table.observer=new MutationObserver(()=>{
        if(!sameRoom()){table.observer.disconnect();return;}
        if(state.gst.room.status!=="created"||box.contains(root))return;
        box.replaceChildren(root);
        if(state.gst.room.owner_uid!==uid||seal.querySelector("button"))return;
        const again=element("button","again",seal);
        again.type="button";again.setAttribute("aria-label","再开一局");again.title="再开一局";
        again.innerHTML=icon("restart");
        again.onclick=()=>{
          if(!sameRoom()||state.gst.room.status!=="created"||again.disabled)return;
          again.disabled=true;
          gameAPI("start",{room_id:rid}).finally(()=>{again.disabled=false;});
        };
      });
      table.observer.observe(box,{childList:true});
    }
    const moveKey=e=>{
      const d={ArrowLeft:"left",ArrowRight:"right",ArrowUp:"up",ArrowDown:"down"}[e.key];
      if(d&&current()){e.preventDefault();send(d,"grid");}
    };
    grid.addEventListener("keydown",moveKey);
    if(active&&(restoreFocus||!table.started)&&document.activeElement===document.body){
      const target=restoreFocus&&restoreFocus!=="grid"?controls.querySelector('[data-dir="'+restoreFocus+'"]'):grid;
      target?.focus({preventScroll:true});
    }
    table.started=true;
    let pointer;
    grid.addEventListener("pointerdown",e=>{
      if(!current()||!e.isPrimary||e.button!==0)return;
      pointer={id:e.pointerId,x:e.clientX,y:e.clientY};
      grid.setPointerCapture(e.pointerId);grid.focus({preventScroll:true});
    });
    grid.addEventListener("pointerup",e=>{
      if(pointer?.id!==e.pointerId)return;
      const dx=e.clientX-pointer.x,dy=e.clientY-pointer.y;pointer=null;
      if(Math.max(Math.abs(dx),Math.abs(dy))>=24)
        send(Math.abs(dx)>Math.abs(dy)?dx>0?"right":"left":dy>0?"down":"up",null);
    });
    grid.addEventListener("lostpointercapture",()=>{pointer=null;});
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.t2048-root){max-height:calc(91dvh - 85px);min-width:0}
#gmain:has(.t2048-root)~#glog,#gmain:has(.t2048-root)>.gsec{display:none}
/* The retained board already has its own next-round control. */
#ghead:has(+ #gmain .t2048-again)>.gbtn{display:none}
.t2048-root,.t2048-root *{box-sizing:border-box}
.t2048-root{
 --grain:url("/game-art/tile2048-walnut-cut.webp");
 --ink:#30241f;--edge:#a87c50;--rail:#4a2e21;--metal:#c89b5d;
 position:relative;isolation:isolate;display:grid;grid-template-columns:minmax(0,1fr) minmax(148px,29%);
 align-items:center;gap:clamp(14px,3vw,30px);width:100%;max-width:800px;margin:auto;
 padding:clamp(14px,3.7vmin,32px);border:1px solid #58371f;border-radius:18px;
 background:linear-gradient(120deg,#eabe8f30,transparent 45%,#240e074d),var(--grain) center / cover;
 box-shadow:inset 0 2px 1px #ffe5ba9c,inset 0 -5px 2px #3a201b,inset 0 0 0 7px #783e1c33;
 color:var(--ink);font-family:Georgia,"Times New Roman",serif;
}
.t2048-root:before,.t2048-root:after{position:absolute;content:"";pointer-events:none;z-index:-1}
.t2048-root:before{inset:9px;border:1px solid #dba46f87;border-radius:11px;box-shadow:0 1px #46211c80}
.t2048-root:after{inset:5px;background:
 radial-gradient(circle at 7px 7px,#e2c48e 1.5px,#503525 2px,transparent 3px),
 radial-gradient(circle at calc(100% - 7px) 7px,#e2c48e 1.5px,#503525 2px,transparent 3px),
 radial-gradient(circle at 7px calc(100% - 7px),#e2c48e 1.5px,#503525 2px,transparent 3px),
 radial-gradient(circle at calc(100% - 7px) calc(100% - 7px),#e2c48e 1.5px,#503525 2px,transparent 3px)}
.t2048-grid{
 position:relative;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));width:100%;min-width:0;
 aspect-ratio:1;gap:clamp(4px,.9vw,8px);padding:clamp(8px,1.6vw,15px);border-radius:11px;
 border:2px solid #503324;background:linear-gradient(#351c1177,#29150770),var(--grain) center / cover;
 box-shadow:0 2px 0 #d4a873,0 -1px 2px #351b0e,inset 0 2px 9px #2f130cf2,inset 0 0 0 4px #6a4027;
 touch-action:none;user-select:none;-webkit-user-select:none;align-self:center;container-type:inline-size
}
.t2048-row{display:contents}
.t2048-cell{position:relative;display:grid;place-items:center;min-width:0;aspect-ratio:1;border-radius:6px;
 background:linear-gradient(135deg,#3a211a5c,#a579481c);
 box-shadow:inset 0 2px 6px #26140dc9,0 1px 0 #d8ac764d}
.t2048-cell.has-tile{--face:#e8cda4;--letter:#35251f;--angle:0deg;--step:9px;
 color:var(--letter);border:1px solid #38241a94;
 background:linear-gradient(135deg,#ffffff30,transparent 60%,#281b1820),var(--face);
 box-shadow:inset 0 2px 1px #fff7dfad,inset 0 -4px 1px #51332569,0 2px 3px #281a15ab}
.t2048-face{position:absolute;inset:2px 2px 4px;overflow:hidden;border-radius:inherit;pointer-events:none}
.t2048-face:before,.t2048-face:after{content:"";position:absolute;inset:0}
.t2048-face:before{background:var(--grain) var(--grain-pos) / 260% 235%;mix-blend-mode:multiply;opacity:.27}
.t2048-face:after{inset:4px;border:1px solid currentColor;opacity:.43;
 background:repeating-linear-gradient(var(--angle),transparent 0 calc(var(--step) - 1px),currentColor calc(var(--step) - 1px) var(--step));
 clip-path:polygon(0 0,100% 0,100% 20%,91% 20%,91% 9%,15% 9%,9% 15%,9% 87%,17% 94%,93% 94%,100% 83%,100% 100%,0 100%)}
.t2048-cell[data-stage="1"]{--face:#d6a16c;--angle:45deg;--step:7px}
.t2048-cell[data-stage="2"]{--face:#a06040;--letter:#fff3d6;--angle:90deg;--step:7px}
.t2048-cell[data-stage="3"]{--face:#533e32;--letter:#fff0cb;--angle:-45deg;--step:7px}
.t2048-cell[data-stage="4"]{--face:#e3bf76;--angle:25deg;--step:6px}
.t2048-cell[data-stage="5"]{--face:#8e4233;--letter:#fff3d6;--angle:65deg;--step:5px}
.t2048-cell[data-stage="6"]{--face:#474939;--letter:#fff1cf;--angle:-65deg;--step:6px}
.t2048-cell[data-stage="7"]{--face:#ceb9a2;--angle:38deg;--step:4px}
.t2048-cell[data-stage="8"]{--face:#794b39;--letter:#fff3d6;--angle:-28deg;--step:4px}
.t2048-cell[data-stage="9"]{--face:#373138;--letter:#ffe6ac;--angle:83deg;--step:4px}
.t2048-cell[data-stage="10"]{--face:#efd48d;--angle:-12deg;--step:3px}
.t2048-number{position:relative;line-height:1;letter-spacing:-.045em;font:bold clamp(25px,10cqw,54px)/1 Georgia,serif;
 text-shadow:0 1px 0 #fff3;z-index:1}
.t2048-cell:is([data-stage="6"],[data-stage="7"],[data-stage="8"]) .t2048-number{font-size:7.5cqw}
.t2048-cell:is([data-stage="9"],[data-stage="10"]) .t2048-number{font-size:6.6cqw}
.t2048-tray{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:clamp(10px,2.4vw,24px);min-width:0}
.t2048-scores{display:flex;flex-direction:column;gap:7px;width:100%;max-width:166px}
.t2048-meter{display:flex;align-items:center;gap:8px;padding:6px 10px;min-height:45px;border:1px solid #402c23;border-radius:5px;
 color:#3d2b20;background:linear-gradient(103deg,#d3ae77,#ebcc98 46%,#bc925c);box-shadow:inset 0 1px #ffe2b3,0 2px 2px #4023199c}
.t2048-meter svg,.t2048-help-key svg,.t2048-seal svg{width:21px;height:21px;flex:none}
.t2048-digits{display:block;margin:auto;font:600 clamp(20px,4vw,29px)/1.1 Georgia,serif;font-variant-numeric:tabular-nums}
.t2048-controls{--key:clamp(43px,3.7vw,49px);display:grid;grid-template-columns:repeat(3,var(--key));grid-template-rows:repeat(2,var(--key));gap:3px;justify-content:center}
#gmain .t2048-root .t2048-btn,.t2048-root .t2048-help-key,#gmain .t2048-root .t2048-again{
 display:grid;place-items:center;cursor:pointer;touch-action:manipulation;
 width:100%;height:100%;padding:0;min-width:0;min-height:0;border:1px solid #3e2b21;border-radius:8px;
 color:#f4dfb1;background:linear-gradient(145deg,#5d4836,#32271e);box-shadow:inset 0 0 0 2px #948064,0 2px 1px #331b13;
 font:600 24px/1 Georgia,serif
}
.t2048-btn[data-dir="up"]{grid-column:2}.t2048-btn[data-dir="left"]{grid-column:1;grid-row:2}
.t2048-btn[data-dir="down"]{grid-column:2;grid-row:2}.t2048-btn[data-dir="right"]{grid-column:3;grid-row:2}
.t2048-root .t2048-btn:disabled{opacity:.45}
.t2048-help{position:relative;justify-self:end}
.t2048-root .t2048-help-key,#gmain .t2048-root .t2048-again{width:44px;height:44px;border-radius:50%}
.t2048-help-key::-webkit-details-marker{display:none}
.t2048-help-text{position:absolute;bottom:calc(100% + 8px);right:0;z-index:6;width:min(210px,65vw);padding:12px;
 background:#fff6df;color:#2f2727;border:1px solid #735444;border-radius:7px;font:14px/1.5 system-ui}
.t2048-root :focus-visible{outline:2px solid #e6c98a;outline-offset:2px}
body[data-game-appearance="anime"] .t2048-root :focus-visible{outline:2px solid #42878f}
.t2048-seal{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:7px;
 width:100%;max-width:166px;min-height:calc(2 * clamp(43px,3.7vw,49px) + 3px);padding:6px;
 background:#e9cfa4;border:3px double #553a26;color:#36261b;box-shadow:0 3px 10px #0007;border-radius:8px}
.t2048-outcome{display:flex;align-items:center;gap:5px;font:700 15px/1.25 system-ui,sans-serif;white-space:nowrap}
.t2048-new .t2048-number{animation:t2048-new .25s ease-out}
@keyframes t2048-new{from{opacity:0;transform:scale(.6)}}
.t2048-strike{position:absolute;z-index:2;pointer-events:none;inset:3%;border:2px solid #f9d895;border-radius:inherit;animation:t2048-ring .38s ease-out both}
@keyframes t2048-ring{from{transform:scale(.7);opacity:1}to{transform:scale(1.08);opacity:0}}

body[data-game-appearance="anime"] .t2048-root{
 --ink:#2c2732;--spot:#df514b;--paper:#fff5db;
 color:var(--ink);border:3px solid var(--ink);border-radius:3px;
 background:radial-gradient(circle,#5d516929 .8px,transparent 1px) 1px 2px / 5px 5px,
 linear-gradient(112deg,#e6d9c8,#fff4de 57%,#f8d98a);
 box-shadow:inset 0 0 0 6px #fcf4df,inset 0 0 0 8px #342c3b;
}
body[data-game-appearance="anime"] .t2048-root:before{inset:12px;border:0;border-radius:0;box-shadow:none;
 background:linear-gradient(135deg,#de5649 0 13px,transparent 13px) top left / 32px 28px no-repeat,
 repeating-linear-gradient(141deg,transparent 0 4px,#3b3045 5px 6px) bottom right / 68px 14px no-repeat}
body[data-game-appearance="anime"] .t2048-root:after{inset:0;background:none}
body[data-game-appearance="anime"] .t2048-grid{
 padding:clamp(6px,1.15vw,10px);border:3px solid #282333;border-radius:1px;background:#fffbeb;
 box-shadow:4px 5px 0 #362e3b;gap:clamp(3px,.6vw,6px)
}
body[data-game-appearance="anime"] .t2048-cell{
 border:1px solid #8e8594;border-radius:0;
 background:radial-gradient(circle,#cfc1c5 .7px,transparent 1px) 0 0 / 5px 5px,#f1e9e3;
 box-shadow:none
}
body[data-game-appearance="anime"] .t2048-cell.has-tile{border:2px solid #302b36;background:#efe5d1}
body[data-game-appearance="anime"] .t2048-cell:nth-child(2n){background-position:2px 2px}
/* One fixed portrait for each power of two. The printed number has its own
   strip below the picture, clear of the figure at phone scale. */
body[data-game-appearance="anime"] .t2048-face{
 inset:0 0 25%;border-radius:0;
 background:url("/game-art/tile2048-ink-chronicle.webp") var(--panel-x) var(--panel-y) / 400% 300% no-repeat
}
body[data-game-appearance="anime"] .t2048-face:before,
body[data-game-appearance="anime"] .t2048-face:after{display:none}
body[data-game-appearance="anime"] .t2048-root .t2048-cell .t2048-number{
 position:absolute;inset:75% 0 0;z-index:3;display:grid;place-items:center;margin:0;padding:0;
 border-top:1px solid #342c3c;background:#fff6de;color:#241f2b;
 font:italic 900 clamp(14px,5.4cqw,27px)/.92 system-ui,sans-serif;
 font-variant-numeric:tabular-nums;letter-spacing:-.035em;text-shadow:none
}
body[data-game-appearance="anime"] .t2048-root .t2048-cell:is([data-stage="4"],[data-stage="5"],[data-stage="6"],[data-stage="7"]) .t2048-number{
 background:#ffe3ce
}
body[data-game-appearance="anime"] .t2048-root .t2048-cell:is([data-stage="8"],[data-stage="9"]) .t2048-number{
 background:#263949;color:#fff2d6
}
body[data-game-appearance="anime"] .t2048-root .t2048-cell[data-stage="10"] .t2048-number{
 background:#902f31;color:#fff9e6
}
@media(prefers-reduced-motion:no-preference){
 body[data-game-appearance="anime"] .t2048-cell:has(>.t2048-strike) .t2048-face{
  transform-origin:center bottom;animation:t2048-unfold .36s cubic-bezier(.2,.7,.2,1)}
 @keyframes t2048-unfold{
  from{transform:scale(.82,.92);filter:brightness(1.35)}
  60%{transform:scale(1.025,1.015)}
  to{transform:scale(1)}
 }
}
body[data-game-appearance="anime"] .t2048-meter{position:relative;border:2px solid var(--ink);border-radius:0;background:#faf1d7;box-shadow:3px 3px 0 var(--ink);transform:rotate(-1deg)}
body[data-game-appearance="anime"] .t2048-meter[data-meter="best"]{background:#ffd872;transform:rotate(1deg)}
body[data-game-appearance="anime"] .t2048-digits{font:italic 900 clamp(21px,4vw,31px)/1 system-ui,sans-serif;letter-spacing:-.06em}
body[data-game-appearance="anime"] #gmain .t2048-root :is(.t2048-btn,.t2048-help-key,.t2048-again){
 background:#fbf4dc;color:var(--ink);border:2px solid var(--ink);border-radius:2px;box-shadow:3px 3px 0 var(--ink);font:bold 27px/1 system-ui}
body[data-game-appearance="anime"] .t2048-root .t2048-help-key{transform:rotate(-7deg);background:#e36759}
body[data-game-appearance="anime"] .t2048-strike{inset:-7%;border:0;border-radius:0;animation:t2048-ring .48s ease-out both}
body[data-game-appearance="anime"] .t2048-strike:before{
 content:"";position:absolute;inset:0;background:repeating-conic-gradient(from 3deg,#241c2b 0deg 3deg,transparent 4deg 16deg);
 mask:radial-gradient(ellipse,transparent 44%,#000 63%)}
body[data-game-appearance="anime"] .t2048-strike:after{
 content:"";position:absolute;right:-5%;top:-7%;width:65%;height:58%;background:#e64a37;
 clip-path:polygon(0 88%,56% 0,20% 70%,94% 10%,42% 80%,100% 53%,51% 99%,59% 78%,21% 97%,35% 69%);
 filter:drop-shadow(1px 1px 0 #302632)}
body[data-game-appearance="anime"] .t2048-seal{border:3px solid var(--ink);border-radius:0;background:#ffd872;box-shadow:5px 5px 0 var(--ink)}
.t2048-root button:active:enabled{transform:translateY(2px)}
@media(max-width:600px){
 .t2048-root{grid-template-columns:minmax(0,1fr);gap:11px;padding:17px 14px 14px}
 .t2048-tray{display:grid;grid-template-columns:1fr auto;grid-template-rows:auto auto;gap:9px;align-items:center}
 .t2048-scores{grid-column:1/-1;flex-direction:row;max-width:none}
 .t2048-meter{flex:1;min-width:0;min-height:37px;padding:3px 8px}
 .t2048-controls{grid-column:1/-1;grid-row:2;justify-self:center;--key:44px}
 .t2048-seal{grid-column:1;grid-row:2;flex-direction:row;justify-self:center;min-height:65px;margin-block:13px;max-width:196px;gap:12px}
 .t2048-help{grid-column:2;grid-row:2;align-self:end}
 .t2048-root .t2048-help-key{width:42px;height:44px}
}
@media(prefers-reduced-motion:reduce){.t2048-new .t2048-number,.t2048-strike{animation:none}.t2048-strike{display:none}}
"""
