# -*- coding: utf-8 -*-
"""花砖物语网页棋面。两种本地外观共用服务器快照和取砖、落位操作。"""

WEB_JS = r"""
Object.assign(GRENDER,{
azul(box,s){
  const CC=s.colors||{}, COLORS=["r","w","b","y","k"];
  const MOTIFS={r:"红花",w:"白叶",b:"蓝浪",y:"黄日",k:"黑星"};
  const players=s.players||[], me=state.uid;
  const score=s.score||{},rowsAll=s.rows||{},wallAll=s.wall||{},floorAll=s.floor||{};
  const floorTilesAll=s.floor_tiles||{};
  const nickOf=u=>gnick(u);
  const printed=typeof gameAppearance==="function"&&gameAppearance()==="anime";
  // Kiln marks are drawn once. On a 24px tile the silhouette carries the suit.
  // Repeat the same print through source, hand, preview, drag, floor and inlaid wall.
  const azulKilnPrints=printed&&(GRENDER.azul.prints??=(()=>{
    const ink="#201931",paper="#fff7dc";
    const petals=Array.from({length:5},(_,i)=>'<path transform="rotate('+i*72+' 32 32)" d="M32 33Q9 16 25 5L32 11 39 5Q55 16 32 33Z"/>').join("");
    const rays=Array.from({length:8},(_,i)=>'<path transform="rotate('+i*45+' 32 32)" d="M27 15 32 3 37 15Z"/>').join("");
    const icons={
      r:["#e64647",'<g fill="'+paper+'">'+petals+'</g><circle cx="32" cy="32" r="8" fill="#ffd261"/>'],
      w:[paper,'<g fill="#2d8069"><path d="M30 51Q-1 46 8 14Q36 17 30 51ZM32 37Q27 8 56 5Q62 35 32 37ZM35 51Q39 38 56 37Q57 54 35 51Z"/></g><path d="M32 59Q27 34 47 17M31 50 15 25" stroke="#172c26" stroke-width="4"/>'],
      b:["#246cb7",'<path fill="'+paper+'" d="M-3 39Q6 38 13 19Q24 -2 46 14L51 23 38 18 42 26 29 22Q14 46 34 43Q48 42 66 30V50Q51 45 41 51Q14 69-3 51Z"/><path d="M-1 47Q8 47 15 36M40 57Q49 49 63 56" stroke="#2ab5d2" stroke-width="5"/><circle cx="53" cy="10" r="4" fill="white"/>'],
      y:["#ffd153",'<g fill="#bf432e">'+rays+'</g><circle cx="32" cy="32" r="14" fill="#f46c32"/><path d="M23 31Q25 23 32 23" stroke="white" stroke-width="4"/>'],
      k:["#231c39",'<path fill="#fff0ad" d="M32 1 40 22 61 22 44 36 51 58 32 45 12 58 20 36 2 22 24 22Z"/><path fill="#d04653" d="M32 19 38 32 32 42 26 32Z"/><path fill="white" stroke="none" d="M49 1 52 8 59 11 52 13 49 20 46 13 39 11 46 8Z"/>']
    };
    return Object.fromEntries(Object.entries(icons).map(([c,[ground,pattern]])=>{
      const svg='<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
        +'<rect width="64" height="64" fill="'+ground+'"/><path stroke="'+ink+'" stroke-width="3" opacity=".18" stroke-dasharray="2 6" d="M0 6H64M0 13H64M0 51H64M0 58H64"/>'
        +'<g stroke="'+ink+'" stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round" fill="none">'+pattern+'</g></svg>';
      return [c,"data:image/svg+xml,"+encodeURIComponent(svg).replaceAll("(","%28").replaceAll(")","%29")];
    }));
  })());
  const tileSrc=c=>printed?azulKilnPrints[c]:BG["azul_tile_"+c];
  const tile=c=>tileSrc(c)
    ?"<img class='aztile' draggable='false' alt='"+MOTIFS[c]+"' src='"+tileSrc(c)+"'>"
    :"<span class='aztile'>"+MOTIFS[c]+"</span>";
  const firstMarker="<span class='azfirst-marker' role='img' aria-label='先手标记'>1</span>";
  const azSource=(tiles,src)=>{
    const colors=tiles.map(t=>t.c||t);
    return colors.map((c,i)=>{
      const n=colors.filter(other=>c===other).length;
      if(src==="center"&&colors.indexOf(c)!==i)return "";
      return "<button type='button' class='azpick' data-azsrc='"+src+"' data-azcol='"+c
        +"' aria-label='"+(src==="center"?"中央池":"工厂 "+(+src+1))+"，"+MOTIFS[c]+" "+n+" 块'>"
        +tile(c)+(src==="center"?"<b>×"+n+"</b>":"")+"</button>";
    }).join("");
  };
  const d=document.createElement("div");
  d.className="azgrid";
  const plates=(s.offers||[]).map((b,i)=>"<div class='azfactory'><div class='azplate' style='"
    +bgImg("azul_plate")+"'><div class='azquartet'>"+azSource(b,i)+"</div></div><b>"+(i+1)+"</b></div>").join("");
  d.innerHTML="<div class='azinfo'><div class='azmural' aria-hidden='true'></div><div class='azlegend'>"
    +"<h3><span class='azordinary-title'>花砖物语</span><span class='azmanga-title'>鲤窑花砖工房</span></h3><span>第 "+s.round+" 轮 · 袋余 "+s.bag+"</span></div></div>"
    +"<section class='azleft' style='"+bgImg("azul_wall_bg")+"'><h4>工厂盘</h4><div class='azfactories'>"+plates+"</div>"
    +"<div class='azcenter'><h4>中央池</h4><div class='azpool' style='"+bgImg("azul_plate_center")+"'>"
    +(s.marker_uid==null?firstMarker:"")+azSource(s.center||[],"center")+(!(s.center||[]).length&&s.marker_uid!=null?"<small>空</small>":"")+"</div></div></section>";
  const boards=players.map(u=>{
    const rows=rowsAll[String(u)]||{},wall=wallAll[String(u)]||{},mine=u===me;
    let left="",wallHtml="";
    for(let r=0;r<5;r++){
      const row=rows[String(r)]||[];
      let slots="";
      for(let i=0;i<=r;i++){
        const idx=i-(r+1-row.length);
        slots+="<span class='azslot"+(idx<0?" azslot-e":"")+"'>"+(idx<0?"":tile(row[idx]))+"</span>";
      }
      left+="<div class='azrow"+(mine?" azdrop":"")+"'"+(mine?" data-azdrop='"+r+"'":"")+">"
        +"<span class='azrowcap'>"+(r+1)+"</span><span class='azrowslots'>"+slots+"</span><span class='azrowhint'></span></div>";
      wallHtml+="<div class='azwrow'>";
      for(let c=0;c<5;c++){
        const v=wall[r+","+c],pattern=COLORS[(c-r+5)%5];
        wallHtml+="<div class='azwcell"+(v?" azfilled":"")+"' role='img' aria-label='"
          +(v?"已铺"+MOTIFS[v]:"待铺"+MOTIFS[pattern])+"' style='"
          +(printed?"background:center/cover no-repeat url("+tileSrc(v||pattern)+")":bgImg((v?"azul_tile_":"azul_wall_cell_")+(v||pattern)))+"'></div>";
      }
      wallHtml+="</div>";
    }
    const floorValues=floorTilesAll[String(u)]||[], count=floorAll[String(u)]||0;
    const markerInFloor=s.marker_uid===u&&count>floorValues.length;
    // The snapshot gives ownership and occupancy but omits the marker's original index.
    const pieces=floorValues.map(tile);
    if(markerInFloor)pieces.push(firstMarker);
    const penalties=[-1,-1,-2,-2,-2,-3,-3];
    const floor=penalties.map((p,i)=>"<span class='azpenalty'><i>"+(pieces[i]||"")+"</i>"+p+"</span>").join("");
    return "<article class='azboard"+(mine?" me":"")+"' style='"+bgImg("azul_board")+"'>"
      +"<div class='azbhead'><span class='azname'>"+esc(nickOf(u))+"</span>"+(mine?"<small>我</small>":"")
      +(s.marker_uid===u&&!markerInFloor?firstMarker:"")
      +(mine?"<div class='azhand'><span aria-hidden='true' class='azheld'></span></div>":"")
      +"<b><img class='azscorechip' src='"+(BG["azul_chip"]||"")+"' alt=''>"+(score[String(u)]||0)+" 分</b></div>"
      +"<div class='azbbody'><div><h4>花纹行</h4>"+left+"</div><div><h4>拼花墙</h4>"+wallHtml+"</div></div>"
      +"<div class='azfloor"+(mine?" azdrop":"")+"'"+(mine?" data-azdrop='-1'":"")+"><h4>地板 <small>"+count+"/7</small></h4>"
      +"<div class='azfloors'>"+floor+"</div><span class='azrowhint'></span></div></article>";
  }).join("");
  d.innerHTML+="<div class='azboards'>"+boards+"</div>";
  // 4) 右侧：圆形计分轨（azul_track_ring）+ 31 刻度 + 各玩家棋子 + 分数清单
  const ang=v=>-Math.PI/2+(v/30)*2*Math.PI;
  let ticks="";
  for(let i=0;i<=30;i++){
    const a=ang(i),heavy=(i%5===0),ri=30,ro=heavy?42:37;
    const x0=50+ri*Math.cos(a),y0=50+ri*Math.sin(a),x1=50+ro*Math.cos(a),y1=50+ro*Math.sin(a);
    ticks+="<line x1='"+x0+"' y1='"+y0+"' x2='"+x1+"' y2='"+y1+"' stroke='"
      +(heavy?"#cfe0ee":"#6e90ae")+"' stroke-width='"+(heavy?"1.6":"1")+"'/>";
  }
  const stops=players.map(u=>{
    const v=Math.max(0,Math.min(30,+score[String(u)]||0)),a=ang(v);
    const x=(50+36*Math.cos(a)).toFixed(1),y=(50+36*Math.sin(a)).toFixed(1);
    const mine=(u===me);
    const mk=BG["azul_marker_"+COLORS[players.indexOf(u)%5]];
    return (mine?"<circle cx='"+x+"' cy='"+y+"' r='6' fill='none' stroke='#ffd977' stroke-width='1.6'/>":"")
      +(mk?"<image href='"+mk+"' x='"+(x-5.2)+"' y='"+(y-5.2)+"' width='10.4' height='10.4'/>"
         :"<circle cx='"+x+"' cy='"+y+"' r='4.5' fill='"+(mine?"#ffd977":"#8fb6ce")
         +"' stroke='#101e2c' stroke-width='1'/>");
  }).join("");
  d.innerHTML+="<div class='azright'><div class='azringw' style='"+bgImg("azul_track_ring")+"'>"
    +"<svg viewBox='0 0 100 100' class='azring' aria-label='计分轨 0 至 30'>"+ticks+stops+"</svg></div>"
    +"<div><h4>本轮先手</h4>"+esc(nickOf(s.start_uid))+"</div><div><h4>下轮先手</h4>"
    +(s.marker_uid==null?"待取":esc(nickOf(s.marker_uid)))+"</div></div>";
  box.appendChild(d);

  // 6) 点颜色预选 → 点行提交；鼠标仍可从来源拖到行。
  // 预选不发 take。一次提交跨 SSE 重绘共享锁；后续 place 只发往捕获的房间/账号。
  const room=state.gst&&state.gst.room;
  const key={room:state.groom,uid:me,token:state.token,gameRound:room&&room.round,round:s.round};
  const active=s.turn_uid===me&&s.winner_uid==null&&room&&room.room_id===state.groom
    &&room.game==="azul"&&room.status==="playing"
    &&players.includes(me);
  let move=state.azulMove;
  if(!active||!move||Object.keys(key).some(k=>move[k]!==key[k])){
    move=Object.assign({pick:null,busy:false,message:""},key);state.azulMove=move;
  }
  // 恢复只认新的公开快照，不把 game_private 引起的同快照重绘当作同步完成。
  if(move.recover&&move.recoverSnapshot!==state.gst){
    move.recover=false;move.busy=false;move.message="";
  }
  const current=()=>{
    const st=state.gst,r=st&&st.room,live=st&&st.state;
    return state.azulMove===move&&state.groom===key.room&&state.uid===me&&state.token===key.token
      &&r&&r.room_id===key.room&&r.game==="azul"&&r.status==="playing"&&r.round===key.gameRound
      &&live&&live.round===key.round&&live.turn_uid===me&&live.winner_uid==null;
  };
  const canInput=()=>active&&current()&&d.isConnected&&!move.busy;
  const rowsMe=rowsAll[String(me)]||{},wallMe=wallAll[String(me)]||{};
  const rowReason=(r,col)=>{
    const row=rowsMe[String(r)]||[];
    if(row.length>=r+1)return "已满";
    if(row.length&&row[0]!==col)return "颜色不符";
    const ci=COLORS.indexOf(col);
    if(ci<0)return "颜色无效";
    return wallMe[r+","+((ci+r)%5)]!=null?"墙上已有此色":"";
  };
  const canRow=(r,col)=>!rowReason(r,col);
  const sourceCount=(src,col)=>{
    const tiles=src==="center"?(s.center||[]):((s.offers||[])[+src]||[]);
    return tiles.filter(t=>(t.c||t)===col).length;
  };
  const pending=active&&Array.isArray(s.pending)&&s.pending.length
    ?{col:s.pending[0],n:s.pending.length,pending:true}:null;
  if(pending)move.pick=null;
  if(move.pick&&sourceCount(move.pick.src,move.pick.col)!==move.pick.n)move.pick=null;
  const selected=()=>pending||move.pick;
  const tip=document.createElement("div");tip.className="aztip";
  tip.setAttribute("role","status");tip.setAttribute("aria-live","polite");
  // The shell owns #glog. Keep its events and its lifetime, only fold it in this room.
  let view=state.azulView;
  if(!view||view.room!==key.room||view.uid!==me||view.gameRound!==key.gameRound)
    state.azulView=view={room:key.room,uid:me,gameRound:key.gameRound,help:false,history:false};
  const tools=document.createElement("div");tools.className="aztools";
  tools.innerHTML="<strong class='azturn'></strong>"
    +"<button type='button' class='azhelp' aria-controls='aztip'>帮助</button>"
    +"<button type='button' class='azhistory' aria-controls='glog'>历史</button>";
  tip.id="aztip";tools.appendChild(tip);
  d.querySelector(".azinfo").after(tools);
  for(const name of ["help","history"]){
    const toggle=tools.querySelector(".az"+name);
    const apply=()=>toggle.setAttribute("aria-expanded",String(view[name]));
    toggle.onclick=()=>{view[name]=!view[name];apply()};
    apply();
  }
  const hand=d.querySelector(".azhand"),heldTiles=d.querySelector(".azheld");
  const bar=document.createElement("div");bar.className="azactions";
  const cancel=document.createElement("button");cancel.type="button";cancel.className="gbtn";
  cancel.textContent="取消";cancel.setAttribute("aria-label","取消选择");
  let origin=null;
  cancel.onclick=()=>{
    if(!canInput()||pending||!move.pick)return;
    const source=origin||d.querySelector(".azchosen");
    move.pick=null;move.message="";refresh();
    source?.focus?.();
  };
  const sync=document.createElement("button");sync.type="button";sync.className="gbtn";
  sync.textContent="刷新状态";
  const requestSync=()=>{
    if(!current()||move.syncing)return;
    move.syncing=true;move.refresh();
    gameAPI("sync",{room_id:key.room},true).catch(()=>{}).finally(()=>{
      move.syncing=false;if(current())move.refresh();
    });
  };
  sync.onclick=requestSync;bar.append(cancel,sync);hand?.appendChild(bar);
  const revealBoard=()=>{
    if(!hand||!box.getBoundingClientRect)return;
    const bounds=box.getBoundingClientRect(),board=hand.closest(".azboard").getBoundingClientRect();
    const top=Math.max(0,bounds.top)+6,bottom=Math.min(innerHeight,bounds.bottom)-6;
    // Only scroll the game pane, once. Never pull it back during a drag or a private repaint.
    if(board.top<top||board.height>bottom-top)box.scrollTop+=Math.floor(board.top-top);
    else if(board.bottom>bottom)box.scrollTop+=Math.ceil(board.bottom-bottom);
  };
  const refresh=()=>{
    const pick=selected(),enabled=canInput();
    tip.textContent=move.message||(move.busy?"正在提交这一手…":!active?"轮到 "+nickOf(s.turn_uid)+" 取砖"
      :pick?(pick.pending?"已取":(pick.src==="center"?"中央池":"工厂 "+(+pick.src+1))+"：取")
        +CC[pick.col]+"色 "+pick.n+" 块。点自己的花纹行或地板完成这一手。"
        +(!pick.pending&&pick.src==="center"&&s.marker_uid==null?"另拿先手标记，占地板 1 格。":"")
      :"轮到你 · 点砖，再点花纹行或地板。");
    tools.querySelector(".azturn").textContent=!active?"轮到 "+nickOf(s.turn_uid)
      :move.busy?"正在提交…":pick?"点花纹行或地板":"轮到你 · 点砖";
    tools.classList.toggle("aznotice",!!move.message);
    if(heldTiles){
      const marker=pick&&!pick.pending&&pick.src==="center"&&s.marker_uid==null;
      heldTiles.innerHTML=pick?(pick.pending?"已取 ":"")+tile(pick.col).repeat(pick.n<=3?pick.n:1)
        +"<b>×"+pick.n+"</b>"+(marker?"＋"+firstMarker:""):"";
    }
    cancel.hidden=!move.pick||!!pending;cancel.disabled=!enabled;
    sync.hidden=!move.recover;sync.disabled=!!move.syncing;
    d.querySelectorAll("[data-azsrc]").forEach(t=>{
      const chosen=!!pick&&!pick.pending&&t.dataset.azsrc===pick.src&&t.dataset.azcol===pick.col;
      t.classList.toggle("azchosen",chosen);t.setAttribute("aria-pressed",String(chosen));
      t.disabled=!enabled||!!pending;
    });
    d.querySelectorAll("[data-azdrop]").forEach(z=>{
      const r=+z.dataset.azdrop,reason=pick&&r>=0?rowReason(r,pick.col):"";
      const ok=!!pick&&!reason;
      z.classList.toggle("azok",ok&&enabled);z.classList.toggle("azbad",!!pick&&!!reason);
      z.setAttribute("role","button");z.tabIndex=ok&&enabled?0:-1;
      z.setAttribute("aria-disabled",String(!ok||!enabled));
      const fill=pick&&r>=0?Math.min(pick.n,Math.max(0,r+1-(rowsMe[String(r)]||[]).length)):0;
      const hint=!pick?"":reason?reason:r<0?"全部 "+pick.n+" 块到地板"
        :"入行 "+fill+" · 溢出 "+(pick.n-fill);
      const slots=z.querySelectorAll(".azslot-e");
      slots.forEach((slot,i)=>{
        const preview=ok&&i>=slots.length-fill;
        slot.classList.toggle("azpreview",preview);
        slot.setAttribute("aria-hidden","true");
        slot.innerHTML=preview?tile(pick.col):"";
      });
      const label=z.querySelector(".azrowhint");
      label.textContent=hint;
      const spill=ok&&r>=0?pick.n-fill:0;
      if(spill){
        const badge=document.createElement("span");badge.className="azoverflow";
        badge.setAttribute("aria-hidden","true");
        badge.innerHTML="↓"+(r<3?tile(pick.col):"")+spill;
        label.appendChild(badge);
      }
      z.classList.toggle("azspill",spill>0);
      z.setAttribute("aria-label",(r<0?"地板":"第 "+(r+1)+" 行")+(hint?"，"+hint:"，先选颜色"));
    });
  };
  move.refresh=refresh;
  const recover=()=>{
    if(!current())return;
    move.busy=true;move.pick=null;move.recover=true;move.recoverSnapshot=state.gst;
    move.message="这手尚未确认，正在刷新；已取的砖可继续落位。";
    move.refresh();requestSync();
  };
  const submit=async r=>{
    const pick=selected();
    if(!canInput()||!pick||(r>=0&&!canRow(r,pick.col)))return;
    move.busy=true;move.message="";move.refresh();
    try{
      if(!pick.pending){
        const x=await gameAPI("action",{room_id:key.room,action:{op:"take",src:pick.src,col:pick.col}});
        if(!current())return;
        if(!x||!x.ok){recover();return}
      }
      if(!current())return;
      const live=state.gst.state,held=live.pending;
      if(held&&held.length&&(held.length!==pick.n||held.some(c=>c!==pick.col))){recover();return}
      // 正常 take 的 SSE 可能已重绘，也可能还没到；HTTP 成功后只续发一次。
      const x=await gameAPI("action",{room_id:key.room,
        action:r<0?{op:"floor"}:{op:"place",row:r}});
      if(current()&&(!x||!x.ok))recover();
    }catch(_e){recover()}
  };
  d.addEventListener("click",e=>{
    if(suppressClick){suppressClick=false;return}
    if(!canInput())return;
    const t=e.target.closest("[data-azsrc]");
    if(t&&!pending){
      const src=t.dataset.azsrc,col=t.dataset.azcol;
      move.pick=move.pick&&move.pick.src===src&&move.pick.col===col?null:{src,col,n:sourceCount(src,col)};
      origin=t;move.message="";refresh();
      if(move.pick){
        revealBoard();
        if(e.detail===0)d.querySelector(".azok")?.focus?.({preventScroll:true});
      }
      return;
    }
    const z=e.target.closest("[data-azdrop]");if(z)submit(+z.dataset.azdrop);
  });
  d.addEventListener("keydown",e=>{
    const z=e.target.closest("[data-azdrop]");
    if(z&&(e.key==="Enter"||e.key===" ")){e.preventDefault();submit(+z.dataset.azdrop)}
    if(e.key==="Escape")cancel.click();
  });
  const colCss={r:"#B9361F",w:"#F7EACB",b:"#17469A",y:"#EAB325",k:"#192231"};
  const ghost=document.createElement("div");ghost.className="azghost";d.appendChild(ghost);
  let drag=null,suppressClick=false;
  const endDrag=()=>{
    drag=null;ghost.style.display="none";
    d.querySelectorAll(".azsel").forEach(z=>z.classList.remove("azsel"));
  };
  d.addEventListener("pointerdown",e=>{
    const t=e.target.closest("[data-azsrc]");
    if(e.pointerType!=="mouse"||e.button!==0||!t||!canInput()||pending)return;
    drag={src:t.dataset.azsrc,col:t.dataset.azcol,x:e.clientX,y:e.clientY,moved:false};
  });
  d.addEventListener("pointermove",e=>{
    if(!drag||!canInput())return;
    if(!drag.moved&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<7)return;
    e.preventDefault();
    if(!drag.moved){
      drag.moved=true;origin=null;
      move.pick={src:drag.src,col:drag.col,n:sourceCount(drag.src,drag.col)};refresh();
    }
    ghost.style.backgroundColor=colCss[drag.col];ghost.style.display="block";
    ghost.style.backgroundImage=tileSrc(drag.col)?"url("+tileSrc(drag.col)+")":"";
    ghost.style.left=(e.clientX-13)+"px";ghost.style.top=(e.clientY-13)+"px";
    try{d.setPointerCapture(e.pointerId)}catch(_e){}
    const el=document.elementFromPoint(e.clientX,e.clientY),z=el&&el.closest("[data-azdrop]");
    d.querySelectorAll(".azsel").forEach(x=>x.classList.remove("azsel"));
    if(z&&d.contains(z)&&z.classList.contains("azok"))z.classList.add("azsel");
  });
  d.addEventListener("pointerup",e=>{
    if(!drag)return;
    const moved=drag.moved;endDrag();if(!moved)return;
    suppressClick=true;setTimeout(()=>{suppressClick=false},0);
    const el=document.elementFromPoint(e.clientX,e.clientY),z=el&&el.closest("[data-azdrop]");
    if(z&&d.contains(z))submit(+z.dataset.azdrop);
  });
  d.addEventListener("pointercancel",endDrag);
  refresh();
  if(pending&&canInput()&&!move.shownPending){
    move.shownPending=true;revealBoard();
  }

},
});
"""

