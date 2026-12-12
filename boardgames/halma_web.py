"""Room-local halma renderer. The game engine supplies all legal destinations."""

WEB_CSS = r"""
#gmain:has(.hm-table){max-height:calc(90dvh - 106px)}
#gmain:has(.hm-table)~#glog{height:min(12vh,100px)}
.hm-table{width:min(100%,max(305px,90dvh - 332px),552px);margin:0 auto;padding:2px 1px 5px;color:#593928;--hilite:#064c48}
.hm-table.anime{--hilite:#fff29a}
.hm-seats{display:grid;grid-template-columns:repeat(2,1fr);gap:4px;margin-bottom:7px}
.hm-seats>div{min-width:0;display:flex;align-items:center;gap:4px;padding:4px 6px;background:#f6eddb;border-radius:16px;color:#654734;font-size:13px;box-shadow:inset 0 0 0 1px #d9c8ac}
.hm-seats b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1}
.hm-seats em{font-style:normal;font-weight:700;white-space:nowrap;font-size:12px}
.hm-seats .active{background:#194e49;color:white;box-shadow:none}
.hm-table.anime .hm-seats>div{border-radius:5px 18px;color:#514274;background:#efeaff;box-shadow:inset 0 0 0 1px #ad9acb}
.hm-table.anime .hm-seats .active{background:linear-gradient(120deg,#432563,#654193);color:#fff4bc;box-shadow:inset 0 0 0 2px #ffc66f}
.hm-stage{position:relative;aspect-ratio:1;border-radius:9%;background:repeating-linear-gradient(97deg,#9b5a2120,transparent 2px 7px,#fff9d024 8px 9px),linear-gradient(130deg,#f7e1ae,#efd1a0 54%,#ba7b45);box-shadow:inset 0 0 0 4px #834626,inset 0 0 0 6px #ffeac1,0 4px 0 #582d20}
.hm-table.anime .hm-stage{background:radial-gradient(ellipse at 70% 26%,#50559c,#2d255c 68%,#20143f);box-shadow:inset 0 0 0 3px #5d3975,inset 0 0 0 5px #ffc780,0 4px 0 #493356}
.hm-layer,.hm-grid{position:absolute;inset:2.5%;width:95%;height:95%;pointer-events:none}
.hm-grid{display:grid;grid-template:repeat(9,1fr)/repeat(9,1fr);pointer-events:auto}
#gmain .hm-grid button{display:grid;place-items:center;min-width:0;position:relative;background:none;border:none;box-shadow:none;border-radius:50%;padding:0;opacity:1;transform:none;touch-action:manipulation}
#gmain .hm-grid button:disabled{cursor:default}
#gmain .hm-grid button:focus-visible{outline:2px dashed var(--hilite)}
.hm-ball{display:block;position:absolute;width:79%;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle at 32% 24%,white 0 4%,var(--shine) 10%,var(--tone) 38%,var(--deep) 73%,var(--tone) 90%);box-shadow:inset -1px -3px 4px #260d2444,0 2px 2px #2d1719a6,inset 0 0 0 1px #fff5cf99}
.hm-anime-ball{background:radial-gradient(circle at 65% 95%,var(--shine),var(--tone) 40%,var(--deep));box-shadow:0 0 0 1px #ffe5b4,0 3px 2px #160b369e}
.hm-anime-ball svg{width:100%;height:100%;display:block}
.hm-seats .hm-ball{position:relative;width:22px;flex:none}
.hm-grid button:enabled:hover .hm-ball,.hm-grid .picked .hm-ball{transform:translateY(-7%)}
.hm-grid .picked .hm-ball{box-shadow:0 0 0 2px white,0 0 0 5px var(--hilite),0 5px 6px #33211099}
.hm-note{text-align:center;padding-top:9px;line-height:20px;font-size:13px;font-weight:600;color:var(--txt)}
.hm-layer .hm-trace{stroke-dasharray:7 5;animation:hm-route 1.6s linear infinite}
@keyframes hm-route{to{stroke-dashoffset:-36}}
@media(prefers-reduced-motion:reduce){.hm-layer .hm-trace{animation:none}}
"""

