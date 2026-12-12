"""Private role flap and public seats for the multi-night Werewolf game."""

WEB_JS = r"""
(() => {
  const phaseName={night_seer:"预言家查验",night_wolf:"狼人行动",night_witch:"女巫用药",
    shoot:"猎人行动",day:"讨论与投票",done:"终局"};
  const roleHelp=["白天讨论，投票放逐狼人。","夜里选一位非同伴的玩家。","每晚查验一位玩家的身份。",
    "解药救人或毒药选人，各一次。","出局时可带走一人，被毒则不能。"];
  function node(tag,c,t){
    const e=document.createElement(tag);e.className="mo-"+c;
    if(t!=null)e.textContent=t;
    return e;
  }
  function button(c,text,label,on){
    const b=node("button",c,text);b.type="button";b.setAttribute("aria-label",label);
    b.disabled=!on;if(on)b.onclick=on;
    return b;
  }
  // Public backs depend only on theme and the public phase. No role-coded variations.
  function back(magic,day){
    const e=node("span","picture");
    e.setAttribute("aria-hidden","true");
    const sky=day?"#f9cf83":magic?"#7754bc":"#213652";
    const moon=day?'<circle cx="52" cy="18" r="13" fill="#fff5cc"/>':
      '<path fill="#ffeaac" d="M63 5A16 16 0 1 0 73 31Q52 29 63 5Z"/>';
    const forest='<path fill="#3a6469" d="M0 58L13 24L23 47L32 18L52 68L74 27L85 44L94 22L108 59V80H0Z"/>'+
      '<path fill="#16383f" d="M0 70L17 38L31 70L79 70L94 37L108 69V80H0Z"/>'+
      '<path fill="#142637" d="M0 68Q18 56 46 70Q80 56 108 69V80H0Z"/>'+
      '<path fill="#bd7251" stroke="#ffdd9e" stroke-width="2" d="M34 51L55 32L76 51V69H34Z"/>'+
      '<path fill="#643534" stroke="#f5c471" stroke-width="2" d="M25 54L55 26L85 54L76 55L55 36L34 55Z"/>'+
      '<path fill="#ffe49a" d="M40 55H49V63H40ZM62 55H71V63H62Z"/><path fill="#4b2b29" d="M52 69V58Q55 52 59 58V69Z"/>'+
      '<path stroke="#d7ab76" stroke-width="2" d="M42 80L54 70H58L70 80"/>';
    const spirit='<path fill="#eab6f6" d="M0 59Q20 43 29 68Q42 43 68 65Q86 38 108 49V80H0Z"/>'+
      '<path fill="#fff4e4" stroke="#492958" stroke-width="2" d="M54 26Q35 16 20 15L26 49Q28 66 54 74Q80 66 82 49L88 15Q73 16 54 26Z"/>'+
      '<path fill="#dc6081" d="M25 21L42 29L29 36ZM83 21L66 29L79 36ZM54 26L61 35L54 45L47 35Z"/>'+
      '<path fill="#493260" d="M32 41Q46 44 48 52Q36 53 32 41ZM76 41Q62 44 60 52Q72 53 76 41ZM50 58H58L54 62Z"/>'+
      '<path stroke="#f18889" stroke-width="3" d="M31 53L40 57M77 53L68 57"/>'+
      '<path fill="#ffde71" d="M54 29L58 35L54 40L50 35ZM15 42L18 49L25 52L18 55L15 62L12 55L5 52L12 49ZM90 48L94 55L101 58L94 61L90 68L87 61L80 58L87 55Z"/>';
    e.innerHTML='<svg viewBox="0 0 108 80" stroke-linejoin="round" stroke-linecap="round"><path fill="'+sky+'" d="M0 0H108V80H0Z"/>'+
      moon+'<path fill="#ffeca6" d="M34 5L36 10L41 12L36 14L34 19L32 14L27 12L32 10ZM84 4L85 8L89 9L85 10L84 14L83 10L79 9L83 8Z"/>'+
      (magic?spirit:forest)+'</svg>';
    return e;
  }
  const marks={
    eye:'<path d="M3 16Q16 -2 29 16Q16 34 3 16Z"/><circle cx="16" cy="16" r="5"/>',
    vote:'<path d="M4 18H28V28H4ZM8 5H24V18H8Z"/><path d="M12 11L15 14L20 8"/>',
    pass:'<path d="M6 23L21 8M6 13V23H16"/><path d="M7 28H26"/>',
    save:'<path fill="#5cbb97" d="M11 3H21V7H19V11A10 10 0 1 1 13 11V7H11Z"/><path d="M16 15V25M11 20H21"/>',
    poison:'<path fill="#9961b3" d="M11 3H21V7H19V11L27 25L25 28H7L5 25L13 11V7H11Z"/><path d="M13 18L19 24M13 24L19 18"/>',
    wolf:'<path d="M5 4L13 9H19L27 4L25 15L28 21L16 29L4 21L7 15Z"/><path d="M9 15L13 18M23 15L19 18M14 23H18"/>',
    hunter:'<circle cx="16" cy="16" r="12"/><path d="M16 6L19 13L26 16L19 19L16 26L13 19L6 16L13 13Z"/>'
  };
  function mark(k){
    const e=node("span","mark");e.setAttribute("aria-hidden","true");
    e.innerHTML='<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">'+marks[k]+'</svg>';
    return e;
  }
  let draft;
  GRENDER.werewolf=function(box,s){
    const room=state.gst.room,rid=room.room_id,me=state.uid,token=state.token,phase=s.phase;
    const member=room.players.includes(me)&&s.players.includes(me)&&!room.spectators?.includes(me);
    const live=member&&room.status==="playing"&&!s.done;
    const pv=live?state.gpriv:null,magic=gameAppearance()==="anime",day=phase==="day";
    const role={night_seer:2,night_wolf:1,night_witch:3,shoot:4}[phase];
    const voted=s.voted||[],alive=s.alive||[],witch=phase==="night_witch";
    const ready=live&&(day?alive.includes(me)&&!voted.includes(me):
      pv?.can_act&&role===pv.role&&(phase==="shoot"||alive.includes(me)));
    if(!draft||draft.rid!==rid||draft.me!==me||draft.token!==token||draft.round!==room.round||
       draft.night!==s.night||draft.phase!==phase||!live){
      draft={rid,me,token,round:room.round,night:s.night,phase,open:false};
    }
    const d=draft;
    const can=ready&&!d.pending&&(day||d.open);
    const valid=u=>u!==me&&alive.includes(u)&&!(phase==="night_wolf"&&pv?.teammates?.includes(u));
    if(!ready||!valid(d.target))d.target=null;
    const root=node("section","table"+(magic?" mo-magic":"")+(day?" mo-day":""));
    box.append(root);
    const fresh=()=>root.isConnected&&state.uid===me&&state.token===token&&draft===d&&
      state.groom===rid&&state.gst?.state===s&&state.gst.room===room&&state.gpriv===pv;
    function change(fields,focus){
      if(!fresh()||d.pending)return;
      Object.assign(d,fields);renderGamePanel();
      if(focus)box.querySelector(focus)?.focus({preventScroll:true});
    }
    function send(action){
      if(!fresh()||!can||(action.target!=null&&!valid(action.target)))return;
      d.pending=true;d.open=false;d.target=null;
      renderGamePanel();
      function release(){
        if(draft!==d)return;
        d.pending=false;
        if(state.uid===me&&state.token===token&&state.groom===rid)renderGamePanel();
      }
      // Dispatch completion is not proof of a rules transition. The next snapshot owns eligibility.
      gameAPI("action",{room_id:rid,action}).then(release,release);
    }
    const head=node("header","head");
    head.append(node("b","cycle",day?"☀ 第 "+s.night+" 天":"☾ 第 "+s.night+" 夜"),
      node("strong","phase",phaseName[phase]||phase),node("span","alive","存活 "+alive.length+"/"+s.players.length));
    root.append(head);
    if(live&&pv?.name){
      const flap=button("flap",null,d.open?"收起身份牌":"翻看我的身份牌",()=>change(
        {open:!d.open,target:day?d.target:null},".mo-flap"));
      flap.setAttribute("aria-expanded",d.open);
      if(d.open){
        const rolePic=node("span","rolepic");
        rolePic.innerHTML=roleIcon("werewolf",pv);
        const text=node("span","details");
        text.append(node("b","role",pv.name),node("span","help",roleHelp[pv.role]));
        const info=[];
        if(pv.role===1&&pv.teammates?.length)info.push("队友 "+pv.teammates.map(gnick).join("、"));
        if(pv.role===2&&pv.seer_view)info.push("查验 "+gnick(pv.seer_view.target)+" · "+pv.seer_view.name);
        if(pv.role===3&&witch&&pv.witch_kill)info.push("今晚遇袭 "+gnick(pv.witch_kill));
        if(pv.saved_by_witch)info.push("你被解药救活");
        if(info.length)text.append(node("strong","private",info.join("　")));
        flap.append(rolePic,text,node("b","fold","收起"));
      }else{
        flap.append(mark("eye"),node("b","hide","我的身份牌"),node("span","fold","翻看"));
      }
      root.append(flap);
    }
    const seats=node("div","seats");
    seats.style.setProperty("--cols",s.players.length>9?4:3);
    if(s.players.length>9)seats.classList.add("mo-many");
    for(const [i,u] of s.players.entries()){
      const self=u===me,dead=!alive.includes(u),done=day&&voted.includes(u),selected=can&&d.target===u;
      const name=gnick(u),status=dead?"出局":done?"已投":self?"我":"";
      const b=button("seat"+(dead?" mo-out":""),null,(i+1)+"号 "+name+" "+status,
        can&&valid(u)?()=>change({target:selected?null:u},selected?'[data-place="'+i+'"]':".mo-confirm"):null);
      b.dataset.place=i;
      if(!b.disabled)b.setAttribute("aria-pressed",selected);
      b.append(back(magic,day),node("b","number",i+1),node("span","name",name));
      if(status||selected)b.append(node("span","badge",selected?"✓":status));
      seats.append(b);
    }
    root.append(seats);
    const foot=node("footer","foot");
    const status=node("span","status");status.setAttribute("role","status");
    const [sign,verb]=day?["vote","放逐"]:witch?["poison","用毒药"]:
      phase==="night_seer"?["eye","查验"]:phase==="night_wolf"?["wolf","袭击"]:["hunter","带走"];
    if(can){
      status.textContent=d.target!=null?gnick(d.target):day?"已投 "+voted.length+"/"+alive.length:witch?"选席用毒药":"点选席位";
      foot.append(status);
      if(day||witch){
        const alt=witch?"解药":"弃票",op=witch?"save":"pass";
        const b=button("alt",alt,witch?"使用解药":"本轮弃票",()=>send({op}));
        b.prepend(mark(op));foot.append(b);
      }
      const ok=button("confirm",verb,verb+(d.target!=null?" "+gnick(d.target):""),d.target!=null?()=>{
        send(witch?{op:"poison",target:d.target}:{target:d.target});
      }:null);
      ok.prepend(mark(sign));foot.append(ok);
    }else{
      status.textContent=s.done?(s.winner?"好人获胜":"狼人获胜"):!member?"观战":d.pending&&ready?"提交中…":
        !alive.includes(me)&&!ready?"已出局 · 旁观中":day?"已投 "+voted.length+"/"+alive.length:
        d.open?"等待其他席位行动":ready?"轮到你 · 翻牌行动":"身份已收起 · 翻牌查看";
      foot.append(status);
    }
    if(s.lynched!=null)foot.append(node("span","result","放逐 "+gnick(s.lynched)));
    root.append(foot);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.mo-table){max-height:calc(90dvh - 164px)}
#gmain:has(.mo-table)~#glog{max-height:58px}
.mo-table{--navy:#152537;--bg:#284653;--lineage:#e4b272;--paper:#ffe8bb;--ink:#3d2521;--accent:#943c31;container-type:inline-size;border-radius:15px;overflow:hidden;border:2px solid var(--lineage);color:var(--paper);font:14px/1.4 "Microsoft YaHei UI",sans-serif;background:radial-gradient(ellipse at 50% 15%,var(--bg),var(--navy))}
.mo-table.mo-magic{--navy:#322451;--bg:#8458b4;--lineage:#edb3e6;--paper:#fff0da;--ink:#42255b;--accent:#912e67}
.mo-table *{box-sizing:border-box}
.mo-table svg{display:block;width:100%;height:100%}
.mo-head,.mo-foot{display:flex;align-items:center;justify-content:space-between;gap:8px;background:var(--navy);padding:9px 14px}
.mo-phase{font-size:16px;color:#fff}
.mo-table .mo-seats{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));gap:14px;padding:16px;margin:auto;max-width:550px}
.mo-table .mo-many{max-width:476px;gap:9px}
#gmain .mo-table button{touch-action:manipulation;cursor:pointer;font:inherit;font-weight:bold;opacity:1;transform:none;border-radius:8px;color:var(--ink);background:var(--paper);padding:0;margin:0;box-shadow:0 4px 0 #15091499;border:2px solid var(--lineage)}
#gmain .mo-table button:disabled{cursor:default}
#gmain .mo-table button:focus-visible{outline:3px solid #68f4ff;outline-offset:1px}
#gmain .mo-table .mo-seat{display:block;position:relative;min-width:0;overflow:hidden}
#gmain .mo-magic .mo-seat{border-radius:34% 34% 12px 12px / 18px 18px 12px 12px;background:#fbe1ff}
.mo-picture{display:block;background:var(--bg);aspect-ratio:108/80}
.mo-name,.mo-status,.mo-result{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.mo-name{display:block;padding:4px 3px}
.mo-number,.mo-badge{position:absolute;top:4px;left:4px;border-radius:50%;width:23px;line-height:21px;background:var(--navy);border:1px solid var(--lineage);font-size:13px;color:white}
.mo-badge{left:auto;right:4px;top:auto;bottom:30px;background:var(--accent);border-radius:6px;width:auto;font-size:12px;padding-inline:5px}
#gmain .mo-table .mo-out{filter:grayscale(1);opacity:.7}
#gmain .mo-table .mo-seat:enabled{border-color:#ffdfa1}
#gmain .mo-table .mo-seat:enabled:hover{box-shadow:0 0 0 2px white}
#gmain .mo-table .mo-seat[aria-pressed=true]{background:#ffcb57;border-color:#ffeaa6;outline:3px solid #ffb63e;outline-offset:1px}
.mo-seat[aria-pressed=true] .mo-badge{font-size:18px;background:#982e39}
#gmain .mo-table .mo-flap{display:flex;width:calc(100% - 28px);margin:12px auto 0;align-items:center;gap:13px;text-align:left;padding:7px 12px;min-height:51px;box-shadow:inset 0 0 0 3px var(--navy),0 2px #180d21;background:repeating-linear-gradient(45deg,#ffffff09 0 5px,transparent 5px 11px),var(--bg);color:white}
#gmain .mo-table .mo-flap[aria-expanded=true]{background:var(--paper);color:var(--ink);box-shadow:inset 0 0 0 2px #fff7df}
.mo-mark,.mo-rolepic{display:block;width:32px;flex:none}
.mo-fold{margin-left:auto;flex:none;font-size:13px}
.mo-details{display:grid;overflow-wrap:anywhere;min-width:0;text-align:left}
.mo-help{font-size:13px;font-weight:normal}
.mo-private{color:var(--accent)}
.mo-foot{min-height:59px;justify-content:center;font-weight:bold}
.mo-status:not(:only-child){margin-right:auto}
#gmain .mo-table .mo-foot button{display:flex;align-items:center;justify-content:center;gap:6px;padding:5px 13px;min-height:46px;flex:none}
#gmain .mo-table .mo-confirm{background:var(--accent);color:white}
#gmain .mo-table .mo-confirm:disabled{opacity:.56}
@container(max-width:500px){
 .mo-head,.mo-foot{padding:7px 9px;font-size:13px}
 .mo-phase{font-size:14px}
 .mo-table .mo-seats{padding:11px 10px 14px;gap:11px 9px}
 .mo-table .mo-many{gap:9px 6px}
 .mo-many .mo-name{font-size:12px}
 .mo-number{width:20px;line-height:18px;font-size:12px}
 .mo-mark,.mo-rolepic{width:26px}
 .mo-badge{bottom:28px}
 #gmain .mo-table .mo-flap{width:calc(100% - 18px);margin-top:8px;gap:8px;font-size:13px}
 #gmain .mo-table .mo-foot button{padding:5px 8px;gap:4px}
}
"""
