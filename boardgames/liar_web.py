"""The two local tabletop appearances for Liar's Tavern."""

WEB_JS = r"""
const LiarTavern = (() => {
  const drafts = new WeakMap();
  const node = (tag, cls, value) => {
    const e = document.createElement(tag);
    e.className = cls;
    if (value != null) e.textContent = value;
    return e;
  };
  function prop(cls, name, click) {
    const e = node("button", cls);
    e.type = "button";
    e.setAttribute("aria-label", name);
    e.title = name;
    if (click) e.onclick = click;
    else e.disabled = true;
    return e;
  }
  // Only the game's public challenge announcement names a face-up card.
  function revealed(events) {
    for (let i = events.length - 1; i >= 0; i--) {
      const lie = /^💥 玩家(\d+) 报 (\d) 实为 (\d)，说谎被戳穿$/.exec(events[i]);
      if (lie) return {owner:+lie[1], claim:+lie[2], value:+lie[3], drinker:+lie[1], bluff:true};
      const truth = /^✅ 玩家(\d+) 说的 (\d) 是真牌，玩家(\d+) 猜错$/.exec(events[i]);
      if (truth) return {owner:+truth[1], claim:+truth[2], value:+truth[2], drinker:+truth[3], bluff:false};
      if (/^🃏 玩家\d+ 扣出一张牌/.test(events[i])) break;
    }
    return null;
  }
  function face(card, value) {
    card.append(node("small","lt-corner",value), node("b","lt-rank",value),
                node("i","lt-suit","♦"));
  }
  // Decorative pictograms. Both buttons keep their full keyboard and screen-reader labels.
  const turnDown = `
    <svg viewBox="0 0 64 64" aria-hidden="true" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <g transform="rotate(-16 17 22)">
        <rect x="6" y="6" width="22" height="31" rx="3" fill="#fff1ce" stroke="#2a211e" stroke-width="2"/>
        <path d="M17 13l5 8-5 8-5-8z" fill="#a44b33"/>
      </g>
      <path d="M31 11q19-2 20 20m-8-7 8 8 7-10" stroke="#ffd67d" stroke-width="5"/>
      <path d="M6 57h52" stroke="currentColor" stroke-width="3"/>
      <path d="M10 51l9-13h30l-8 13Z" fill="var(--deck)" stroke="currentColor" stroke-width="3"/>
      <path d="M22 45l9-4 7 3-10 4z" fill="currentColor"/>
    </svg>`;
  const strike = `
    <svg viewBox="0 0 68 68" aria-hidden="true" stroke-linecap="round" stroke-linejoin="round">
      <path d="M5 45l13-1-5-10 15 8 4-19 7 16 11-5-3 10 17 1-17 6 6 12-20-10-8 11-2-12z" fill="#ffd874" stroke="#40281f" stroke-width="1.7"/>
      <g transform="rotate(24 48 24)">
        <rect x="37" y="8" width="23" height="33" rx="3" fill="var(--deck)" stroke="#fff1cb" stroke-width="3"/>
        <path d="M40 11h17v15L40 37z" fill="none" stroke="#ebc17d"/>
        <path d="M37 39l23-16-6 19z" fill="#fff1cb" stroke="#442720" stroke-width="1.7"/>
        <path d="M49 15l4 6-4 6-4-6z" fill="#ffd87c"/>
      </g>
      <path d="M5 17l7 7M14 6l6 13M25 6l1 9" fill="none" stroke="#fff0c8" stroke-width="3"/>
      <g transform="rotate(-22 23 33)">
        <circle cx="22" cy="36" r="16" fill="#3e251d" stroke="#3e251d" stroke-width="2"/>
        <circle cx="22" cy="33" r="16" fill="#ffd88b" stroke="#40261c" stroke-width="2"/>
        <circle cx="22" cy="33" r="13" fill="#923c28" stroke="#622b1d"/>
        <path d="M19 23h6l-1.5 12h-3z" fill="#fff8dc"/>
        <circle cx="22" cy="39.5" r="2.5" fill="#fff8dc"/>
      </g>
    </svg>`;
  function render(box, st) {
    const {room, state:s} = st, me = state.uid;
    if (state.groom !== room.room_id) { box.replaceChildren(); return; }
    const seated = room.players.includes(me) && s.players.includes(me);
    const live = room.status === "playing" && !s.done;
    const active = live && seated && s.alive.includes(me) && s.turn === me;
    const hand = live && seated && Array.isArray(state.gpriv?.hand) ? state.gpriv.hand : [];
    const key = JSON.stringify([room.room_id, room.round, me, active, hand, s.pending, s.drink]);
    let draft = drafts.get(box);
    if (draft?.key !== key) {
      draft = {key, index:null, claim:null, busy:false};
      drafts.set(box,draft);
    }
    const focus = box.contains(document.activeElement) ? document.activeElement.dataset.ltFocus : null;
    const table = node("section","lt-table");
    table.setAttribute("aria-label","骗子酒馆牌桌");
    const reveal = !s.pending && revealed(state.glog || []);
    if (reveal) table.dataset.reveal = reveal.bluff ? "bluff" : "truth";
    const title = node("header","lt-sign");
    title.append(node("div","lt-art"));
    const sign = node("div","lt-lettering");
    sign.append(node("h2","","骗子酒馆"),
                node("span","lt-cue",s.done ? gnick(s.winner)+" 获胜" :
                  active ? "轮到你" : "轮到 "+gnick(s.turn)));
    title.append(sign);
    const felt = node("div","lt-felt");
    const seats = node("div","lt-seats");
    for (const uid of s.players) {
      const seat = node("div","lt-seat");
      seat.classList.toggle("lt-current",uid === s.turn && live);
      seat.classList.toggle("lt-out",!s.alive.includes(uid));
      const name = node("b","",gnick(uid)+(uid===me?" · 你":""));
      const tally = node("span","lt-tally",s.drink[uid]+"/3");
      tally.setAttribute("aria-label","罚杯 "+s.drink[uid]+"，三杯出局");
      const count = node("span","lt-count","▱ "+s.hand_size[uid]);
      count.setAttribute("aria-label","剩余手牌 "+s.hand_size[uid]+" 张");
      seat.append(name, tally, count);
      seats.append(seat);
    }
    const center = node("div","lt-center");
    const caption = node("div","lt-caption");
    caption.setAttribute("role","status");
    const play = prop("lt-drop", "扣下选中的手牌并报数", active ? ()=>send({
      op:"play", card:hand[draft.index], claim:draft.claim
    }) : null);
    play.innerHTML = turnDown;
    const report = node("small","lt-report");
    play.append(report);
    const canChallenge = active && s.pending && s.pending.uid !== me;
    const challenge = prop("lt-coaster","质疑上一张牌并揭牌", canChallenge ? ()=>send({op:"challenge"}) : null);
    challenge.innerHTML = strike;
    const middle = node("div","lt-middle");
    const exhibit = node("div","lt-exhibit");
    if (s.pending) {
      const back = node("span","lt-sealed","✥");
      back.setAttribute("aria-label","未揭开的暗牌");
      exhibit.append(back,node("strong","lt-number",s.pending.claim));
      caption.textContent = gnick(s.pending.uid)+" 报 "+s.pending.claim;
    } else if (reveal) {
      const shown = node("span","lt-shown");
      face(shown,reveal.value);
      exhibit.append(shown);
      caption.append(node("span","",gnick(reveal.owner)+" 报 "+reveal.claim+" · "+(reveal.bluff?"说谎被揭穿":"真牌")),
                     node("small","lt-penalty",gnick(reveal.drinker)+(reveal.bluff?"":" 质疑失手")+" · 罚一杯"));
    } else {
      exhibit.append(node("span","lt-empty","◇"));
      exhibit.setAttribute("aria-label","桌面待出牌");
    }
    middle.append(exhibit,caption);
    center.append(play,middle,challenge);
    felt.append(seats,center);
    const rack = node("div","lt-rack");
    const chooser = node("div","lt-chips");
    const handRow = node("div","lt-hand");
    handRow.setAttribute("role","group");
    handRow.setAttribute("aria-label","你的手牌");
    chooser.setAttribute("role","group");
    chooser.setAttribute("aria-label","选择报数，可虚报");
    const hint = node("div","lt-hint", s.done ? "最后留在桌上的玩家获胜" :
      !seated ? "观战席" : !s.alive.includes(me) ? "已出局" : "");
    const refresh = () => {
      handRow.querySelectorAll("button").forEach((b,i)=>b.setAttribute("aria-pressed",String(i===draft.index)));
      chooser.hidden = !active || draft.index===null;
      chooser.querySelectorAll("button").forEach((b,i)=>b.setAttribute("aria-pressed",String(i===draft.claim)));
      play.disabled = !active || draft.index===null || draft.claim===null || draft.busy;
      challenge.disabled = !canChallenge || draft.busy;
      report.textContent = draft.claim===null ? "" : "报 "+draft.claim;
      play.setAttribute("aria-label", draft.claim===null ? "扣下选中的手牌并报数" :
        "扣下选中的手牌，报数 "+draft.claim);
    };
    async function send(action) {
      if (draft.busy || !active || (action.op==="play" && (draft.index===null || draft.claim===null))) return;
      draft.busy = true; refresh();
      try {
        const result = await gameAPI("action",{room_id:room.room_id,action});
        // Ordinary game actions acknowledge transport over HTTP and settle via SSE.
        // Resync a still-pending draft once if the public update did not arrive.
        if (result.ok && drafts.get(box)===draft && box.isConnected) {
          await new Promise(resolve=>setTimeout(resolve,650));
          if (drafts.get(box)===draft && box.isConnected && state.groom===room.room_id) {
            await gameAPI("sync",{room_id:room.room_id},true);
          }
        }
      } catch (_) { showStatus("传送失败，请重试"); }
      draft.busy = false;
      if (table.isConnected) refresh();
      else if (box.isConnected && drafts.get(box)===draft && state.groom===room.room_id && state.gst?.room?.status==="playing") render(box,state.gst);
    }
    hand.forEach((v,i)=>{
      const b = prop("lt-card","挑选第 "+(i+1)+" 张手牌，点数 "+v, active ? ()=>{
        if (draft.busy) return;
        draft.index = draft.index===i ? null : i;
        draft.claim = null;
        refresh();
      } : null);
      b.dataset.ltFocus = "card-"+i; face(b,v); handRow.append(b);
    });
    if (active && hand.length) {
      for (let i=0;i<=9;i++) {
        const chip = prop("lt-chip","报数 "+i,()=>{
          if (!draft.busy) {draft.claim=i;refresh();}
        });
        chip.textContent=i; chip.dataset.ltFocus="chip-"+i; chooser.append(chip);
      }
    }
    play.dataset.ltFocus="drop"; challenge.dataset.ltFocus="challenge";
    if (hint.textContent) rack.append(hint);
    rack.append(handRow,chooser);
    felt.append(rack);
    table.append(title,felt); refresh(); box.replaceChildren(table);
    if (focus) Array.from(table.querySelectorAll("[data-lt-focus]"))
      .find(el=>el.dataset.ltFocus===focus && !el.disabled)?.focus({preventScroll:true});
  }
  return {render};
})();
"""