WEB_JS = r"""
    const room=state.gst.room, uid=state.uid, anime=gameAppearance()==="anime";
    const ended=room.status==="ended"||s.winner_uid!=null||s.common?.ended;
    const mine=!ended&&s.turn_uid===uid&&s.players.includes(uid)&&room.players.includes(uid);
    const key=JSON.stringify([room.room_id,room.round,uid]);
    // Keep only the previous public position in this panel. Validate the change
    // against its allowed moves so that undo and departures don't invent paths.
    const view=box.halmaView?.key===key?box.halmaView:(box.halmaView={key});
    const pos=(x,y)=>y*s.size+x, point=i=>[i%s.size,Math.floor(i/s.size)];
    const board=s.board.flat(), same=(a,b)=>a.join()===b.join();
    const before=view.snapshot;
    if(before&&!same(before.board,s.board)){
      const old=before.board.flat(), changed=board.map((v,i)=>v!==old[i]?i:-1).filter(i=>i>=0);
      const arrivals=changed.filter(i=>board[i]&&!old[i]);
      const to=arrivals.length===1?arrivals[0]:null;
      const from=to==null?null:changed.find(i=>old[i]&&!board[i]&&before.hints?.[point(i)]?.some(p=>pos(...p)===to));
      view.last=from!=null&&changed.length===2&&old[from]===board[to]
        ?{from,to,jump:distance(from,to)===2}:null;
      view.selected=null;
    }
    view.snapshot=s;
    const legal=new Map();
    if(mine)for(const {from,to} of gLegal()){
      if(!s.hints?.[from]?.some(p=>same(p,to)))continue;
      const i=pos(...from);
      if(!legal.has(i))legal.set(i,[]);
      legal.get(i).push(pos(...to));
    }
    if(!legal.has(view.selected))view.selected=null;
    const table=document.createElement("section");
    table.className="hm-table"+(anime?" anime":"");
    const fresh=()=>table.isConnected&&state.groom===room.room_id&&state.uid===uid&&state.gst?.state===s;
    function play(i){
      if(!fresh()||!mine||table.inert)return;
      const j=view.selected;
      if(legal.has(i)){
        view.selected=i===j?null:i;
        paint();
        table.querySelector('[data-pos="'+i+'"]').focus({preventScroll:true});
      }else if(legal.get(j)?.includes(i)){
        const [fx,fy]=point(j),[tx,ty]=point(i);
        table.inert=true;
        const retry=()=>{if(fresh())table.inert=false;};
        gameAPI("action",{room_id:room.room_id,action:{fx,fy,tx,ty}})
          .then(d=>{if(!d.ok)retry();}).catch(()=>{retry();if(fresh())showStatus("走子失败，请重试");});
      }
    }
    table.onclick=e=>{
      const cell=e.target.closest("button[data-pos]");
      if(cell&&!cell.disabled)play(+cell.dataset.pos);
    };
    table.onkeydown=e=>{if(e.key==="Escape"&&view.selected!=null)play(view.selected);};
    const names=u=>esc(gnick(u))+(u===uid?" · 我":"");
    function distance(i,j){
      const [x,y]=point(i),[u,v]=point(j);
      return Math.max(Math.abs(x-u),Math.abs(y-v));
    }
    const colors=anime?[
      ["#ff628d","#ab2167","#ffcfb4"],["#719dff","#333095","#bbf8ff"],
      ["#24ceb1","#097781","#d5ffd5"],["#ffa928","#ae540e","#fff6a8"]
    ]:[
      ["#ce3528","#631521","#ffbaa0"],["#265ab2","#122652","#aacdff"],
      ["#12816b","#063335","#9ffbd1"],["#eba126","#88421e","#fff0a7"]
    ];
    const symbols=[
      "M50 16 59 38 83 40 64 56 70 80 50 67 29 80 35 56 17 40 41 38Z",
      "M72 19A33 33 0 1 0 78 72Q30 65 72 19Z",
      "M50 13Q55 42 80 50 55 58 50 88 45 58 20 50 45 42 50 13Z",
      "M50 13 60 33 84 30 72 50 84 70 60 67 50 87 40 67 16 70 28 50 16 30 40 33Z"
    ];
    function marble(arm){
      const [tone,deep,shine]=colors[arm];
      const mark=anime?'<svg viewBox="0 0 100 100"><path d="'+symbols[arm]+'" fill="#fff4b2" stroke="#fffbe4" stroke-width="3"/>'
        +'<path d="M12 40Q18 14 44 10Q25 24 12 40M87 60Q84 80 63 88Q75 76 87 60" fill="white"/></svg>':"";
      return '<span class="hm-ball'+(anime?' hm-anime-ball':'')+'" style="--tone:'+tone+';--deep:'+deep+';--shine:'+shine+'">'+mark+'</span>';
    }
    const arms=s.arms.map(mask=>mask.flat()), valid=s.valid.flat();
    const center=i=>point(i).map(c=>20+40*c);
    const layer=art=>'<svg aria-hidden="true" class="hm-layer" viewBox="0 0 360 360">'+art+'</svg>';
    let wood="",rails="",holes="";
    for(let a=0;a<4;a++){
      const hue=colors[a][0];
      wood+='<g transform="rotate('+a*90+' 180 180)"><path d="M22 4H338L180 162Z" fill="'+hue+'" fill-opacity="'+(anime ? .19 : .13)+'"/>'
        +(anime?'<path d="M-2 24Q15 24 24 -2M-3 34Q24 29 34 -3" fill="none" stroke="#eac57c"/><path d="M11 -2 14 8 24 11 14 14 11 24 8 14 -2 11 8 8Z" fill="#ffe890"/>'
        :'<circle cx="12" cy="12" r="7" fill="#995530"/><circle cx="12" cy="11" r="5" fill="#f4d699"/><path d="m9 13 6 -4" stroke="#865431" stroke-width="2"/>')+'</g>';
    }
    if(anime)wood+='<g stroke="#e3b9ff" opacity=".48" fill="none"><circle cx="180" cy="180" r="123"/><circle cx="180" cy="180" r="117" stroke-width="3" stroke-dasharray="1 7"/><path d="M180 35 265 297 42 135H318L95 297Z"/></g>';
    valid.forEach((v,i)=>{
      if(!v)return;
      const [x,y]=point(i), [cx,cy]=center(i), arm=arms.findIndex(mask=>mask[i]);
      for(const [dx,dy] of [[1,0],[0,1],[1,1],[-1,1]]){
        if(x+dx>=0&&x+dx<9&&valid[pos(x+dx,y+dy)])rails+='M'+cx+' '+cy+'l'+dx*40+' '+dy*40;
      }
      const edge=arm<0?(anime?"#eadfff":"#f8dfae"):colors[arm][0];
      holes+='<g transform="translate('+cx+' '+cy+')"><circle r="11.5" cy="1" fill="'+(anime?"#7464a7":"#fff2c2")+'"/>'
        +'<circle r="10" fill="'+(anime?"#171535":"#724633")+'" stroke="'+edge+'" stroke-width="1.6"/>'
        +'<ellipse cy="2.5" rx="8" ry="6" fill="'+(anime?"#433e76":"#b98258")+'"/></g>';
    });
    const surface=layer(wood+'<path d="'+rails+'" fill="none" stroke="'+(anime?"#e6d1ff66":"#70432259")+'" stroke-width="1.1"/>'+holes);
    function route(from,to,preview){
      const [x,y]=center(from), [u,v]=center(to), jump=distance(from,to)===2;
      const dx=u-x,dy=v-y, bend=jump?42/Math.hypot(dx,dy):0;
      const d='M'+x+' '+y+'Q'+((x+u)/2+dy*bend)+' '+((y+v)/2-dx*bend)+' '+u+' '+v;
      const ink=anime?"#ffed8e":"#07554f",rim=anime?"#63315e":"#fff8cd";
      return '<g fill="none" stroke="'+ink+'" stroke-width="3"><path stroke="'+rim+'" stroke-width="6" d="'+d+'"/>'
        +'<path class="'+(preview?"hm-trace":"")+'" d="'+d+'"/>'
        +(preview?'<circle cx="'+u+'" cy="'+v+'" r="15" fill="'+rim+'"/><circle cx="'+u+'" cy="'+v+'" r="'+(jump?9:5)+'" fill="'+(jump?"none":ink)+'"/>'
          :'<circle cx="'+x+'" cy="'+y+'" r="8" fill="'+rim+'"/><circle cx="'+u+'" cy="'+v+'" r="18" stroke="'+rim+'" stroke-width="5"/><circle cx="'+u+'" cy="'+v+'" r="19"/>')+'</g>';
    }
    function paint(){
      const j=view.selected,last=view.last,targets=legal.get(j)||[];
      const seats=s.players.map(u=>{
        const a=s.owners[u],goal=(a+2)%4,arrived=board.filter((v,i)=>v===u&&arms[goal][i]).length;
        const active=u===(ended?s.winner_uid:s.turn_uid);
        return '<div class="'+(active?"active":"")+'" data-player="'+u+'">'+marble(a)+'<b>'+names(u)+'</b><em>'+["↓","←","↑","→"][a]+' '+arrived+'/'+arms[goal].filter(Boolean).length+'</em></div>';
      }).join("");
      let grid="";
      board.forEach((v,i)=>{
        if(!valid[i])return;
        const [x,y]=point(i), target=targets.includes(i), pick=i===j;
        const what=v?gnick(v)+"的棋子":target?(distance(j,i)===2?"跳到这里":"移到这里"):"空位";
        grid+='<button type="button" data-pos="'+i+'" class="'+(pick?"picked":target?"target":"")+'" style="grid-area:'+(y+1)+'/'+(x+1)+'"'
          +' aria-label="'+esc((y+1)+"行"+(x+1)+"列 "+what)+'" aria-pressed="'+pick+'"'+(legal.has(i)||target?"":" disabled")+'>'+ (v?marble(s.owners[v]):"")+'</button>';
      });
      const path=j!=null?targets.map(i=>route(j,i,true)).join(""):last?route(last.from,last.to,false):"";
      const note=ended?(s.winner_uid!=null?esc(gnick(s.winner_uid))+" 获胜":"本局结束")
        :j!=null?"实心走一步 · 空心跳一子 · 再点取消":(last?(last.jump?"跳过一子":"移动一格")+"　":"")+(mine?"轮到你 · 选一颗弹珠":"轮到 "+esc(gnick(s.turn_uid)));
      table.innerHTML='<div class="hm-seats">'+seats+'</div><div class="hm-stage" data-last="'+(last?[last.from,last.to]:"")+'">'+surface+layer(path)+'<div class="hm-grid">'+grid+'</div></div><div class="hm-note" role="status">'+note+'</div>';
    }
    paint();
    box.append(table);
"""
