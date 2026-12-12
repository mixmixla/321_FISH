"""Web table for rock, paper and scissors. Uses the existing hand atlas."""
from boardgames.registry import GamePackage, register

register(GamePackage(name="rps", label="石头剪刀布", rules="games_pkg.rps:RpsGame",
                     web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS"))

WEB_JS = r"""
(()=>{
  const sending=new WeakSet();
  GRENDER.rps=function(box,s){
    const hands=GALLERY.rpsHands, room=state.gst.room, uid=state.uid;
    if(room.game!=="rps"||state.groom!==room.room_id||s.game!=="rps")return;
    const submitted=s.submitted||[], players=s.players||[];
    const section=document.createElement("section");
    section.className="rps-table";
    const header=document.createElement("header");
    header.textContent="第 "+(s.round+1)+" 轮";
    section.appendChild(header);
    const note=document.createElement("span");note.setAttribute("role","status");
    const seated=players.includes(uid)&&room.players.includes(uid)&&!room.spectators?.includes(uid);
    note.textContent=!seated?"观战中":(submitted.includes(uid)||sending.has(s)?"已锁定":"待出拳");
    header.append(note," "+submitted.length+"/"+players.length);
    const cards=document.createElement("div");cards.className="rps-cards";section.appendChild(cards);
    const mine=state.gpriv;
    const locked=seated&&room.status==="playing"&&submitted.includes(uid)&&mine?.game==="rps"
      &&mine.uid===uid&&mine.round===s.round?mine.choice:null;
    const allowed=()=>state.groom===room.room_id&&state.uid===uid&&state.gst?.state===s
      &&state.gst.room===room&&room.status==="playing"&&s.status==="collecting"&&seated
      &&!submitted.includes(uid)&&!sending.has(s);
    // Match the wire order in HANDS. All paths are local constants.
    const anime=gameAppearance()==="anime";
    const emblems=anime?[
      '<path fill="#934a47" d="M10 61 22 31 47 20 72 25 89 60 71 78 34 83Z"/><path fill="#e97451" d="M10 61 22 31 47 20 72 25 67 56 37 67Z"/><path fill="#ffb668" d="M22 31 47 20 72 25 44 44Z"/><path d="M37 67 44 44M67 56 89 60 71 78Z"/><path fill="#fff5a6" stroke="none" d="M55 35 35 51 47 54 36 75 65 48 51 46Z"/>',
      '<path fill="#298c83" d="M16 32 75 16 87 70Q53 70 32 83Z"/><path fill="#69e9d4" d="M21 16Q44 28 78 18L81 72Q47 82 14 72Z"/><path fill="none" stroke="#26706f" stroke-dasharray="4 5" d="M26 26Q44 34 72 26L74 66Q48 73 21 66Z"/><path fill="#fff897" d="M49 34 54 44 66 45 57 53 60 65 49 59 38 65 41 53 32 45 44 44Z"/>',
      '<path fill="#eae3ff" d="M28 64 73 16Q74 39 39 70ZM72 64 27 16Q26 39 61 70Z"/><g stroke="#44315b" stroke-width="12"><circle cx="32" cy="68" r="11"/><circle cx="68" cy="68" r="11"/></g><g stroke="#ba7fe2" stroke-width="6"><circle cx="32" cy="68" r="11"/><circle cx="68" cy="68" r="11"/></g><path fill="#ffbd59" d="M50 33 55 43 65 47 55 52 50 62 45 52 35 47 45 43Z"/>'
    ]:[
      '<path fill="#778894" d="M10 61 21 32 42 17 69 21 88 43 91 66 68 81 32 79Z"/><path fill="#cbd2d4" d="M21 32 42 17 69 21 55 36 32 42Z"/><path fill="#a1adb1" d="M10 61 21 32 32 42 34 61 28 72Z"/><path fill="#536272" d="M34 61 63 64 88 43 91 66 68 81 32 79 28 72Z"/><path d="M55 36 63 64M68 81 63 64" fill="none"/>',
      '<path fill="#509d93" d="M19 31Q44 39 74 20L86 77Q60 93 28 82Z"/><path fill="#ade2cf" d="M12 24Q30 12 51 19T86 17L77 72Q56 80 41 72T7 77Z"/><path fill="none" stroke="#397c77" stroke-dasharray="4 5" d="M19 29Q30 21 51 26T77 26L71 65Q55 71 42 65T15 65Z"/><path fill="none" stroke="#397c77" d="M44 18Q56 19 48 40T43 72M57 21Q67 25 60 42"/>',
      '<path fill="#b5c7d3" d="M32 68 69 12Q77 24 63 43L39 74Z"/><path fill="#f1fafc" d="M61 74 37 43Q23 24 31 12L68 68Z"/><g fill="none"><path stroke-width="13" d="M38 71a12 12 0 1 0 0 .1M62 71a12 12 0 1 1 0 .1"/><path stroke="#d45748" stroke-width="7" d="M38 71a12 12 0 1 0 0 .1M62 71a12 12 0 1 1 0 .1"/></g><circle cx="50" cy="48" r="4" fill="#edb656"/>'
    ];
    // Expression accents use the original 384px-wide atlas columns.
    const expression=[
      '<path fill="#fed0b3" d="M178 286Q216 274 250 278L249 316Q229 339 201 329L181 309Z"/><path d="M192 309Q216 297 242 303" fill="none" stroke="#592c31" stroke-width="6" stroke-linecap="round"/><path d="M132 195 184 215M224 205 268 177" stroke="#412132" stroke-width="6"/>',
      '',
      '<path fill="#fdd1bb" d="M185 293 255 284 255 317Q234 351 211 334L191 318Z"/><ellipse cx="226" cy="313" rx="12" ry="15" fill="#923e45" stroke="#382132" stroke-width="4"/><path d="M215 320Q227 309 236 319Q229 331 215 320" fill="#ef9393"/><path d="M207 188Q236 138 269 179" stroke="#332441" stroke-width="8" stroke-linecap="round" fill="none"/>'
    ];
    hands.forEach(([label,,color],choice)=>{
      const card=document.createElement("button");card.type="button";card.className="rps-card";
      card.dataset.choice=String(choice);card.style.setProperty("--hand-color",color);
      const image=document.createElement("span");image.className="rps-face";image.setAttribute("aria-hidden","true");
      image.style.backgroundPosition=(choice*50)+"% top";
      image.innerHTML=(anime&&expression[choice]?'<svg class="rps-expression" viewBox="0 0 384 384">'+expression[choice]+'</svg>':'')
        +'<svg class="rps-object" viewBox="0 0 100 100" fill="none" stroke="#293644" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">'+emblems[choice]+'</svg>';
      card.appendChild(image);
      const name=document.createElement("strong");name.textContent=label;card.appendChild(name);
      if(locked===choice){
        card.classList.add("rps-locked");
        card.setAttribute("aria-label",label+"，已锁定");
        card.insertAdjacentHTML("beforeend",'<svg class="rps-lock" aria-hidden="true" viewBox="0 0 44 44"><circle cx="22" cy="22" r="20" fill="#ffce64" stroke="#fff4be" stroke-width="3"/><path d="M15 21V16a7 7 0 0 1 14 0v5" fill="none" stroke="#392834" stroke-width="4"/><rect x="10" y="19" width="24" height="16" rx="4" fill="#392834"/><circle cx="22" cy="26" r="3" fill="#ffdf83"/><path d="M22 26V31" stroke="#ffdf83" stroke-width="3"/></svg>');
      }
      card.disabled=!allowed();card.onclick=()=>{
        if(!card.isConnected||card.disabled||!allowed())return;
        sending.add(s);
        note.textContent="已锁定";
        cards.querySelectorAll("button").forEach(button=>button.disabled=true);
        const retry=()=>{
          sending.delete(s);
          if(allowed())renderGamePanel();
        };
        gameAPI("action",{room_id:room.room_id,action:{choice,round:s.round}})
          .then(reply=>{if(!reply?.ok)retry();},retry);
      };cards.appendChild(card);
    });
    const scores=document.createElement("p");scores.innerHTML=scoreHTML(s.scores);section.appendChild(scores);
    if((s.matches||[]).length||(s.byes||[]).length){
      const last=document.createElement("div");last.className="rps-result";last.setAttribute("role","status");const caption=document.createElement("b");caption.textContent="第 "+s.round+" 轮结果";
      last.appendChild(caption);section.appendChild(last);
      const hand=value=>hands[value]?.[0]||"未出拳";
      (s.matches||[]).forEach(match=>{
        const line=document.createElement("div");
        line.textContent=gnick(match.a)+" "+hand(match.ca)
          +(match.winner===match.a?"  ＞  ":match.winner===match.b?"  ＜  ":"  ＝  ")
          +hand(match.cb)+" "+gnick(match.b);
        line.setAttribute("aria-label",line.textContent+(match.winner==null||match.winner===-1?"，平局":"，"+gnick(match.winner)+" 胜"));
        last.appendChild(line);
      });
      if((s.byes||[]).length){
        const line=document.createElement("div");line.textContent=s.byes.map(gnick).join("、")+" 轮空";last.appendChild(line);
      }
    }
    box.appendChild(section);
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.rps-table){max-height:calc(90dvh - 115px)}
#gmain:has(.rps-table)~#glog{display:none}
.rps-table{box-sizing:content-box;padding:18px 10px;border-radius:16px;background:radial-gradient(ellipse at top,#416f69,#223f40);color:#fff5d9;text-align:center;box-shadow:inset 0 0 0 5px #254345,inset 0 0 0 6px #cfb58b;overflow-wrap:anywhere}
.rps-table header{display:inline-flex;align-items:center;gap:16px;font-weight:bold}
.rps-table header span{border-left:1px solid;padding-left:16px}
.rps-cards{display:flex;justify-content:center;gap:clamp(6px,1.5vw,20px);margin:19px auto}
#gmain .rps-card{flex:0 1 158px;min-width:0;padding:0;overflow:hidden;border:3px solid #fffcf1;border-radius:12px;background:linear-gradient(150deg,#fffdf5,#ecdfc8);color:#273947;box-shadow:0 3px #c2ad8f,0 7px 9px #10181680,inset 0 0 0 1px #bca785}
.rps-face{display:grid;place-items:center;position:relative;aspect-ratio:1/1.22;background-image:none}
.rps-face:before,.rps-face:after{position:absolute;content:"◆";color:var(--hand-color);top:4%;left:8%;font-size:13px}
.rps-face:after{inset:auto 8% 4% auto}
.rps-face .rps-object{width:91%;filter:drop-shadow(0 4px 1px #483b2524)}
.rps-card strong{display:block;margin:0 12% 5%;border-top:2px solid var(--hand-color);padding:6px 0;font:700 16px serif;letter-spacing:.16em}
#gmain .rps-card:disabled{cursor:default;opacity:1;transform:none}
#gmain .rps-card:focus-visible,#gmain .rps-card:enabled:hover{outline:3px solid #ffcd67;outline-offset:2px;opacity:1;transform:translateY(-4px)}
.rps-table .rps-result{margin:6px auto;max-width:480px;padding:6px;border-block:1px dashed #ffffff66}
.rps-table p{margin:0;font-size:13px}
.rps-expression{position:absolute;top:0;left:0;width:100%;pointer-events:none}
.rps-lock{position:absolute;right:3px;top:3px;width:clamp(30px,8vw,44px);filter:drop-shadow(1px 2px 2px #251425aa)}
#gmain .rps-cards:has(.rps-locked) .rps-card:not(.rps-locked){filter:saturate(.28) brightness(.52)}
#gmain .rps-card.rps-locked{position:relative;outline:3px solid #ffce64;outline-offset:1px;box-shadow:0 0 16px #ffc4398a;transform:translateY(-4px)}
.rps-result b{display:block;margin-bottom:3px;color:#ffdc88;font-size:13px}
[data-game-appearance=anime] .rps-table{background:radial-gradient(#fcdae037 1px,transparent 1.5px) 0 0/6px 6px,linear-gradient(125deg,#272447 53%,#49306f 53%);color:white;box-shadow:none}
[data-game-appearance=anime] #gmain .rps-card{border:3px solid white;border-radius:16px 5px;background:var(--hand-color);box-shadow:3px 4px #130d32}
[data-game-appearance=anime] .rps-face{aspect-ratio:1/1.7;background:url("/game-art/rps-hands.webp") no-repeat;background-size:300% auto}
[data-game-appearance=anime] .rps-face:before,[data-game-appearance=anime] .rps-face:after{display:none}
[data-game-appearance=anime] .rps-face .rps-object{position:absolute;bottom:-3%;left:6%;width:88%;background:#ffefaa;clip-path:polygon(0 50%,14% 38%,6% 13%,33% 20%,47% 0,59% 17%,87% 7%,84% 29%,100% 37%,87% 53%,98% 79%,74% 79%,68% 100%,47% 88%,20% 98%,22% 78%,0 74%,11% 62%);transform:rotate(-9deg)}
[data-game-appearance=anime] .rps-card strong{margin:0;background:white;color:#31254b;border:none;font:900 16px sans-serif}
"""
