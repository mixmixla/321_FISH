"""Board presentation for the existing lingdi snapshots."""

WEB_JS = r"""
(() => {
  const node=(tag,cls,text)=>{
    const e=document.createElement(tag);
    e.className=cls;
    if(text!=null)e.textContent=text;
    return e;
  };
  const button=(cls,label,enabled,click)=>{
    const b=node("button",cls);
    b.type="button";b.title=label;b.disabled=!enabled;
    b.setAttribute("aria-label",label);
    if(enabled)b.onclick=click;
    return b;
  };
  // Only fixed drawing fragments and palette values enter the SVG.
  function art(cls,drawing){
    const e=node("span",cls);
    e.setAttribute("aria-hidden","true");
    e.innerHTML='<svg viewBox="0 0 64 64" stroke-linejoin="round" stroke-linecap="round">'+drawing+'</svg>';
    return e;
  }
  function drag(b,board,valid,drop){
    let origin=null,over=null;
    const clear=()=>{over?.classList.remove("lingdi-hover");over=null;};
    b.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0)return;
      b.setPointerCapture(e.pointerId);origin=[e.clientX,e.clientY];
    };
    b.onpointermove=e=>{
      if(!origin||!e.isPrimary)return;
      clear();
      const t=document.elementFromPoint(e.clientX,e.clientY)?.closest(".lingdi-cell");
      if(t&&board.contains(t)&&valid(t.dataset.key)){
        over=t;t.classList.add("lingdi-hover");
      }
    };
    b.onlostpointercapture=b.onpointercancel=()=>{clear();origin=null;};
    b.onpointerup=e=>{
      if(!origin||!e.isPrimary)return;
      const moved=Math.hypot(e.clientX-origin[0],e.clientY-origin[1])>6;
      clear();origin=null;
      if(!moved)return;
      const t=document.elementFromPoint(e.clientX,e.clientY)?.closest(".lingdi-cell");
      if(t&&board.contains(t)&&valid(t.dataset.key))drop(t.dataset.key);
    };
  }
  const types={c:"城",r:"路",f:"场"},dirs=["N","E","S","W"];
  const adjacent=key=>{
    const [r,c]=key.split(",").map(Number);
    return [[r-1,c],[r,c+1],[r+1,c],[r,c-1]].map(p=>p.join(","));
  };
  function main(edges){
    const values=dirs.map(k=>edges[k]);
    const count=t=>values.filter(v=>v===t).length;
    return values.reduce((a,b)=>count(a)>=count(b)?a:b);
  }
  // As in _region, the most frequent edge defines a tile's component.
  // Equal counts use the first edge in N,E,S,W order, after rotation.
  function canOwn(cells,key,uid){
    if(!cells[key]||cells[key].owner!=null)return false;
    const kind=main(cells[key].edges),seen=new Set([key]);
    for(const at of seen){
      if(cells[at].owner!=null&&cells[at].owner!==uid)return false;
      for(const next of adjacent(at))if(cells[next]&&main(cells[next].edges)===kind)seen.add(next);
    }
    return true;
  }
  function tile(edges,anime,large=false){
    const grass=anime?"#69d9b9":"#9dc866",brick=anime?"#ed81b7":"#c76738";
    const road=anime?"#b6e6ff":"#ffedbe",line=anime?"#494795":"#785035";
    const paths={
      c:'<path d="M9 0H55V10L45 20H19L9 10Z" fill="'+brick+'"/><path d="M10 1V10L19 20H45L54 10V1 M20 14V9H26V14H38V9H44V14" fill="none" stroke="'+line+'" stroke-width="2.7"/>',
      r:'<path d="M32 0V32" stroke="'+line+'" stroke-width="17"/><path d="M32 0V32" stroke="'+road+'" stroke-width="12"/><path d="M32 2V18" stroke="'+line+'" stroke-width="2" stroke-dasharray="3 5"/>',
      f:anime?'<path d="M32 2L35 9L42 11L35 14L32 20L29 14L22 11L29 9Z" fill="#fffdd1"/>':
        '<path d="M28 13L24 8M33 13V5M38 13L42 8" stroke="#46754b" stroke-width="3"/>'
    };
    let drawing='<path fill="'+grass+'" d="M0 0H64V64H0Z"/><path fill="#f8ffab" opacity=".38" d="M0 0H64L0 64Z"/>';
    dirs.forEach((d,i)=>drawing+='<g transform="rotate('+(i*90)+' 32 32)">'+paths[edges[d]]+'</g>');
    const emblem={
      c:'<path d="M19 43V26H45V43Z" fill="#fff1c7"/><path d="M16 29L32 14L48 29Z" fill="'+brick+'"/><path d="M28 43V36Q32 29 36 36V43" fill="'+line+'"/>',
      f:'<path d="M32 42V29M32 38Q18 37 20 24Q32 24 32 38Q32 22 45 21Q46 36 32 38" fill="#4e9951"/>',
      r:'<circle cx="32" cy="32" r="10" fill="'+road+'"/><path d="M25 32H39L33 26M39 32L33 38" fill="none"/>'
    };
    drawing+='<g stroke="'+line+'" stroke-width="2.8">'+emblem[main(edges)]+'</g>';
    const e=art("lingdi-tile",drawing);
    if(large)dirs.forEach(d=>e.append(node("b","lingdi-edge lingdi-"+d,types[edges[d]])));
    return e;
  }
  function pawn(color,anime){
    const body=anime?'M12 29L13 4L26 14H38L52 4L53 29L47 37L54 55Q33 63 10 55L17 37Z':
      'M20 26A13 13 0 1 1 44 26L58 33L53 43L45 40L50 57H37L32 49L27 57H14L19 40L11 43L6 33Z';
    const e=art("lingdi-pawn",'<path d="'+body+'" fill="currentColor" stroke="#262039" stroke-width="4"/>'+
      (anime?'<path d="M24 23V27M40 23V27" stroke="#36243f" stroke-width="4"/><path d="M32 33L41 42L32 51L23 42Z" fill="#fff0ad"/>':
        '<path d="M23 31L32 39L41 31M26 13L29 11" stroke="#fff8dc" stroke-width="4" fill="none"/>'));
    e.style.color=color;return e;
  }
  const frames=new WeakMap();
  GRENDER.lingdi=function(box,s){
    const room=state.gst.room, uid=state.uid, token=state.token, round=room.round;
    const anime=gameAppearance()==="anime", end=s.winner_uid!=null;
    const member=s.players.includes(uid)&&room.players.includes(uid)&&!room.spectators?.includes(uid);
    const root=node("section","lingdi-table"+(anime?" lingdi-magic":""));
    box.append(root);
    const fresh=()=>root.isConnected&&state.groom===room.room_id&&state.uid===uid&&state.token===token&&
      state.gst?.room===room&&state.gst.state===s&&room.round===round;
    const repaint=(selector)=>{
      if(!fresh())return;
      renderGamePanel();
      if(selector)box.querySelector(selector)?.focus({preventScroll:true});
    };
    function send(action){
      if(!fresh()||!active||v.sending)return;
      v.sending=true;v.failed=false;repaint();
      function retry(){
        v.sending=false;v.failed=true;
        if(state.groom===room.room_id&&state.token===token&&state.gst?.state===s)renderGamePanel();
      }
      gameAPI("action",{room_id:room.room_id,action}).then(reply=>{if(!reply?.ok)retry();},retry);
    }
    const head=node("header","lingdi-head"),seats=node("div","lingdi-seats"),board=node("div","lingdi-board");
    const tools=node("div","lingdi-tools"),foot=node("footer","lingdi-foot"),status=node("span","lingdi-status");
    status.setAttribute("role","status");
    board.style.setProperty("--n",s.size);
    if(!frames.has(s))frames.set(s,{rot:0,at:null,target:null});
    const v=frames.get(s);
    const active=member&&s.turn_uid===uid&&room.status==="playing"&&!end&&!!s.current&&!v.sending;
    const color=u=>["#ff713f","#58aefa","#d984f6","#f5c727"][s.players.indexOf(u)];
    const edges=s.current&&Object.fromEntries(dirs.map((d,i)=>[d,s.current.edges[dirs[(i-v.rot+4)%4]]]));
    const empty=!Object.keys(s.board).length;
    function legal(key){
      if(!active||s.board[key])return false;
      let touch=empty;
      for(const [i,k] of adjacent(key).entries()){
        if(!s.board[k])continue;
        touch=true;
        if(s.board[k].edges[dirs[(i+2)%4]]!==edges[dirs[i]])return false;
      }
      return touch;
    }
    if(empty)board.classList.add("lingdi-start");
    const cells=v.at?{...s.board,[v.at]:{edges,owner:null}}:s.board;
    const available=active&&s.meeples[uid]>0;
    const owned=v.target==="self"?v.at:v.target;
    const allowed=available&&owned!=null&&canOwn(cells,owned,uid);
    const ready=active&&v.at!=null&&legal(v.at)&&(!v.target||allowed);
    const pick=key=>{
      if(!fresh()||!legal(key))return;
      v.at=key;v.failed=false;
      if(v.target&&v.target!=="self")v.target=null;
      repaint(".lingdi-place:enabled");
    };
    const turn=end?gnick(s.winner_uid)+" 获胜":active?"轮到你":gnick(s.turn_uid)+" 行动中";
    head.append(node("b","",anime?"星野领地":"领地"),node("span","",turn),node("small","","余牌 "+s.deck_left));
    for(const u of s.players){
      const seat=node("div","lingdi-seat"+(u===s.turn_uid?" lingdi-turn":""));
      seat.append(node("b","lingdi-name",gnick(u)),pawn(color(u),anime),node("span","lingdi-stock","×"+s.meeples[u]),node("strong","",s.score[u]+"分"));
      seat.title=gnick(u)+"，米宝 "+s.meeples[u]+"，"+s.score[u]+"分";seats.append(seat);
    }
    let count=0;
    for(let r=0;r<s.size;r++)for(let c=0;c<s.size;c++){
      const key=r+","+c,t=cells[key],staged=key===v.at,ok=legal(key);
      const claim=!!(available&&v.at&&s.board[key]&&canOwn(cells,key,uid));
      if(ok)count++;
      let label="坐标 "+key;
      if(t)label+="，北东南西 "+dirs.map(d=>types[t.edges[d]]).join("、")+"，主地型 "+types[main(t.edges)];
      if(t?.owner!=null)label+="，"+gnick(t.owner)+" 的米宝";
      if(claim)label+="，可放米宝";
      if(ok)label+=staged?"，已预放，再点取消":"，可预放";
      const b=button("lingdi-cell",label,ok||claim,()=>{
        if(!fresh())return;
        if(claim){v.failed=false;v.target=v.target===key?null:key;repaint(".lingdi-place:enabled");}
        else if(staged){v.failed=false;v.at=null;v.target=null;repaint();}
        else pick(key);
      });
      b.dataset.key=key;b.dataset.ldr=r;b.dataset.ldc=c;
      if(ok)b.classList.add("lingdi-open");
      if(claim)b.classList.add("lingdi-claimable");
      if(staged)b.classList.add("lingdi-preview");
      if(t){
        b.dataset.edges=dirs.map(d=>t.edges[d]).join("");
        b.append(tile(t.edges,anime));
        if(t.owner!=null){b.dataset.owner=t.owner;b.append(pawn(color(t.owner),anime));}
        if(key===owned&&allowed){b.append(pawn(color(uid),anime));b.classList.add("lingdi-draft");}
      }else if(ok){
        b.append(node("span","lingdi-dot",empty&&r===4&&c===4?"✥":"+"));
      }else if((r*11+c*5)%7===0){
        b.append(art("lingdi-grove",anime?'<path fill="#dbb7ff" d="M32 5L38 23L57 30L38 37L32 57L26 37L7 30L26 23Z"/>':
          '<path d="M5 48L20 15L35 48ZM26 48L44 6L62 48Z" fill="#749357"/><path d="M20 47V55M44 47V55" stroke="#766842" stroke-width="4"/>'));
      }
      board.append(b);
    }
    if(edges&&!end){
      const face=button("lingdi-face","当前板块，北东南西 "+dirs.map(d=>types[edges[d]]).join("、")+"，点按旋转或拖到空格",active,rotate);
      face.append(tile(edges,anime,true));tools.append(face);
      if(active)drag(face,board,legal,pick);
      function rotate(){
        if(!fresh())return;
        v.rot=(v.rot+1)%4;v.at=null;v.failed=false;
        if(v.target!=="self")v.target=null;
        repaint(".lingdi-rotate");
      }
      const rb=button("lingdi-rotate","顺时针旋转 90 度",active,rotate);
      rb.textContent="↻ "+v.rot*90+"°";
      const mb=button("lingdi-toggle","在新板块上放米宝",available,()=>{
        if(!fresh())return;
        v.failed=false;v.target=v.target?null:"self";repaint(".lingdi-toggle");
      });
      mb.setAttribute("aria-pressed",!!v.target);
      if(member)mb.append(pawn(color(uid),anime));
      mb.append(node("span","",v.target?(v.target==="self"?"随板":"旧地"):"米宝"));
      tools.append(rb);if(member)tools.append(mb);
    }
    const pass=button("lingdi-pass","跳过本手",active,()=>send({op:"pass"}));
    pass.textContent="跳过";
    const place=button("lingdi-place",(v.failed?"重试放置":"确认放置")+(owned?"，米宝 "+owned:""),ready,()=>{
      if(!ready)return;
      const [r,c]=v.at.split(",").map(Number);
      const action={op:"place",r,c,rot:v.rot};
      if(v.target)action.meeple=v.target;
      send(action);
    });
    place.textContent=v.failed?"重试":"放置";
    status.textContent=end?turn:v.sending?"提交中…":!member?"观战 · "+turn:!active?turn:v.failed?"未放置，可重试":
      v.at&&v.target&&!allowed?"已有对方米宝，请取消随板":v.at?(owned?"米宝 → "+owned:available?"可点无主地块放米宝":"米宝已用完"):
      count?(empty?"任选空格预放":"可放 "+count+" 格"):"试试旋转或跳过";
    foot.append(status);
    if(member&&!end)foot.append(pass,place);
    const play=node("div","lingdi-play");
    play.append(board,tools);root.append(head,seats,play,foot);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.lingdi-table){max-height:calc(90dvh - 125px)}
#gpanel .card:has(.lingdi-table) #glog{max-height:53px}
.lingdi-table{container-type:inline-size;border:2px solid var(--rim);border-radius:13px;overflow:hidden;background:var(--wood);color:var(--ink);font:14px/1.3 "Microsoft YaHei UI",sans-serif}
.lingdi-table *{box-sizing:border-box}
.lingdi-table svg{width:100%;height:100%;display:block}
#gmain .lingdi-table button{display:flex;position:relative;align-items:center;justify-content:center;color:inherit;cursor:pointer;padding:0;margin:0;border:0;border-radius:0;background:none;box-shadow:none;font:inherit;touch-action:manipulation;opacity:1;transform:none}
#gmain .lingdi-table button:disabled{cursor:default}
#gmain .lingdi-table button:focus-visible{outline:3px solid #ee841f;outline-offset:-3px;z-index:3}
.lingdi-head,.lingdi-seat,.lingdi-tools,.lingdi-foot{display:flex;align-items:center;gap:6px}
.lingdi-head,.lingdi-foot{padding:7px 10px}
.lingdi-head,.lingdi-foot,.lingdi-tools{background:var(--wood)}
.lingdi-head b{letter-spacing:.06em;font-size:16px}
.lingdi-head small{margin-left:auto;font-size:12px}
.lingdi-head span,.lingdi-name,.lingdi-status{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.lingdi-seats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;padding:6px}
.lingdi-seat,#gmain .lingdi-table .lingdi-seat{color:var(--wood);background:var(--ink);padding:5px 7px;gap:4px;border-radius:7px;font-size:13px;justify-content:flex-start}
.lingdi-turn,#gmain .lingdi-table .lingdi-turn{background:#ffdf84}
.lingdi-name{margin-right:auto}
.lingdi-seat strong{font-variant-numeric:tabular-nums;white-space:nowrap}
.lingdi-board{width:100%;display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));grid-template-rows:repeat(var(--n),minmax(0,1fr));aspect-ratio:1;gap:1px;padding:6px;border:2px solid var(--rim);border-radius:9px}
#gmain .lingdi-table .lingdi-cell{min-width:0;min-height:0;overflow:hidden;border-radius:2px}
#gmain .lingdi-table .lingdi-cell.lingdi-hover,#gmain .lingdi-table .lingdi-cell:enabled:hover{box-shadow:inset 0 0 0 3px #ffb83a}
.lingdi-table .lingdi-cell.lingdi-preview:after{content:"";position:absolute;inset:0;border:3px solid #ffb828;pointer-events:none}
.lingdi-status{flex:1;font-size:13px}
.lingdi-tools{padding:6px 8px;justify-content:center}
#gmain .lingdi-table :is(.lingdi-rotate,.lingdi-pass,.lingdi-place,.lingdi-toggle){border:1px solid var(--rim);border-radius:8px;min-height:42px;padding:5px 10px;font-weight:bold;background:var(--ink);color:var(--wood);gap:3px}
#gmain .lingdi-table .lingdi-pass{background:none;color:var(--ink);font-size:13px}
#gmain .lingdi-table .lingdi-place{background:#ffdb76;color:#44281f;min-width:75px}
#gmain .lingdi-table :is(.lingdi-rotate,.lingdi-pass,.lingdi-place,.lingdi-toggle):disabled{opacity:.55}
#gmain .lingdi-table :is(.lingdi-rotate,.lingdi-pass,.lingdi-place,.lingdi-toggle):enabled:hover{outline:2px solid #ffc659}
.lingdi-play{padding:0 6px}
@container(min-width:595px){
 .lingdi-play{display:grid;grid-template-columns:minmax(0,1fr) 194px;gap:8px;padding:4px 10px 10px;max-width:686px;margin:auto}
 .lingdi-tools{flex-direction:column;gap:14px}
 .lingdi-foot{border-top:1px solid var(--rim)}
 .lingdi-status{font-size:15px}
}
@container(max-width:400px){
 .lingdi-head b{font-size:15px}
 .lingdi-head,.lingdi-foot{padding:5px 7px}
 .lingdi-seat,#gmain .lingdi-table .lingdi-seat{padding:4px 5px;font-size:12px}
 .lingdi-tools{padding:5px 0}
}
.lingdi-table{--rim:#b0844d;--wood:#403120;--ink:#fff2cf;background:repeating-linear-gradient(3deg,#594026,#634829 6px,#594026 9px)}
.lingdi-table.lingdi-magic{--rim:#9584d5;--wood:#2a254e;--ink:#f5eaff;background:linear-gradient(130deg,#353477,#8459a6)}
.lingdi-board{background:linear-gradient(45deg,#789365,#9da568)}
.lingdi-magic .lingdi-board{background:linear-gradient(35deg,#a16fbb,#5891d2)}
#gmain .lingdi-table .lingdi-cell{background:#e0db9a}
#gmain .lingdi-table .lingdi-cell:nth-child(2n){background:#d0d58a}
#gmain .lingdi-table.lingdi-magic .lingdi-cell{background:#353871;border-radius:15%}
#gmain .lingdi-table.lingdi-magic .lingdi-cell:nth-child(2n){background:#3e4388}
#gmain .lingdi-table .lingdi-cell.lingdi-open{background:#ffedb7}
#gmain .lingdi-table.lingdi-magic .lingdi-cell.lingdi-open{background:radial-gradient(ellipse at top,#7367c2,#393882)}
.lingdi-tile,.lingdi-grove{display:block;position:absolute;inset:0}
.lingdi-grove{inset:13%;opacity:.45}
.lingdi-dot{color:#825724;font-size:18px;font-weight:bold}
.lingdi-magic .lingdi-dot{color:#ffe8ac}
.lingdi-cell:nth-child(41) .lingdi-dot{font-size:24px}
.lingdi-open:not(:nth-child(41)) .lingdi-dot{opacity:.82}
.lingdi-open .lingdi-dot{line-height:1}

.lingdi-board.lingdi-start .lingdi-open:not(:nth-child(41)) .lingdi-dot{font-size:11px;opacity:.55}
.lingdi-pawn{display:block;width:26px;aspect-ratio:1;filter:drop-shadow(0 1px 0 white)}
.lingdi-seat .lingdi-pawn{width:21px;margin-right:-5px}
.lingdi-cell .lingdi-pawn{position:absolute;width:68%;filter:drop-shadow(0 0 2px white)}
.lingdi-cell.lingdi-draft .lingdi-pawn{filter:drop-shadow(0 0 3px yellow)}
.lingdi-claimable:before{content:"+";position:absolute;z-index:1;right:1px;bottom:1px;border-radius:50%;width:14px;line-height:14px;background:white;color:#194f51}
#gmain .lingdi-table .lingdi-face{width:80px;aspect-ratio:1;touch-action:none;border:2px solid #ffe9a3;box-shadow:0 3px 0 var(--rim);border-radius:7px;overflow:hidden;cursor:grab}
.lingdi-edge{position:absolute;transform:translate(-50%,-50%);border-radius:3px;font:700 11px/14px sans-serif;width:14px;background:#fff4cc;color:#332e2d}
.lingdi-N{left:50%;top:12%}.lingdi-S{left:50%;top:88%}.lingdi-W{left:12%;top:50%}.lingdi-E{left:88%;top:50%}
#gmain .lingdi-table .lingdi-toggle[aria-pressed=true]{background:#ffce50;box-shadow:inset 0 0 0 2px #fff3b6}
@container(min-width:595px){
 #gmain .lingdi-table .lingdi-face{width:135px}
 .lingdi-edge{font-size:15px;line-height:21px;width:21px}
 #gmain .lingdi-table :is(.lingdi-toggle,.lingdi-rotate){width:120px}
}
"""
