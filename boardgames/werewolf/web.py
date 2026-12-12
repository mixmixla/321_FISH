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
  // Both decks are indexed solely by public seat. The eight pigments pair with
  // six different silhouettes, so even a full 16-place table has distinct backs.
  const villagePaint=[
    ["#aa402d","#eb8650"],["#215a65","#68b4aa"],["#784567","#c47e92"],["#385187","#85aad0"],
    ["#87472b","#d79745"],["#42644f","#95b670"],["#633f75","#a995d2"],["#803746","#e77684"]
  ];
  const festivalPaint=[
    ["#992753","#ed5984"],["#165069","#34b9bb"],["#593481","#9872e2"],["#9c381f","#f78739"],
    ["#273c89","#5a8ee5"],["#6f295d","#dc62ac"],["#28563a","#7bbe68"],["#793d34","#e7a34f"]
  ];
  function skyArt(day,festival){
    const sky=day?(festival?"#ffb697":"#88cbd6"):(festival?"#483367":"#162947");
    const glow=day?"#fff8da":"#ffe9a8";
    return '<path fill="'+sky+'" d="M0 0H108V80H0Z"/>'+
      '<circle fill="'+glow+'" opacity=".16" cx="76" cy="20" r="20"/>'+
      (day?'<circle fill="'+glow+'" cx="76" cy="20" r="12"/>':
      '<path fill="'+glow+'" d="M80 7A13 13 0 1 0 89 27Q70 29 80 7Z"/>'+
      '<path fill="#fff6c9" d="M37 4L38 8L42 9L38 10L37 14L36 10L32 9L36 8ZM96 14L97 18L101 19L97 20L96 24L95 20L91 19L95 18Z"/>'+
      '<g fill="#fbe5b1"><circle cx="50" cy="5" r="1"/><circle cx="59" cy="14" r="1.4"/><circle cx="27" cy="24" r="1"/></g>');
  }
  function village(place,day){
    const [shade,roof]=villagePaint[place%villagePaint.length];
    const trees=day?["#439184","#245850"]:["#31556b","#102633"];
    const timber="#462b2a",lamp=day?"#abdbda":"#ffdc69";
    const pane=(x,y)=>'<g transform="translate('+x+' '+y+')"><rect width="9" height="11" rx="1" fill="'+lamp+
      '" stroke="'+timber+'" stroke-width="1.5"/><path d="M4.5 0V11M0 5H9" stroke="'+timber+'"/></g>';
    const home=(x,y,scale,kind)=>{
      const [ridge,eaves,trim]=[
        ['M-29 0L0-26L29 0','L24 3L0-16L-24 3Z','M-23-2L0-21L23-2'],
        ['M-30 2L-15-19H15L30 2','L21 4H-21Z','M-24-1L-13-16H13L24-1M-17-7H17'],
        ['M-27 3L-19-17L0-27L19-17L27 3','L20 2L0-15L-20 2Z','M-23-1L-16-15L0-23L16-15L23-1'],
        ['M-30 2Q-18-24 0-24Q18-24 30 2','L22 5L0-10L-22 5Z','M-25-1Q0-41 25-1']
      ][kind];
      return '<g transform="translate('+x+' '+y+') scale('+scale+')" stroke="'+timber+'" stroke-width="1.6">'+
        '<path fill="#c98055" d="M-22 22V-1L0-19L22-1V22Z"/>'+
        '<path fill="#f0b278" stroke="none" d="M-20 3L0-12L20 3V21H-20Z"/>'+
        '<path fill="#98614b" d="M-17-9V-23H-10V-9Z"/><path stroke="#f4d6ae" stroke-width="3" d="M-19-23H-8"/>'+
        '<path fill="'+shade+'" d="'+ridge+eaves+'"/>'+
        '<path fill="none" stroke="'+roof+'" stroke-width="3" d="'+trim+'"/>'+
        '<path stroke="#ffe0a8" stroke-width="2" fill="none" d="'+ridge+'"/>'+
        '<path d="M-22 20H22M-19 2V21M19 2V21" fill="none"/>'+
        '<path fill="'+shade+'" d="M-5 22V10Q0 4 5 10V22Z"/><circle cx="2" cy="15" r="1" fill="#ffc973" stroke="none"/>'+
        pane(-16,6)+pane(7,6)+'<circle cy="-4" r="4" fill="'+lamp+'"/><path d="M-3-4H3M0-7V-1" stroke-width="1"/></g>';
    };
    const scenes=[
      ()=>home(54,44,1.12,0),
      ()=>home(67,46,1,1)+home(33,54,.72,0),
      ()=>home(54,37,1,2)+home(54,56,.66,1),
      ()=>home(54,42,1.2,3),
      ()=>home(54,38,1,0)+home(30,56,.59,1)+home(78,56,.59,1),
      ()=>home(39,44,1.05,2)+home(72,54,.69,3)
    ];
    const paths=['M48 69H60L70 80H38Z','M62 68H72L63 80H40Z','M51 70H57L68 80H39Z',
      'M48 68H60L70 80H38Z','M49 60H59L68 80H40Z','M34 67H44L61 80H35Z'];
    return '<path fill="'+trees[0]+'" d="M0 43L16 28L29 43L45 25L67 48L88 28L108 39V80H0Z"/>'+
      '<path fill="'+trees[1]+'" d="M0 43L10 24L20 48H15L25 66H0ZM81 66L94 43H89L99 22L108 45V80H0V65Q52 53 108 65Z"/>'+
      '<path fill="'+(day?"#57966a":"#223d49")+'" d="M0 65Q21 59 63 64Q85 58 108 67V80H0Z"/>'+
      '<path fill="#e1b872" d="'+paths[place%paths.length]+'"/>'+
      scenes[place%scenes.length]()+
      '<path d="M3 72L10 68M16 74L21 71M87 74L93 71M96 70L100 68" stroke="#edc075" stroke-width="2"/>';
  }
  function festival(place,day){
    const [ink,paint]=festivalPaint[place%festivalPaint.length];
    const cream="#fff4df",gold="#ffcd61",night="#302343";
    const faces=[
      'M55 74Q25 66 25 43L20 13Q37 16 45 23Q55 20 65 23Q73 16 90 13L85 43Q85 66 55 74Z',
      'M55 74Q26 67 23 47Q12 30 30 19L42 25Q55 19 68 25L80 19Q98 30 87 47Q84 67 55 74Z',
      'M55 74L34 64L21 45L32 9L46 24H64L78 9L89 45L76 64Z',
      'M55 74Q30 71 21 48L30 37L23 20L41 25Q55 13 69 25L87 20L80 37L89 48Q80 71 55 74Z',
      'M55 74Q27 66 23 50L19 24L36 29L43 17Q55 22 67 17L74 29L91 24L87 50Q83 66 55 74Z',
      'M55 74L28 60L33 51L20 37L27 14L43 25Q55 18 67 25L83 14L90 37L77 51L82 60Z'
    ];
    const motifs=[
      'M55 22L64 33L55 42L46 33Z',
      'M55 42Q35 27 47 24Q54 23 55 29Q56 23 63 24Q75 27 55 42Z',
      'M39 23L55 30L71 23L55 42Z',
      'M55 20L60 29L69 32L60 35L55 43L50 35L41 32L50 29Z',
      'M43 25Q55 42 67 25L63 38L55 43L47 38Z',
      'M55 42Q30 24 55 22Q80 24 55 42Z'
    ];
    const half=[
      'M26 21L42 28L31 34ZM30 37L43 39L37 34ZM30 53L45 59L40 62Z',
      'M26 29Q42 23 41 34L26 37ZM27 52L44 54Q40 62 27 52Z',
      'M30 21L41 32L27 37ZM31 51L45 58L39 62ZM31 56L36 61L29 59Z',
      'M28 25L44 28L38 35ZM30 51Q34 61 46 55Q39 66 30 51Z',
      'M25 30L42 33L34 39ZM27 52L41 56L36 61Z',
      'M29 21L42 35L27 31ZM25 36L43 39L32 42ZM35 52L46 56L38 60Z'
    ];
    const k=place%faces.length;
    const block='<path fill="'+paint+'" d="'+half[k]+'"/><path fill="'+night+
      '" d="M29 40Q43 41 49 51Q36 53 29 40Z"/><path stroke="'+gold+'" stroke-width="1.5" d="M36 45L40 48"/>';
    const trim='<g transform="translate('+(k%2?88:21)+' 46)">'+
      '<path fill="'+ink+'" stroke="'+gold+'" d="M0 4L5 23L0 20L-5 23Z"/>'+
      [0,72,144,216,288].map(a=>'<ellipse fill="'+paint+'" stroke="'+cream+'" rx="3" ry="5" cy="-5" transform="rotate('+a+')"/>').join('')+
      '<circle r="3" fill="'+gold+'" stroke="'+ink+'"/></g>';
    return '<path fill="'+(day?"#fff4d5":"#c79ced")+'" d="M0 59Q11 42 27 56Q55 45 69 63Q81 40 108 50V80H0Z"/>'+
      '<path fill="'+ink+'" opacity=".6" d="M0 67Q21 54 36 72Q68 53 84 65Q95 59 108 64V80H0Z"/>'+
      '<path fill="'+ink+'" d="'+faces[k]+'" transform="translate(0 3)"/>'+
      '<path fill="'+cream+'" stroke="'+night+'" stroke-width="2" d="'+faces[k]+'"/>'+
      '<path fill="'+ink+'" d="'+motifs[k]+'"/><path fill="'+gold+'" d="M55 28L59 33L55 38L51 33Z"/>'+
      block+'<g transform="translate(110) scale(-1 1)">'+block+'</g>'+
      '<path fill="'+night+'" d="M50 56Q55 53 60 56L55 60Z"/>'+
      '<path stroke="'+ink+'" stroke-width="1.8" fill="none" d="M49 62Q51 65 55 61Q59 65 61 62"/>'+trim;
  }
  function back(magic,day,place){
    const e=node("span","picture");
    e.setAttribute("aria-hidden","true");
    e.innerHTML='<svg viewBox="0 0 108 80" stroke-linejoin="round" stroke-linecap="round">'+
      skyArt(day,magic)+(magic?festival(place,day):village(place,day))+'</svg>';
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
      b.append(back(magic,day,i),node("b","number",i+1),node("span","name",name));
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
#gmain .mo-seat[aria-pressed=false] .mo-picture::after {
  content:"";position:absolute;right:5px;top:5px;width:14px;height:14px;border-radius:50%;
  background:#fff9e5;box-shadow:0 0 0 2px #271d36,inset 0 0 0 2px #ffcb57;
}
#gmain .mo-table .mo-seat[aria-pressed=true] .mo-badge {
  top:3px;bottom:auto;right:3px;width:23px;line-height:23px;padding:0;
  background:#721c35;color:#fff9e5;border:1px solid #fff4cf;border-radius:50%;
}
#gmain .mo-table .mo-seat:enabled:hover{box-shadow:0 0 0 2px white}
#gmain .mo-table .mo-seat[aria-pressed=true]{background:#ffcb57;border-color:#ffeaa6;outline:3px solid #ffb63e;outline-offset:1px}
.mo-seat[aria-pressed=true] .mo-badge{font-size:18px}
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
