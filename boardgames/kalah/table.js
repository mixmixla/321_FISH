// A presentation of server snapshots. Only the server decides the result of a move.
(() => {
  const tables = new WeakMap();
  const node = (tag, cls, text) => {
    const e = document.createElement(tag);
    e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };

  function beans(count) {
    const pile = node("span", "kl-pile");
    pile.setAttribute("aria-hidden", "true");
    // A deterministic spiral keeps each polished seed in its bowl on a resize.
    for (let n = 0; n < count; n++) {
      const bean = node("i", "kl-bean");
      const angle = n * 2.39996 + 0.4;
      const radius = Math.sqrt((n + 0.4) / Math.max(6, count));
      bean.style.left = (50 + Math.cos(angle) * radius * 37) + "%";
      bean.style.top = (50 + Math.sin(angle) * radius * 32) + "%";
      bean.style.rotate = (n * 79 - 22) + "deg";
      pile.appendChild(bean);
    }
    return pile;
  }

  function roll(board, previous, s) {
    if (!previous || !s.last || previous.turn !== s.last[0] ||
        matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const [player, source, last] = s.last;
    const skippedStore = player === s.p0 ? 7 : 6;
    const path = [source];
    let position = source;
    for (let n = 0; n < previous.cells[source]; n++) {
      do { position = (position + 1) % 14; } while (position === skippedStore);
      path.push(position);
    }
    // A rejoin or a missed frame can start mid-game. Never invent a route.
    if (path.length < 2 || position !== last) return;
    const expected = [...previous.cells];
    expected[source] = 0;
    path.slice(1).forEach(i => expected[i]++);
    if (s.last[4]) {
      const opposite = 13 - last;
      expected[player === s.p0 ? 6 : 7] += expected[last] + expected[opposite];
      expected[last] = expected[opposite] = 0;
    }
    if (s.status === "ended") {
      for (let i = 0; i < 14; i++) {
        if (i === 6 || i === 7) continue;
        expected[i < 6 ? 6 : 7] += expected[i];
        expected[i] = 0;
      }
    }
    if (!expected.every((n,i) => n === s.cells[i])) return;
    const bounds = board.getBoundingClientRect();
    const frames = path.map((i, step) => {
      const bowl = board.querySelector('[data-cell="'+i+'"]');
      const r = bowl.getBoundingClientRect();
      return {left: (100 * (r.x + r.width/2 - bounds.x) / bounds.width) + "%",
              top: (100 * (r.y + r.height/2 - bounds.y) / bounds.height) + "%",
              transform: "translate(-50%,-50%) rotate("+step*120+"deg)"};
    });
    const seed = node("i", "kl-bean kl-rolling");
    seed.setAttribute("aria-hidden", "true");
    board.appendChild(seed);
    const beat = Math.min(155, 1100 / (path.length - 1));
    path.slice(1).forEach((i,k) => {
      const bowl = board.querySelector('[data-cell="'+i+'"] .kl-well');
      bowl.animate([{filter:"brightness(1.55)"},{filter:"brightness(1)"}],
                   {delay:(k+1)*beat,duration:240});
    });
    const effect = seed.animate(frames, {duration:beat*(path.length-1), fill:"both"});
    effect.onfinish = () => seed.remove();
  }

  GRENDER.kalah = function renderKalah(box, s) {
    const room = state.gst.room;
    const rid = room.room_id;
    const prior = tables.get(box);
    const key = JSON.stringify([rid,room.round,room.status,state.uid,s.p0,s.p1,s.turn,s.status,s.cells,s.last,s.winner_uid,
                                gnick(s.p0),gnick(s.p1)]);
    if (prior?.key === key) {
      prior.snapshot = s;
      box.appendChild(prior.root);
      return;
    }
    const root = node("section","kl-table");
    root.setAttribute("aria-label","非洲播棋");
    const view = {key, root, snapshot:s, rid, round:room.round};
    tables.set(box,view);
    const live = () => state.groom === rid && state.gst?.room?.room_id === rid &&
      state.gst.room.status === "playing" && state.gst.state === view.snapshot && tables.get(box) === view;
    const legal = (owner,i) => live() && view.snapshot.status === "playing" &&
      owner === state.uid && view.snapshot.turn === owner && view.snapshot.cells[i] > 0;
    const stage = node("div","kl-stage");
    const illustration = node("div","kl-festival");
    illustration.setAttribute("aria-hidden","true");
    const turnNote = node("div","kl-status");
    turnNote.setAttribute("role","status");
    const ended = s.status === "ended";
    turnNote.textContent = ended ? (s.winner_uid != null ? gnick(s.winner_uid)+" 获胜" : "平局") :
      (s.turn === state.uid ? "轮到你" : gnick(s.turn)+" 播子");
    if (!ended && s.last?.[3]) turnNote.append(" · 再走一次");
    if (s.last?.[4]) turnNote.append(" · 收 "+s.last[4]+" 子");
    const help = node("details","kl-help");
    const summary = node("summary","", "?");
    summary.setAttribute("aria-label","播棋玩法与对局记录");
    help.append(summary,node("p","","圈号是穴位，深底数字是子数。点亮的穴位可播子。逐穴各落一子，跳过对方仓。末子入己仓可再走，末子落己方空穴可收对穴的子。一侧穴尽即归仓，多子者胜。"));
    stage.append(illustration,turnNote,help);
    const seat = (uid,side) => {
      const row = node("div","kl-seat kl-"+side);
      row.classList.toggle("kl-current",!ended && s.turn===uid);
      row.append(node("i","kl-mark"),node("span","",gnick(uid)+(uid===state.uid?" · 你":"")));
      return row;
    };
    const board = node("div","kl-board");
    board.setAttribute("role","group");
    board.setAttribute("aria-label","播棋板");
    function bowl(i, isStore) {
      const side = i >= 7 ? "b":"a";
      const owner = side==="a" ? s.p0 : s.p1;
      const number = i < 6 ? i+1 : i-7;
      const count = s.cells[i];
      const item = node(isStore?"div":"button","kl-cell kl-"+side+(isStore?" kl-store":" kl-pit"));
      item.dataset.cell = String(i);
      item.style.gridArea = "c"+i;
      const name = (owner===state.uid?"己方":gnick(owner)) + (isStore?"仓":("第"+number+"号穴"))+"，"+count+" 子";
      item.setAttribute("aria-label", name);
      if (isStore) item.setAttribute("role","img");
      else {
        item.type="button";
        item.title=name;
        item.disabled=!legal(owner,i);
        item.onclick=async event => {
          if (!legal(owner,i) || view.sending) return;
          view.sending = true;
          view.keyboard = event.detail === 0;
          try {
            const result = await gameAPI("action",{room_id:rid,action:{hole:i+1}});
            if (!result.ok) view.sending = false;
          } catch {
            view.sending = false;
            showStatus("播子未送达，请重试");
          }
        };
      }
      const well = node("span","kl-well");
      well.append(beans(count),node("strong","kl-count",String(count)));
      const index = node("span","kl-index",isStore?"":String(number));
      if (isStore) index.appendChild(node("i","kl-mark"));
      item.append(well,index);
      if (s.last && i===s.last[2]) item.classList.add("kl-last");
      return item;
    }
    board.append(bowl(7,true));
    for(let i=13;i>=8;i--) board.append(bowl(i,false));
    for(let i=0;i<6;i++) board.append(bowl(i,false));
    board.append(bowl(6,true));
    root.append(stage,seat(s.p1,"b"),board,seat(s.p0,"a"));
    box.appendChild(root);
    if (prior?.keyboard && prior.rid === rid && prior.round === room.round && s.turn === state.uid) {
      board.querySelector("button:enabled")?.focus({preventScroll:true});
    }
    if (prior?.rid===rid && prior.round===room.round && prior.snapshot.last!==s.last &&
        !prior.snapshot.cells.every((n,i)=>n===s.cells[i])) roll(board,prior.snapshot,s);
  };
})();
