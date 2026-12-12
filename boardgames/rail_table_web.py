"""Railway web table. Route ownership, fares and private tickets come from the room."""

WEB_CSS = r"""
.rail-desk{--rail-navy:#203b49;--rail-cream:#fff8e8;--rail-ink:#1b3945;--rail-edge:#c4ae81;box-sizing:border-box;container-type:inline-size;background:#f1e6ca;color:var(--rail-ink);border:1px solid #af9570;border-radius:12px;overflow:hidden;font-family:"Microsoft YaHei UI",sans-serif;text-align:left}
.rail-desk *{box-sizing:border-box}.rail-desk h3,.rail-desk h4,.rail-desk p{margin:0}.rail-desk button{font:inherit;cursor:pointer;color:inherit}.rail-desk button:disabled{cursor:default;opacity:.65}
.rail-head{display:flex;align-items:center;gap:10px;min-height:53px;padding:7px 12px;background:var(--rail-navy);color:#fff7df;border-bottom:3px solid #dfae62}
.rail-head .rail-stamp{width:40px;height:40px;border:2px solid #f4d7a1;border-radius:50%;flex:none}
.rail-head h3{font-size:18px;line-height:1.22;color:#fff7df;letter-spacing:.09em}.rail-head small{display:block;font-size:11px;color:#ebdabb;margin-top:2px}
.rail-scores{margin-left:auto;display:flex;flex-wrap:wrap;justify-content:flex-end;gap:3px}.rail-seat{padding:2px 5px 2px 7px;border-left:4px solid var(--owner);background:#38505a;border-radius:3px;color:#fff7df;font-size:11px}.rail-seat.is-turn{background:#fff2d2;color:#213e49;font-weight:700}
.rail-body{display:grid;grid-template-columns:minmax(0,1fr) minmax(142px,25%);gap:9px;padding:9px}.rail-field,.rail-side{min-width:0}.rail-side{display:flex;flex-direction:column;gap:8px}
.rail-chart{position:relative;background:#e9dbb4;border:1px solid #9c8565;border-radius:7px;overflow:hidden;line-height:0}.rail-chart svg{display:block;width:100%;height:auto}
.rail-route{cursor:pointer;outline:none}.rail-route[data-chosen="true"] .rail-rail{stroke:#ffcf6b;stroke-width:13}.rail-route[data-muted="true"]{opacity:.24}
.rail-station-name{font:700 15px "Microsoft YaHei UI",sans-serif;fill:#213b43;paint-order:stroke fill;stroke:#fffae8;stroke-width:4.5px;stroke-linejoin:round}
.rail-quote{min-height:42px;display:flex;align-items:center;justify-content:space-between;gap:5px;padding:6px 8px;margin:0 2px;background:#fff8e6;color:#213a47;border:1px solid var(--rail-edge);border-top:0;border-radius:0 0 6px 6px;font-size:12px}
.rail-quote strong,.rail-side h4,.rail-field h4{font-weight:750;font-size:12px}.rail-fares{display:inline-flex;align-items:center;vertical-align:middle;margin-left:4px}
.rail-fare{display:inline-block;width:10px;height:15px;margin-right:-2px;background:var(--fare);border:1px solid #fff8e8;outline:1px solid #5b5c55;transform:rotate(6deg);border-radius:2px}.rail-fare.short{background:transparent;border:1px dashed var(--fare);outline:none}
.rail-claim{border:0;border-radius:4px;padding:5px 9px!important;background:#224b50!important;color:#fff9e9!important;font-weight:700!important;white-space:nowrap}.rail-claim:disabled{background:#7c8176!important}.rail-hand{padding:7px 2px 0}.rail-hand h4,.rail-side h4{margin-bottom:5px;color:#29414b}
.rail-cards{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:5px}.rail-coach{position:relative;padding:3px!important;border:1px solid #9e845e!important;background:#fff8e8!important;color:#243942!important;border-radius:5px;overflow:hidden;box-shadow:0 2px 0 #c6ac82}
.rail-coach[aria-pressed="true"]{outline:2px solid #204752;outline-offset:0}.rail-coach.is-empty .rail-print{opacity:.5}
.rail-picture{background-image:url("/game-art/tielu-coach-cards.webp");background-size:300% 200%;background-repeat:no-repeat}
.rail-print{overflow:hidden;aspect-ratio:1.75;display:block;border-radius:2px;background:#ded8c6;position:relative}.rail-print .rail-picture{position:absolute;display:block;width:100%;aspect-ratio:1;top:50%;transform:translateY(-50%)}
.rail-caption{display:flex;align-items:center;justify-content:space-between;gap:1px;padding:2px 2px 0;font-weight:700;font-size:11px;line-height:1.2}.rail-caption b{font:800 15px/1.2 "Segoe UI",sans-serif;color:var(--rail-navy)}
.rail-piles{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:2px 3px 5px}.rail-deck{border-radius:6px;position:relative;min-height:69px;padding:5px 4px 4px!important;display:flex;align-items:center;justify-content:center;flex-direction:column;isolation:isolate;box-shadow:2px 2px #efe1be,3px 3px #786e59,4px 4px #e0cba3;line-height:1.12;text-align:center}
.rail-deck.ticket-deck{border:2px solid #a75d46;background:repeating-linear-gradient(135deg,#a44038 0 4px,#af4e42 4px 7px)!important;color:#fff1d0!important}.rail-deck.goal-deck{border:2px solid #32716f;background:repeating-linear-gradient(135deg,#1e6766 0 4px,#286f6c 4px 7px)!important;color:#fff1d0!important}.rail-deck::after{content:"";position:absolute;inset:3px;border:1px solid #f8dfac;border-radius:3px;opacity:.78;pointer-events:none}.rail-deck b{font-size:12px}.rail-deck small{font-size:10px;color:inherit}.rail-deck svg{width:25px;height:20px;margin-bottom:3px}
.rail-contracts{display:grid;gap:6px}.rail-contract{position:relative;display:grid;grid-template-columns:1fr auto;align-items:center;width:100%;padding:5px 6px!important;background:#fff6df!important;color:#253d48!important;border:1px solid #b79e71!important;border-left:4px solid #877b5b!important;border-radius:4px;text-align:left}
.rail-contract[aria-pressed="true"]{border-color:#207979!important;outline:1px solid #207979}.rail-contract.is-connected{border-left-color:#2f8272!important}.rail-contract .rail-stops{display:flex;gap:3px;align-items:center;font-size:12px;font-weight:700}.rail-contract .rail-ticket-score{padding:1px 4px;border-left:1px dashed #a68e62;font-size:12px;font-weight:700;color:#7f5131}.rail-contract small{grid-column:1/-1;font-size:10px;color:#56695d}
.rail-pass{align-self:flex-end;background:transparent!important;border:0!important;font-size:11px!important;color:#415455!important;text-decoration:underline;padding:3px!important}.rail-desk button:focus-visible{outline:3px solid #2b7787;outline-offset:1px}
.rail-seat{display:inline-flex;gap:3px;align-items:center}.rail-seat .name{max-width:56px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.rail-seat b{flex:none}
.rail-contract{display:grid;grid-template-columns:minmax(0,1fr) 25px;padding:5px!important;background:linear-gradient(105deg,#fff9e5 60%,#ead8ac)!important;box-shadow:0 2px 0 #d3c396}
.rail-contract::after{content:"";position:absolute;right:26px;top:0;bottom:0;border-left:1px dashed #9f875d}
.rail-stops{justify-content:space-around;align-items:center}.rail-place{display:flex;align-items:center;flex-direction:column;gap:2px;min-width:0;color:#2b424a;font-size:11px}
.rail-postmark{width:clamp(29px,5cqw,44px);aspect-ratio:1;background-image:url("/game-art/tielu-stations.webp");background-repeat:no-repeat;background-size:400% 200%;border:2px dotted #fbf5d9;box-shadow:0 0 0 1px #a18a6d;transform:rotate(-3deg)}
.rail-place:last-child .rail-postmark{transform:rotate(3deg)}.rail-contract .rail-ticket-score{display:flex;flex-direction:column;gap:1px;font-weight:750;border:0;text-align:center;padding:0}.rail-ticket-score small{font-size:10px}
.rail-contract .rail-seal{padding:2px 4px;border:1px solid #aa9571;border-radius:30%;color:#806e57;font-size:9px;justify-self:center;margin-top:3px;letter-spacing:1px}.rail-contract.is-connected .rail-seal{color:#17755c;border-color:#368b6b}
.rail-end{grid-column:1/-1;width:100%;border-collapse:collapse;margin:6px 0;font-size:12px;text-align:center}.rail-end th,.rail-end td{padding:4px;border-bottom:1px solid #cdb894}.rail-end caption{font-weight:700;text-align:left;margin-bottom:5px}
#gpanel .card:has(.rail-desk){width:min(900px,96vw)}#gmain:has(.rail-desk){max-height:calc(90vh - 122px)}#gpanel .card:has(.rail-desk) #glog{max-height:53px}
@container(max-width:510px){.rail-body{grid-template-columns:minmax(0,1fr);padding:6px;gap:7px}.rail-side{display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.2fr);gap:7px}.rail-pass{grid-column:1/-1;justify-self:end}.rail-piles{gap:4px}.rail-head{padding:5px 7px;gap:6px}.rail-head h3{font-size:16px}.rail-head .rail-stamp{width:34px;height:34px}.rail-seat{font-size:10px;max-width:80px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rail-chart{border-radius:5px}.rail-quote{font-size:11px}.rail-cards{gap:3px}.rail-caption{font-size:10px}.rail-caption b{font-size:13px}.rail-deck b{font-size:10px}.rail-deck{min-height:66px}.rail-print{aspect-ratio:1.5}}
.rail-desk .rail-chart{background:#f4e5bb}
.rail-desk .rail-station-name{font-size:20px;stroke-width:6px}
.rail-desk .rail-badge{cursor:pointer;font:bold 20px sans-serif}
@media(hover:hover){.rail-desk .rail-badge:hover .rail-sign{stroke:#ffca55;stroke-width:5}.rail-route:hover .rail-rail{stroke:#ffc464;stroke-width:10}}
.rail-desk .rail-route[aria-pressed=true] .rail-rail{stroke:#ffb734;stroke-width:19}
.rail-desk .rail-route:focus-visible .rail-rail{stroke:#02adbb;stroke-width:16}
.rail-desk .rail-quote{overflow-wrap:anywhere;min-height:49px;padding:4px 6px}
.rail-desk .rail-quote strong{display:block;font-size:13px}
.rail-desk .rail-quote small{font-size:12px;font-variant-numeric:tabular-nums}
.rail-desk .rail-claim{min-height:44px;display:flex;align-items:center;gap:4px;font-size:13px;padding:1px 8px!important;border-radius:9px;box-shadow:inset 0 -3px #0002}
.rail-desk .rail-claim:disabled{opacity:1;background:#58625f!important}
.rail-desk .rail-claim svg{display:block;width:56px;height:42px}
.rail-desk .rail-claim:disabled svg{width:41px;opacity:.8}
.rail-desk .rail-claim:focus-visible{outline:3px solid #cf651e;outline-offset:2px}
.rail-desk .rail-quote{min-height:54px}
.rail-desk .rail-pass{min-height:36px;font-size:12px!important}
.rail-desk .rail-head>div{min-width:0;overflow-wrap:anywhere}
.rail-desk .rail-seat:before{content:attr(data-seat);font-weight:bold}
.rail-desk .rail-head>div:first-of-type{flex:none;max-width:45%}
.rail-desk .rail-seal{position:absolute;bottom:3px;left:calc(50% - 13px);transform:translateX(-50%);border:0;font-weight:bold;letter-spacing:0}
.rail-desk .rail-stops{justify-content:space-between;padding:0 4px}
.rail-desk .rail-print{aspect-ratio:2}
.rail-desk .rail-coach{border-top:4px solid var(--fare)!important}
.rail-desk.is-anime{background:linear-gradient(135deg,#caeefa,#f3e5ff 65%,#d8d4f5);border-color:#6964a5;--rail-navy:#3c3468;--rail-edge:#b691c6}
.rail-desk.is-anime .rail-quote,.rail-desk.is-anime .rail-coach{background:#fffaff!important;color:#422f6b!important}
.rail-desk.is-anime .rail-claim:not(:disabled){background:linear-gradient(135deg,#5447a2,#9b428f)!important}
.rail-desk.is-anime .rail-coach{border:2px solid #534573!important;border-radius:14px 5px 12px 5px;padding:1px!important;box-shadow:0 2px #8c73a8}
.rail-desk.is-anime .rail-coach[aria-pressed=true]{outline:3px solid #f18919;outline-offset:-1px}
.rail-desk.is-anime .rail-print{background:radial-gradient(ellipse at top,#fff6 10%,transparent 80%),var(--fare);border-radius:11px 3px 9px 4px;aspect-ratio:1.9}
.rail-desk.is-anime .rail-print svg{display:block;width:100%;height:100%}
.rail-desk.is-anime .rail-caption{padding:0 4px}
.rail-desk.is-anime .rail-caption b{font-size:15px}
.rail-desk.is-anime .rail-contract{background:linear-gradient(110deg,#fff8ea,#fee2f0 55%,#dee8ff)!important;border:2px solid #6c5599!important;border-radius:23px 7px 7px 23px;padding:4px 1px!important;box-shadow:0 2px #bfabc9}
.rail-desk.is-anime .rail-contract.is-connected{background:linear-gradient(115deg,#fff9e4,#bdf4e7)!important;border-color:#27836c!important}
.rail-desk.is-anime .rail-contract[aria-pressed=true]{outline:3px solid #c4621d}
.rail-desk.is-anime .rail-postmark{border:2px solid #fff8cb;border-radius:50%;transform:none;box-shadow:0 0 0 2px #a46696}
.rail-desk.is-anime .rail-stops{padding:0 7px;gap:1px}
.rail-desk.is-anime .rail-link{width:min(38%,60px);flex-shrink:1;align-self:flex-start;margin-top:4px}
.rail-desk.is-anime .rail-seal{font-size:10px;color:#693967;bottom:4px}
.rail-desk.is-anime .is-connected .rail-seal{color:#10654a}
.rail-desk.is-anime .rail-contract::after{border-color:#95668b;right:25px}
.rail-desk.is-anime .rail-ticket-score{color:#6b335d}
.rail-desk.is-anime .rail-deck{border-radius:14px 4px;box-shadow:0 2px #ffefaa,0 4px #695294}
.rail-desk.is-anime .ticket-deck{background:linear-gradient(145deg,#743e80,#bf4562)!important;border-color:#803968}
.rail-desk.is-anime .goal-deck{background:linear-gradient(145deg,#3d438c,#166d93)!important;border-color:#424884}
.rail-desk.is-anime .rail-chart{border:2px solid #7364a3}
.rail-desk .rail-loco{color:#ffe9aa;width:41px;flex:none}
.rail-desk .rail-seat{overflow-wrap:anywhere;min-width:0}
@container(max-width:510px){
 .rail-desk .rail-side:has(.rail-end){display:flex}
 .rail-desk .rail-side:has(.rail-end) .rail-contracts{grid-template-columns:repeat(2,minmax(0,1fr))}
 .rail-desk .rail-side:has(.rail-end) .rail-stops{padding:0}
 .rail-desk .rail-end{margin:0}
 .rail-desk .rail-hand,.rail-desk .rail-side{padding-top:1px}
 .rail-desk .rail-body{gap:2px}
 .rail-desk .rail-hand h4,.rail-desk .rail-side h4{margin:2px 0;font-size:11px}
 .rail-desk .rail-side{grid-template-rows:auto 1fr;gap:3px 6px}
 .rail-desk .rail-pass{grid-column:1;grid-row:2;align-self:start;justify-self:center}
 .rail-desk .rail-satchel{grid-row:1/3;grid-column:2}
 .rail-desk .rail-print{aspect-ratio:1.85}
 .rail-desk .rail-deck{padding-inline:2px!important}
 .rail-desk .rail-seat{padding:2px 3px;gap:2px}
 .rail-desk .rail-head{min-height:45px;padding:4px 5px;gap:4px}
 .rail-desk .rail-place{font-size:11px}
 .rail-desk .rail-loco{width:32px}
}
"""