WEB_CSS = r"""
#gpanel .card:has(.lt-table){width:min(900px,96vw);max-height:94dvh}
#gmain:has(.lt-table){max-height:calc(94dvh - 90px);min-height:0}
#gpanel:has(.lt-table) #glog{display:none}
.lt-table{--paper:#fff0cf;--ink:#252b23;--foil:#e2be78;--face:#fcf1d2;--deck:#355347;--pic:url('/game-art/liar-still.webp');
 display:grid;grid-template-columns:minmax(138px,26%) 1fr;color:var(--paper);background:#30251d;border:6px solid #48372b;border-radius:9px;overflow:hidden;font:500 14px/1.35 system-ui,sans-serif}
.lt-table *{box-sizing:border-box}
.lt-sign{position:relative;isolation:isolate;min-height:310px;background:#30291e;overflow:hidden}
.lt-art{position:absolute;inset:0;background:var(--pic) center center/cover no-repeat;z-index:-1}
.lt-lettering{position:absolute;inset:auto 0 0;padding:38px 14px 17px;background:linear-gradient(transparent,#171c16f2)}
.lt-lettering h2{font:700 clamp(22px,3.1vw,35px)/1.2 Georgia,"Songti SC",serif;letter-spacing:.08em;color:#fff1d0;margin:0 0 6px}
.lt-cue{font-weight:700;color:#ffdc94;overflow-wrap:anywhere}
.lt-felt{min-width:0;display:flex;flex-direction:column;gap:13px;justify-content:space-between;padding:16px;background:radial-gradient(ellipse at 47% 40%,#346153cc,transparent 72%),repeating-linear-gradient(36deg,#fff1 0 1px,transparent 1px 3px),#244639;box-shadow:inset 0 0 25px #142b2399}
.lt-seats{display:flex;flex-wrap:wrap;justify-content:center;gap:5px}
.lt-seat{max-width:100%;display:flex;align-items:center;gap:7px;padding:4px 9px;color:#eee4ce;background:#263c31;border:1px solid #abc4ab60;border-radius:6px;font-size:12px}
.lt-seat b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:13ch}
.lt-current{border-color:#e6c47c;box-shadow:inset 3px 0 var(--foil)}
.lt-out{text-decoration:line-through;opacity:.75}
.lt-tally{display:inline-flex;align-items:center;gap:4px;font-variant-numeric:tabular-nums}
.lt-tally:before{content:"";display:block;width:8px;height:9px;background:linear-gradient(transparent 30%,#cb9554 31%);border:1px solid #ecd6ac;border-radius:1px 1px 3px 3px}
.lt-count{color:#d2dacc}
.lt-center{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:8px;border:1px solid #d4bc8166;outline:1px solid #d4bc813b;outline-offset:-5px;padding:16px clamp(8px,2.5vw,24px);border-radius:46% 46% 25% 25% / 15% 15% 10% 10%;min-height:142px}
.lt-table button:focus-visible{outline:3px solid #ffe076;outline-offset:3px}
.lt-table button:disabled{cursor:default}
.lt-middle{text-align:center;min-width:0}
.lt-exhibit{height:77px;display:flex;align-items:center;justify-content:center}
.lt-caption,.lt-hint{font-size:13px;font-weight:700;text-align:center;overflow-wrap:anywhere}
.lt-empty{display:grid;place-items:center;width:43px;height:61px;border:1px dashed #c5b1859e;border-radius:5px;color:#d7c392}
#gmain .lt-drop,.lt-sealed{width:64px;height:83px;padding:2px;gap:1px;background:repeating-linear-gradient(45deg,#fff1 0 1px,transparent 1px 5px),var(--deck);border:3px solid #e8d7aa;border-radius:6px;outline:1px solid #3e3a28;box-shadow:inset 0 0 0 2px #756b47,inset 0 0 0 3px #d6c191,1px 3px #a89e82,2px 5px #544835;transform:rotate(-8deg);color:#fff0c6}
#gmain .lt-drop{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4px;transform:rotate(-5deg)}
.lt-table .lt-drop svg{width:100%;min-height:0;max-height:100%}
.lt-report{display:block;font:800 13px/1.15 system-ui,sans-serif;white-space:nowrap;color:#fff6ce}
.lt-report:empty{display:none}
#gmain .lt-drop:disabled,#gmain .lt-coaster:disabled{filter:saturate(.45) brightness(.78)}
#gmain .lt-drop:enabled,#gmain .lt-coaster:enabled{outline:2px solid #ffe29c;outline-offset:2px}
.lt-sealed{display:grid;place-items:center;width:43px;height:61px;font:27px Georgia,serif}
.lt-number,.lt-chip{display:grid;place-items:center;border-radius:50%;font-family:Georgia,serif}
.lt-number{width:36px;height:36px;margin:22px 0 0 -6px;z-index:1;color:#382813;background:#d2ab62;border:4px double #785522;font-size:22px}
#gmain .lt-coaster{display:grid;place-items:center;width:70px;height:70px;border:4px double #cbaa73;border-radius:50%;background:repeating-radial-gradient(ellipse at 28% 37%,#fff1 0 1px,transparent 1.5px 5px),#805c38;color:#fff1cf;box-shadow:0 4px #3e3325;padding:0}
.lt-coaster svg{width:100%;height:100%;overflow:visible}
.lt-rack{padding-top:9px;border-top:1px solid #dfc48b66;text-align:center}
.lt-hint{margin-bottom:9px;color:var(--paper)}
.lt-hand:not(:empty){padding-top:8px}
.lt-hand{display:flex;gap:clamp(4px,1vw,10px);justify-content:center}
#gmain .lt-card,.lt-shown{position:relative;display:grid;place-items:center;width:clamp(43px,6.2vw,70px);height:clamp(64px,8.2vw,96px);padding:0;background:linear-gradient(125deg,#fff9e9,var(--face) 65%,#dec8a1);color:var(--ink);border:1px solid #a29573;outline:1px solid #d0b88d;outline-offset:-5px;border-radius:5px;box-shadow:0 3px #a39372,0 5px 6px #171f19aa}
.lt-corner{position:absolute;top:4px;left:6px;font:700 11px/1 Georgia,serif}
.lt-rank{font:700 clamp(24px,3vw,38px)/1 Georgia,serif}
.lt-suit{position:absolute;right:6px;bottom:4px;font:12px/1 Georgia,serif;color:#926538}
#gmain .lt-card[aria-pressed=true]{transform:translateY(-6px);outline:3px solid #efb74d;outline-offset:-4px;box-shadow:0 5px #715427}
.lt-card[aria-pressed=true]:after{content:"";position:absolute;right:-3px;top:-4px;width:21px;height:23px;border-radius:3px 3px 6px 6px;background:#9e3925;border:2px solid #ffe7a2;box-shadow:0 2px 3px #35251099}
.lt-card[aria-pressed=true]:before{content:"";position:absolute;right:3px;top:1px;width:10px;height:5px;border:solid #fff8df;border-width:0 0 3px 3px;transform:rotate(-45deg);z-index:1}
.lt-shown{width:43px;height:62px;transform:rotate(5deg);animation:lt-flip .35s ease-out}
.lt-shown .lt-rank{font-size:27px}
.lt-penalty{display:block;font-size:12px;font-weight:600}
.lt-table .lt-rank{position:relative;isolation:isolate}
.lt-rank:before{content:"";position:absolute;z-index:-1;top:50%;left:50%;width:1.12em;height:1.12em;border:1px solid #a7874b55;transform:translate(-50%,-50%) rotate(45deg)}
.lt-table .lt-rank:after{content:"";position:absolute;inset:-.22em -.48em;border-block:1px solid #a7874b44;border-radius:50%;pointer-events:none}
#gmain .lt-chip:focus-visible,#gmain .lt-card:focus-visible,#gmain .lt-drop:focus-visible,#gmain .lt-coaster:focus-visible{outline:3px solid #3acfff;outline-offset:2px}
body:not([data-game-appearance=anime]) .lt-table{border-color:#523a2a;box-shadow:0 2px 0 #37251a}
body:not([data-game-appearance=anime]) .lt-rack{border:1px solid #694b30;padding:9px 4px 12px;border-radius:5px;background:repeating-linear-gradient(2deg,#3d271510 0 1px,transparent 2px 6px),linear-gradient(110deg,#4a362a,#6c503c 52%,#44372b);box-shadow:inset 0 1px #d9b37e77}
body[data-game-appearance=anime] .lt-rank:before{border-width:2px;border-color:#bd684e60;background:#fff3cc}
.lt-chips{display:flex;justify-content:center;flex-wrap:wrap;gap:4px;margin:14px auto 0;max-width:495px}
.lt-chips[hidden]{display:none}
#gmain .lt-chip{width:44px;height:44px;border-radius:50%;padding:0;border:4px double #815d2c;background:radial-gradient(at 35% 20%,#f6dc9e,#d1a759 70%);box-shadow:0 2px #70532e;color:#382815;font-size:23px}
#gmain .lt-chip[aria-pressed=true]{outline:2px solid #fff0ac;outline-offset:1px;background:#ffde7a}
body[data-game-appearance=anime] .lt-table{--pic:url('/game-art/liar-watch.webp');--paper:#fff2cb;--face:#fbdba0;--deck:#97443b;--ink:#28282c;border:4px solid #252429;border-radius:2px;box-shadow:3px 3px #a95537}
body[data-game-appearance=anime] .lt-table[data-reveal=bluff]{--pic:url('/game-art/liar-bluff.webp')}
body[data-game-appearance=anime] .lt-table[data-reveal=truth]{--pic:url('/game-art/liar-truth.webp')}
body[data-game-appearance=anime] .lt-art{background-position:center 24%}
body[data-game-appearance=anime] .lt-felt{background:radial-gradient(#173f4477 .9px,transparent 1.2px) 0 0/5px 5px,#71aba1;color:#20292b;box-shadow:inset 4px 0 #2c3030}
body[data-game-appearance=anime] .lt-center{background:repeating-conic-gradient(from 13deg at 50% 55%,#e5b874 0deg .8deg,transparent 1deg 18deg),#fae0a5;border:3px solid #262828;outline:0;border-radius:2px;box-shadow:3px 4px #25464a}
body[data-game-appearance=anime] .lt-seat{background:#243c40;border:2px solid #25282a;color:#ffefc8;border-radius:2px}
body[data-game-appearance=anime] .lt-current{box-shadow:inset 4px 0 #ffd474}
body[data-game-appearance=anime] .lt-rack{border-top:2px solid #284543}
body[data-game-appearance=anime] .lt-hint{color:#172d2f}
body[data-game-appearance=anime] .lt-empty{color:#8f622e;border-color:#9e773f}
body[data-game-appearance=anime] #gmain .lt-card,body[data-game-appearance=anime] .lt-shown{border:2px solid #222a2e;box-shadow:2px 3px #252b2d;background:linear-gradient(134deg,#fff1cb 68%,#efd398 69%);outline-color:#ba7656}
body[data-game-appearance=anime] .lt-rank{font-style:italic;color:#813d37}
body[data-game-appearance=anime] #gmain .lt-coaster{border-color:#2d3030;background:#aa493b;box-shadow:3px 4px #272d2c}
body[data-game-appearance=anime] .lt-number,
body[data-game-appearance=anime] #gmain .lt-chip{--bubble:#fff3cf;position:relative;border:2px solid #242328;border-radius:52% 46% 51% 42%;box-shadow:2px 2px #273132;background:var(--bubble);color:#251f20;font-style:italic;font-weight:800}
body[data-game-appearance=anime] .lt-number{margin:-17px 0 0 4px;width:44px;height:37px}
body[data-game-appearance=anime] :is(.lt-number,.lt-chip):after{content:"";position:absolute;bottom:-4px;left:6px;width:10px;height:10px;transform:skew(-28deg) rotate(-12deg);border:solid #242328;border-width:0 0 2px 2px;background:var(--bubble)}
body[data-game-appearance=anime] #gmain .lt-chip[aria-pressed=true]{--bubble:#ffd260;transform:translateY(-3px);box-shadow:2px 4px #8d392e;outline-color:#ffe3a1}
body[data-game-appearance=anime] .lt-chips{row-gap:10px;margin-bottom:7px}
body[data-game-appearance=anime] .lt-card[aria-pressed=true]:after{background:#bd402d;box-shadow:2px 2px #252328}
@keyframes lt-flip{from{transform:perspective(280px) rotateY(80deg)}}
@media (max-width:600px){
 .lt-table{grid-template-columns:1fr;border-width:4px}
 .lt-sign{min-height:76px;background:#2d3125}
 .lt-art{inset:0 auto 0 0;width:37%;background-position:center 61%}
 .lt-lettering{inset:0 0 0 35%;padding:9px 14px;display:grid;align-content:center;background:#302e25}
 body[data-game-appearance=anime] .lt-lettering{background:#3b3030;border-left:4px solid #252426}
 body[data-game-appearance=anime] .lt-art{background-position:center 20%}
 .lt-lettering h2{font-size:23px;margin-bottom:3px}
 .lt-cue{font-size:12px}
 .lt-felt{padding:10px 8px;gap:9px}
 .lt-center{min-height:115px;padding:8px 10px;gap:4px}
 #gmain .lt-drop{width:49px;height:68px}
 #gmain .lt-coaster{width:57px;height:57px}
 .lt-exhibit{height:65px}
 .lt-caption,.lt-hint{font-size:12px}
 .lt-chips{display:grid;grid-template-columns:repeat(5,44px);gap:5px}
 .lt-chips[hidden]{display:none}
 .lt-hand{gap:6px}
}
@media(prefers-reduced-motion:reduce){.lt-shown{animation:none}.lt-table button{transition:none}}
"""
