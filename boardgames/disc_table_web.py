"""Shared web table frame for the two disc games. The game owns its playing surface."""
WEB_CSS = r"""
#gpanel .card:has(.disc-table){width:min(96vw,510px);padding:10px;box-sizing:border-box}
/* Reserve the complete action bar under the 3:1 illustration, even on short desktops. */
body[data-game-appearance="anime"] #gpanel .card:not(.full):has(.disc-table){width:min(96vw,clamp(350px,calc(66dvh - 108px),510px))}
#gmain:has(.disc-table){min-height:0;max-height:calc(89dvh - 70px)}
#gpanel .card.full:has(.disc-table){width:98vw}
#gmain:has(.disc-table)~#glog{display:none}
.disc-table{--ink:#403529;--paper:#eee5d1;--metal:#b08b50;--dark:#352a24;--grain:repeating-linear-gradient(3deg,#ac7e4910 0px 2px,transparent 2px 6px);
  position:relative;max-width:500px;margin:auto;padding:clamp(9px,2vw,16px);box-sizing:border-box;color:var(--ink);
  border:1px solid #b7a78d;border-radius:12px;background:var(--grain),linear-gradient(110deg,#f8f4e9,var(--paper));font:600 14px/1.35 system-ui,sans-serif}
.disc-table *{box-sizing:border-box}
.disc-table button,.disc-table summary{touch-action:manipulation;color:inherit;font:inherit;cursor:pointer}
.disc-table button:disabled{cursor:default;opacity:1}
#gmain .disc-table :focus-visible{outline:3px solid #0088b6;outline-offset:-3px;z-index:2}
#gmain .disc-table button:is(:hover,:active){transform:none;opacity:1}
.disc-art{display:none}
body[data-game-appearance="anime"] .disc-art{display:block;aspect-ratio:3/1;border:2px solid var(--ink);background:var(--scene) center/cover;border-radius:3px;margin-bottom:8px}
.disc-status{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:5px;margin:0 auto 9px}
.disc-caption{font-size:clamp(13px,2vw,15px);text-align:center;max-width:15em;overflow-wrap:anywhere}
.disc-seat{justify-self:start;display:inline-flex;gap:6px;align-items:center;font:700 18px/1 ui-monospace,monospace;
  padding:5px 8px;border:1px solid transparent;border-radius:20px}
.disc-seat:last-child{justify-self:end;flex-direction:row-reverse}
.disc-seat.active{background:#fff9e5;border-color:var(--metal);box-shadow:0 1px 2px #40331c40}
.disc-seat .disc-piece{width:20px;height:20px;flex:none}
.disc-piece{display:block;position:relative;aspect-ratio:1;border-radius:50%;background:var(--piece);
  border:1px solid #28221d8c;box-shadow:inset 0 2px 2px #ffffff80,inset 0 -3px 3px #18151144,1px 2px 2px #1c171b66}
.disc-rail{position:relative;display:flex;align-items:center;justify-content:center;gap:clamp(4px,1vw,8px);margin:12px 0 2px;flex-wrap:wrap}
.disc-rail>*{flex:1 0 44px;max-width:88px}
.disc-rail [data-op="draw_accept"],.disc-rail [data-op="draw_reject"]{flex-basis:54px}
#gmain .disc-tool{color:var(--ink);border:1px solid #908069;border-radius:8px;min-width:44px;min-height:46px;
  background:linear-gradient(#fffbee,#efe3c9);box-shadow:0 2px 0 #806f59;display:grid;place-content:center;
  justify-items:center;gap:2px;font:700 12px/1.2 system-ui,sans-serif;padding:3px 0;list-style:none}
.disc-journal .disc-tool{width:100%}
.disc-tool svg{width:19px;height:19px}
#gmain .disc-tool[data-op="draw_accept"]{background:#23594c;border-color:#204539;color:#fff}
#gmain .disc-tool[data-op="draw_reject"]{color:#853623}
#gmain .disc-rail .disc-tool:is(:hover,:focus-visible):not(:disabled){background:#fff8d5;color:#342923}
#gmain .disc-rail .disc-tool:active:not(:disabled){translate:0 2px;box-shadow:none}
body[data-game-appearance="anime"] #gmain .disc-tool{border:2px solid var(--ink);border-radius:3px;box-shadow:2px 2px var(--ink);background:#fff5d9}
body[data-game-appearance="anime"] #gmain .disc-tool[data-op="draw_accept"]{background:#23594c}
body[data-game-appearance="anime"] #gmain .disc-tool:is(:hover,:focus-visible):not(:disabled){background:#ffcf70;color:#342923}
body[data-game-appearance="anime"] #gmain .disc-tool:active:not(:disabled){box-shadow:none}
#gmain .disc-tool[hidden]{display:none}#gmain .disc-tool:disabled{filter:grayscale(1);color:#71685e}
.disc-journal summary::-webkit-details-marker{display:none}
.disc-journal[open] .disc-notes{display:block}
.disc-notes{position:absolute;z-index:4;bottom:calc(100% + 6px);left:3%;right:3%;max-height:12em;overflow:auto;background:#fff9e9;color:#302c28;
  padding:12px 14px;border:1px solid #817766;box-shadow:0 4px 10px #211c2640;border-radius:5px;font-size:13px;line-height:1.6}
.disc-notes::before{content:"操作说明";display:block;font-size:14px;color:var(--ink);margin-bottom:4px}
.disc-journal[open] summary{outline:2px solid var(--metal);outline-offset:-5px}
#gmain .disc-table button[data-op="resign"]{color:#854435}
@media(prefers-reduced-motion:reduce){.disc-table *{animation-duration:0s!important;transition:none!important}}
"""