WEB_CSS = r"""
#gpanel .card:has(.azgrid){width:min(1230px,calc(100vw - 12px));box-sizing:border-box}
#gmain:has(.azgrid){max-height:calc(94dvh - 132px)}
.azgrid{--ink:#173856;--gold:#ae854c;--paper:#fcf5e7;--line:#b6a27f;
  display:grid;grid-template-columns:minmax(290px,1fr) minmax(0,2fr);
  grid-template-areas:"info boards" "tip boards" "left boards" "right boards";
  align-items:start;align-content:start;gap:0 14px;padding:14px;color:var(--ink);
  border:1px solid #97784e;border-radius:9px;background:repeating-linear-gradient(2deg,#e6d4b7 0,#ecdcc3 3px,#ebdbc2 8px,#e3d1b5 9px);
  box-shadow:inset 0 0 0 4px #ffffff52;font:14px/1.35 system-ui,sans-serif}
.azgrid *{box-sizing:border-box}
.azgrid h3,.azgrid h4{margin:0;color:inherit}
.azgrid h4{font:bold 12px/1.4 system-ui,sans-serif;letter-spacing:.12em}
.azinfo{grid-area:info;overflow:hidden;border:1px solid var(--gold);background:#153650;color:#fff3db;border-radius:6px 6px 0 0}
.azmural{height:clamp(78px,8vw,102px);background:url(/game-art/azul-harbor.webp) center/cover}
.azlegend{display:flex;align-items:center;justify-content:space-between;padding:7px 12px;gap:5px}
.azlegend h3{font:700 22px/1.15 Georgia,serif;letter-spacing:.13em}.azlegend>span{font-size:12px}.azmanga-title{display:none}
#gmain:has(.azgrid .azhistory[aria-expanded=false])~#glog{display:none}
.aztools{grid-area:tip;display:flex;align-items:center;flex-wrap:wrap;padding:0 8px;background:var(--paper);border-inline:1px solid var(--line)}
.azturn{flex:1;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:13px}
.aztools button,.azactions button{min-width:44px;min-height:44px;padding:0 7px;cursor:pointer;font:600 13px system-ui}
#gpanel .aztools button,#gpanel .azactions button{background:none;border:none;color:inherit;box-shadow:none}
#gpanel .aztools button:hover,#gpanel .azactions button:hover{text-decoration:underline}
.aztools button[aria-expanded=true]{text-decoration:underline;text-underline-offset:4px}
.aztip{flex-basis:100%;padding-bottom:8px;font-size:13px}
.aztools:not(.aznotice):has(.azhelp[aria-expanded=false]) .aztip,.azdrop.azok:not(.azspill) .azrowhint{
  position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);padding:0}
.azhand,.azheld{display:flex;align-items:center;gap:4px}
.azheld{font:700 13px system-ui;white-space:nowrap}
.azheld .aztile{width:27px;height:27px}
.azhand .azheld b{font:700 14px system-ui}
.azbhead small,.azhand,.azbhead>b{flex:none}
.azactions button[hidden]{display:none}
.azactions button{text-decoration:underline;text-underline-offset:3px}
.azname{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.azleft{grid-area:left;padding:10px;border-radius:0 0 6px 6px;background-color:#183a52!important;background-size:160px!important;background-repeat:repeat!important;color:#fff3d9;box-shadow:inset 0 0 0 2px #bda374}
.azfactories{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:6px 0 9px}
.azfactory{position:relative;display:grid;justify-items:center}
.azplate{display:grid;place-items:center;width:min(100%,98px);aspect-ratio:1;border-radius:50%;background-color:#faf6e8!important;box-shadow:inset 0 0 0 2px #d4c49d,0 3px 3px #061b28aa}
.azquartet{width:68%;aspect-ratio:1;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-content:center;gap:2px;transform:rotate(-5deg)}
.azfactory:nth-child(even) .azquartet{transform:rotate(5deg)}
.azfactory>b{position:absolute;bottom:-2px;background:#ffefd0;color:#18394d;border:1px solid #b19463;border-radius:10px;padding:0 5px;font:600 10px/14px Georgia,serif}
.azpick{appearance:none;border:0;padding:0;display:block;position:relative;width:100%;aspect-ratio:1;
  color:var(--ink);background:transparent;border-radius:4px;touch-action:manipulation;cursor:grab;user-select:none}
.aztile{display:block;width:100%;height:100%;border-radius:3px;object-fit:contain;box-shadow:0 2px 2px #261b1755;pointer-events:none}
.azpick:disabled{opacity:1;cursor:default}.azpick.azchosen,.azpick:focus-visible,.azdrop:focus-visible{outline:3px solid #f06c28;outline-offset:1px;z-index:1}
.azcenter{display:flex;align-items:center;gap:8px;border-top:1px solid #dfcfad66;padding-top:7px}
.azpool{flex:1;min-width:0;min-height:44px;display:flex;align-items:center;gap:7px;flex-wrap:wrap;padding:5px 8px;border-radius:22px;background:#e7d8b8!important;box-shadow:inset 0 1px 4px #503a26aa}
.azpool .azpick{width:30px}.azpool b{position:absolute;bottom:-2px;right:-4px;font:700 10px/12px system-ui;background:#182a3a;color:#fff;padding:0 2px;border-radius:2px}
.azfirst-marker{display:inline-grid;place-items:center;width:22px;height:22px;max-width:100%;max-height:100%;background:#fff0c2;border:2px double #a57831;color:#68481e;border-radius:50%;font:bold 15px/1 Georgia,serif}
.azright{grid-area:right;display:flex;gap:16px;align-items:center;padding:6px 10px;background:#f5eddc;border:1px solid var(--line);margin-top:6px;border-radius:5px}
.azright h4{font-size:10px;color:#6b654e}.azringw{position:relative;width:42px;height:42px}.azring{width:100%;height:100%}
.azboards{grid-area:boards;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,322px),1fr));gap:12px;min-width:0}
.azboard{--cell:clamp(19px,2vw,29px);min-width:0;padding:10px;border-radius:8px;border:1px solid var(--gold)!important;
  background-color:var(--paper)!important;box-shadow:0 3px 6px #47352033}
.azboard.me{order:-1}.azboard.me .azbhead{min-height:48px;padding-block:1px}.azbhead{display:flex;align-items:center;gap:6px;padding:2px 1px 9px;border-bottom:2px solid var(--ink);font:700 18px/1.2 Georgia,serif}
.azbhead small{font:600 11px/1.5 system-ui;color:white;background:var(--ink);padding:0 4px;border-radius:2px}
.azscorechip{width:15px;height:15px;vertical-align:middle;margin-right:3px}.azbhead b{margin-left:auto;white-space:nowrap;font:700 16px/1.3 Georgia,serif}
.azbbody{display:grid;grid-template-columns:1.09fr 1fr;gap:7px;padding:8px 0}.azbbody h4{margin-bottom:4px}
.azrow,.azwrow{height:54px;display:flex;align-items:center;gap:2px}
.azrow{position:relative;justify-content:space-between;padding:0 2px}.azrowcap{font:12px Georgia,serif;color:#486067}
.azrowslots{display:flex;gap:2px}.azslot,.azwcell{width:var(--cell);height:var(--cell);border-radius:3px}
.azslot-e,.azpenalty i{background:#c5ccc0;box-shadow:inset 0 1px 3px #39564a77,0 1px 0 #fff}
.azwcell{opacity:.72;box-shadow:0 0 0 1px #939c86}.azwcell.azfilled{opacity:1;box-shadow:0 2px 3px #283c35}
.azdrop{border-radius:3px;touch-action:manipulation}
.azdrop.azok{outline:1px solid #448265;background:#e7f3d9;cursor:pointer}.azdrop.azsel{outline:3px solid #d57823}
.azdrop.azbad{background:#d5d9cd}.azrowhint{font:10px/12px system-ui;color:#2d4637;white-space:nowrap}
.azrow.azbad .azrowslots{transform:translateY(-5px)}
.azpreview{outline:1px dashed var(--ink);outline-offset:1px}
.azpreview .aztile{opacity:.58;box-shadow:none}
.azrow.azspill .azrowhint{font-size:0;left:19px;right:auto;bottom:50%;transform:translateY(50%)}
.azoverflow{display:inline-flex;align-items:center;gap:2px;font:700 13px/16px system-ui;color:#92361c}
.azoverflow .aztile{width:16px;height:16px}
.azspill[data-azdrop="4"] .azrowcap{align-self:flex-start;margin-top:4px}
.azspill[data-azdrop="4"] .azrowhint{left:0;bottom:1px;transform:none}
.azspill[data-azdrop="4"] .azoverflow{gap:0;font-size:10px;background:var(--paper)}
.azdrop.azok:focus-visible{outline:3px solid #ed6828;outline-offset:-3px}
.azrowhint:empty{display:none}.azrow .azrowhint{position:absolute;bottom:0;right:2px}
.azfloor{position:relative;border-top:1px solid var(--line);padding:7px 4px 2px}.azfloor h4{display:flex;gap:5px;align-items:baseline}
.azfloor small{font:11px system-ui;letter-spacing:0}.azfloors{display:flex;gap:5px;margin-top:5px}
.azpenalty{display:grid;justify-items:center;gap:2px;font:700 11px/1.2 Georgia,serif;color:#804b32}
.azpenalty i{display:grid;place-items:center;width:var(--cell);height:var(--cell);border-radius:3px}
.azghost{position:fixed;width:27px;height:27px;border-radius:4px;background-size:cover;pointer-events:none;z-index:99;display:none}
[data-game-appearance=anime] .azgrid{--ink:#211d21;--line:#514344;--paper:#fff7e6;border:2px solid #201c21;background:#f2e8d4 radial-gradient(#a598833f 1px,transparent 1px) 0 0/5px 5px;border-radius:0;box-shadow:none}
[data-game-appearance=anime] .azmural{background-image:url(/game-art/azul-carp-kiln.webp)}
[data-game-appearance=anime] .azinfo{background:#252125;border:2px solid #211d21;border-radius:0}
[data-game-appearance=anime] .azlegend h3{transform:skew(-8deg);text-shadow:2px 2px #ba4d39}
[data-game-appearance=anime] .azleft{background:#efe2c7 repeating-linear-gradient(-35deg,#fff8e8 0 3px,#f3e9d4 3px 5px)!important;color:#261e20;box-shadow:inset 0 0 0 2px #292125;border-radius:0}
[data-game-appearance=anime] .azplate{background:#fff8e8 radial-gradient(#a9c9bf 25%,transparent 26%) 0 0/5px 5px!important;box-shadow:inset 0 0 0 3px #292125,inset 0 0 0 7px #f39875,3px 3px #292125}
[data-game-appearance=anime] .azboard{background:#fff8e9!important;border:2px solid #211d21!important;border-radius:0;box-shadow:3px 3px #302526}
[data-game-appearance=anime] .azbhead{background:#251f24;color:#fff5de;padding:6px 8px;margin:-10px -10px 0}
[data-game-appearance=anime] .azbhead small{background:#a93b2d}
[data-game-appearance=anime] .azslot-e,[data-game-appearance=anime] .azpenalty i{background:#ebddcb;box-shadow:inset 0 0 0 1px #7c6f64}
[data-game-appearance=anime] .azdrop.azok{background:#ffe3b9;outline-color:#aa412f}
[data-game-appearance=anime] .azpick .aztile{border:1px solid #231f20;box-shadow:2px 2px #292125}
[data-game-appearance=anime] .azwcell:not(.azfilled){opacity:.25;filter:saturate(.6)}
[data-game-appearance=anime] .azwcell.azfilled{box-shadow:0 0 0 1px #24182b,1px 2px #261b2b}
[data-game-appearance=anime] .azpick.azchosen{outline-color:#ff6323;box-shadow:0 0 0 5px #24182b}
/* Each board sizes its tile pitch from its available space, including narrow rooms. */
.azboard{container-type:inline-size;overflow:hidden}
.azbbody,.azfloors{--cell:clamp(14px,8.35cqw,37px)}
.azbbody>div+div{padding-left:4px;border-left:1px solid #a094775e}
.azbhead{border-image:linear-gradient(to right,var(--ink) 78%,var(--gold) 78%) 1}
.azrowcap{font-weight:700}
.azpool small{color:#6a583e}
.azfloor{background:#f4edd680;border-radius:4px}
[data-game-appearance=anime] .azordinary-title{display:none}
[data-game-appearance=anime] .azmanga-title{display:inline}
[data-game-appearance=anime] .azbbody h4{display:table;color:#fff6e6;background:#343038;padding:0 7px;transform:skew(-7deg);letter-spacing:.08em}
[data-game-appearance=anime] .azrowcap{border:1px solid #40383a;background:#fff3db;padding:0 2px;transform:rotate(-6deg)}
[data-game-appearance=anime] .azfloor{border-top:2px solid #282327;background:radial-gradient(#53493923 .8px,transparent 1px) 0 0/4px 4px}
[data-game-appearance=anime] .aztools{border-inline:2px solid #282327}
[data-game-appearance=anime] .azheld .aztile{border:1px solid #120f17;box-shadow:2px 2px #e56649;transform:rotate(-5deg)}
[data-game-appearance=anime] .azheld .aztile:nth-child(even){transform:rotate(5deg)}
[data-game-appearance=anime] .azpool{border:2px solid #292125;background:#ffe7ca!important;box-shadow:inset 0 0 0 3px #f39875}
[data-game-appearance=anime] .azpick:after{content:"";position:absolute;inset:1px;border-radius:3px;pointer-events:none;
  background:linear-gradient(135deg,#fff9 0 9%,transparent 10% 14%,#fffa 15% 17%,transparent 18% 85%,#211a224d 86%)}
[data-game-appearance=anime] .azcenter{border-color:#53493a55}
@media(max-width:900px) and (min-width:641px){.azgrid{grid-template-columns:minmax(240px,.8fr) minmax(0,1fr)}}
@media(max-width:640px){
  #gpanel .card:has(.azgrid){padding:8px;max-height:96dvh}
  #gmain:has(.azgrid){max-height:calc(96dvh - 74px)}
  .azgrid{grid-template-columns:minmax(0,1fr);grid-template-areas:"info" "tip" "left" "boards" "right";padding:8px}
  .azmural{height:70px}.azlegend{padding:5px 9px}.azlegend h3{font-size:19px}
  .azfactories{grid-template-columns:repeat(3,minmax(0,1fr));gap:4px}.azplate{max-width:84px}
  .azboards{margin-top:9px;gap:9px}.azboard{--cell:clamp(17px,5.7vw,27px)}.azrow,.azwrow{height:44px}
}
"""
