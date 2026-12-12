"""Board presentation for the existing chengzhu snapshots."""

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
    const clear=()=>{over?.classList.remove("chengzhu-hover");over=null;};
    b.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0)return;
      b.setPointerCapture(e.pointerId);origin=[e.clientX,e.clientY];
    };
    b.onpointermove=e=>{
      if(!origin||!e.isPrimary)return;
      clear();
      const t=document.elementFromPoint(e.clientX,e.clientY)?.closest(".chengzhu-cell");
      if(t&&board.contains(t)&&valid(t.dataset.key)){
        over=t;t.classList.add("chengzhu-hover");
      }
    };
    b.onlostpointercapture=b.onpointercancel=()=>{clear();origin=null;};
    b.onpointerup=e=>{
      if(!origin||!e.isPrimary)return;
      const moved=Math.hypot(e.clientX-origin[0],e.clientY-origin[1])>6;
      clear();origin=null;
      if(!moved)return;
      const t=document.elementFromPoint(e.clientX,e.clientY)?.closest(".chengzhu-cell");
      if(t&&board.contains(t)&&valid(t.dataset.key))drop(t.dataset.key);
    };
  }
  const types={fd:"田",fo:"林",mo:"山",wa:"水",gr:"牧"};
  const nearby=(x,y)=>[[x-1,y],[x+1,y],[x,y-1],[x,y+1]];
  const coordinates=(key,k)=>{
    const [r,c]=key.split(",").map(Number);
    return [[r,c],[r+k,c+1-k]];
  };
  // Count each orthogonal component once. This is an estimate until settlement.
  function score(cells){
    let total=0;
    const used=new Set();
    for(const start of Object.keys(cells)){
      if(used.has(start))continue;
      const group=new Set([start]);
      let crowns=0;
      for(const key of group){
        used.add(key);
        crowns+=cells[key].crown;
        for(const next of nearby(...key.split(",").map(Number))){
          if(cells[next]?.terr===cells[start].terr)group.add(next.join(","));
        }
      }
      total+=group.size*crowns;
    }
    return total;
  }
  const day={
    fd:['#f4d47c','<path d="M0 45L28 23L64 36V64H0" fill="#e5a135"/><path d="M10 63L36 37M34 64L46 40M55 64L54 44" stroke="#f9d477" stroke-width="5"/><path d="M23 53L32 18M27 36Q13 32 17 22Q28 24 27 36M30 30Q32 15 41 18Q43 28 30 30M26 45Q35 31 42 36Q39 46 26 45" fill="#fff4a5" stroke="#8c5326" stroke-width="2.6"/>'],
    fo:['#5eaf81','<path d="M0 40L21 24L64 47V64H0" fill="#408467"/><path stroke="#684028" stroke-width="5" d="M20 40V52M44 43V55"/><path stroke="#214e46" stroke-width="2" fill="#abd668" d="M21 10L6 34H12L3 45H36L27 34H34Z"/><path stroke="#214e46" stroke-width="2" fill="#54b27c" d="M43 21L28 43H34L26 49H59L51 43H57Z"/>'],
    mo:['#b4c8d2','<path d="M0 47L19 18L32 38L44 22L64 48V64H0" fill="#93a4bd"/><path d="M4 54L29 10L58 54Z" fill="#6a809a" stroke="#384665" stroke-width="2"/><path d="M29 10L38 54H58Z" fill="#535475"/><path d="M18 30L29 10L42 30L33 27L28 34L25 27Z" fill="white"/>'],
    wa:['#66c6eb','<path fill="#388dce" d="M0 30Q12 24 24 30T48 30T72 30V64H0Z"/><path stroke="#e1fcff" stroke-width="3" fill="none" d="M2 44Q10 39 18 44M43 33Q53 29 62 32M14 55Q21 59 29 55T45 55"/><path d="M32 10V42M10 41H54L45 50H20Z" stroke="#744139" stroke-width="2" fill="#c16342"/><path d="M29 13V37H13ZM36 17L50 37H36Z" fill="#fff2ce"/>'],
    gr:['#aad463','<path d="M0 43Q25 26 64 39V64H0" fill="#78b354"/><path stroke="#664532" stroke-width="4" d="M22 44V52M39 44V52"/><path d="M15 45Q4 44 9 32Q7 23 18 24Q21 14 30 21Q39 13 43 24Q54 22 50 36Q53 46 42 46Q32 52 25 46Q18 51 15 45" fill="#fff7df" stroke="#795342" stroke-width="2"/><ellipse cx="43" cy="36" rx="9" ry="10" fill="#66514a"/><path stroke="white" stroke-width="3" d="M40 34V35M46 34V35"/>']
  };
  const night={
    fd:['#f58f66','<path d="M30 59L31 29M30 48Q5 48 11 32Q27 33 30 48M31 54Q49 58 56 37Q35 38 31 54" stroke="#984253" stroke-width="2" fill="#fea84c"/><path d="M30 7L37 19L50 20L41 31L44 44L30 37L17 44L19 31L9 20L24 19Z" fill="#ffea7a" stroke="#fff5cd" stroke-width="3"/><path d="M26 25V28M35 25V28" stroke="#863c47" stroke-width="3"/>'],
    fo:['#b879bf','<path d="M32 54V28M32 42L20 31M32 40L43 32" stroke="#682f63" stroke-width="6"/><path d="M13 35Q1 30 10 19Q12 9 23 13Q32 1 40 17Q50 14 54 24Q62 39 47 39L33 34Q22 43 13 35" fill="#ffa4d2" stroke="#7d3767" stroke-width="2"/><path fill="#ffe6ee" d="M21 13L24 21L32 24L24 27L21 35L18 27L10 24L18 21Z"/><circle cx="43" cy="25" r="4" fill="#fff5da"/>'],
    mo:['#7b7ad5','<path d="M4 50L21 24L34 46L48 18L61 50Z" fill="#4e4a99"/><path d="M13 33L28 6L45 34L31 57Z" stroke="#fff" stroke-width="2" fill="#6cdafa"/><path d="M28 6L33 31L13 33M33 31L31 57L45 34Z" fill="#effcff"/><path d="M41 41L49 26L58 44L49 54Z" stroke="#ffebff" stroke-width="2" fill="#db86fa"/>'],
    wa:['#328fd8','<path d="M5 40Q14 30 24 40T48 40M23 54Q31 49 38 54T60 54" stroke="#59e3ff" stroke-width="3" fill="none"/><path d="M37 38Q55 34 58 30L55 40L57 52L37 44Q10 45 6 31Q19 12 38 28Z" fill="#fff3db" stroke="#444594" stroke-width="2"/><path d="M18 22Q27 18 36 26L28 32Z M31 34L38 28V41Z" fill="#fa705d"/><circle cx="15" cy="31" r="2.5" fill="#322459"/>'],
    gr:['#5dc6ad','<path d="M0 50Q13 38 31 48T64 46V64H0Z" fill="#39958c"/><path d="M17 30Q6 11 16 7Q24 5 28 27H34Q35 3 44 10Q50 13 43 30Q60 53 30 54Q1 52 17 30Z" fill="#fff5ed" stroke="#68558a" stroke-width="2"/><path d="M18 14L22 25M42 15L39 25M16 44H21M41 44H46" stroke="#fda2c4" stroke-width="4"/><path d="M23 37V39M38 37V39M29 43L31 45L33 43" stroke="#493469" fill="none" stroke-width="3"/>']
  };
  function terrain(half,anime){
    const [base,object]=(anime?night:day)[half.terr];
    const artboard=art("chengzhu-land",'<path fill="'+base+'" d="M0 0H64V64H0Z"/><path d="M0 0H64L0 54Z" fill="white" opacity=".13"/>'+object+
      (anime?'<path d="M7 5L9 10L14 12L9 14L7 20L5 14L0 12L5 10ZM56 45L58 50L63 52L58 54L56 59L54 54L49 52L54 50Z" fill="#fff2a9"/>':""));
    artboard.dataset.terr=half.terr;artboard.dataset.crown=half.crown;
    artboard.append(node("b","chengzhu-kind",types[half.terr]));
    if(half.crown){
      const cr=node("b","chengzhu-crown");
      cr.append(art("chengzhu-gold",'<path d="M4 14L20 29L32 8L44 29L60 14L53 53H11Z" fill="#ffda54" stroke="#fff4a7" stroke-width="3"/>'),node("span","",half.crown));
      artboard.append(cr);
    }
    return artboard;
  }
  const frames=new WeakMap();
  GRENDER.chengzhu=function(box,s){
    const room=state.gst.room, uid=state.uid, token=state.token, round=room.round;
    const anime=gameAppearance()==="anime", end=s.winner_uid!=null;
    const member=s.players.includes(uid)&&room.players.includes(uid)&&!room.spectators?.includes(uid);
    const root=node("section","chengzhu-table"+(anime?" chengzhu-magic":""));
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
    const head=node("header","chengzhu-head"),seats=node("div","chengzhu-seats"),board=node("div","chengzhu-board");
    const tools=node("div","chengzhu-tools"),foot=node("footer","chengzhu-foot"),status=node("span","chengzhu-status");
    status.setAttribute("role","status");
    board.style.setProperty("--n",s.size);
    if(!frames.has(s))frames.set(s,{rot:0,sel:null,at:null,view:member?uid:s.players[0]});
    const v=frames.get(s),active=member&&s.picker_uid===uid&&room.status==="playing"&&!end&&!v.sending;
    const cells=s.grid[v.view]||{},own=v.view===uid&&member;
    // The engine caps each player at twelve dominos and still requires a pass.
    const full=member&&s.placed[uid]>=12;
    const chosen=s.market[v.sel];
    function legal(i,key){
      const dom=s.market[i];
      if(!dom||!active||!own||full)return false;
      const pair=coordinates(key,v.rot);
      if(pair.some(([x,y])=>x<0||x>=s.size||y<0||y>=s.size||cells[[x,y]]))return false;
      if(!s.placed[uid])return true;
      return pair.some(([x,y],j)=>nearby(x,y).some(q=>cells[q]?.terr===(j?dom.B:dom.A).terr));
    }
    const ready=v.at!=null&&legal(v.sel,v.at);
    const pair=ready?coordinates(v.at,v.rot).map(q=>q.join(",")):[];
    const plan=ready?{...cells,[pair[0]]:chosen.A,[pair[1]]:chosen.B}:cells;
    const turn=end?gnick(s.winner_uid)+" 获胜":active?"轮到你":gnick(s.picker_uid)+" 挑选中";
    head.append(node("b","",anime?"星岛城主":"我是城主"),node("span","",turn),node("small","","余牌 "+s.piles));
    for(const u of s.players){
      const points=end?s.score[u]:score(s.grid[u]);
      const label=gnick(u)+"，已放 "+s.placed[u]+" 块，"+(end?"得分":"估分")+points;
      const seat=button("chengzhu-seat"+(u===s.picker_uid?" chengzhu-turn":""),"查看 "+label,!end&&!v.sending,()=>{
        if(!fresh())return;
        v.view=u;v.at=null;v.sel=null;repaint('.chengzhu-seat[aria-pressed="true"]');
      });
      seat.setAttribute("aria-pressed",u===v.view);
      seat.append(node("b","chengzhu-name",gnick(u)),node("span","chengzhu-stock",s.placed[u]+"/12"),node("strong","",(end?"":"估")+points+"分"));
      seats.append(seat);
    }
    let count=0;
    for(let r=0;r<s.size;r++)for(let c=0;c<s.size;c++){
      const key=r+","+c,t=plan[key],ok=legal(v.sel,key),staged=pair.includes(key);
      let label=gnick(v.view)+" 的第 "+(r+1)+" 行第 "+(c+1)+" 列";
      if(t)label+="，"+types[t.terr]+"，"+t.crown+" 王冠";
      if(ok){count++;label+=v.at===key?"，已预放，再点取消":"，可向"+(v.rot?"下":"右")+"放置";}
      const b=button("chengzhu-cell",label,ok,()=>{
        if(!fresh()||!legal(v.sel,key))return;
        v.at=v.at===key?null:key;v.failed=false;repaint(".chengzhu-place:enabled");
      });
      b.dataset.key=key;b.dataset.czr=r;b.dataset.czc=c;
      if(ok)b.classList.add("chengzhu-open");
      if(staged)b.classList.add("chengzhu-preview");
      if(t)b.append(terrain(t,anime));
      else if(ok)b.append(node("span","chengzhu-arrow",v.rot?"↓":"→"));
      else if(!Object.keys(cells).length&&r===2&&c===2){
        b.append(art("chengzhu-crest",anime?'<path fill="currentColor" d="M32 4L40 23L60 32L40 41L32 60L24 41L4 32L24 23Z"/>':
          '<path fill="currentColor" d="M5 56V20H19V31H24V14H30V3L46 8L32 13V14H39V31H44V20H59V56H39V45Q32 37 25 45V56Z"/>'));
      }
      board.append(b);
    }
    const market=node("div","chengzhu-market");
    const describe=h=>types[h.terr]+h.crown+"冠";
    for(const [i,dm] of s.market.entries()){
      const b=button("chengzhu-dom","第 "+(i+1)+" 块，"+describe(dm.A)+"、"+describe(dm.B),active&&!full,()=>{
        if(!fresh())return;
        v.sel=i;v.at=null;v.view=uid;v.failed=false;repaint('[data-czm="'+i+'"]');
      });
      b.dataset.czm=i;b.dataset.tile=dm.id;b.setAttribute("aria-pressed",i===v.sel);
      b.append(terrain(dm.A,anime),terrain(dm.B,anime));
      if(active&&own&&!full)drag(b,board,key=>legal(i,key),key=>{
        if(!fresh())return;
        v.sel=i;v.at=key;v.failed=false;repaint(".chengzhu-place");
      });
      market.append(b);
    }
    if(!end){
      if(v.rot)market.classList.add("chengzhu-vertical");
      tools.append(market);
    }
    const rotate=button("chengzhu-rotate","改变放置方向",active&&own&&!full,()=>{
      if(!fresh())return;
      v.rot=1-v.rot;v.at=null;v.failed=false;repaint(".chengzhu-rotate");
    });
    rotate.textContent=v.rot?"↻ 竖":"↻ 横";
    const pass=button("chengzhu-pass","跳过本手",active,()=>send({op:"pass"}));
    pass.textContent="跳过";
    const place=button("chengzhu-place",(v.failed?"重试放置":"确认放置"),ready,()=>{
      if(!ready)return;
      const [x,y]=v.at.split(",").map(Number);
      send({op:"place",dom:v.sel,x,y,rot:v.rot});
    });
    place.textContent=v.failed?"重试":"放置";
    status.textContent=end?turn:v.sending?"提交中…":!own?"查看 "+gnick(v.view):!active?turn:v.failed?"未放置，可重试":
      full?"已放满，请跳过":ready?"估 "+score(cells)+" → "+score(plan)+" 分":!chosen?"点选双格板块":
      count?"可放 "+count+" 处":"换块或旋转";
    foot.append(status);
    if(member&&!end)foot.append(rotate,pass,place);
    const play=node("div","chengzhu-play");
    if(end)play.classList.add("chengzhu-settled");
    play.append(board,tools);root.append(head,seats,play,foot);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.chengzhu-table){max-height:calc(90dvh - 125px)}
