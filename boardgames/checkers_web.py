"""Room-local checkers renderer. The game engine supplies all legal destinations."""

WEB_CSS = r"""
#gmain:has(.ck-table){max-height:calc(90dvh - 106px)}
#gmain:has(.ck-table)~#glog{height:min(12vh,100px)}
.ck-table{width:min(100%,max(306px,90dvh - 322px),560px);margin:auto;padding:2px 1px 5px;--bright:#fff58a;--quiet:#afffe8}
.ck-seats{display:flex;gap:6px;margin-bottom:7px}
.ck-seats>div{display:flex;align-items:center;gap:6px;padding:3px 8px 4px 5px;border-radius:6px;background:#f2e9da;box-shadow:inset 0 0 0 1px #bdab8e;flex:1;min-width:0;color:#533824;font-size:13px;font-weight:700}
.ck-seats .active{background:#54392f;color:#fff3cf;box-shadow:inset 0 -3px 0 #e7ab59}
.ck-seats b{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.ck-table.anime .ck-seats>div{border-radius:18px 7px;background:#ffe7e4;color:#632947;box-shadow:inset 0 0 0 1px #d99397}
.ck-table.anime .ck-seats .active{background:#214955;color:#ffefc7;box-shadow:inset 0 -3px 0 #eda35e}
.ck-stage{position:relative;aspect-ratio:1;background:linear-gradient(135deg,#74422c,#b37843 35%,#74422c 70%,#915a36);border-radius:3%;box-shadow:inset 0 0 0 2px #684028,inset 0 0 0 4px #c99760,0 4px 0 #4c291c}
.ck-table.anime .ck-stage{background:repeating-linear-gradient(135deg,#ad2840 0 5px,#da534f 5px 10px);box-shadow:inset 0 0 0 2px #5c1531,inset 0 0 0 4px #ffc875,0 4px 0 #5f1838}
.ck-grid{position:absolute;inset:3.6%;display:grid;grid-template:repeat(8,1fr)/repeat(8,1fr);box-shadow:0 0 0 2px #4e281c,0 0 0 3px #fdd895}
#gmain .ck-grid button{position:relative;min-width:0;border:0;padding:0;display:grid;place-items:center;border-radius:0;background:repeating-linear-gradient(5deg,#9e541015 0 1px,transparent 2px 5px),linear-gradient(150deg,#ffeac1,#e8c188);box-shadow:inset 0 1px 0 #fff3db57,inset 1px 0 0 #4d24171a;touch-action:manipulation;transform:none;opacity:1}
#gmain .ck-grid button.dark{background:repeating-linear-gradient(92deg,#f8dfad0c 0 1px,transparent 1px 4px),linear-gradient(140deg,#906348,#704936)}
#gmain .ck-table.anime .ck-grid button{background:radial-gradient(ellipse at bottom,#ffe4ba,#fff3dd);box-shadow:none}
#gmain .ck-table.anime .ck-grid button.dark{background:radial-gradient(circle at 50% 100%,transparent 35%,#b9efdf22 37% 41%,transparent 42%) 0 0/25% 16%,linear-gradient(150deg,#397578,#1d4957)}
#gmain .ck-grid button:disabled{cursor:default}
#gmain .ck-grid button:enabled:hover,#gmain .ck-grid button:focus-visible{outline:3px solid var(--quiet);outline-offset:-3px}
.ck-disc{position:absolute;width:88%;aspect-ratio:1;filter:drop-shadow(0 2px 1px #280717a6)}
.ck-seats .ck-disc{position:relative;flex:none;width:25px}
.ck-grid .picked .ck-disc{transform:translateY(-6%)}
.ck-grid .picked,.ck-grid .target{z-index:1}
.ck-grid .picked:before,.ck-grid .land:before,.ck-grid .start:before{content:"";position:absolute;inset:0;background:#ffe37154;box-shadow:inset 0 0 0 2px #ffc65a}
.ck-grid .picked:before{background:#ffe45c94;box-shadow:inset 0 0 0 3px var(--bright)}
.ck-grid .start:after{content:"";position:absolute;inset:16%;border:2px dashed #ffe799;border-radius:50%}
.ck-grid .target:before{content:"";position:absolute;width:34%;aspect-ratio:1;border-radius:50%;background:var(--quiet);box-shadow:0 0 0 2px #165c54,0 0 0 4px #fff8d0}
.ck-grid .target.special:before{width:70%;background:#ffe282;box-shadow:0 0 0 2px #842a2a,0 0 0 4px #fff8d0}
.ck-grid .threat:before{content:"";position:absolute;inset:0;background:#ff604490;box-shadow:inset 0 0 0 3px #ffba6a}
.ck-grid .threat:after{content:"";position:absolute;top:-2%;right:-1%;width:26%;height:26%;background:#fff59f;clip-path:polygon(0 0,100% 0,100% 100%)}
.ck-take,.ck-crown,.ck-gone,.ck-petal{position:absolute;width:61%;pointer-events:none}
.ck-take.combo{width:38%;right:0;top:0;background:#fff4c1;border-radius:50%}
.ck-gone{opacity:.94}
.ck-petal{width:40%;opacity:.35}
/* Keep the four medallions within the 3.6% rim, clear of playable corners. */
.ck-flower{position:absolute;pointer-events:none;width:3.6%;border-radius:50%;background:#81243c;box-shadow:inset 0 0 0 1px #ffc875}
.ck-flower:nth-of-type(odd){left:0}
.ck-flower:nth-of-type(even){right:0}
.ck-flower:nth-of-type(-n+2){top:0}
.ck-flower:nth-of-type(n+3){bottom:0}
.ck-note{text-align:center;padding-top:9px;line-height:20px;font-size:13px;font-weight:600;color:var(--txt)}
@media(prefers-reduced-motion:no-preference){
 .ck-grid .land .ck-disc{animation:ck-drop .28s ease-out}
 .ck-grid .land .ck-king{animation:ck-drop .48s ease-out}
}
@keyframes ck-drop{from{transform:translateY(-12%) scale(1.15)}70%{transform:translateY(3%) scale(.98)}}
"""

