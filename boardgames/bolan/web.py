"""bolan web table. The room owns all rules and settlement."""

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
  const colors=["#d24139","#2161ae","#168163","#9750ad"];
  const marks=["●","◆","▲","■"];
  function chip(index,n,cls=""){
    const e=el("span","bolan-chip "+cls);
    e.style.setProperty("--tone",colors[index]);
    e.append(el("i","",marks[index]),el("b","",n));return e;
  }
  const local=[
    // North, east, capital, west and south. All five are equal-cost targets.
    '<path fill="#859aaa" d="M0 64L35 7L63 42L86 18L120 66Z"/><path fill="#f8f5df" d="M20 31L35 7L49 25L38 22L34 30L29 23ZM73 32L86 18L100 38L86 29Z"/><path d="M5 70L22 32L38 70M48 72L61 44L77 72M80 70L94 37L110 70" fill="#226454"/>',
    '<path fill="#458fbb" d="M0 41Q35 35 60 43T120 40V78H0Z"/><path fill="#fff5d8" d="M21 58L29 14H46L51 58Z"/><path fill="#b14436" d="M23 15L37 3L51 15ZM26 26H48L50 36H24Z"/><path stroke="#fffbdf" stroke-width="3" d="M8 66H52M74 62H107M98 37L110 28"/><path fill="#fffce3" d="M86 14V48H63Z"/><path d="M61 50H104L95 58H70Z" fill="#764333"/>',
    '<path fill="#ffedc4" stroke="#835f40" stroke-width="2" d="M15 66V31H44V18H76V31H105V66Z"/><path fill="#b64837" d="M9 34L22 17H44V34ZM76 34V17H98L111 34ZM37 20L60 3L83 20Z"/><circle cx="60" cy="28" r="7" fill="#fff" stroke="#654934" stroke-width="2"/><path d="M60 24V28L64 30M26 44V52M37 44V52M83 44V52M94 44V52" stroke="#615e4c" stroke-width="5"/><path fill="#794635" d="M50 66V48Q60 34 70 48V66Z"/>',
    '<path fill="#588765" d="M0 60L21 21L39 58L100 18L120 58V80H0Z"/><path fill="#fff3cf" stroke="#835638" stroke-width="2" d="M39 65L47 28H72L80 65Z"/><path fill="#a84830" d="M33 33L60 8L86 33Z"/><path stroke="#623f28" stroke-width="4" d="M29 6L91 58M29 58L91 6"/><path stroke="#ffcd68" stroke-width="8" d="M27 10L43 24M77 40L93 54M34 58L50 44M70 20L86 6"/><circle cx="60" cy="32" r="5" fill="#5d3b2a"/>',
    '<path fill="#d6a046" d="M0 41L120 46V80H0Z"/><path d="M11 75L60 46M45 75L71 46M80 75L83 46M112 75L94 46" stroke="#f9d778" stroke-width="6"/><path fill="#aa4a39" d="M24 51V29L45 12L67 29V51Z"/><path fill="none" d="M18 31L45 8L73 31M35 50V34H54V50" stroke="#fff3cb" stroke-width="5"/><path stroke="#634333" stroke-width="6" d="M93 23V53"/><circle cx="93" cy="23" r="17" fill="#4e884f"/>'
  ];
  const magic=[
    '<path fill="#8276cd" d="M14 61L36 15L61 57L86 14L108 62Z"/><path fill="#e2f6ff" d="M24 39L36 15L48 37L36 29ZM73 37L86 14L98 39L85 31Z"/><path fill="#93e8fc" stroke="#f9fcff" stroke-width="2" d="M39 34L60 5L81 34L60 64Z"/><path fill="#4388d7" d="M39 34L60 64L63 29L81 34Z"/><path fill="white" d="M60 5L63 29L39 34Z"/>',
    '<path fill="#47a5ce" d="M14 47Q37 36 62 47T108 43L104 61H17Z"/><path d="M73 12Q105 17 96 43L66 47Q48 28 73 12" fill="#fff7ce"/><path fill="#fff" d="M22 31L12 14L41 23Q62 13 83 34Q57 60 39 43L13 53Z"/><path d="M37 28L50 21L58 28L44 38ZM63 29L73 27L81 34L69 38Z" fill="#f7796a"/><circle cx="59" cy="33" r="3" fill="#382354"/><path d="M43 50Q62 57 88 47" fill="none" stroke="#97ffff" stroke-width="4"/>',
    '<path d="M23 62V26H42V37H49V20H71V37H78V26H97V62Z" fill="#fff2e3" stroke="#8a477e" stroke-width="2"/><path d="M17 27L33 6L48 27ZM72 27L87 6L103 27ZM42 22L60 0L78 22Z" fill="#ee6197"/><path d="M50 62V47Q60 32 70 47V62M30 34H36V44H30M84 34H90V44H84" fill="#7457ad"/><path d="M60 15L65 24L74 28L65 31L60 40L55 31L46 28L55 24Z" fill="#ffd75f" stroke="#fff4b3" stroke-width="2"/>',
    '<path stroke="#744576" stroke-width="8" d="M55 62Q62 34 43 23M56 47L79 29"/><path fill="#fb98ce" stroke="#bc559f" stroke-width="2" d="M22 40Q5 23 26 17Q34 -2 52 12Q76 -9 85 16Q111 11 102 34Q94 49 79 43Q68 34 60 38Q45 50 37 40Z"/><path d="M39 11L44 21L55 25L44 29L39 39L34 29L23 25L34 21Z" fill="#ffe9eb"/><circle cx="75" cy="19" r="6" fill="#fff1cc"/>',
    '<path fill="#fac05c" d="M18 42Q55 22 102 39V62H18Z"/><path d="M41 29Q24 3 36 3Q46 2 54 24L66 24Q74 2 84 3Q96 4 79 29Q98 64 60 62Q22 64 41 29" stroke="#904276" stroke-width="2" fill="#fff8ed"/><path d="M49 39V43M71 39V43M56 48L60 51L64 48" stroke="#573768" fill="none" stroke-width="4"/><path stroke="#fca6bf" stroke-width="5" d="M39 47H45M75 47H81"/>'
  ];
  function district(i,anime){
    const base=anime?
      '<path fill="#9365aa" d="M10 57L34 78L78 82L110 57Z"/><ellipse cx="60" cy="57" rx="51" ry="12" fill="#75d9bc" stroke="#f4ffff" stroke-width="2"/>'+
      '<path fill="#ffe684" d="M9 4L12 13L20 16L12 19L9 28L6 19L0 16L6 13ZM108 22L111 30L118 33L111 36L108 44L105 36L98 33L105 30Z"/>':
      '<path fill="#aed9d5" d="M0 0H120V84H0Z"/><circle cx="82" cy="19" r="14" fill="#ffdf94"/><path fill="#87ad75" d="M0 50Q30 24 76 48T120 32V84H0Z"/>';
    return icon("bolan-art","120 84",base+(anime?magic:local)[i]);
  }
  function ballot(n,anime){
    const ticket='<path d="M14 4H43V34H14Z" fill="#fff7cc" stroke="#5b3935" stroke-width="2"/><path d="M21 14L26 19L36 9" fill="none" stroke="#269580" stroke-width="4"/>';
    const papers=n===1?ticket:'<g transform="rotate(-17 29 35)">'+ticket+'</g><g transform="rotate(18 29 35)">'+ticket+'</g>';
    return icon("bolan-box","60 57",papers+'<path d="M4 29L10 23H50L56 29V54H4Z" fill="'+(anime?"#a180da":"#437690")+'" stroke="#302f4b" stroke-width="2"/><path stroke="#fff0c3" stroke-width="3" d="M14 29H46"/>'+
      (anime?'<path fill="#ffeb7e" d="M30 31L34 38L43 40L36 45L37 53L30 48L23 53L24 45L17 40L26 38Z"/>':'<path fill="#fff3c5" d="M16 42L30 34L44 42ZM18 44H42V50H18Z"/>'));
  }
  const frames=new WeakMap();
  GRENDER.bolan=function(box,s){
    const room=state.gst.room, uid=state.uid, token=state.token, round=room.round;
    const anime=gameAppearance()==="anime", ended=s.winner_uid!=null;
    const member=s.players.includes(uid)&&room.players.includes(uid)&&!room.spectators?.includes(uid);
    if(!frames.has(s))frames.set(s,{district:null});
    const v=frames.get(s), active=member&&s.turn_uid===uid&&!ended&&room.status==="playing"&&!v.pending;
    const root=el("section","bolan-desk"+(anime?" bolan-magic":""));
    const fresh=()=>root.isConnected&&state.groom===room.room_id&&state.uid===uid&&state.token===token&&
      state.gst?.room===room&&state.gst.state===s&&room.round===round;
    const head=el("header","bolan-head"),seats=el("div","bolan-seats"),map=el("div","bolan-map");
    box.append(root);
    const turn=ended?gnick(s.winner_uid)+" 获胜":active?"轮到你":gnick(s.turn_uid)+" 行动";
    head.append(el("b","","波兰大选"),el("span","bolan-name",turn),el("span","",ended?"已结算":"第 "+s.election_round+" 轮"));
    for(const [i,u] of s.players.entries()){
      const seat=el("div","bolan-seat"+(!ended&&u===s.turn_uid?" bolan-turn":""));
      const name=gnick(u), count=s.influence[u];
      seat.title=name+"，剩余影响力 "+count+" 枚，"+s.score[u]+" 分";
      seat.setAttribute("aria-label",seat.title);
      seat.append(el("b","bolan-name",(u===uid?"我 · ":"")+name),chip(i,count,"bolan-bank"),el("strong","",s.score[u]+"分"));
      seats.append(seat);
    }
    map.append(icon("bolan-chart","360 360",anime?
      '<path d="M30 76Q94 121 163 44T320 85M40 307Q81 218 185 290T342 266" fill="none" stroke="#c7abeb" stroke-width="2" stroke-dasharray="3 9"/><path class="bolan-compass" fill="#ffdf93" d="M59 19Q15 57 73 74Q23 97 19 55Q17 28 59 19M86 46L89 55L98 58L89 61L86 70L83 61L74 58L83 55Z"/><path d="M3 310Q7 277 30 283Q39 248 69 265Q97 260 103 299T180 330L0 360ZM280 360Q263 281 302 291Q315 261 351 269L360 360Z" fill="#8278c8"/>':
      '<path fill="#abc9b7" d="M0 0H360V360H0Z"/><path d="M0 73Q87 99 96 20L135 0H297Q257 54 309 86T360 154V274Q261 245 241 360H101Q126 286 0 265Z" fill="#e1d59d" stroke="#faf0ca" stroke-width="5"/><path d="M270 0Q278 90 181 136T151 256T196 360" fill="none" stroke="#77b5b1" stroke-width="9"/><path d="M96 300L118 257L140 300ZM61 286L79 254L96 286ZM263 71L283 32L303 71ZM290 92L316 46L342 92Z" fill="#729264"/><g class="bolan-compass"><circle cx="53" cy="51" r="26" fill="#f6edc7" stroke="#605f46" stroke-width="2"/><path fill="#436360" d="M53 13L61 44L91 51L61 58L53 89L45 58L15 51L45 44Z"/><path fill="#ba5144" d="M53 13L61 44L53 51L45 44Z"/></g>'));
    for(const key of Object.keys(s.regions)){
      const r=Number(key),counts=s.players.map(u=>s.board[key][u]);
      const max=Math.max(...counts),ties=counts.filter(x=>x===max).length;
      const leader=counts.indexOf(max),picked=v.district===r;
      const label=s.regions[key]+"，"+counts.map((x,i)=>gnick(s.players[i])+x+" 枚").join("，");
      const zone=button("bolan-zone",label,active,()=>{
        if(!fresh()||v.pending)return;
        v.district=picked?null:r;v.failed=false;
        renderGamePanel();
        box.querySelector('[data-region="'+key+'"]')?.focus({preventScroll:true});
      });
      zone.dataset.region=r;zone.setAttribute("aria-pressed",picked);
      const plate=el("span","bolan-plate",s.regions[key]);
      zone.append(district(r,anime),plate);
      if(max){
        const badge=el("span","bolan-flag",ties>1?"平":marks[leader]);
        badge.style.background=ties>1?"#67574a":colors[leader];
        badge.title=ties>1?"并列，不计分":gnick(s.players[leader])+" 领先";
        zone.setAttribute("aria-label",label+"，"+badge.title);
        zone.append(badge);
      }
      const row=el("span","bolan-row");
      counts.forEach((n,i)=>row.append(chip(i,n,"bolan-stack"+(n?"":" bolan-empty"))));
      zone.append(row);map.append(zone);
    }
    const foot=el("footer","bolan-foot"),status=el("span","bolan-status");
    status.setAttribute("role","status");
    const r=v.district,has=r!=null&&s.board[r]!=null;
    status.textContent=ended?turn:!member?"观战 · "+turn:v.pending?"投放中…":!active?turn:
      v.failed?"未投放，请重试":!has?"点选区投放":s.regions[r]+" · 余 "+s.influence[uid]+" 枚";
    foot.append(status);
    function place(n){
      if(!fresh()||!active||!has||v.pending||s.influence[uid]<n)return;
      v.pending=true;renderGamePanel();
      function retry(){
        v.pending=false;v.failed=true;
        if(state.groom===room.room_id&&state.token===token&&state.gst?.state===s)renderGamePanel();
      }
      gameAPI("action",{room_id:room.room_id,action:{op:n===1?"place":"devote",r}}).then(reply=>{if(!reply?.ok)retry();},retry);
    }
    if(member&&!ended){
      for(const n of [1,2]){
        const text=(n===1?"投 1 枚":"投 2 枚");
        const label=has?s.regions[r]+"，"+text+"，本区影响力加 "+n:text;
        const b=button("bolan-drop",label,active&&has&&s.influence[uid]>=n,()=>place(n));
        b.dataset.amount=n;
        const detail=el("span","bolan-cost");
        detail.append(el("b","",text));
        if(active&&has){
          const now=s.board[r][uid];
          detail.append(el("small","",s.influence[uid]<n?"余量不足":now+" → "+(now+n)));
        }
        b.append(ballot(n,anime),detail);foot.append(b);
      }
    }
    root.append(head,seats,map,foot);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.bolan-desk){max-height:calc(90dvh - 128px)}