WEB_JS = r"""
const RailTable=(()=>{
  const colors=[
    ["red","红","#bf493d"],["yellow","黄","#d6a129"],["green","绿","#36815e"],
    ["blue","蓝","#3379ba"],["purple","紫","#81549d"]
  ];
  const stations=[[84,76],[246,63],[440,63],[538,192],[474,336],[276,336],[98,330],[56,214]];
  const bends={"0-7":28,"0-3":-210,"0-4":6,"1-4":-10,"2-6":-12,"3-6":-24,"1-5":10};
  // Anchors on quadratic curves. Each fare has its own unobstructed hit area.
  const signs={"0-1":.50,"1-2":.35,"2-3":.51,"0-4":.24,"4-5":.50,"5-6":.50,
    "6-7":.48,"3-7":.80,"0-3":.57,"1-4":.265,"2-5":.645,"3-6":.23,
    "0-7":.50,"1-5":.725,"2-6":.72};
  const seats=["#ef8366","#64aed9","#82be8c","#d8aa65"];
  const svgNS="http://www.w3.org/2000/svg";
  let board=null;

  function el(tag,cls,content){
    const e=document.createElement(tag);if(cls)e.className=cls;
    if(content!=null)e.textContent=String(content);return e;
  }
  function svg(tag,attrs){
    const e=document.createElementNS(svgNS,tag);
    for(const [key,value] of Object.entries(attrs||{}))e.setAttribute(key,String(value));
    return e;
  }
  function btn(cls,label,handler){
    const b=el("button",cls);b.type="button";b.setAttribute("aria-label",label);b.onclick=handler;return b;
  }
  function picture(index,cls){
    const p=el("span","rail-picture "+(cls||""));
    p.style.backgroundPosition=(index%3)*50+"% "+Math.floor(index/3)*100+"%";p.setAttribute("aria-hidden","true");return p;
  }
  function routeId(a,b){return [Math.min(a,b),Math.max(a,b)].join("-");}
  function ink(key){return colors.find(c=>c[0]===key)||["","", "#655f54"];}
  function finalTickets(known,routes,uid){
    const owned=routes.filter(r=>r.claimed===uid);
    return known.map(t=>{
      const reachable=new Set([t.a]);
      for(const station of reachable){
        for(const r of owned){
          if(r.a===station)reachable.add(r.b);
          if(r.b===station)reachable.add(r.a);
        }
      }
      return {...t,connected:reachable.has(t.b)};
    });
  }
  function atlas(map){
    const land=svg("g",{"pointer-events":"none","aria-hidden":"true"});
    const path=(d,fill,stroke,width)=>land.append(svg("path",{d,fill,stroke,"stroke-width":width}));
    path("M0 0H600V410H0Z","#f4e5bb","none",0);
    for(let i=0;i<15;i++){
      const x=i*42;
      path("M"+x+" 0v410M0 "+x+"h600","none","#e4d5af",1);
    }
    path("M-10 280Q46 242 38 182T80 102L106 97L88 60Q140 50 158 0H-10Z","#aacdc1","#6fa49e",2);
    for(let i=0;i<8;i++){
      path("M0 "+(11+i*18)+"q8 6 16 0t16 0t16 0","none","#fff5cd",2);
    }
    path("M615 235Q537 261 511 310T409 368T340 415H620Z","#dfbc86","none",0);
    path("M0 413V288Q60 278 130 312T245 414Z","#c6cf9d","none",0);
    for(const [x,y] of [[450,35],[490,27],[510,64],[557,48],[592,86],[569,110],[588,147]]){
      path("M"+x+" "+y+"l24 -37 22 37 -22 -10Z","#dcd5ba","#938972",1.6);
      path("M"+x+" "+y+"l24 -37 -9 23 9 -3 -7 11Z","#a8b5a0","none",0);
    }
    for(const [x,y] of [[12,343],[28,311],[47,349],[75,384],[16,397],[152,398],[179,381],[203,402],[119,263],[137,276]]){
      path("M"+x+" "+y+"v-12h-10l6 -10h-4l8 -16 8 16h-4l6 10h-10","#669076","#567868",2);
    }
    const river="M328 -10Q305 46 231 66T227 122T235 246Q162 331 266 351T310 418";
    path(river,"none","#fdf3cd",12);path(river,"none","#91bfbb",7);
    for(let i=0;i<4;i++)path("M"+(518-i*19)+" 407q32 -45 90 -48","none","#c59b6e",1.6);
    map.append(land);
  }
  // Keep symbols independent of the fare labels and the room's route data.
  function emblem(cls,box,paths){
    const icon=svg("svg",{class:cls,viewBox:box,"aria-hidden":"true","stroke-linejoin":"round","stroke-linecap":"round"});
    for(const [d,fill,stroke="none",width=0] of paths)
      icon.append(svg("path",{d,fill,stroke,"stroke-width":width}));
    return icon;
  }
  function punch(){
    return emblem("rail-punch","0 0 64 48",[
      ["M4 25H58V31Q50 35 58 39V45H4V39Q12 35 4 31Z","#fff2c9","#312844",1.6],
      ["M14 30V32M14 37V40M20 36L24 40 31 33","none","#1d7062",2.8],
      ["M34 40L53 36","none","#be3853",3],
      ["M37 15C22 2 53 -2 45 14L45 19H52Q56 19 56 23V28H27V23Q27 19 31 19H37Z","#ffb54f","#36223e",2.3],
      ["M26 28H57V32H26Z","#e65655","#36223e",1.8],
      ["M32 22H49M38 7L41 6","none","#fff8bd",2.6],
      ["M14 10L21 16M22 6L26 12M10 18L17 20","none","#ffefbd",2.4]
    ]);
  }
  function skyCoach(i,color){
    // Each engine has a different roof silhouette, visible even without the caption.
    const roof=[
      "M23 19L19 2 37 12 50 11 65 2 62 20Z",
      "M25 18L20 6 36 11 43 1 50 11 67 6 60 21Z",
      "M42 19Q21 20 22 4Q40 4 42 16Q43 2 65 3Q65 19 42 19Z",
      "M23 21L9 6 31 10 48 19 52 11 68 7 59 22Z",
      "M24 18Q29 3 49 1Q40 13 64 13L60 21Z"
    ][i];
    const dark="#332754";
    return emblem("rail-sky-coach","0 0 96 50",[
      ["M6 7L8 11 12 13 8 15 6 19 4 15 0 13 4 11ZM81 2L84 8 90 10 84 12 81 18 78 12 72 10 78 8Z","#fff7c1"],
      [roof,"#ffda79",dark,2],
      ["M22 15H58Q70 15 77 25L86 35Q89 41 79 41H20Q15 41 15 34V22Q15 15 22 15Z",color,dark,3],
      ["M20 30H79L85 36H19Z","#fff5dc"],
      ["M25 20H34V28H25ZM40 20H49V28H40ZM56 20H67L74 28H56Z","#b8f6ff",dark,2.5],
      ["M31 38a5 5 0 1 0 .1 0M65 38a5 5 0 1 0 .1 0","#ffc65b",dark,2.5],
      ["M27 35Q10 37 4 22L18 25 11 17 26 24Z","#fff6ea",dark,2],
      ["M77 32L81 35H75Z","#fff19a",dark,1.4]
    ]);
  }
  function wingBadge(connected){
    return emblem("rail-link","0 0 68 34",[
      ["M31 14L2 5Q3 13 11 16L6 17Q9 23 16 24L14 27 32 26ZM37 14L66 5Q65 13 57 16L62 17Q59 23 52 24L54 27 36 26Z","#fffdf2","#69457c",2],
      ["M34 2L40 12 52 14 43 22 45 32 34 27 23 32 25 22 16 14 28 12Z",connected?"#3eb59b":"#ffbd51","#704575",2],
      [connected?"M27 18L32 23 41 13":"M31 13L38 18 31 23","none",connected?"white":"#864050",3]
    ]);
  }
  function paintMap(s,selected,choose,anime){
    const chart=el("div","rail-chart");
    const map=svg("svg",{viewBox:"0 0 600 410",role:"group","aria-label":"铁路地图，选择线路查看票价",class:"tl-map"});
    if(anime&&BG.tielu_travel){
      map.append(svg("image",{href:BG.tielu_travel,width:600,height:410,preserveAspectRatio:"none","pointer-events":"none"}));
      map.append(svg("rect",{width:600,height:410,fill:"#fff7dc",opacity:".19","pointer-events":"none"}));
    }else atlas(map);
    const ticket=selected.goal,badges=svg("g",{"aria-hidden":"true"});
    for(const rt of s.routes||[]){
      const a=Math.min(rt.a,rt.b),b=Math.max(rt.a,rt.b),A=stations[a],B=stations[b];
      if(!A||!B)continue;
      const key=routeId(a,b),dx=B[0]-A[0],dy=B[1]-A[1],dist=Math.hypot(dx,dy);
      const bend=bends[key]||0,C=[(A[0]+B[0])/2-dy*bend/dist,(A[1]+B[1])/2+dx*bend/dist];
      const d="M"+A+" Q"+C+" "+B;
      const owner=rt.claimed, color=owner?seats[s.players.indexOf(owner)%seats.length]:ink(rt.color)[2];
      const title=s.cities[a]+" — "+s.cities[b]+"，"+(owner?gnick(owner)+"已认领":ink(rt.color)[1]+"票 "+rt.length+" 张");
      const g=svg("g",{class:"rail-route",tabindex:0,role:"button","aria-label":title,"data-tla":a,"data-tlb":b,
        "data-chosen":selected.route===key,"aria-pressed":selected.route===key,
        "data-muted":selected.route!==key&&(selected.route!=null||!!selected.color&&selected.color!==rt.color)});
      const tip=svg("title");tip.textContent=title;g.append(tip);
      g.append(svg("path",{class:"rail-rail",d,fill:"none",stroke:"#fff0c7","stroke-width":8}));
      g.append(svg("path",{d,fill:"none",stroke:"#6b6350","stroke-width":5,"stroke-dasharray":"1.5 5"}));
      g.append(svg("path",{d,fill:"none",stroke:"#73674e","stroke-width":2.2}));
      const count=rt.length,carW=Math.min(31,(dist-22)/count*.79);
      for(let n=0;n<count;n++){
        const t=.07+.86*(n+.5)/count,u=1-t;
        const x=u*u*A[0]+2*t*u*C[0]+t*t*B[0],y=u*u*A[1]+2*t*u*C[1]+t*t*B[1];
        const angle=Math.atan2(u*(C[1]-A[1])+t*(B[1]-C[1]),u*(C[0]-A[0])+t*(B[0]-C[0]))*180/Math.PI;
        const car=svg("g",{class:"rail-car",transform:"translate("+x+" "+y+") rotate("+angle+")","pointer-events":"none"});
        if(anime){
          const pod=svg("g",{transform:"scale("+(carW/32)+" 1)"});
          pod.append(svg("path",{d:"M-15 -6Q-16 -8 -10 -8H4Q9 -8 16 2Q16 6 10 6H-10Q-16 6 -15 -6Z",fill:color,stroke:"#35254e","stroke-width":1.7}));
          pod.append(svg("path",{d:"M-15 3L-20 -4 -11 -2 -9 3ZM-7 -5H-2V0H-7ZM1 -5H6L10 0H1Z",fill:"#fffad3",stroke:"#4f3a65","stroke-width":.9}));
          pod.append(svg("path",{d:"M-10 7H10",stroke:"#482955","stroke-width":2.5}));
          car.append(pod);
        }else{
          for(const wheel of [-.29,.29])car.append(svg("circle",{cx:wheel*carW,cy:4.4,r:2.2,fill:"#3a3e3e"}));
          car.append(svg("rect",{x:-carW/2,y:-5,width:carW,height:9,rx:2.1,fill:color,stroke:"#4c4436","stroke-width":1.1}));
          car.append(svg("path",{d:"M"+(-carW*.32)+" -2 h"+carW*.64,stroke:owner?"#243036":"#fff4d3","stroke-width":2.4,"stroke-dasharray":"3.2 1.65"}));
        }
        g.append(car);
      }
      g.append(svg("path",{d,fill:"none",stroke:"transparent","stroke-width":25}));
      g.onclick=()=>choose(key);g.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();choose(key);
        const claim=document.querySelector?.(".rail-claim:enabled");
        (claim||document.querySelector?.('.rail-route[data-tla="'+a+'"][data-tlb="'+b+'"]'))?.focus();}};
      map.append(g);
      const t=signs[key]??.5,u=1-t;
      const x=u*u*A[0]+2*u*t*C[0]+t*t*B[0],y=u*u*A[1]+2*u*t*C[1]+t*t*B[1];
      const picked=selected.route===key;
      const sign=svg("g",{class:"rail-badge","data-key":key,transform:"translate("+x+" "+y+")",
        opacity:!picked&&(selected.route||selected.color&&selected.color!==rt.color) ? .56 : 1});
      sign.append(svg("rect",{x:-32,y:-26,width:64,height:52,fill:"transparent"}));
      sign.append(svg("rect",{class:"rail-sign",x:-26,y:-16,width:52,height:32,rx:owner?3:anime?16:8,
        stroke:picked?"#ffb425":"#fff4d1","stroke-width":picked?6:3,fill:owner?color:({red:"#ab342a",green:"#196449",blue:"#1a5b96",yellow:"#ffce49",purple:"#713785"})[rt.color]}));
      const label=svg("text",{x:0,y:7,"text-anchor":"middle",fill:owner||rt.color==="yellow"?"#142a39":"white"});
      label.textContent=owner?"P"+(s.players.indexOf(owner)+1):ink(rt.color)[1]+count;
      const hint=svg("title");hint.textContent=title;
      sign.append(label,hint);sign.onclick=()=>choose(key);badges.append(sign);
    }
    map.append(badges);
    const route=(s.routes||[]).find(r=>routeId(r.a,r.b)===selected.route);
    for(const [id,name] of Object.entries(s.cities||{})){
      const i=Number(id),P=stations[i];if(!P)continue;
      const marked=!!(ticket&&(ticket.a===i||ticket.b===i))||!!(route&&(route.a===i||route.b===i));
      const station=svg("g",{"pointer-events":"none","data-station":i,"data-highlight":marked});
      if(marked)station.append(svg("circle",{cx:P[0],cy:P[1],r:14,fill:"#ffdb75",stroke:"#784c1d","stroke-width":2}));
      station.append(svg("circle",{cx:P[0],cy:P[1],r:7,fill:"#24444d",stroke:"#fff5d9","stroke-width":3}));
      const above=[0,1,2].includes(i);
      const label=svg("text",{x:P[0],y:P[1]+(above?-16:32),"text-anchor":"middle",class:"rail-station-name"});
      label.textContent=name;station.append(label);map.append(station);
    }
    chart.append(map);return chart;
  }

  function paint(box,s){
    const room=state.gst?.room;if(!room)return;
    const uid=state.uid,rid=room.room_id;
    if(!board||board.rid!==rid||board.uid!==uid||board.token!==state.token||board.round!==room.round){
      board={rid,uid,token:state.token,round:room.round,route:null,goal:null,color:null,pending:null,tickets:[]};
    }
    const view=board,pv=state.gpriv;
    // A public turn change arrives before the new private hand. Clear previews immediately.
    if(view.turn!==s.turn_uid){
      view.turn=s.turn_uid;view.route=null;view.color=null;view.goal=null;view.pending=null;
    }
    const member=(s.players||[]).includes(uid)&&(room.players||[]).includes(uid)&&!(room.spectators||[]).includes(uid);
    const hand=member&&pv?.hand||{};
    if(!member){view.tickets=[];view.goal=null;}
    else if(Array.isArray(pv?.tickets))view.tickets=pv.tickets.map(({a,b,v})=>({a,b,v}));
    const tickets=member?(s.winner_uid!=null?finalTickets(view.tickets,s.routes||[],uid):(pv?.tickets||[])):[];
    function fresh(){
      return board===view&&view.token===state.token&&view.round===state.gst?.room?.round
        &&state.groom===rid&&state.uid===uid&&state.gst?.room===room&&state.gst?.state===s&&state.gpriv===pv;
    }
    const onTurn=()=>fresh()&&member&&room.status==="playing"&&s.winner_uid==null&&s.turn_uid===uid&&view.pending!==s;
    const refresh=()=>{if(fresh())renderGamePanel();};
    function send(action){
      if(!onTurn())return;view.pending=s;refresh();
      const retry=()=>{if(view.pending===s){view.pending=null;refresh();}};
      gameAPI("action",{room_id:rid,action}).then(reply=>{if(!reply?.ok)retry();},retry);
    }
    function choose(key){
      if(!fresh())return;
      view.route=view.route===key?null:key;view.goal=null;view.color=null;refresh();
    }
    const anime=typeof gameAppearance==="function"&&gameAppearance()==="anime";
    const root=el("section","rail-desk"+(anime?" is-anime":""));box.append(root);
    const header=el("div","rail-head");if(anime)header.append(picture(5,"rail-stamp"));
    else{
      const loco=svg("svg",{viewBox:"0 0 44 40",class:"rail-loco","aria-hidden":"true"});
      loco.append(svg("path",{d:"M3 29H40L36 23V14H31L33 6H24L26 14H17V6H19V3H2V6H4V23H3Z M8 8H14V16H8Z",fill:"currentColor","fill-rule":"evenodd"}));
      for(const x of [10,22,33])loco.append(svg("circle",{cx:x,cy:29,r:5,fill:"#203b49",stroke:"currentColor","stroke-width":3}));
      header.append(loco);
    }
    const title=el("div");title.append(el("h3",null,"铁路"));
    const turn=s.winner_uid!=null?"已结算":s.turn_uid===uid?"轮到你":s.turn_uid!=null?"轮到"+gnick(s.turn_uid):"等待结算";
    title.append(el("small",null,turn+(s.final_round?" · 最后一轮":"")+" · 余 "+s.route_left+" 条线路"));
    header.append(title);
    const scores=el("div","rail-scores");
    (s.players||[]).forEach((u,i)=>{
      const p=el("span","rail-seat"+(s.turn_uid===u?" is-turn":""));p.title=gnick(u);p.dataset.seat="P"+(i+1);
      const points=s.winner_uid!=null?s.final_scores?.[u]?.total:s.score?.[u];
      p.append(el("span","name",gnick(u)),el("b",null,(points??0)+"分"));
      p.style.setProperty("--owner",seats[i%seats.length]);scores.append(p);
    });header.append(scores);root.append(header);
    const body=el("div","rail-body"),field=el("div","rail-field"),side=el("div","rail-side");
    root.append(body);body.append(field,side);
    if(!tickets.some(t=>view.goal&&t.a===view.goal.a&&t.b===view.goal.b))view.goal=null;
    field.append(paintMap(s,view,choose,anime));
    const rt=(s.routes||[]).find(r=>routeId(r.a,r.b)===view.route);
    const quote=el("div","rail-quote");quote.setAttribute("role","status");field.append(quote);
    if(rt){
      const detail=el("div");detail.append(el("strong",null,s.cities[rt.a]+" — "+s.cities[rt.b]));
      if(!rt.claimed){
        const fare=el("span","rail-fares");fare.setAttribute("aria-label",ink(rt.color)[1]+"票 "+rt.length+" 张");
        for(let i=0;i<rt.length;i++){const t=el("i","rail-fare"+(i<(hand[rt.color]||0)?"":" short"));t.style.setProperty("--fare",ink(rt.color)[2]);fare.append(t);}
        const have=hand[rt.color]||0;
        const balance=member&&pv?.hand&&have>=rt.length?" "+have+" → "+(have-rt.length):" × "+rt.length;
        detail.append(el("small",null,ink(rt.color)[1]+"票"+balance),fare);
      }
      quote.append(detail);
      if(rt.claimed)quote.append(el("span",null,gnick(rt.claimed)+" 已认领"));
      else{
        const cost=ink(rt.color)[1]+"票 "+rt.length;
        const missing=rt.length-(hand[rt.color]||0);
        const claim=btn("rail-claim","支付 "+cost+" 张认领",()=>send({op:"claim",a:rt.a,b:rt.b}));
        const shortage=missing>0&&member?"还差 "+missing+" 张"+ink(rt.color)[1]+"票":"";
        claim.append(punch(),el("span",null,shortage||"+"+rt.length+"分"));
        claim.setAttribute("aria-label","支付 "+cost+" 张，盖章认领，得 "+rt.length+" 分"+(shortage?"，"+shortage:""));
        claim.dataset.railClaim="";claim.disabled=!onTurn()||missing>0;
        quote.append(claim);
      }
    }else if(view.goal){
      quote.append(el("strong",null,s.cities[view.goal.a]+" → "+s.cities[view.goal.b]),el("span",null,"目的票 · "+view.goal.v+"分"));
    }else{
      quote.append(el("span",null,member&&s.winner_uid==null?"点票价选线路 · 点车票筛同色":s.winner_uid!=null?"点线路查看归属":"观战 · 点票价查看线路"));
    }

    if(member&&pv?.hand){
      const rack=el("section","rail-hand"),row=el("div","rail-cards");
      rack.append(el("h4",null,"我的车票"),row);field.append(rack);
      colors.forEach(([key,label,color],i)=>{
        const count=hand[key]||0;
        const card=btn("rail-coach"+(count?"":" is-empty"),label+"票 "+count+" 张，查看同色线路",()=>{
          if(!fresh())return;view.color=view.color===key?null:key;view.route=null;view.goal=null;refresh();});
        card.style.setProperty("--fare",color);card.dataset.color=key;card.setAttribute("aria-pressed",view.color===key);
        const print=el("span","rail-print");print.append(anime?skyCoach(i,color):picture(i));card.append(print);
        const cap=el("span","rail-caption");cap.append(el("span",null,label+"票"),el("b",null,count));card.append(cap);row.append(card);
      });
    }
    if(s.winner_uid!=null){
      const table=el("table","rail-end"),heading=el("tr");
      table.append(el("caption",null,gnick(s.winner_uid)+" 获胜"),heading);
      for(const text of ["玩家","线路","连通","未连通","总分"])heading.append(el("th",null,text));
      (s.players||[]).forEach(u=>{const v=s.final_scores?.[u]||{},row=el("tr");
        for(const val of [gnick(u),v.route||0,"+"+(v.ticket_bonus||0),"−"+(v.ticket_penalty||0),v.total||0])row.append(el("td",null,val));table.append(row);
      });side.append(table);
    }
    if(s.winner_uid==null){
    const drawArea=el("section"),piles=el("div","rail-piles");drawArea.append(el("h4",null,"牌堆"),piles);side.append(drawArea);
    function pile(cls,label,sub,op,disabled,path){
      const p=btn("rail-deck "+cls,label,()=>send({op}));p.disabled=!onTurn()||disabled;p.dataset.railDraw=op;
      const icon=svg("svg",{viewBox:"0 0 32 24","aria-hidden":"true"});icon.append(svg("path",{d:path,fill:"none",stroke:"currentColor","stroke-width":2,"stroke-linecap":"round","stroke-linejoin":"round"}));
      p.append(icon,el("b",null,label),el("small",null,sub));piles.append(p);
    }
    const left=s.ticket_left||0;
    pile("ticket-deck","摸车票 ×"+Math.min(2,left),"余 "+left+" 张","draw",left<1,"M5 4h21v13H5z M9 8h5v4H9z M18 8h5v4h-5z M9 20h1 M21 20h1");
    pile("goal-deck","抽目的票","两站 · 1 张","ticket",tickets.length>=RAIL_TICKET_COUNT,"M4 5l7-2 9 3 8-2v15l-8 2-9-3-7 2z M11 4v13 M20 6v14");
    }
    if(tickets.length){
      const satchel=el("section","rail-satchel"),list=el("div","rail-contracts");
      satchel.append(el("h4",null,"我的目的票"),list);side.append(satchel);
      for(const t of tickets){
        const picked=view.goal&&view.goal.a===t.a&&view.goal.b===t.b;
        const name=s.cities[t.a]+" → "+s.cities[t.b];
        const pass=btn("rail-contract"+(t.connected?" is-connected":""),name+" "+t.v+"分，"+(t.connected?"已连通":"未连通"),()=>{
          if(!fresh())return;view.route=null;view.color=null;view.goal=picked?null:t;refresh();});
        pass.setAttribute("aria-pressed",!!picked);
        const stops=el("span","rail-stops");
        for(const city of [t.a,t.b]){
          if(stops.children.length)stops.append(anime?wingBadge(t.connected):el("span",null,"→"));
          const place=el("span","rail-place"),stamp=el("span","rail-postmark");stamp.dataset.city=city;
          stamp.style.backgroundPosition=(city%4*100/3)+"% "+(Math.floor(city/4)*100)+"%";
          place.append(stamp,el("b",null,s.cities[city]));stops.append(place);
        }
        const score=el("span","rail-ticket-score");
        score.append(el("b",null,"+"+t.v),el("small",null,"−"+t.v));
        pass.append(stops,score,el("small","rail-seal",t.connected?"已连通":s.winner_uid!=null?"未连通":"待连通"));
        list.append(pass);
      }
    }
    if(member&&s.winner_uid==null){const skip=btn("rail-pass","跳过回合",()=>send({op:"skip"}));skip.textContent="跳过回合";skip.disabled=!onTurn();side.append(skip);}
  }
  return {paint,reset(){board=null;}};
})();
"""