WEB_JS = r"""
    const room=state.gst.room, uid=state.uid, anime=gameAppearance()==="anime";
    const ended=room.status==="ended"||s.winner_uid!=null||s.common?.ended;
    const mine=!ended&&s.turn_uid===uid&&s.players.includes(uid)&&room.players.includes(uid);
    const key=JSON.stringify([room.room_id,room.round,uid]);
    // Keep only the previous public position in this panel. Validate the change
    // against its allowed moves so that undo and departures don't invent paths.
    const view=box.checkersView?.key===key?box.checkersView:(box.checkersView={key});
    const pos=(x,y)=>y*s.size+x, point=i=>[i%s.size,Math.floor(i/s.size)];
    const board=s.board.flat(), same=(a,b)=>a.join()===b.join();
    const before=view.snapshot;
    if(before&&!same(before.board,s.board)){
      const old=before.board.flat(), changed=board.map((v,i)=>v!==old[i]?i:-1).filter(i=>i>=0);
      const arrivals=changed.filter(i=>board[i]&&!old[i]);
      const to=arrivals.length===1?arrivals[0]:null;
      const from=to==null?null:changed.find(i=>old[i]&&!board[i]&&before.hints?.[point(i)]?.some(p=>pos(...p)===to));
      view.last=from!=null&&changed.length<=3&&old[from]%2===board[to]%2
        ?{from,to,taken:changed.find(i=>i!==from&&i!==to),crown:old[from]<3&&board[to]>2}:null;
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
    table.className="ck-table"+(anime?" anime":"");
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
    const crown='<path d="M15 34 35 49 50 23 65 49 85 34 77 69H23Z M24 78H76" stroke-linejoin="round" stroke-linecap="round" stroke="#542219" stroke-width="8" fill="#ffcf4d"/>'
      +'<path d="M15 34 35 49 50 23 65 49 85 34 77 69H23Z M24 78H76" fill="#ffcb41" stroke="#fff0b3" stroke-width="4"/><path fill="#9d2936" d="M50 45 57 54 50 63 43 54Z"/>';
    const blades='<path stroke="#772438" stroke-width="9" stroke-linecap="round" d="M25 24 76 75M75 24 24 75M21 54 47 80M53 80 79 54"/>';
    const flower='<g fill="#ed9a9b">'+[0,72,144,216,288].map(a=>'<path transform="rotate('+a+' 50 50)" d="M50 53Q14 18 43 5L50 15 58 5Q86 18 50 53"/>').join("")+'</g><circle cx="50" cy="50" r="10" fill="#ffc760"/>';
    const icon=(cls,art)=>'<svg aria-hidden="true" viewBox="0 0 100 100" class="'+cls+'">'+art+'</svg>';
    function disc(v){
      const red=v%2===0, king=v>2;
      const [dark,mid,light]=red?["#66111d","#c0262b","#ff8773"]:["#0d0f1c","#292b36","#77798a"];
      let face="";
      if(king)face=crown;
      else if(anime){
        // Two masks, with different ears and eyes. A king replaces the face with a crown.
        face=red?'<path fill="#fff2dc" d="M19 19 41 33Q50 30 59 33L81 19 77 47Q86 60 50 81Q14 60 23 47Z"/>'
          +'<path fill="#c12436" d="M24 25 37 35 29 41 M76 25 63 35 71 41 M50 33 57 42 50 52 43 42Z M25 45Q41 49 43 59Q26 57 25 45M75 45Q59 49 57 59Q74 57 75 45"/>'
          +'<path fill="#5a1727" d="M43 64Q50 60 57 64L50 70Z"/>'
          :'<path d="M21 45 21 18 39 32Q50 29 61 32L79 18 79 45Q93 76 50 77Q7 76 21 45Z" fill="#12152e" stroke="#ffdda3" stroke-width="3"/>'
          +'<path fill="#ffdc79" d="M28 46Q43 44 44 57Q31 60 28 46M72 46Q57 44 56 57Q69 60 72 46M45 61H55L50 67Z M54 35A8 8 0 1 0 57 44Q48 45 54 35"/>'
          +'<path d="M15 56 31 60M15 67 31 65 M85 56 69 60M85 67 69 65" stroke="#fff2c4" stroke-width="3"/>';
      }else face='<circle cx="50" cy="49" r="29" fill="none" stroke="'+dark+'" stroke-width="5"/><circle cx="50" cy="50" r="27" fill="none" stroke="'+light+'" stroke-width="2"/>'
        +'<circle cx="50" cy="48" r="17" fill="'+dark+'" opacity=".35"/><path d="M35 53Q50 66 65 53" stroke="'+light+'" stroke-width="2" fill="none"/>';
      const edge=anime?"#ffe2a6":light;
      return icon("ck-disc"+(king?" ck-king":""),'<circle cx="50" cy="54" r="45" fill="'+dark+'" stroke="'+(king?"#ffd256":dark)+'" stroke-width="2"/>'
        +'<circle cx="50" cy="47" r="44" fill="'+mid+'" stroke="'+edge+'" stroke-width="3"/>'
        +'<circle cx="50" cy="47" r="39" fill="none" stroke="'+edge+'" stroke-width="5" stroke-dasharray="2 5" opacity=".72"/>'
        +'<path d="M13 28Q48 -14 87 29Q51 14 13 28" fill="white" opacity=".16"/>'+face);
    }
    function capture(i,j){
      // Scan only the server-approved diagonal. A long king move can be quiet.
      const [x,y]=point(i),[u,v]=point(j);
      const step=Math.sign(u-x)+s.size*Math.sign(v-y);
      for(let d=1;d<Math.abs(u-x);d++)if(board[i+d*step])return i+d*step;
      return null;
    }
    const takes=new Map();
    for(const [i,moves] of legal){
      for(const j of moves){
        const k=capture(i,j);
        if(k!=null)takes.set(j+":"+i,k);
      }
    }
    const corners=anime?icon("ck-flower",flower).repeat(4):"";
    function paint(){
      const j=view.selected,last=view.last,targets=legal.get(j)||[];
      const threats=new Set(targets.map(i=>takes.get(i+":"+j)).filter(k=>k!=null));
      const seats=s.players.map((u,side)=>{
        const count=board.filter(v=>v&&(v-1)%2===side).length;
        const active=u===(ended?s.winner_uid:s.turn_uid);
        return '<div class="'+(active?"active":"")+'" data-player="'+u+'">'+disc(side+1)+'<b>'+names(u)+'</b>'+(side?"↑ ":"↓ ")+count+' 子</div>';
      }).join("");
      let grid="",promotes=false;
      board.forEach((v,i)=>{
        const [x,y]=point(i),target=targets.includes(i),pick=i===j,dark=(x+y)%2===1;
        const take=target&&takes.has(i+":"+j),crownHere=target&&board[j]<3&&(y===0||y===s.size-1);
        if(crownHere)promotes=true;
        let label=v?s.legend[v]:target?(take?"吃子":"走子")+(crownHere?"并升王":""):"空位";
        const classes=[dark?"dark":"",pick?"picked":"",target?"target":"",take||crownHere?"special":"",threats.has(i)?"threat":""];
        let art=v?disc(v):anime&&!dark&&(x+y)%4===0?icon("ck-petal",flower):"";
        if(j==null&&last){
          if(last.from===i)classes.push("start");
          if(last.to===i)classes.push("land");
          if(last.taken===i)art=icon("ck-gone",'<path stroke="#ffe090" stroke-width="6" d="M30 30 70 70M70 30 30 70"/><circle cx="50" cy="50" r="44" stroke="#ffe090" stroke-width="4" stroke-dasharray="8 8" fill="none"/>');
        }
        if(take||crownHere)art=icon(crownHere?"ck-crown":"ck-take",crownHere?crown:blades);
        if(take&&crownHere)art+=icon("ck-take combo",blades);
        grid+='<button type="button" data-pos="'+i+'" class="'+classes.join(" ")+'" aria-label="'+esc((y+1)+"行"+(x+1)+"列 "+label+(threats.has(i)?" 可吃":""))+'" aria-pressed="'+pick+'"'+(target||legal.has(i)?"":" disabled")+'>'+art+'</button>';
      });
      const outcome=last?[last.taken!=null?"吃掉一子":"",last.crown?"升王":""].filter(Boolean).join(" · "):"";
      const note=ended?(s.winner_uid!=null?esc(gnick(s.winner_uid))+" 获胜":"本局结束")
        :j!=null?(promotes?"皇冠格升王":threats.size?"交叉格吃子":"点亮格落子")+" · 再点取消"
        :(outcome?outcome+"　":"")+(mine?"轮到你"+(takes.size?" · 可吃子":""):"轮到 "+esc(gnick(s.turn_uid)));
      table.innerHTML='<div class="ck-seats">'+seats+'</div><div class="ck-stage" data-last="'+(last?[last.from,last.to]:"")+'"><div class="ck-grid">'+grid+'</div>'+corners+'</div><div class="ck-note" role="status">'+note+'</div>';
    }
    paint();
    box.append(table);
"""