#gpanel .card:has(.bolan-desk) #glog{max-height:58px}
.bolan-desk{container-type:inline-size;color:var(--ink);background:var(--ground);overflow:hidden;border:2px solid var(--edge);border-radius:14px;font:14px/1.3 "Microsoft YaHei UI",sans-serif}
.bolan-desk *{box-sizing:border-box}
.bolan-desk svg{display:block;width:100%;height:100%}
#gmain .bolan-desk button{font:inherit;font-weight:700;cursor:pointer;border:0;position:relative;margin:0;padding:0;border-radius:0;background:none;color:inherit;box-shadow:none;transform:none;opacity:1;touch-action:manipulation}
#gmain .bolan-desk button:disabled{cursor:default}
#gmain .bolan-desk button:focus-visible{outline:3px solid #24dcff;outline-offset:-3px;z-index:4}
.bolan-head,.bolan-foot{padding:8px 12px;display:flex;align-items:center;gap:8px}
.bolan-head{background:var(--dark);color:#fff4d8;font-weight:bold}
.bolan-head b{font-size:16px;letter-spacing:.08em;margin-right:auto}
.bolan-head span{font-size:13px}
.bolan-name,.bolan-status{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.bolan-status{font-size:13px;font-weight:700}
@container(max-width:440px){
 .bolan-head,.bolan-foot{padding:6px 8px;gap:6px}
 .bolan-head b{font-size:15px}
 .bolan-head span,.bolan-status{font-size:12px}
}
.bolan-desk{--ink:#3e3728;--ground:#f8e8c7;--edge:#9a7241;--dark:#2e514d}
.bolan-desk.bolan-magic{--ink:#38234e;--ground:#f5edff;--edge:#745197;--dark:#3b2a63}
.bolan-seats{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:5px;padding:6px}
.bolan-seat,.bolan-chip,.bolan-row{display:flex;align-items:center;justify-content:center;gap:4px}
.bolan-seat{border-radius:6px;padding:5px 7px;background:#fffaf0;font-size:13px}
.bolan-seat .bolan-name{margin-right:auto}
.bolan-seat strong{white-space:nowrap}
.bolan-turn{background:#ffde89;box-shadow:inset 0 0 0 1px #b37834}
.bolan-chip{font:bold 14px/1.1 sans-serif;gap:2px}
.bolan-chip i{display:grid;place-items:center;color:white;width:17px;height:17px;font:normal 11px/1 sans-serif;border-radius:50%;background:var(--tone);box-shadow:0 2px 0 #54323888}
.bolan-map{display:grid;position:relative;isolation:isolate;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr));gap:7px;max-width:604px;margin:auto;padding:10px;aspect-ratio:1.27;background:#d9d6b0;border-block:2px solid var(--edge)}
.bolan-chart{position:absolute;inset:0;z-index:-1;overflow:hidden}
.bolan-chart svg{position:absolute;width:100%;height:auto;top:50%;transform:translateY(-50%)}
@container(min-width:581px){.bolan-compass{transform:translateY(34px)}}
.bolan-magic .bolan-map{background:radial-gradient(circle,#9882ec,#54469b 80%,#373675)}
#gmain .bolan-desk .bolan-zone{display:grid;grid-template-rows:minmax(0,1fr) auto;position:relative;overflow:hidden;border-radius:12px;border:2px solid var(--edge);background:#abd7d6;box-shadow:0 3px #79522c,0 5px 7px #34283e45}
#gmain .bolan-desk .bolan-zone:enabled:hover{border-color:#fff7cc}
#gmain .bolan-magic .bolan-zone{border-radius:32% 32% 10px 10px / 19% 19% 10px 10px;background:linear-gradient(#7166c1,#e6bcff);border-color:#f0cef8;box-shadow:0 3px #473674,0 5px 9px #24104188}
#gmain .bolan-desk .bolan-zone[aria-pressed=true]{outline:3px solid #fdf5a6;outline-offset:0;border-color:#653a14;box-shadow:0 0 0 5px #ed8f1f}
.bolan-zone[data-region="0"]{grid-area:1/2}
.bolan-zone[data-region="1"]{grid-area:2/3}
.bolan-zone[data-region="2"]{grid-area:2/2}
.bolan-zone[data-region="3"]{grid-area:2/1}
.bolan-zone[data-region="4"]{grid-area:3/2}
.bolan-art{display:block;min-height:0;margin-top:13px;overflow:hidden}
.bolan-plate{position:absolute;top:0;left:50%;transform:translateX(-50%);border-radius:0 0 6px 6px;padding:1px 9px 2px;background:var(--dark);color:#fff5d8;font-size:14px;white-space:nowrap}
.bolan-flag{position:absolute;top:4px;right:6px;min-width:23px;padding:4px 2px 7px;color:#fff;clip-path:polygon(0 0,100% 0,100% 100%,50% 80%,0 100%);font-size:13px}
.bolan-row{padding:4px 2px 5px;gap:9px;background:#fff8e3}
.bolan-magic .bolan-row{background:#fff1fd}
.bolan-empty{opacity:.62}
.bolan-foot{min-height:65px}
.bolan-foot .bolan-status{margin-right:auto}
#gmain .bolan-desk .bolan-drop{display:flex;align-items:center;justify-content:center;gap:6px;min-height:52px;padding:3px 11px;border-radius:9px;color:#fff4d6;background:var(--dark);box-shadow:0 2px #3e2838}
#gmain .bolan-desk .bolan-drop[data-amount="2"]{background:#984631}
#gmain .bolan-magic .bolan-drop[data-amount="2"]{background:#944489}
#gmain .bolan-desk .bolan-drop:disabled{opacity:.58}
.bolan-box{width:46px;display:block}
.bolan-cost{display:grid;gap:1px}
.bolan-cost small{font-size:12px;font-weight:normal}
@container(max-width:580px){
 .bolan-map{aspect-ratio:.97;gap:6px;padding:8px}
 .bolan-art{margin-top:14px}
 .bolan-row{gap:5px}
 .bolan-chip{font-size:12px}
 .bolan-plate{font-size:12px;padding-inline:7px}
 .bolan-flag{top:4px;right:3px;min-width:18px;font-size:11px}
 .bolan-foot{min-height:59px}
 .bolan-box{width:34px}
 #gmain .bolan-desk .bolan-drop{gap:4px;padding:3px 6px;min-height:47px;font-size:13px}
 .bolan-seats{grid-template-columns:repeat(2,minmax(0,1fr))}
 .bolan-seat{padding:3px 6px;font-size:12px}
 .bolan-seat .bolan-bank{margin-right:5px}
 .bolan-seats:has(> :nth-child(3):last-child){grid-template-columns:repeat(3,minmax(0,1fr))}
 .bolan-seats:has(> :nth-child(3):last-child) .bolan-seat{flex-wrap:wrap;gap:3px}
 .bolan-seats:has(> :nth-child(3):last-child) .bolan-name{flex-basis:100%;text-align:center}
 .bolan-chip i{width:14px;height:14px;font-size:9px}
 .bolan-stack:where(:nth-last-child(4),:nth-last-child(4)~*){font-size:10px;gap:1px}
 .bolan-row:has(> :nth-child(4)){gap:3px}
 .bolan-row:has(> :nth-child(4)) i{width:11px;height:11px;font-size:8px}
}
"""
