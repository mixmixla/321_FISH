"""A workbench per server spot. Props illustrate points only, with no inventory."""

WEB_JS = r"""
(() => {
  const pending = new WeakSet();
  const node = (tag, cls, text) => {
    const e = document.createElement(tag);
    e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };
  // Only fixed drawing instructions and palette entries enter SVG markup.
  function icon(cls, art) {
    const tile = node("span", cls);
    tile.setAttribute("aria-hidden", "true");
    tile.innerHTML = '<svg viewBox="0 0 120 94" fill="none" stroke-linejoin="round" stroke-linecap="round">' + art + '</svg>';
    return tile;
  }
  function worker(magic, vacant) {
    return icon("gf-worker"+(vacant?" gf-vacant":""),
      '<g stroke="#352537" stroke-width="3" fill="currentColor">'+
      '<path d="M47 39 Q18 41 25 59 L38 58 L29 85 H53 L60 71 L67 85 H91 L82 58 L95 59 Q100 41 73 39 Z"/>'+
      '<circle cx="60" cy="29" r="19"/>'+
      (magic ? '<path d="M26 33 L40 25 L56 1 80 9 70 13 82 25 94 33 Q59 43 26 33Z"/><path fill="#ffdb78" stroke="none" d="M61 13l4 7 7 3-7 3-4 7-4-7-7-3 7-3z"/>' :
      '<path d="M36 25 Q38 4 60 4 T84 25 H89 V32 H31 V25Z"/><path d="M56 9V20M64 9V20" stroke="#fff3cb"/>')+
      '<path d="M52 46L60 55 68 46M39 78L47 57" stroke="#fff5cf"/></g>');
  }
  const clay = [
    '',
    '<path d="M43 70H77V82H43Z" fill="#497987"/><path d="M16 37Q20 77 60 76T104 37Z" fill="#94ccc0"/><ellipse cx="60" cy="37" rx="44" ry="12" fill="#fff6d8"/><ellipse cx="60" cy="38" rx="35" ry="7" fill="#3d8594"/><path d="M25 54Q60 73 95 54" stroke="#235774" stroke-width="6"/>',
    '<path d="M81 34Q112 25 106 50T78 70L78 61Q96 57 97 46T81 45Z" fill="#bf5b37"/><path fill="#e98d4a" d="M25 25L28 69Q29 83 56 83T84 69L87 25Z"/><ellipse cx="56" cy="25" rx="31" ry="9" fill="#ffe8b4"/><ellipse cx="56" cy="26" rx="24" ry="5" fill="#8c4432"/><path d="M30 50L43 62 56 51 69 62 82 50" stroke="#ffebae" stroke-width="7"/>',
    '<path d="M43 11Q54 27 36 40T38 80Q60 87 82 80Q102 53 84 40T77 11Z" fill="#ffefcd"/><ellipse cx="60" cy="12" rx="18" ry="5" fill="#406ca1"/><path d="M46 26Q60 31 74 26M37 74H83" stroke="#327196" stroke-width="5"/><path d="M43 66Q61 60 69 38M55 58Q39 56 41 44Q55 44 55 58M59 56Q72 44 79 52Q73 62 59 56" stroke="#285381" fill="#5796a4"/>',
    '<path d="M82 34C115 11 126 64 84 69V60C107 57 106 28 85 45Z" fill="#477b68"/><path d="M36 52L17 35 4 37Q11 60 36 69" fill="#488871"/><path d="M41 28Q15 43 34 76Q60 90 86 76Q103 42 78 28Z" fill="#337669"/><circle cx="60" cy="15" r="7" fill="#e7a547"/><path d="M32 31Q60 5 88 31Z" fill="#77aa7b"/><path d="M36 71Q62 79 84 71M41 36H79" stroke="#ffc36b"/><path d="M60 39L66 50 78 54 66 58 60 69 54 58 42 54 54 50Z" fill="#ffc86a" stroke="none"/>'
  ];
  // One silhouette, liquid line and seal per reward. The number remains
  // visible on the shelf even when a worker stands in front of the vessel.
  const bottles = [
    '',
    // Dew. A long-necked glass vial with a silver collar.
    '<path d="M50 11H70L67 39Q99 58 80 80Q60 91 40 80Q21 58 53 39Z" fill="#aeefff"/>'+
    '<path d="M36 56Q46 50 60 56T84 56Q89 84 60 84T36 56Z" fill="#1398ce" stroke="none"/>'+
    '<path d="M37 58Q46 52 60 58T83 58M53 28H67" stroke="#6dffff"/>'+
    '<path d="M47 14L45 7H75L73 14Z" fill="#bca0ff" stroke="#4d3671"/>'+
    '<path d="M49 19H71M48 23H72" stroke="#ffdc7d" stroke-width="4"/>'+
    '<path d="M60 46Q78 64 68 72Q60 79 52 72Q42 64 60 46Z" fill="#73f6fd"/>'+
    '<path d="M56 64L55 67M40 53L43 50" stroke-width="4"/>',
    // Rose. A twin lobed flask, silk bow and an enamel heart.
    '<path d="M50 15H70V34C94 18 117 51 60 85C3 51 26 18 50 34Z" fill="#ffb5c9"/>'+
    '<path d="M30 50Q45 43 58 51T90 49Q88 62 60 81Q35 65 30 50Z" fill="#e34080" stroke="none"/>'+
    '<path d="M49 21L44 6H76L71 21Z" fill="#ff9687" stroke="#802d63"/>'+
    '<path d="M59 24Q30 4 40 32L59 27L81 32Q89 4 59 24Z" fill="#ff6494"/>'+
    '<circle cx="60" cy="25" r="6" fill="#ffec8e"/>'+
    '<path d="M60 50C73 35 87 54 60 70C33 54 47 35 60 50Z" fill="#ffebae"/>'+
    '<path d="M35 44Q36 39 41 38M79 56L76 60" stroke-width="4"/>',
    // Solar glass. A broad faceted base, a gold neck and a rising sun.
    '<path d="M48 16H72V32L104 70L94 82H26L16 70L48 32Z" fill="#ffdea3"/>'+
    '<path d="M21 70L37 50Q51 43 65 49T86 53L100 70L92 79H28Z" fill="#f37637" stroke="none"/>'+
    '<path d="M23 70H97M53 35L37 70 45 80M67 35L83 70 75 80" stroke="#ffb34f"/>'+
    '<path d="M45 14L60 2L75 14L69 21H51Z" fill="#ffbd40" stroke="#9b4a2b"/>'+
    '<path d="M46 23H74M48 29H72" stroke="#fff6ca" stroke-width="5"/>'+
    '<path d="M60 35V45M60 67V76M40 56H48M72 56H80M45 41L51 47M45 71L51 65M69 47L75 41M69 65L75 71" stroke="#fff7a7" stroke-width="4"/>'+
    '<circle cx="60" cy="56" r="9" fill="#ffed89"/><path d="M32 60L41 49" stroke-width="4"/>',
    // Lunar glass. The two handles and crescent read against the dark niche.
    '<path d="M35 39Q14 15 10 42Q10 59 36 66M85 39Q106 15 110 42Q110 59 84 66" stroke="#ffdf88" stroke-width="6"/>'+
    '<path d="M41 84L48 72H72L79 84Z" fill="#ffbb48" stroke="#ffc66c"/>'+
    '<path d="M45 23H75V30C109 37 100 79 60 79C20 79 11 37 45 30Z" fill="#ca9fff"/>'+
    '<path d="M27 48Q43 38 60 46T93 47Q98 76 60 76Q26 76 27 48Z" fill="#713dde" stroke="none"/>'+
    '<path d="M41 23L35 7L50 15L60 3L70 15L85 7L79 23Z" fill="#ffca60" stroke="#fff1b6"/>'+
    '<path d="M43 28H77" stroke="#ffdb87" stroke-width="5"/>'+
    '<path d="M55 37A17 17 0 1 0 76 57A15 15 0 0 1 55 37Z" fill="#ffec96" stroke="#fff5b5"/>'+
    '<path d="M69 31L72 40L80 44L72 47L69 56L66 47L58 44L66 40Z" fill="#fff7b1" stroke="none"/>'+
    '<path d="M35 42L31 49M85 61L82 64" stroke-width="4"/>'
  ];
  function product(pts, magic) {
    let art = '<ellipse cx="60" cy="83" rx="47" ry="7" fill="#221637" opacity=".32"/>';
    if (!magic) {
      art += '<g stroke="#623e2e" stroke-width="2.6">'+clay[pts]+
        '<path d="M37 45l-1 6" stroke="#fff9db" stroke-width="5"/></g>';
    } else {
      art += '<g stroke="#fff5ff" stroke-width="2.6">'+bottles[pts]+'</g>'+
        '<path d="M21 18L24 25 30 27 24 30 21 38 18 30 12 27 18 25Z" fill="#fff4a5"/>'+
        '<path d="M100 59L102 65 107 67 102 69 100 75 98 69 93 67 98 65Z" fill="#ffe3ad"/>';
    }
    return icon("gf-prop", art);
  }
  GRENDER.gongfang = function(box, s) {
    const room=state.gst.room, uid=state.uid, token=state.token, round=room.round;
    const magic=gameAppearance()==="anime", ended=s.winner_uid!=null;
    const table=node("section","gf-table"+(magic?" gf-magic":""));
    const colors=["#f57945","#48b6e7","#81ce72","#f8c247"];
    const tint=u=>colors[s.players.indexOf(u)];
    const left=u=>s.workers-s.placed[u];
    const member=s.players.includes(uid)&&room.players.includes(uid)&&!room.spectators?.includes(uid);
    const active=member&&!ended&&room.status==="playing"&&s.turn_uid===uid&&!s.done.includes(uid)&&!pending.has(s);
    const ready=active&&left(uid)>0;
    const fresh=()=>table.isConnected&&state.uid===uid&&state.token===token&&state.groom===room.room_id&&
      state.gst?.state===s&&state.gst.room===room&&room.round===round;
    function send(action){
      if(!fresh()||!active||pending.has(s))return;
      pending.add(s);
      renderGamePanel();
      const retry=()=>{pending.delete(s);if(state.gst?.state===s)renderGamePanel();};
      gameAPI("action",{room_id:room.room_id,action}).then(r=>{if(!r?.ok)retry();},retry);
    }
    const bar=node("header","gf-bar");
    bar.append(node("b","",magic?"星愿工坊":"陶艺工坊"),node("span","gf-round","第 "+s.round+" / "+s.rounds+" 轮"));
    const lamps=node("span","gf-lamps");
    for(let i=1;i<=s.rounds;i++)lamps.append(node("i",i<=s.round?"gf-lit":""));
    bar.append(lamps);
    const seats=node("div","gf-seats");
    for(const u of s.players){
      const done=s.done.includes(u), seat=node("div","gf-seat"+(u===s.turn_uid?" gf-turn":""));
      seat.style.setProperty("--gf-owner",tint(u));
      const name=gnick(u), crew=node("span","gf-crew");
      const label=name+"，"+s.score[u]+" 分，"+(done?"已收工":"空闲工人 "+left(u));
      seat.title=label;seat.setAttribute("aria-label",label);
      if(done)crew.append(node("small","","已收工"));
      else for(let i=0;i<s.workers;i++)crew.append(worker(magic,i>=left(u)));
      seat.append(node("b","gf-name",name),crew,node("strong","gf-count",s.score[u]+"分"));
      seats.append(seat);
    }
    const bench=node("div","gf-bench");
    for(const spot of s.spots){
      const u=spot.owner, busy=u!=null, id=spot.id;
      const b=node("button","gf-spot"+(busy?" gf-busy":""));
      const label="工位 "+id+"，"+spot.pts+" 分，"+(busy?gnick(u)+" 已占用":ready?"派工":"空闲");
      b.type="button";b.dataset.id=id;b.title=label;b.setAttribute("aria-label",label);
      b.disabled=busy||!ready;
      b.append(product(spot.pts,magic),node("b","gf-value","+"+spot.pts));
      const tag=node("span","gf-tag");
      // Keep the original zero-based station number used in the round log.
      b.append(node("span","gf-id",id+"号"));
      if(!busy&&ready){
        tag.style.setProperty("--gf-owner",tint(uid));
        tag.append(worker(magic,false));
      }
      tag.append(node("span","gf-name",busy?gnick(u):ready?"派工":"空闲"));
      if(busy){
        b.style.setProperty("--gf-owner",tint(u));b.append(worker(magic,false));
      }else if(ready)b.onclick=()=>send({op:"work",id});
      b.append(tag);bench.append(b);
    }
    const foot=node("footer","gf-foot");
    const hint=ended?gnick(s.winner_uid)+" 获胜":active?(ready?"轮到你 · 空闲 "+left(uid)+" 人":"工人已派完") :
      (member?"":"观战 · ")+(s.turn_uid!=null?gnick(s.turn_uid)+" 行动中":"等待结算");
    const status=node("b","gf-status",hint);status.setAttribute("role","status");foot.append(status);
    if(member&&!ended){
      const pass=node("button","gf-pass");
      pass.type="button";pass.disabled=!active;
      pass.append(icon("gf-bell",'<g fill="#ffe290" stroke="#643b34" stroke-width="4"><circle cx="60" cy="15" r="10"/><path d="M23 68Q24 29 60 25Q96 29 97 68Z"/><rect x="14" y="68" width="92" height="13" rx="5"/><path d="M39 53L48 42" stroke="white" stroke-width="6"/></g>'),node("b","","本轮收工"));
      pass.onclick=()=>send({op:"pass"});foot.append(pass);
    }
    table.append(bar,seats,bench,foot);box.append(table);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.gf-table){max-height:calc(90dvh - 128px)}
#gpanel .card:has(.gf-table) #glog{max-height:54px}
.gf-table{--gf-edge:#73482f;--gf-dark:#493225;--gf-tag:#854b29;--gf-seats:#ebce9b;--gf-ink:#fff3d2;--gf-cream:#fff4d3;--gf-button:#176357;
 background:var(--gf-dark);color:var(--gf-ink);border:2px solid var(--gf-edge);border-radius:13px;
 font:14px/1.3 "Microsoft YaHei UI",sans-serif;container-type:inline-size;overflow:hidden}
.gf-table.gf-magic{--gf-edge:#895292;--gf-dark:#282048;--gf-tag:#493773;--gf-seats:#66559e;--gf-ink:#fff0c4;--gf-cream:#f4edff;--gf-button:#7b379d}
.gf-table *{box-sizing:border-box}
.gf-table svg{display:block;width:100%;height:100%}
.gf-table button{border:0;margin:0;cursor:pointer;touch-action:manipulation;font:inherit;position:relative}
.gf-table button:disabled{opacity:1;cursor:default}
.gf-table button:focus-visible{outline:3px solid #11f0ff;outline-offset:-4px}
.gf-bar,.gf-foot,.gf-pass,.gf-seat,.gf-crew,.gf-lamps,.gf-tag{display:flex;align-items:center}
.gf-bar,.gf-foot{padding:8px 12px;gap:8px}
.gf-bar b{letter-spacing:.09em;font-size:17px}
.gf-round{margin-left:auto}
.gf-lamps{gap:4px}
.gf-lamps i{background:#281e23;border-radius:50%;border:1px solid #cca262;width:11px;height:11px}
.gf-lamps .gf-lit{background:#ffee8e;box-shadow:0 0 7px #ffcd51}
.gf-seats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;padding:7px;background:var(--gf-seats)}
.gf-seat{background:var(--gf-cream);color:var(--gf-dark);gap:5px;padding:4px 7px;border-radius:7px;border-left:6px solid var(--gf-owner);box-shadow:0 2px 1px #40203855}
.gf-turn{outline:2px solid var(--gf-dark);background:#ffefaa}
.gf-name,.gf-status{white-space:nowrap;text-overflow:ellipsis;min-width:0;overflow:hidden}
.gf-crew{margin-left:auto;flex:none}
.gf-count{font:800 16px/1.2 sans-serif;white-space:nowrap}
.gf-worker{display:block;width:36px;aspect-ratio:1;color:var(--gf-owner);margin:0 -4px}
.gf-vacant{opacity:.25;filter:grayscale(1)}
.gf-bench{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;padding:10px;
 background:repeating-linear-gradient(0deg,#7b452b 0 1px,transparent 2px 20px),linear-gradient(115deg,#925733,#b07240,#85502d)}
#gmain .gf-table .gf-spot{height:clamp(110px,26cqw,173px);overflow:hidden;padding:0;border-radius:9px;border:2px solid var(--gf-edge);box-shadow:0 3px 0 #3f221b,inset 0 0 0 3px #fff2bf88;
 background:repeating-linear-gradient(2deg,#c890531f 0 3px,transparent 3px 9px),radial-gradient(ellipse at 40% 75%,#ffeac1 0 27%,#efc58c 28% 30%,#ffdfa6 31% 50%,#d8a069)}
#gmain .gf-table .gf-spot:enabled:active{border-color:#ffeb8a;box-shadow:0 0 0 2px var(--gf-button)}
.gf-prop{position:absolute;inset:7% 6% 21% 3%;display:block;filter:drop-shadow(0 3px 1px #602b242b)}
.gf-value{position:absolute;top:5%;right:4%;padding:3px 6px;line-height:1.3;color:#542820;background:linear-gradient(#fff3ad,#ffbb51);border-radius:20px;border:1px solid #864921;box-shadow:0 2px 0 #8f4e2c;font-size:clamp(14px,3cqw,21px)}
.gf-tag{position:absolute;background:var(--gf-tag);color:var(--gf-ink);bottom:0;left:0;right:0;gap:5px;justify-content:center;height:22%;font-size:clamp(12px,2.2cqw,15px);font-weight:700;padding:0 4px}
.gf-id{position:absolute;top:6%;left:4%;font:700 clamp(11px,2cqw,14px)/1.3 system-ui;
 padding:1px 3px;border-radius:3px;background:var(--gf-tag);color:var(--gf-ink)}
.gf-tag .gf-worker{width:25px;margin:0 -3px;filter:drop-shadow(0 1px 0 #ffefa8)}
.gf-spot:disabled:not(.gf-busy) .gf-tag{background:var(--gf-dark);color:var(--gf-cream)}
.gf-spot:enabled:active .gf-prop{transform:translateY(2px)}
@media(hover:hover) and (prefers-reduced-motion:no-preference){
 .gf-spot:enabled .gf-prop{transition:transform .15s}
 .gf-spot:enabled:hover .gf-prop{transform:translateY(-3%)}
}
.gf-busy .gf-prop{transform:translate(-18%,12%) scale(.67)}
.gf-busy .gf-worker{position:absolute;width:52%;height:51%;margin:0;right:7%;bottom:21%;filter:drop-shadow(0 2px 1px #42282b99)}
.gf-busy .gf-tag{background:var(--gf-owner);color:#201b30}
.gf-status{flex:1}
#gmain .gf-table .gf-pass{background:var(--gf-button);color:white;border-radius:8px;gap:6px;padding:4px 12px;min-height:42px;border:1px solid #f6cf90}
.gf-bell{display:block;width:31px}
#gmain .gf-table .gf-pass:disabled{opacity:.6}
#gmain .gf-table .gf-pass:enabled:hover{outline:2px solid #ffcd68}
.gf-magic .gf-bench{background:linear-gradient(130deg,#4a3a84,#221a42 70%)}
#gmain .gf-table.gf-magic .gf-spot{border-color:#deb780;border-radius:50% 50% 10px 10px / 20% 20% 10px 10px;
 background:radial-gradient(ellipse 47% 8% at 50% 74%,#ae99f9aa,transparent 92%),
 radial-gradient(circle at 18% 57%,#fffda7 0 1px,transparent 1.5px),
 radial-gradient(circle at 84% 38%,#ffd1ec 0 1.3px,transparent 2px),
 radial-gradient(ellipse at 50% 46%,#7362bc,#302055 72%);
 box-shadow:inset 0 0 0 3px #534479,0 3px 0 #211641}
.gf-magic .gf-tag{border-top:1px solid #d6acfa;background:linear-gradient(90deg,#49357c,#69459c,#49357c)}
.gf-magic .gf-busy .gf-tag{background:var(--gf-owner);border-color:#ffefa2}
.gf-magic .gf-prop{filter:drop-shadow(0 2px 1px #342151) drop-shadow(0 0 4px #d7aff488)}
.gf-magic .gf-value{top:9%;right:3%}
.gf-magic .gf-id{top:11%;left:4%;background:#302050;color:#f0dbff}
@media(hover:hover){
 #gmain .gf-table .gf-spot:enabled:hover{border-color:#ffeb8a;box-shadow:0 0 0 2px var(--gf-button)}
 #gmain .gf-table.gf-magic .gf-spot:enabled:hover{border-color:#fffbb9;box-shadow:0 0 9px #fffaa2}
}
@container(min-width:531px){
 .gf-bench:has(> :nth-child(12)){grid-template-columns:repeat(4,minmax(0,1fr))}
 #gmain .gf-table .gf-bench:has(> :nth-child(9)) .gf-spot{height:clamp(116px,15dvh,135px)}
}
@container(max-width:530px){
 #gmain .gf-table .gf-bench:has(> :nth-child(12)) .gf-spot{height:clamp(85px,10.5dvh,103px)}
 .gf-bar,.gf-foot{padding:6px 9px;font-size:13px}
 .gf-bar b{font-size:15px}
 .gf-seats{gap:5px;padding:6px}
 .gf-seat{padding:4px;gap:3px;font-size:12px}
 .gf-crew .gf-worker{width:28px}
 .gf-count{font-size:14px}
 .gf-bench{padding:7px;gap:6px}
 #gmain .gf-table .gf-spot{height:clamp(100px,33cqw,131px)}
 .gf-prop{inset:16% 4% 20%}
 .gf-tag .gf-worker{width:23px}
 .gf-id{font-size:11px;padding-inline:2px}
 .gf-value{padding:1px 4px}
 #gmain .gf-table .gf-pass{padding:3px 8px}
}
"""