#gpanel .card:has(.chengzhu-table) #glog{max-height:53px}
.chengzhu-table{container-type:inline-size;border:2px solid var(--rim);border-radius:13px;overflow:hidden;background:var(--wood);color:var(--ink);font:14px/1.3 "Microsoft YaHei UI",sans-serif}
.chengzhu-table *{box-sizing:border-box}
.chengzhu-table svg{width:100%;height:100%;display:block}
#gmain .chengzhu-table button{display:flex;position:relative;align-items:center;justify-content:center;color:inherit;cursor:pointer;padding:0;margin:0;border:0;border-radius:0;background:none;box-shadow:none;font:inherit;touch-action:manipulation;opacity:1;transform:none}
#gmain .chengzhu-table button:disabled{cursor:default}
#gmain .chengzhu-table button:focus-visible{outline:3px solid #ee841f;outline-offset:-3px;z-index:3}
.chengzhu-head,.chengzhu-seat,.chengzhu-tools,.chengzhu-foot{display:flex;align-items:center;gap:6px}
.chengzhu-head,.chengzhu-foot{padding:7px 10px}
.chengzhu-head,.chengzhu-foot,.chengzhu-tools{background:var(--wood)}
.chengzhu-head b{letter-spacing:.06em;font-size:16px}
.chengzhu-head small{margin-left:auto;font-size:12px}
.chengzhu-head span,.chengzhu-name,.chengzhu-status{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.chengzhu-seats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;padding:6px}
.chengzhu-seat,#gmain .chengzhu-table .chengzhu-seat{color:var(--wood);background:var(--ink);padding:5px 7px;gap:4px;border-radius:7px;font-size:13px;justify-content:flex-start}
.chengzhu-turn,#gmain .chengzhu-table .chengzhu-turn{background:#ffdf84}
.chengzhu-name{margin-right:auto}
.chengzhu-seat strong{font-variant-numeric:tabular-nums;white-space:nowrap}
.chengzhu-board{width:100%;display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));grid-template-rows:repeat(var(--n),minmax(0,1fr));aspect-ratio:1;gap:1px;padding:6px;border:2px solid var(--rim);border-radius:9px}
#gmain .chengzhu-table .chengzhu-cell{min-width:0;min-height:0;overflow:hidden;border-radius:2px}
#gmain .chengzhu-table .chengzhu-cell.chengzhu-hover,#gmain .chengzhu-table .chengzhu-cell:enabled:hover{box-shadow:inset 0 0 0 3px #ffb83a}
.chengzhu-table .chengzhu-cell.chengzhu-preview:after{content:"";position:absolute;inset:0;border:3px solid #ffb828;pointer-events:none}
.chengzhu-status{flex:1;font-size:13px}
.chengzhu-tools{padding:6px 8px;justify-content:center}
#gmain .chengzhu-table :is(.chengzhu-rotate,.chengzhu-pass,.chengzhu-place,.chengzhu-toggle){border:1px solid var(--rim);border-radius:8px;min-height:42px;padding:5px 10px;font-weight:bold;background:var(--ink);color:var(--wood);gap:3px}
#gmain .chengzhu-table .chengzhu-pass{background:none;color:var(--ink);font-size:13px}
#gmain .chengzhu-table .chengzhu-place{background:#ffdb76;color:#44281f;min-width:75px}
#gmain .chengzhu-table :is(.chengzhu-rotate,.chengzhu-pass,.chengzhu-place,.chengzhu-toggle):disabled{opacity:.55}
#gmain .chengzhu-table :is(.chengzhu-rotate,.chengzhu-pass,.chengzhu-place,.chengzhu-toggle):enabled:hover{outline:2px solid #ffc659}
.chengzhu-play{padding:0 6px}
@container(min-width:595px){
 .chengzhu-play{display:grid;grid-template-columns:minmax(0,1fr) 194px;gap:8px;padding:4px 10px 10px;max-width:686px;margin:auto}
 .chengzhu-tools{flex-direction:column;gap:14px}
 .chengzhu-foot{border-top:1px solid var(--rim)}
 .chengzhu-status{font-size:15px}
}
@container(max-width:400px){
 .chengzhu-head b{font-size:15px}
 .chengzhu-head,.chengzhu-foot{padding:5px 7px}
 .chengzhu-seat,#gmain .chengzhu-table .chengzhu-seat{padding:4px 5px;font-size:12px}
 .chengzhu-tools{padding:5px 0}
}
.chengzhu-table{--rim:#bf8e4e;--wood:#473429;--ink:#fff2cb;background:linear-gradient(130deg,#835027,#b87c46)}
.chengzhu-table.chengzhu-magic{--rim:#b894e7;--wood:#33245c;--ink:#fbf4fc;background:radial-gradient(ellipse at 40% 20%,#815cb0,#473476)}
.chengzhu-board{background:#836140;gap:3px;box-shadow:inset 0 0 0 2px #f7c36f}
.chengzhu-magic .chengzhu-board{background:#383062;box-shadow:inset 0 0 0 2px #e0b8ff}
#gmain .chengzhu-table .chengzhu-seat[aria-pressed=true]{box-shadow:inset 0 -4px 0 #269c8c}
#gmain .chengzhu-table .chengzhu-cell{border-radius:5px;background:repeating-linear-gradient(4deg,#e2c18a 0 5px,#e2bc80 5px 8px);box-shadow:inset 0 2px 4px #69472b60}
#gmain .chengzhu-table .chengzhu-cell:nth-child(even){background:#eace99}
#gmain .chengzhu-table.chengzhu-magic .chengzhu-cell{background:radial-gradient(circle at 50% 45%,#69529a,#483b7a);border-radius:12%}
#gmain .chengzhu-magic .chengzhu-cell:nth-child(even){background:#52478a}
.chengzhu-crest{display:block;width:76%;color:#86613d;opacity:.44}
.chengzhu-magic .chengzhu-crest{color:#d7c5ff}
.chengzhu-arrow{font-size:22px;color:#7a511f}
.chengzhu-magic .chengzhu-arrow{color:#ffe6a4}
.chengzhu-market{width:100%;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:7px}
#gmain .chengzhu-table .chengzhu-dom{display:grid;grid-template-columns:1fr 1fr;gap:2px;width:calc(50% - 5px);max-width:142px;touch-action:none;cursor:grab;border-radius:7px;padding:3px;background:#634329;border:2px solid #daa760;box-shadow:0 2px 0 #361f19}
#gmain .chengzhu-table.chengzhu-magic .chengzhu-dom{border-color:#9675df;background:#362257}
#gmain .chengzhu-table .chengzhu-dom:disabled{cursor:default}
#gmain .chengzhu-table .chengzhu-dom[aria-pressed=true]{background:#ffdb72;border-color:#fff8c5;box-shadow:0 0 0 2px #f0a637}
#gmain .chengzhu-table .chengzhu-vertical .chengzhu-dom{grid-template-columns:1fr;max-width:62px;width:calc(25% - 6px)}
.chengzhu-land{position:relative;display:block;aspect-ratio:1;width:100%;min-width:0;overflow:hidden;border-radius:4px;box-shadow:0 2px 0 #33234799}
.chengzhu-crown,.chengzhu-kind{position:absolute;display:flex;align-items:center;background:#432633e8;color:white;border-radius:4px;font:700 clamp(11px,2.6cqw,16px)/1.1 sans-serif;padding:1px 3px}
.chengzhu-kind{left:1px;bottom:1px}
.chengzhu-crown{right:1px;top:1px;color:#ffe08a;gap:1px}
.chengzhu-gold{display:block;width:1.1em}
.chengzhu-magic .chengzhu-crown,.chengzhu-magic .chengzhu-kind{background:#282155e8}
.chengzhu-table .chengzhu-tools{background:none}
@container(max-width:400px){
 #gmain .chengzhu-table .chengzhu-dom{max-width:123px}
 #gmain .chengzhu-table .chengzhu-vertical .chengzhu-dom{max-width:55px}
 #gmain .chengzhu-table :is(.chengzhu-rotate,.chengzhu-place,.chengzhu-pass){padding-inline:8px;min-width:48px}
 .chengzhu-status{font-size:12px}
}
@container(min-width:595px){
 .chengzhu-play.chengzhu-settled{display:block;width:465px;margin:auto}
 .chengzhu-market{gap:12px}
 #gmain .chengzhu-table .chengzhu-dom{width:100%;max-width:166px}
 #gmain .chengzhu-table .chengzhu-vertical .chengzhu-dom{width:72px;max-width:72px}
}
"""
