"""ninja web table. The room owns all rules and settlement."""

WEB_JS = r"""
(() => {
  const el=(tag,cls,text)=>{
    const e=document.createElement(tag);
    e.className=cls;
    if(text!=null)e.textContent=text;
    return e;
  };
  function button(cls,label,enabled,click){
    const b=el("button",cls);
    b.type="button";b.disabled=!enabled;b.title=label;
    b.setAttribute("aria-label",label);
    if(enabled)b.onclick=click;
    return b;
  }
  // SVGs use only the fixed drawings and palettes below. Names use textContent.
  function icon(cls,view,drawing){
    const e=el("span",cls);
    e.setAttribute("aria-hidden","true");
    e.innerHTML='<svg viewBox="0 0 '+view+'" stroke-linecap="round" stroke-linejoin="round">'+drawing+'</svg>';
    return e;
  }
  const cloth=["#db6148","#41aca8","#e3a33d","#987cdf","#689dd7","#78be70","#e482af","#adc9ca"];
  function avatar(i,anime){
    const tint=cloth[i%cloth.length];
    const scarf='<path d="M38 73Q20 81 5 103L48 94L81 104L92 91L105 95L86 74Z" fill="#24213d"/>'+
      '<path d="M27 78Q51 89 82 76L95 85Q69 98 40 96L22 87Z" fill="'+tint+'"/>'+
      '<path d="M34 81Q60 95 84 80" fill="none" stroke="#fff2cb" stroke-width="2"/>';
    const motto=['M49 32L60 21L71 32L60 37Z','M50 26Q62 19 71 30Q63 37 55 32Z','M49 34L60 20L71 34Z','M60 19L65 26L73 28L65 31L60 39L56 31L46 28L56 26Z'][i%4];
    if(!anime){
      const brows=[
        'M31 49L53 56M67 56L89 49',
        'M32 52L51 50M69 54L90 49',
        'M32 53L51 52M69 52L88 53'
      ][i%3];
      return icon("ninja-avatar","120 106",
        '<path d="M16 38L3 15L27 28L38 43L4 52Z" fill="'+tint+'"/>'+
        '<path d="M20 75L17 47Q19 7 60 6Q103 7 104 46L99 75L81 86H39Z" fill="#202c3c" stroke="#101931" stroke-width="3"/>'+
        '<path d="M26 33Q31 11 60 10L40 36ZM62 11Q90 13 96 32L76 30Z" fill="#384b60"/>'+
        '<path d="M16 29Q61 14 104 29V46Q60 36 16 46Z" fill="'+tint+'" stroke="#181e31" stroke-width="2"/>'+
        '<path d="'+motto+'" fill="#fff3ce"/>'+
        '<path d="M22 47Q60 38 98 47L87 64L60 60L33 64Z" fill="#fbd7a1"/>'+
        '<path d="M43 54V58M77 54V58" stroke="#251d2a" stroke-width="6"/>'+
        '<path d="'+brows+'" fill="none" stroke="#302130" stroke-width="4"/>'+
        '<path d="M28 66L60 59L92 66L73 82H45Z" fill="#36465a"/>'+
        '<path d="M60 61L91 66L73 82H54Z" fill="#182941"/>'+
        '<path d="M26 66L51 71M30 72L54 78" stroke="#66738a" stroke-width="2"/>'+scarf);
    }
    const ears=[
      '<path d="M19 54L8 9Q26 9 43 26L77 26Q94 8 112 9L100 54Z" fill="#fff5dc"/><path d="M22 40L16 18L37 31M83 31L104 18L98 40" fill="'+tint+'" stroke="none"/>',
      '<path d="M28 39Q10 1 30 2Q45 3 49 29L72 29Q80 0 93 3Q110 8 91 41Z" fill="#fff5dc"/><path d="M30 10L38 29M91 12L82 29" stroke="'+tint+'" stroke-width="7"/>',
      '<circle cx="29" cy="30" r="19" fill="#fff5dc"/><circle cx="91" cy="30" r="19" fill="#fff5dc"/><circle cx="29" cy="30" r="11" fill="'+tint+'"/><circle cx="91" cy="30" r="11" fill="'+tint+'"/>'
    ][i%3];
    return icon("ninja-avatar","120 106",
      '<g stroke="#352447" stroke-width="3">'+ears+
      '<path d="M18 49Q22 19 60 20Q99 19 102 49Q116 80 60 92Q5 80 18 49Z" fill="#fff1d4"/>'+
      '<path d="M21 46Q44 28 60 38Q78 28 99 46L88 66Q60 75 32 66Z" fill="#3c3056" stroke="none"/>'+
      '<path d="M23 43Q37 30 52 42L42 47ZM97 43Q82 30 68 42L78 47Z" fill="'+tint+'" stroke="none"/>'+
      '<path d="M60 20L68 30L60 42L52 30Z" stroke="none" fill="'+tint+'"/>'+
      '<path d="M44 53V59M76 53V59" stroke="#ffeb96" stroke-width="7"/>'+
      '<path d="M42 52V53M74 52V53" stroke="#fffdf5" stroke-width="4"/>'+
      '<path d="M22 63L34 68M25 70L33 74M98 63L86 68M95 70L87 74" stroke="'+tint+'" stroke-width="4"/>'+
      '<path d="M52 71L60 77L68 71Z" fill="#ef9166"/>'+scarf+'</g>'+
      '<path d="M100 59L104 68L114 72L104 76L100 85L96 76L86 72L96 68Z" fill="#ffdd7e" stroke="#fffcdb" stroke-width="2"/>');
  }
  function scroll(move,anime){
    const mark=move==="guard"?
      '<path d="M30 15L45 21Q45 40 30 47Q15 40 15 21Z" fill="#2a8678"/><path d="M22 30L28 36L38 25" fill="none" stroke="#fff9e9" stroke-width="4"/>':
      '<circle cx="30" cy="31" r="15" fill="#b63e3b"/><circle cx="30" cy="31" r="9" stroke="#fff8e9" stroke-width="3" fill="none"/><circle cx="30" cy="31" r="3" fill="#fff8e9"/>';
    return icon("ninja-scroll","60 60",'<g stroke="#382440" stroke-width="2">'+
      (anime?'<path fill="#fff3fa" d="M15 5H45L54 16V43L30 57L6 43V16Z"/><path d="M11 21V16L17 10H43L49 16V21M15 42L30 51L45 42" stroke="#d88cc4" fill="none"/><circle cx="30" cy="10" r="4" fill="#ffe193"/>':
      '<path d="M9 7H51V53H9Z" fill="#fff0c5"/><rect x="3" y="3" width="54" height="8" rx="3" fill="#af7042"/><rect x="3" y="49" width="54" height="8" rx="3" fill="#af7042"/>')+
      '</g>'+mark);
  }
  function seal(){
    return icon("ninja-seal","60 60",'<path d="M9 5H51L55 12V49L48 55H12L5 48V12Z" fill="#c34539" stroke="#ffcc8d" stroke-width="3"/><path d="M17 18H43V27H17ZM17 34H43V43H17ZM25 11V49M35 11V49" stroke="#fff2cd" stroke-width="3" fill="none"/>');
  }
  function night(anime){
    return icon("ninja-night","700 235",anime?
      '<circle cx="480" cy="82" r="74" fill="#ffda95"/><circle cx="510" cy="50" r="65" fill="#6451a8"/><path d="M22 201Q77 102 154 163Q166 84 278 150Q374 90 433 167Q515 101 572 151Q620 86 700 99V235H0Z" fill="#9675cf"/><path d="M98 9L104 26L124 32L104 38L98 55L92 38L72 32L92 26ZM631 22L639 46L662 54L639 62L631 86L623 62L600 54L623 46Z" fill="#ffe8a0"/>':
      '<circle cx="350" cy="92" r="88" fill="#e49a5e"/><path d="M0 90L92 38L173 130L251 92L296 135L432 68L533 115L597 74L700 127V235H0Z" fill="#294453"/><path d="M0 187L180 108L345 180L522 114L700 180V235H0Z" fill="#182631"/><path d="M5 64L155 53M48 74L173 66M472 35L674 46M540 28L695 38" fill="none" stroke="#d5c299" opacity=".5" stroke-width="4"/>');
  }
  // Only the current browser holds an unsealed choice. Keep it across other
  // seats' public ready updates and clear it on submission, round or room change.
  let draft;
  GRENDER.ninja=function(box,s){
    const room=state.gst.room,uid=state.uid,token=state.token,rid=room.room_id;
    const anime=gameAppearance()==="anime";
    const alive=s.alive,member=s.players.includes(uid)&&room.players.includes(uid)&&!room.spectators?.includes(uid);
    const live=member&&alive.includes(uid)&&room.status==="playing"&&!s.done;
    const picked=s.picked.includes(uid),picking=s.phase==="pick";
    if(!draft||draft.rid!==rid||draft.token!==token||draft.uid!==uid||draft.match!==room.round||draft.round!==s.round||
       !live||picked||!picking){
      draft={rid,uid,token,match:room.round,round:s.round,move:null,target:null};
    }
    const v=draft;
    if(v.target!=null&&!alive.includes(v.target))v.target=null;
    const root=el("section","ninja-desk"+(anime?" ninja-magic":""));
    const canPick=live&&picking&&!picked&&!v.pending;
    const canNext=live&&s.phase==="resolve"&&!v.pending;
    const fresh=()=>root.isConnected&&draft===v&&state.token===token&&state.uid===uid&&state.groom===rid&&
      state.gst?.room===room&&state.gst.state===s&&room.round===v.match;
    function repaint(selector){
      if(!fresh())return;
      renderGamePanel();
      if(selector)box.querySelector(selector)?.focus({preventScroll:true});
    }
    function send(action){
      if(!fresh()||v.pending)return;
      if(action.op==="next"?!canNext:!canPick)return;
      v.pending=true;v.move=null;v.target=null;
      // Hide the choice before sending, including from title and aria text.
      if(action.op==="next")root.querySelector(".ninja-next").disabled=true;
      else repaint();
      function retry(){
        if(draft!==v||state.token!==token||state.groom!==rid)return;
        v.pending=false;renderGamePanel();
      }
      gameAPI("action",{room_id:rid,action}).then(reply=>{if(!reply?.ok)retry();},retry);
    }
    const head=el("header","ninja-head"),stage=el("div","ninja-stage"),seats=el("div","ninja-seats");
    const result=s.winner!=null?gnick(s.winner)+" 获胜":"全部出局";
    head.append(el("b","","忍者之夜"),el("span","","第 "+s.round+" 回合"),
      el("span","ninja-count",s.done?"终局":picking?"已封 "+s.picked.length+" / "+alive.length:"结算"));
    stage.append(night(anime),seats);root.append(head,stage);
    seats.style.setProperty("--cols",s.players.length<=3?3:s.players.length===4?2:s.players.length<=6?3:4);
    for(const [i,u] of s.players.entries()){
      const self=u===uid&&member,out=!alive.includes(u),sealed=picking&&s.picked.includes(u);
      const canAim=canPick&&!out&&!self;
      const selected=canAim&&v.move==="attack"&&v.target===u;
      const hp=s.hp[u],name=gnick(u),mark=out?"出局":s.done?"胜出":!picking?"存活":sealed?"已封":"待选";
      const label=name+"，生命 "+hp+"，"+mark+(canAim?"，选作攻击目标":"");
      const seat=button("ninja-seat"+(out?" ninja-out":"")+(self?" ninja-self":""),label,canAim,()=>{
        if(!fresh()||!canAim)return;
        v.move="attack";v.target=selected?null:u;
        repaint(v.target!=null?".ninja-submit":'[data-seat="'+i+'"]');
      });
      seat.dataset.seat=i;seat.dataset.hp=hp;
      if(canAim)seat.setAttribute("aria-pressed",selected);
      const face=el("span","ninja-face");
      face.append(avatar(i,anime));
      if(sealed&&!out)face.append(seal());
      if(selected)face.append(el("b","ninja-lock","◎"));
      const title=el("span","ninja-name",(self?"我 · ":"")+name);
      const life=el("span","ninja-life");
      for(let k=0;k<3;k++)life.append(el("i",k<hp?"ninja-lit":"","♥"));
      life.append(el("b","",hp));
      seat.append(face,title,life,el("small","ninja-state"+(sealed?" ninja-sealed":""),mark));
      seats.append(seat);
    }
    const foot=el("footer","ninja-foot"),status=el("span","ninja-status");
    status.setAttribute("role","status");
    if(canPick){
      const tools=el("div","ninja-tools");
      for(const [move,title] of [["attack","攻击"],["guard","防御"]]){
        const card=button("ninja-order","选择"+title,true,()=>{
          if(!fresh())return;
          v.move=v.move===move?null:move;v.target=null;
          repaint(v.move==="guard"?".ninja-submit":v.move==="attack"?".ninja-seat:enabled":'[data-order="'+move+'"]');
        });
        card.dataset.order=move;card.setAttribute("aria-pressed",move===v.move);
        card.append(scroll(move,anime),el("b","",title));tools.append(card);
      }
      const confirm=button("ninja-submit","封令并提交",v.move==="guard"||v.target!=null,()=>{
        if(v.move==="guard")send({op:"move",move:"guard"});
        else if(v.move==="attack"&&v.target!==uid&&alive.includes(v.target))send({op:"move",move:"attack",target:v.target});
      });
      confirm.append(seal(),el("b","","封令"));tools.append(confirm);root.append(tools);
      status.textContent=v.move==="guard"?"防御 · 待封令":v.target!=null?"攻击 "+gnick(v.target)+" · 待封令":
        v.move==="attack"?"点对手席位选目标":"点对手席位或选防御";
    }else if(!picking){
      const report=el("div","ninja-report");
      for(const line of s.last||[])report.append(el("div","",line));
      root.append(report);
      status.textContent=s.done?result:!member?"观战 · 本轮结束":!live?"已出局 · 旁观中":"本轮结束";
    }else{
      status.textContent=!member?"观战 · 暗选中":!live?"已出局 · 旁观中":picked?"已封令 · 等待其他席位":"提交中…";
    }
    foot.append(status);
    if(canNext){
      const next=button("ninja-next","进入下一回合",true,()=>send({op:"next"}));
      next.textContent="下一回合 →";foot.append(next);
    }
    root.append(foot);box.append(root);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.ninja-desk){max-height:calc(90dvh - 128px)}
#gpanel .card:has(.ninja-desk) #glog{max-height:58px}
.ninja-desk{container-type:inline-size;color:var(--ink);background:var(--ground);overflow:hidden;border:2px solid var(--edge);border-radius:14px;font:14px/1.3 "Microsoft YaHei UI",sans-serif}
.ninja-desk *{box-sizing:border-box}
.ninja-desk svg{display:block;width:100%;height:100%}
#gmain .ninja-desk button{font:inherit;font-weight:700;cursor:pointer;border:0;position:relative;margin:0;padding:0;border-radius:0;background:none;color:inherit;box-shadow:none;transform:none;opacity:1;touch-action:manipulation}
#gmain .ninja-desk button:disabled{cursor:default}
#gmain .ninja-desk button:focus-visible{outline:3px solid #24dcff;outline-offset:-3px;z-index:4}
.ninja-head,.ninja-foot{padding:8px 12px;display:flex;align-items:center;gap:8px}
.ninja-head{background:var(--dark);color:#fff4d8;font-weight:bold}
.ninja-head b{font-size:16px;letter-spacing:.08em;margin-right:auto}
.ninja-head span{font-size:13px}
.ninja-name,.ninja-status{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.ninja-status{font-size:13px;font-weight:700}
@container(max-width:440px){
 .ninja-head,.ninja-foot{padding:6px 8px;gap:6px}
 .ninja-head b{font-size:15px}
 .ninja-head span,.ninja-status{font-size:12px}
}
.ninja-desk{--ink:#fff0ce;--ground:#172535;--edge:#b98758;--dark:#14202d;--tile:#f4ddb5;--text:#2e2831;--shadow:#1b202f}
.ninja-desk.ninja-magic{--ink:#fff3fd;--ground:#45357f;--edge:#c398df;--dark:#36265d;--tile:#fff1fd;--text:#3d285d;--shadow:#281e4d}
.ninja-stage{position:relative;isolation:isolate;overflow:hidden;background:linear-gradient(#435366,#172738)}
.ninja-magic .ninja-stage{background:linear-gradient(#6451a8,#815bb8)}
.ninja-night{position:absolute;inset:0;display:block;z-index:-1}
.ninja-night svg{position:absolute;height:auto;bottom:0}
.ninja-seats{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));justify-items:center;gap:16px 10px;padding:30px 18px 20px;max-width:630px;margin:auto}
#gmain .ninja-desk .ninja-seat{display:flex;flex-direction:column;align-items:center;width:100%;max-width:178px;border:2px solid #d19e61;background:linear-gradient(168deg,#f8deb0 20%,#d5a66f);color:var(--text);border-radius:5px 5px 18px 18px;box-shadow:0 4px 0 var(--shadow),inset 0 0 0 3px #ffefc5;padding:5px 4px 8px}
#gmain .ninja-desk.ninja-magic .ninja-seat{background:linear-gradient(#e5c8ff,#fff0fa);border:2px solid #ffdab7;border-radius:46% 46% 16px 16px / 23% 23% 16px 16px;box-shadow:inset 0 0 0 3px #b18edc,0 5px 0 #443279}
#gmain .ninja-desk .ninja-seat[aria-pressed=true]{outline:3px solid #ffca5c;outline-offset:1px;background:#fff3c6}
#gmain .ninja-desk .ninja-seat:enabled:hover{box-shadow:inset 0 0 0 3px #fff8cd,0 0 10px #ffeca2}
.ninja-face{display:block;width:100%;position:relative;max-width:145px;aspect-ratio:120/106}
.ninja-avatar{display:block;position:absolute;inset:0}
.ninja-face .ninja-seal{position:absolute;width:34%;right:0;bottom:2%;transform:rotate(-13deg)}
.ninja-lock{position:absolute;right:1%;bottom:1%;border-radius:50%;background:#be423a;color:#fff2c8;font:700 24px/1 sans-serif;padding:3px}
.ninja-seat .ninja-name{display:block;max-width:100%;padding:3px;font-size:15px}
.ninja-life{display:flex;align-items:center;gap:2px;font-size:19px}
.ninja-life i{font:normal 1em/1 sans-serif;color:#72596566}
.ninja-life .ninja-lit{color:#b43444}
.ninja-life b{font-size:14px;margin-left:2px}
.ninja-state{font-size:12px;margin-top:4px;padding:2px 9px;color:#fff4d6;background:var(--dark);border-radius:5px}
.ninja-sealed{background:#a13b37}
.ninja-out .ninja-avatar{filter:grayscale(1);opacity:.53}
.ninja-tools{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;padding:11px 15px 4px}
#gmain .ninja-desk :is(.ninja-order,.ninja-submit,.ninja-next){display:flex;align-items:center;justify-content:center;border:2px solid var(--edge);background:var(--tile);color:var(--text);border-radius:9px;gap:6px;padding:5px;box-shadow:0 3px 0 var(--shadow)}
#gmain .ninja-desk .ninja-order[aria-pressed=true]{border-color:#ffecab;outline:2px solid #ffbc42;background:#fbd875}
#gmain .ninja-desk :is(.ninja-submit,.ninja-next){background:#8d3836;color:#fff3d3}
#gmain .ninja-desk.ninja-magic :is(.ninja-submit,.ninja-next){background:#924073}
#gmain .ninja-desk .ninja-submit:disabled{opacity:.55}
#gmain .ninja-desk .ninja-next{min-height:41px;padding-inline:12px}
.ninja-scroll,.ninja-seal{display:block;width:48px;aspect-ratio:1}
.ninja-foot{justify-content:center;min-height:46px}
.ninja-report{padding:7px 12px;font-size:13px;line-height:1.55;overflow-wrap:anywhere;background:#0f142345}
.ninja-report+.ninja-foot{justify-content:space-between}
.ninja-seats:has(> :nth-child(4)) .ninja-face{max-width:95px}
.ninja-seats:has(> :nth-child(4)){padding-block:14px;gap:10px}
@container(max-width:510px){
 .ninja-seats{gap:7px;padding:26px 8px 14px}
 .ninja-seat .ninja-name{font-size:13px}
 .ninja-life{font-size:15px}
 .ninja-life b{font-size:12px}
 .ninja-tools{padding:9px 7px 3px;gap:6px}
 .ninja-scroll,.ninja-seal{width:34px}
 #gmain .ninja-desk :is(.ninja-order,.ninja-submit){font-size:13px;gap:3px;min-height:52px;padding:3px}
 .ninja-seats:has(> :nth-child(7)){gap:10px 4px}
 .ninja-seats:has(> :nth-child(7)) .ninja-life{font-size:13px;gap:1px}
 .ninja-life i{font-family:Arial,sans-serif}
 .ninja-report{font-size:12px}
}
"""