WEB_JS = r"""
const DiscTable=(()=>{
  function labeled(el,label){
    el.setAttribute("aria-label",label);el.title=label;
  }
  function element(tag,cls,parent){
    const el=document.createElement(tag);el.className=cls;parent.append(el);return el;
  }
  function button(cls,parent,label){
    const el=element("button",cls,parent);el.type="button";labeled(el,label);return el;
  }
  // Small screens need the action verb alongside the symbol. Keep the full accessible name.
  const paths={
    undo:"M9 4 3 10l6 6M4 10h10a6 6 0 0 1 0 12h-4",
    draw:"M14 12a6 6 0 1 1-12 0 6 6 0 0 1 12 0ZM22 12a6 6 0 1 1-12 0 6 6 0 0 1 12 0Z",
    pending:"M6 3h12v3l-5 6 5 6v3H6v-3l5-6-5-6ZM9 7h6M9 18h6",
    draw_accept:"M3 12l6 6L21 5",draw_reject:"M5 5l14 14M5 19 19 5",
    resign:"M5 22V3c5-5 9 5 16 0v11c-7 5-11-5-16 0",
    journal:"M12 6Q8 3 2 4v15q6-1 10 2 4-3 10-2V4q-6-1-10 2v15M6 9l2 .5M16 9.5l2-.5"
  };
  function toolFace(el,op,text){
    const ns="http://www.w3.org/2000/svg";
    const svg=document.createElementNS(ns,"svg"),path=document.createElementNS(ns,"path");
    svg.setAttribute("viewBox","0 0 24 24");svg.setAttribute("aria-hidden","true");
    path.setAttribute("fill","none");path.setAttribute("stroke","currentColor");
    path.setAttribute("stroke-linejoin","round");path.setAttribute("stroke-linecap","round");
    path.setAttribute("stroke-width","2");path.setAttribute("d",paths[op]);
    svg.append(path);el.append(svg,text);
  }
  function make(box,s,room,game){
    const table=document.createElement("section");table.className="disc-table "+s.game+"-table";
    box.replaceChildren(table);
    element("div","disc-art",table).setAttribute("aria-hidden","true");
    const status=element("div","disc-status",table);
    const seats=[], caption=document.createElement("strong");
    caption.className="disc-caption";caption.setAttribute("role","status");
    for(let i=0;i<2;i++){
      const seat=element("span","disc-seat",status);
      const stone=element("i","disc-piece",seat);stone.dataset.color=i+1;
      seats.push({seat,count:element("b","disc-count",seat)});
      if(i===0)status.append(caption);
    }
    const field=element("div","disc-field",table);
    const rail=element("div","disc-rail",table);
    const view={box,table,seats,caption,field,rail,room:room.room_id,round:room.round,uid:state.uid};
    const ops=[["undo","悔棋"],["draw","提议和棋","求和"],["pending","等待对手回应","待回应"],
      ["draw_accept","同意和棋"],["draw_reject","拒绝和棋"],["resign","认输"]];
    for(const [op,label,short] of ops){
      const tool=button("disc-tool",rail,label);tool.dataset.op=op;toolFace(tool,op,short||label);
      tool.onclick=()=>{
        if(tool.disabled||tool.hidden)return;
        if(op==="resign"&&!confirm("确定认输？"))return;
        send(view,{op});
      };
    }
    const journal=element("details","disc-journal",rail);
    const summary=element("summary","disc-tool",journal);toolFace(summary,"journal","说明");labeled(summary,"棋谱与操作说明");
    view.notes=element("div","disc-notes",journal);view.notes.tabIndex=0;
    game.build(view);box.discView=view;return view;
  }
  function send(v,action){
    if(!v.table.isConnected||v.pending||state.groom!==v.room||state.uid!==v.uid||
       state.gst?.room?.round!==v.round||state.gst?.room?.status!=="playing"||
       state.gst.state!==v.snapshot||!v.snapshot.players.includes(state.uid))return;
    const ticket={};v.pending=ticket;
    const release=()=>{if(v.pending===ticket)v.pending=null;};
    gameAPI("action",{room_id:v.room,action}).then(reply=>{
      if(v.pending!==ticket)return;
      // HTTP confirms dispatch; if the broadcast has not arrived, refresh the room once.
      if(reply?.ok&&v.table.isConnected&&state.groom===v.room)
        gameAPI("sync",{room_id:v.room},true).then(release,release);
      else release();
    },release);
  }
  function renderer(game){
    const render=(box,s)=>{
      const room=state.gst.room;
      let v=box.discView;
      if(!v?.table.isConnected||v.room!==room.room_id||v.round!==room.round||v.uid!==state.uid)v=make(box,s,room,game);
      if(s!==v.snapshot)v.pending=null;
      v.snapshot=s;
      const ended=room.status==="ended"||s.common?.ended||s.scores!=null||s.winner_uid!=null||s.draw;
      const mine=!ended&&s.turn_uid===state.uid&&s.players.includes(state.uid);
      const counts=game.counts(s);
      const color=s.players.indexOf(s.turn_uid);
      const side=game.colors[color];
      let message=ended?(s.winner_uid==null?"和局":game.colors[s.players.indexOf(s.winner_uid)]+"胜"):
        (s.passing?"对手让行 · ":"")+(mine?"轮到你 · "+game.prompt:side+"行棋");
      if(v.caption.textContent!==message)v.caption.textContent=message;
      v.seats.forEach(({seat,count},i)=>{
        count.textContent=counts[i];seat.classList.toggle("active",!ended&&color===i);
        labeled(seat,game.colors[i]+" · "+gnick(s.players[i])+" · "+counts[i]+" 枚");
      });
      const c=s.common||{},player=s.players.includes(state.uid)&&!ended&&!!s.common;
      const visible={undo:c.can_undo,draw:c.draw_offer==null,pending:c.draw_offer===state.uid,
        draw_accept:c.draw_offer!=null&&c.draw_offer!==state.uid,draw_reject:c.draw_offer!=null&&c.draw_offer!==state.uid,resign:true};
      for(const tool of v.rail.querySelectorAll("button")){
        tool.hidden=!(player&&visible[tool.dataset.op]);tool.disabled=tool.hidden||tool.dataset.op==="pending";
      }
      const notes=[game.help,...(state.glog||[])].join("\n");
      if(v.notes.textContent!==notes){v.notes.textContent=notes;v.notes.style.whiteSpace="pre-line";}
      game.update(v,s,mine);
    };
    render.discTable=true;return render;
  }
  return {renderer,element,button,labeled,send};
})();
"""
