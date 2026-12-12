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
  // The three edges meet at the same points after each quarter turn. The
  // centre seal keeps its orientation so the dominant region is readable.
  function starTile(edges){
    const north={
      c:'<path d="M11 0H53V15L43 20H21L11 15Z" fill="#fa788d" stroke="#662c65" stroke-width="2"/>'+
        '<path d="M14 14V5H21V10H28V5H36V10H43V5H50V14" stroke="#fff1be" stroke-width="3" fill="none"/>'+
        '<path d="M16 18H48L44 22H20Z" fill="#9a4076"/>',
      r:'<path d="M32 0V32" stroke="#172d68" stroke-width="20"/>'+
        '<path d="M32 0V32" stroke="#68e7ff" stroke-width="15"/>'+
        '<path d="M32 0V31" stroke="#3880d7" stroke-width="9"/>'+
        '<path d="M32 2L35 10 32 18 29 10Z" fill="#fff9ba"/>',
      f:'<path d="M11 0Q20 11 32 6Q45 11 53 0" fill="#dcf894"/>'+
        '<path d="M32 17L19 10Q29 8 32 17Q35 8 45 10Z" fill="#27856e"/>'+
        '<path d="M32 2L36 9 32 16 28 9Z" fill="#ffffdc"/>'
    };
    const seals={
      c:'<path d="M19 43V30H45V43Z" fill="#fff1d2"/><path d="M16 31L22 22 28 31M36 31L42 22 48 31" fill="#ff7688"/>'+
        '<path d="M26 43V26H38V43" fill="#ffbdae"/><path d="M23 28L32 15 41 28Z" fill="#cf346c"/>'+
        '<path d="M29 43V38A3 3 0 0 1 35 38V43Z" fill="#573369"/>',
      f:'<path d="M32 46Q15 41 16 28Q26 28 32 38Q38 28 48 28Q49 41 32 46Z" fill="#57ce88"/>'+
        '<path d="M32 15L36 25 46 28 36 32 32 41 28 32 18 28 28 25Z" fill="#fff69e"/>',
      r:'<path d="M16 35L21 24 39 44 28 48Z" fill="#ffbc50"/>'+
        '<path d="M16 39L23 23 47 17 40 40 24 47Z" fill="#fffbc4"/>'+
        '<path d="M23 23L47 17 32 33Z" fill="#fa7794"/><path d="M23 44L32 33 40 40Z" fill="#64d3ff"/>'
    };
    const background='<path d="M0 0H64V64H0Z" fill="#78d9b5"/>'+
      '<path d="M0 18L18 0H45L0 45ZM64 20V46L46 64H20Z" fill="#b6edab"/>'+
      '<path d="M5 5H9M7 3V7M56 56H60M58 54V58" stroke="#fff8ab" stroke-width="2"/>';
    return background+dirs.map((d,i)=>'<g transform="rotate('+(i*90)+' 32 32)">'+north[edges[d]]+'</g>').join("")+
      '<g stroke="#3b2859" stroke-width="2.2">'+seals[main(edges)]+'</g>';
  }
  function landTile(edges){
    const grass="#9dc866",brick="#c76738",road="#ffedbe",line="#785035";
    const paths={
      c:'<path d="M9 0H55V10L45 20H19L9 10Z" fill="'+brick+'"/><path d="M10 1V10L19 20H45L54 10V1 M20 14V9H26V14H38V9H44V14" fill="none" stroke="'+line+'" stroke-width="2.7"/>',
      r:'<path d="M32 0V32" stroke="'+line+'" stroke-width="17"/><path d="M32 0V32" stroke="'+road+'" stroke-width="12"/><path d="M32 2V18" stroke="'+line+'" stroke-width="2" stroke-dasharray="3 5"/>',
      f:'<path d="M28 13L24 8M33 13V5M38 13L42 8" stroke="#46754b" stroke-width="3"/>'
    };
    let drawing='<path fill="'+grass+'" d="M0 0H64V64H0Z"/><path fill="#f8ffab" opacity=".38" d="M0 0H64L0 64Z"/>';
    dirs.forEach((d,i)=>drawing+='<g transform="rotate('+(i*90)+' 32 32)">'+paths[edges[d]]+'</g>');
    const emblem={
      c:'<path d="M19 43V26H45V43Z" fill="#fff1c7"/><path d="M16 29L32 14L48 29Z" fill="'+brick+'"/><path d="M28 43V36Q32 29 36 36V43" fill="'+line+'"/>',
      f:'<path d="M32 42V29M32 38Q18 37 20 24Q32 24 32 38Q32 22 45 21Q46 36 32 38" fill="#4e9951"/>',
      r:'<circle cx="32" cy="32" r="10" fill="'+road+'"/><path d="M25 32H39L33 26M39 32L33 38" fill="none"/>'
    };
    drawing+='<g stroke="'+line+'" stroke-width="2.8">'+emblem[main(edges)]+'</g>';
    return drawing;
  }
  function tile(edges,anime,large=false){
    const e=art("lingdi-tile",anime?starTile(edges):landTile(edges));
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
    // An independent chart behind the grid, with no hit target or seat data.
    if(anime)board.append(art("lingdi-chart",
      '<g fill="none" stroke="#d9c4ff" stroke-width=".2">'+
      '<circle cx="32" cy="32" r="26"/><circle cx="32" cy="32" r="25"/>'+
      '<circle cx="32" cy="32" r="19" stroke-dasharray=".35 .65"/>'+
      '<path d="M0 8Q19 15 21 64M64 56Q43 49 43 0M3 64L64 3" opacity=".6"/>'+
      '<path d="M32 4L35 25 51 13 39 29 60 32 39 35 51 51 35 39 32 60 29 39 13 51 25 35 4 32 25 29 13 13 29 25Z"/>'+
      '<path d="M8 15L17 8 19 20 12 25 6 22M46 49L51 42 58 47 55 53 49 56"/></g>'+
      '<g fill="#ffe6a0"><path d="M48 6A7 7 0 1 0 56 15A7.5 7.5 0 0 1 48 6"/>'+
      '<path d="M9 43L10 47 14 48 10 49 9 53 8 49 4 48 8 47Z"/>'+
      '<path d="M12 14L13 17 16 18 13 19 12 22 11 19 8 18 11 17Z"/>'+
      '<path d="M48 45L49 48 52 49 49 50 48 53 47 50 44 49 47 48Z"/>'+
      '<path d="M52 6L53 8 55 9 53 10 52 12 51 10 49 9 51 8Z"/>'+
      '<circle cx="8" cy="15" r=".6"/><circle cx="17" cy="8" r=".7"/><circle cx="19" cy="20" r=".55"/>'+
      '<circle cx="12" cy="25" r=".6"/><circle cx="6" cy="22" r=".65"/><circle cx="46" cy="49" r=".6"/>'+
      '<circle cx="51" cy="42" r=".7"/><circle cx="58" cy="47" r=".5"/><circle cx="55" cy="53" r=".6"/>'+
      '<circle cx="49" cy="56" r=".6"/></g>'));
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
        const centre=empty&&r===4&&c===4;
        if(anime&&centre)b.append(art("lingdi-compass",
          '<circle cx="32" cy="32" r="26" fill="#362268" stroke="#ffe497" stroke-width="3"/>'+
          '<path d="M32 3L38 26 60 32 38 38 32 61 26 38 4 32 26 26Z" fill="#ffe287"/>'+
          '<path d="M32 17L39 32 32 47 25 32Z" fill="#ff7599" stroke="white" stroke-width="2"/>'));
        else b.append(node("span","lingdi-dot",centre?"✥":"+"));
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
      rb.append(art("lingdi-turn-icon",'<path d="M47 18A22 22 0 1 0 53 37M48 4V21H31" stroke="currentColor" stroke-width="6" fill="none"/>'),
        node("span","","旋转 "+v.rot*90+"°"));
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
      v.at&&v.target&&!allowed?"对方已占，取消随板":v.at?(owned?"米宝 → "+owned:available?"可点米宝随板或选旧地":"米宝已用完"):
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
.lingdi-status{flex:1;font-size:13px;white-space:normal;overflow-wrap:anywhere}
.lingdi-tools{padding:6px 8px;justify-content:center;flex-wrap:wrap}
#gmain .lingdi-table :is(.lingdi-rotate,.lingdi-pass,.lingdi-place,.lingdi-toggle){border:1px solid var(--rim);border-radius:8px;min-height:42px;padding:5px 10px;font-weight:bold;background:var(--ink);color:var(--wood);gap:3px}
#gmain .lingdi-table .lingdi-pass{background:none;color:var(--ink);font-size:13px}
#gmain .lingdi-table .lingdi-place{background:#ffdb76;color:#44281f;min-width:75px}
#gmain .lingdi-table :is(.lingdi-rotate,.lingdi-pass,.lingdi-place,.lingdi-toggle):disabled{opacity:.55}
#gmain .lingdi-table :is(.lingdi-rotate,.lingdi-pass,.lingdi-place,.lingdi-toggle):enabled:hover{outline:2px solid #ffc659}
.lingdi-play{padding:0 6px}
@container(min-width:595px){
 .lingdi-play{display:grid;grid-template-columns:minmax(0,1fr) 194px;gap:8px;padding:4px 10px 10px;max-width:686px;margin:auto}
 .lingdi-tools{flex-direction:column;gap:14px;flex-wrap:nowrap}
 .lingdi-foot{border-top:1px solid var(--rim)}
 .lingdi-status{font-size:15px}
}
@container(max-width:400px){
 .lingdi-head b{font-size:15px}
 .lingdi-head,.lingdi-foot{padding:5px 7px}
 .lingdi-seat,#gmain .lingdi-table .lingdi-seat{padding:4px 5px;font-size:12px}
 .lingdi-tools{padding:5px 0}
 #gmain .lingdi-table :is(.lingdi-rotate,.lingdi-toggle){padding-inline:6px}
}
.lingdi-table{--rim:#b0844d;--wood:#403120;--ink:#fff2cf;background:repeating-linear-gradient(3deg,#594026,#634829 6px,#594026 9px)}
.lingdi-table.lingdi-magic{--rim:#9584d5;--wood:#2a254e;--ink:#f5eaff;background:linear-gradient(130deg,#353477,#8459a6)}
.lingdi-board{background:linear-gradient(45deg,#789365,#9da568)}
#gmain .lingdi-table .lingdi-turn-icon{width:19px;display:block}
.lingdi-magic .lingdi-head{background:linear-gradient(90deg,#352760,#292047)}
.lingdi-magic .lingdi-head b{color:#ffdf96;letter-spacing:.08em}
.lingdi-magic .lingdi-board{position:relative;isolation:isolate;
 background:radial-gradient(ellipse at 12% 100%,#bd70b1,transparent 60%),
 radial-gradient(ellipse at 94% 6%,#489abd,transparent 63%),#31276d;
 border-color:#e8c687;box-shadow:inset 0 0 0 2px #362061,inset 0 0 0 3px #d5ae8577}
.lingdi-chart{position:absolute;inset:4px;z-index:-1;pointer-events:none;opacity:.63}
.lingdi-compass{display:block;width:88%;aspect-ratio:1;pointer-events:none}
.lingdi-magic .lingdi-tools{background:linear-gradient(145deg,#39285a,#251e40);border-radius:9px}
.lingdi-magic .lingdi-foot{background:#251e40}
.lingdi-magic .lingdi-edge{color:#30224a;background:#fffae6;box-shadow:0 1px 0 1px #6d4072ab}
#gmain .lingdi-table .lingdi-cell{background:#e0db9a}
#gmain .lingdi-table .lingdi-cell:nth-of-type(2n){background:#d0d58a}
#gmain .lingdi-table.lingdi-magic .lingdi-cell{background:#170e4059;border-radius:3px;box-shadow:inset 0 0 0 1px #e3edff33}
#gmain .lingdi-table.lingdi-magic .lingdi-cell:nth-of-type(2n){background:#22164e47}
#gmain .lingdi-table .lingdi-cell.lingdi-open{background:#ffedb7}
#gmain .lingdi-table.lingdi-magic .lingdi-cell.lingdi-open{background:#dbb3ff0a;box-shadow:inset 0 0 0 1px #ffeaff52}
#gmain .lingdi-table.lingdi-magic .lingdi-board:not(.lingdi-start) .lingdi-open{
 background:#ffe196;color:#32195b;box-shadow:inset 0 0 0 2px #ffb64e}
.lingdi-magic .lingdi-board:not(.lingdi-start) .lingdi-open .lingdi-dot{font-size:20px;opacity:1;color:#43255f}
#gmain .lingdi-table .lingdi-cell:is(.lingdi-hover,:enabled:hover):after,
#gmain .lingdi-table .lingdi-cell.lingdi-preview:after{
 content:"";position:absolute;inset:0;border:3px solid #ffb828;box-shadow:inset 0 0 0 1px #6c321a;pointer-events:none}
@media(hover:none){
 #gmain .lingdi-table .lingdi-cell:hover:not(.lingdi-preview,.lingdi-hover):after{content:none}
}
/* Open each side of the preview at the join with neighbouring tiles. */
#gmain .lingdi-table .lingdi-cell.lingdi-preview:after{
 mask:linear-gradient(90deg,#000 29%,transparent 29% 71%,#000 71%),
      linear-gradient(#000 29%,transparent 29% 71%,#000 71%);mask-composite:intersect}
#gmain .lingdi-table.lingdi-magic .lingdi-cell.lingdi-preview:after{
 border:2px solid #fff9b6;box-shadow:inset 0 0 0 2px #ee5a8e}
#gmain .lingdi-table .lingdi-cell[data-edges]{border-radius:1px}
#gmain .lingdi-table .lingdi-cell:focus-visible{outline:3px solid #ffb828;outline-offset:1px}
#gmain .lingdi-table .lingdi-cell[data-edges] .lingdi-pawn{width:58%;background:#fffaec;box-shadow:0 0 0 1px #493831;border-radius:50%;filter:none}
#gmain .lingdi-table .lingdi-cell.lingdi-draft .lingdi-pawn{background:#ffda60;box-shadow:0 0 0 2px #502666}
.lingdi-tile,.lingdi-grove{display:block;position:absolute;inset:0}
.lingdi-grove{inset:13%;opacity:.45}
.lingdi-dot{color:#825724;font-size:18px;font-weight:bold}
.lingdi-magic .lingdi-dot{color:#ffe8ac}
.lingdi-cell:nth-of-type(41) .lingdi-dot{font-size:24px}
.lingdi-open:not(:nth-of-type(41)) .lingdi-dot{opacity:.82}
.lingdi-open .lingdi-dot{line-height:1}

.lingdi-board.lingdi-start .lingdi-open:not(:nth-of-type(41)) .lingdi-dot{font-size:11px;opacity:.55}
.lingdi-pawn{display:block;width:26px;aspect-ratio:1;filter:drop-shadow(0 1px 0 white)}
.lingdi-seat .lingdi-pawn{width:21px;margin-right:-5px}
.lingdi-cell .lingdi-pawn{position:absolute}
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
