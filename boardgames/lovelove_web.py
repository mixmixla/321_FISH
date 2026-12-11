"""Love Letter's two web editions. Embedded inside CardTableWeb to reuse its ownership and art helpers."""

LOVE_JS = r"""
  const loveNames = ['', '护卫', '牧师', '男爵', '侍女', '王子', '国王', '伯爵夫人', '公主'];
  const loveEffects = ['', '猜中持牌，目标出局', '私下查看目标持牌', '比较持牌，低者出局', '保护至自己下回合',
    '目标弃牌重抽，可选自己', '与目标交换持牌', '与公主同持时必须弃出', '弃出公主，自己出局'];
  const addressed = new Set([1, 2, 3, 5, 6]);
  const privateFrames = new WeakMap();
  const openedDraws = new WeakSet();
  const postedHands = new WeakSet();
  function loveCard(value, label, button, anime, effect) {
    const card = node(button ? 'button' : 'article', 'ct-role');
    if (button) card.type = 'button';
    const name = loveNames[value];
    card.dataset.value = String(value);
    const file = anime ? 'lovelove-court.webp?v=anime-court-v1' : 'lovelove-exlibris.webp';
    const image = art(file, value - 1, 4, 2, name);
    image.appendChild(node('b', 'ct-role-value', String(value)));
    card.append(image, node('strong', 'ct-card-name', name));
    if (effect) card.appendChild(node('span', 'll-effect', loveEffects[value]));
    if (label) card.appendChild(node('span', 'ct-role-label', label));
    card.setAttribute('aria-label', [label, value + ' ' + name, loveEffects[value]].join(' · '));
    return card;
  }

  function lovelove(box, s) {
    const anime = typeof gameAppearance === 'function' && gameAppearance() === 'anime';
    const table = node('section', 'ct-love ll-table ' + (anime ? 'll-campus' : 'll-desk'));
    box.appendChild(table);
    const room = state.gst.room, me = state.uid, live = s.alive || [], dead = s.dead || [];
    const discards = Array.isArray(s.discard) && s.discard.length ? s.discard :
      Number.isInteger(s.table) ? [[null, s.table]] : [];
    const ended = s.status === 'ended' || room.status === 'ended';
    if (ended) box.inert = false; // The archive and rules remain readable at settlement.
    const mine = owned('lovelove', s), active = mine && live.includes(me) && !ended;
    const valid = value => Number.isInteger(value) && value > 0 && value < loveNames.length;
    // A public SSE update may arrive just before the replacement private hand.
    let pv = active ? state.gpriv : null;
    if (pv) {
      const binding = JSON.stringify([room.room_id, room.round, me, s.cur, discards.length, s.deck_left]);
      if (privateFrames.has(pv) && privateFrames.get(pv) !== binding) pv = null;
      else privateFrames.set(pv, binding);
    }
    const myTurn = active && canAct('lovelove', s, s.cur);
    const hero = node('header', 'll-hero');
    const imprint = node('div', 'll-imprint');
    imprint.append(node('small', '', '第 ' + (room.round || 1) + ' 局'),
      node('h2', '', anime ? '学园寄信部' : '蜡封信笺'),
      node('strong', 'll-turn', ended ? (s.winner_uid == null ? '同点胜出' : gnick(s.winner_uid) + ' 胜出')
        : (s.cur === me ? '你的回合' : gnick(s.cur) + ' 的回合')));
    hero.appendChild(imprint);
    table.appendChild(hero);

    const mail = node('div', 'll-mail');
    const seats = node('div', 'll-seats');
    seats.setAttribute('aria-label', '收信人');
    const seatNodes = new Map();
    const lastDiscard = new Map(discards);
    for (const uid of room.players || live.concat(dead)) {
      const out = dead.includes(uid), protectedNow = !ended && live.includes(uid) && uid !== s.cur && lastDiscard.get(uid) === 4;
      const mark = out ? '出局' : protectedNow ? '保护' : uid === me ? '自己' : '';
      const env = node('button', 'll-envelope');
      env.type = 'button'; env.disabled = true;
      env.dataset.uid = String(uid);
      env.dataset.status = out ? 'out' : protectedNow ? 'protected' : 'alive';
      env.classList.toggle('ll-current', !ended && uid === s.cur);
      env.append(node('b', '', gnick(uid)), node('small', '', mark));
      env.setAttribute('aria-label', '收信人 ' + gnick(uid) + ' · ' + mark);
      seats.appendChild(env); seatNodes.set(uid, env);
    }
    const stock = node('div', 'll-stock', String(s.deck_left || 0));
    stock.title = '剩余牌堆 ' + (s.deck_left || 0);
    stock.setAttribute('aria-label', stock.title);
    mail.append(stock, seats); table.appendChild(mail);

    const work = node('div', 'll-work'); table.appendChild(work);
    if (pv && valid(pv.hand)) {
      const section = node('section', 'ct-love-private');
      const hand = node('div', 'ct-love-hand'); section.appendChild(hand);
      work.appendChild(section);
      const values = [pv.hand];
      if (myTurn && valid(pv.drawn)) values.push(pv.drawn);
      const forced = values.includes(7) && values.includes(8);
      const controls = node('div', 'ct-love-controls');
      const targets = node('select', 'ct-love-target'), guess = node('select', 'ct-love-guess');
      // Native value models for selection. The actual inputs are envelopes and stamps.
      targets.hidden = guess.hidden = true;
      function option(select, value, label) {
        const opt = node('option', '', label); opt.value = value; select.appendChild(opt);
      }
      const guesses = node('div', 'ct-love-guess-grid'); guesses.hidden = true;
      const seal = node('button', 'ct-love-submit'); seal.type = 'button';
      const note = node('span', 'll-instruction'); note.setAttribute('aria-live', 'polite');
      let selected = null, sent = postedHands.has(pv);
      const current = () => !sent && !postedHands.has(pv) && table.isConnected !== false && canAct('lovelove', s, s.cur) && state.gpriv === pv;
      function action() {
        if (!current() || selected === null) return null;
        const play = values[selected], a = {op:'discard', play};
        if (forced && play !== 7) return null;
        if (addressed.has(play)) {
          const uid = Number(targets.value);
          if (!targets.value || !live.includes(uid) || (uid === me && play !== 5)) return null;
          a.target = uid;
        }
        if (play === 1) {
          if (!valid(Number(guess.value))) return null;
          a.val = Number(guess.value);
        }
        return a;
      }
      function paint() {
        const play = values[selected], a = action();
        const message = sent ? '正在投递' : selected === null ? (forced ? '须出伯爵夫人' : '点选手牌')
          : addressed.has(play) && !targets.value ? '先选目标' : play === 1 && !guess.value ? '再选猜值' : '盖印投递';
        seal.disabled = !a;
        seal.textContent = message;
        seal.setAttribute('aria-label', a ? '盖印投递 · ' + loveNames[play] + (a.target != null ? ' → ' + gnick(a.target) : '') : message);
        note.textContent = message;
        for (const [uid, env] of seatNodes) {
          const available = addressed.has(play) && live.includes(uid) && (uid !== me || play === 5);
          env.disabled = !available || sent;
          env.classList.toggle('ct-love-player', available);
          const picked = available && String(uid) === targets.value;
          env.classList.toggle('ll-picked', picked);
          env.setAttribute('aria-pressed', String(picked));
        }
        guesses.hidden = play !== 1;
        for (const stamp of guesses.children) {
          const picked = stamp.dataset.value === guess.value;
          stamp.classList.toggle('ll-picked', picked); stamp.setAttribute('aria-pressed', String(picked));
        }
        for (let i = 0; i < hand.children.length; i++) {
          hand.children[i].classList.toggle('ll-picked', selected === i);
          hand.children[i].setAttribute('aria-pressed', String(selected === i));
        }
      }
      values.forEach((v, i) => {
        const card = loveCard(v, i ? '新摸牌' : '持牌', myTurn, anime, true);
        const faceLabel = '新摸牌 · ' + v + ' ' + loveNames[v] + ' · ' + loveEffects[v];
        if (i && !forced && !openedDraws.has(pv)) {
          card.classList.add('ll-folded');
          card.setAttribute('aria-label', '翻开新摸牌');
        }
        hand.appendChild(card);
        if (!myTurn) return;
        card.disabled = forced && v !== 7;
        card.onclick = () => {
          if (!current() || card.disabled) return;
          if (i) {
            openedDraws.add(pv);
            card.classList.toggle('ll-folded', false);
            card.setAttribute('aria-label', faceLabel);
          }
          selected = i; targets.innerHTML = ''; option(targets, '', '');
          for (const uid of live) if (uid !== me || v === 5) option(targets, uid, gnick(uid));
          targets.value = ''; guess.value = ''; paint();
        };
      });
      if (myTurn) {
        option(guess, '', '');
        for (let v = 1; v < loveNames.length; v++) {
          option(guess, v, loveNames[v]);
          const stamp = loveCard(v, '猜 ' + v, true, anime, false);
          stamp.classList.add('ct-love-guess-card');
          stamp.onclick = () => { if (current()) { guess.value = String(v); paint(); } };
          guesses.appendChild(stamp);
        }
        for (const [uid, env] of seatNodes) {
          env.onclick = () => { if (current() && !env.disabled) { targets.value = String(uid); paint(); } };
        }
        targets.onchange = targets.oninput = guess.onchange = guess.oninput = paint;
        seal.onclick = () => {
          const a = action(); if (!a) return;
          sent = true; postedHands.add(pv); paint();
          const request = gameAPI('action', {room_id:room.room_id, action:a});
          const retry = () => {
            postedHands.delete(pv);
            if (seal.isConnected) { sent = false; paint(); }
            else if (state.gpriv === pv && canAct('lovelove', s, s.cur)) renderGamePanel();
          };
          if (request && typeof request.then === 'function') request.then(r => { if (r && r.ok === false) retry(); }, retry);
        };
        controls.append(guesses, targets, guess, seal, note); work.appendChild(controls); paint();
      }
      if (pv.peek && live.includes(pv.peek.target) && valid(pv.peek.value)) {
        const peek = node('details', 'ct-love-peek');
        peek.append(node('summary', '', '牧师私见'), loveCard(pv.peek.value, gnick(pv.peek.target) + ' · 当时查看', false, anime, false));
        section.appendChild(peek);
      }
    } else if (!ended) {
      work.appendChild(node('p', 'll-viewer', mine ? (dead.includes(me) ? '已出局' : '等待发牌') : '观战中'));
    }

    const foot = node('footer', 'll-foot');
    const archive = node('details', 'll-archive');
    const last = discards[discards.length - 1];
    const displayLast = !myTurn && last && valid(last[1]);
    if (displayLast) {
      const latest = loveCard(last[1], last[0] == null ? '桌面牌' : gnick(last[0]) + ' · 公开弃牌', false, anime, false);
      latest.classList.add('ll-latest');
      work.appendChild(latest);
    }
    const archived = displayLast ? discards.slice(0, -1) : discards;
    const summary = node('summary', '', (displayLast ? '此前弃牌' : '弃牌') + ' · ' + archived.length);
    if (last && !displayLast && valid(last[1])) summary.textContent += '　' + loveNames[last[1]] + ' ' + last[1];
    const history = node('div', 'ct-love-discards');
    for (const [uid, value] of archived) if (valid(value)) history.appendChild(loveCard(value, uid == null ? '桌面牌' : gnick(uid), false, anime, false));
    archive.append(summary, history);
    const help = node('details', 'll-help');
    const rules = node('div', 'll-rules');
    rules.appendChild(node('p', '', '点手牌、收信人或猜值邮票，再点蜡印出牌。侍女护体期间免疫指向效果。剩一人时胜，牌堆空时比较持牌点数。'));
    for (let v = 1; v < loveNames.length; v++) rules.appendChild(node('div', '', v + ' ' + loveNames[v] + ' · ' + loveEffects[v]));
    help.append(node('summary', '', '牌规'), rules);
    const log = node('details', 'll-log');
    log.appendChild(node('summary', '', '回合记录'));
    foot.append(archive, help, log); table.appendChild(foot);
  }
"""

LOVE_CSS = r"""
#gmain:has(.ll-table){max-height:calc(90dvh - 84px);min-height:0}
#gpanel .card:has(.ll-table){box-sizing:border-box;padding:12px;width:min(850px,96vw)}
#gpanel .card.full:has(.ll-table){width:98vw}
#gpanel .card:has(.ll-table) #glog{display:none}
#gpanel .card:has(.ll-log[open]) #glog{display:block}
#gpanel .ll-table{--ink:#3f3029;--paper:#f9eed5;--accent:#923929;--rim:#a68b60;--stage:#2e4841;
  position:relative;isolation:isolate;overflow:hidden;background:var(--stage);color:var(--ink);
  border:1px solid #795a37;border-radius:6px;box-shadow:inset 0 0 0 4px #fff1;font-family:Georgia,"Noto Serif CJK SC","Songti SC",serif}
#gpanel .ll-table *{box-sizing:border-box}
#gpanel .ll-table [hidden]{display:none!important}
#gpanel .ll-campus{--ink:#29294e;--paper:#fffbf4;--accent:#aa2756;--rim:#424363;--stage:#cfdfeb;
  background-image:radial-gradient(#748fa740 1px,transparent 1px);background-size:6px 6px;border:2px solid var(--ink);border-radius:2px}
#gpanel .ll-hero{position:relative;display:flex;align-items:center;justify-content:flex-end;min-height:170px;padding:14px 5%;
  background:#4c3421 url(/game-art/lovelove-desk.webp) center 47%/cover;border-bottom:3px double #b79a60}
#gpanel .ll-campus .ll-hero{background:#e3c2d2 url(/game-art/lovelove-campus.webp) center 44%/cover;border-bottom:4px solid var(--ink)}
#gpanel .ll-imprint{position:relative;min-width:124px;max-width:52%;padding:7px 15px;text-align:center;color:#ffead0;background:#312315ce;border:1px solid #e2c79899}
#gpanel .ll-imprint small{font-size:11px;letter-spacing:.18em}
#gpanel .ll-imprint h2{font-family:inherit;font-size:clamp(22px,3.4vw,36px);letter-spacing:.1em;line-height:1.15;margin:2px 0 5px;color:inherit}
#gpanel .ll-turn{display:block;font-size:13px;overflow-wrap:anywhere}
#gpanel .ll-campus .ll-imprint{font-family:system-ui,sans-serif;transform:rotate(-3deg);background:#fffdf5f2;color:var(--ink);
  border:2px solid var(--ink);box-shadow:4px 4px 0 #d789a2}
#gpanel .ll-campus .ll-imprint:after{content:'';position:absolute;bottom:-10px;left:10%;width:16px;height:16px;transform:skewY(-32deg);border-left:2px solid;border-bottom:2px solid;background:#fffcf5}
#gpanel .ll-mail{display:flex;align-items:center;gap:22px;padding:14px 6% 8px}
#gpanel .ll-seats{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px;min-width:0;flex:1}
#gpanel .ll-envelope,#gpanel .ll-stock{position:relative;background:linear-gradient(147deg,transparent 49%,#c0a681 50%,transparent 52%) left top/50% 75% no-repeat,
  linear-gradient(213deg,transparent 49%,#c0a681 50%,transparent 52%) right top/50% 75% no-repeat,#f1dfba;
  border:1px solid #af936b;box-shadow:1px 3px 3px #0005}
#gpanel .ll-table .ll-envelope{flex:1 1 68px;max-width:150px;min-width:0;min-height:47px;display:grid;align-content:end;
  justify-items:center;gap:0;padding:10px 5px 3px;border-radius:2px;color:var(--ink);font:inherit;line-height:1.15}
#gpanel .ll-envelope b{max-width:100%;white-space:nowrap;text-overflow:ellipsis;overflow:hidden;background:transparent;font-size:14px;line-height:18px}
#gpanel .ll-envelope small{font-size:11px;color:#4c3b28}#gpanel .ll-envelope.ll-current:before,#gpanel .ll-envelope.ll-picked:before{content:'◆';position:absolute;left:4px;top:0;color:var(--accent);font-size:14px}
#gpanel .ll-table .ll-envelope:disabled{opacity:1;cursor:default}
#gpanel .ll-table .ll-envelope:not(:disabled){outline:2px dashed #fbd49b;outline-offset:2px;cursor:pointer}
#gpanel .ll-table .ll-envelope.ll-picked{outline:3px solid #fbc16b;transform:translateY(-3px)}
#gpanel .ll-envelope[data-status="out"]{filter:grayscale(1);text-decoration:line-through}
#gpanel .ll-envelope[data-status="protected"]:after{content:'♜';position:absolute;right:2px;top:0;color:#106449}
#gpanel .ll-stock{display:grid;place-items:center;flex:0 0 40px;height:44px;transform:rotate(-7deg);color:var(--accent);font:bold 20px/1 Georgia,serif;
  border:3px double var(--rim);background:repeating-linear-gradient(45deg,#f1dfbd,#f1dfbd 2px,#e9d6ae 2px,#e9d6ae 3px);
  box-shadow:1px 2px #866f4c,2px 4px #e9d7b5,3px 5px #866f4c,4px 6px #d8c39b,5px 8px 4px #0006}
#gpanel .ll-stock:after{content:'牌堆';font:9px/1 system-ui;color:var(--ink)}
#gpanel .ll-campus .ll-envelope{background-color:#fff3f3;border:1.5px solid var(--ink);box-shadow:2px 2px 0 #535374}
#gpanel .ll-campus .ll-envelope:not(:disabled){outline-color:#8a2555}
#gpanel .ll-campus .ll-envelope.ll-picked{outline-color:#a92f60}
#gpanel .ll-campus .ll-envelope b{background:transparent}
#gpanel .ll-work{display:flex;justify-content:center;align-items:center;gap:clamp(16px,6vw,74px);padding:16px 5% 19px;min-height:110px}
#gpanel .ll-table .ct-love-hand{display:flex;justify-content:center;gap:13px;margin:0}
#gpanel .ll-table .ct-role{position:relative;display:flex;flex-direction:column;align-items:stretch;width:138px;flex:0 0 auto;min-width:0;
  padding:5px 5px 4px;color:var(--ink);background:var(--paper);border:1px solid #aa916e;border-radius:3px;
  box-shadow:0 3px 4px #0005;text-align:center;font:inherit;overflow:hidden}
#gpanel .ll-table .ct-love-hand .ct-role:first-child{transform:rotate(-2deg)}
#gpanel .ll-table .ct-love-hand .ct-role:nth-child(2){transform:rotate(2deg)}
#gpanel .ll-table .ct-love-hand .ct-role.ll-picked{transform:translateY(-6px);outline:3px solid #f2bd70}
#gpanel .ll-table button.ct-role:disabled{filter:grayscale(.8);opacity:.72}
#gpanel .ll-table .ct-art{position:relative;background-repeat:no-repeat;width:100%;aspect-ratio:3/4;border:1px solid #b79a6555}
#gpanel .ll-table .ct-role-value{position:absolute;top:2px;left:2px;background:#f9eed5;color:#643321;border:1px solid var(--rim);border-radius:1px;
  font:bold 17px/20px Georgia,serif;width:21px;height:22px;box-shadow:none}
#gpanel .ll-table .ct-card-name{display:block;padding:3px 0 1px;font:bold 17px/1.15 Georgia,"Noto Serif CJK SC",serif;letter-spacing:.07em;color:var(--ink)}
#gpanel .ll-effect{font:12px/1.5 system-ui;color:var(--ink)}
#gpanel .ll-table .ct-role-label{display:block;overflow-wrap:anywhere;font:10px/1.4 system-ui;padding:2px 0 0;color:#6e4e39}
#gpanel .ll-campus .ct-role{border:2px solid var(--ink);box-shadow:3px 3px 0 #585572;padding:3px;border-radius:2px}
#gpanel .ll-campus .ct-role-value{color:white;background:#a72d59;border:1px solid white;border-radius:50%}
#gpanel .ll-campus .ct-role-label{color:#743756}
#gpanel .ll-table .ct-love-controls{display:grid;justify-items:center;gap:6px;align-items:center;min-width:92px;margin:0}
#gpanel .ll-table .ct-love-submit{position:relative;display:grid;place-items:center;font:0/1 sans-serif;color:#ffe9c5;
  background:radial-gradient(ellipse at 30% 24%,#b96d4f,#863b2f 58%,#64281d);width:66px;height:66px;min-height:0;padding:0;margin:0;
  border:5px solid #924432;border-radius:47% 51% 45% 49%;box-shadow:inset 1px 1px 0 #edab7d,inset -2px -2px 1px #6b291e,2px 4px 3px #0005;cursor:pointer}
#gpanel .ll-table .ct-love-submit:before{content:'封';display:grid;place-items:center;width:40px;height:40px;border:1px solid #dfaa80;
  border-radius:50%;font:700 23px/1 Georgia,"Noto Serif CJK SC",serif;transform:rotate(-9deg);text-shadow:1px 1px #63251e}
#gpanel .ll-table .ct-love-submit:disabled{filter:saturate(.4);opacity:.76;cursor:default}
#gpanel .ll-campus .ct-love-submit{background:#c84c79;border-color:#a82d59;box-shadow:inset 1px 1px #fba9bf,2px 3px 0 var(--ink)}
#gpanel .ll-instruction,#gpanel .ll-viewer,#gpanel .ll-table .ct-love-peek{font:12px/1.4 system-ui;color:#fff4d9;text-align:center}
#gpanel .ll-campus .ll-instruction,#gpanel .ll-campus .ll-viewer,#gpanel .ll-campus .ct-love-peek{color:var(--ink)}
#gpanel .ll-table .ct-love-guess-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}
#gpanel .ll-table .ct-love-guess-card{width:44px;padding:1px;border:1px dashed var(--rim);box-shadow:none}
#gpanel .ll-table .ct-love-guess-card .ct-role-label{display:none}#gpanel .ll-table .ct-love-guess-card .ct-card-name{font-size:10px;letter-spacing:0}
#gpanel .ll-table .ct-love-guess-card .ct-role-value,#gpanel .ll-table .ct-love-discards .ct-role-value{width:14px;height:16px;font:12px/14px Georgia;left:0;top:0}
#gpanel .ll-table .ct-love-guess-card.ll-picked{outline:2px solid #e78c35}
#gpanel .ll-table .ll-latest{width:90px;transform:rotate(3deg)}
#gpanel .ll-table .ct-love-peek{margin:8px auto 0;max-width:140px}#gpanel .ll-table .ct-love-peek .ct-role{margin:4px auto}
#gpanel .ll-foot{display:flex;flex-wrap:wrap;align-items:start;gap:8px 16px;padding:7px 5%;border-top:1px solid var(--rim);background:#eadaaf;font:12px/1.65 system-ui}
#gpanel .ll-campus .ll-foot{background:#fff8ec;border-top:2px solid var(--ink)}
#gpanel .ll-foot details[open]{flex-basis:100%}#gpanel .ll-table summary{cursor:pointer;min-height:32px;align-content:center}
#gpanel .ll-table .ct-love-discards{display:flex;flex-wrap:wrap;gap:6px;padding:4px 0}
#gpanel .ll-table .ct-love-discards .ct-role{width:57px;padding:2px;box-shadow:1px 2px 2px #0004}
#gpanel .ll-table .ct-love-discards .ct-card-name{font-size:11px}#gpanel .ll-rules{max-width:420px;padding:6px 10px 12px}#gpanel .ll-rules p{margin:0 0 6px}
#gpanel .ll-table button:focus-visible,#gpanel .ll-table summary:focus-visible{outline:3px solid #1599cc!important;outline-offset:3px}
@media(max-width:560px){
  #gpanel .card:has(.ll-table){padding:8px}
  #gpanel .ll-hero{min-height:112px;padding:8px 4%;background-position:32% center}
  #gpanel .ll-campus .ll-hero{background-position:32% center}
  #gpanel .ll-imprint{padding:5px 9px;min-width:98px}
  #gpanel .ll-mail{padding:11px 10px 4px;gap:10px}
  #gpanel .ll-seats{gap:5px}#gpanel .ll-table .ll-envelope{flex-basis:65px}
  #gpanel .ll-stock{flex-basis:29px;height:37px;font-size:16px}
  #gpanel .ll-work{gap:11px;padding:13px 8px;flex-wrap:wrap}
  #gpanel .ll-table .ct-role{width:105px;padding:3px}
  #gpanel .ll-table .ct-love-hand{gap:7px}
  #gpanel .ll-table .ct-love-controls{min-width:62px}
  #gpanel .ll-table .ct-love-submit{width:53px;height:53px}
  #gpanel .ll-table .ct-love-submit:before{width:33px;height:33px;font-size:22px}
  #gpanel .ll-table .ct-love-controls:has(.ct-love-guess-grid:not([hidden])){display:flex;flex-wrap:wrap;justify-content:center;max-width:100%}
  #gpanel .ll-table .ct-love-guess-grid{grid-template-columns:repeat(4,42px)}
  #gpanel .ll-table .ct-love-guess-card{width:42px}
  #gpanel .ll-table .ct-role-label{font-size:9px}#gpanel .ll-effect{font-size:11px}
}

#gpanel .ll-desk{background:radial-gradient(ellipse at 45% 0%,#466257,#263e38 75%);box-shadow:inset 0 0 0 4px #ffffff12}
#gpanel .ll-table .ll-envelope{align-content:end;padding-top:15px;background-color:#f3e3c7}
#gpanel .ll-table .ll-envelope:after{content:'';position:absolute;top:5px;left:calc(50% - 4px);width:8px;height:8px;border-radius:47%;
  background:radial-gradient(circle at 30% 30%,#cb8873,#813c30);box-shadow:0 1px 1px #0005}
#gpanel .ll-table .ll-envelope[data-status="protected"]:after{content:'♜';background:#396646;color:white;font:10px/12px Georgia;width:13px;height:13px}
#gpanel .ll-table .ll-envelope[data-status="out"]:after{background:#8c8980}
#gpanel .ll-campus .ll-envelope{background-color:#fff1e6}#gpanel .ll-campus .ll-envelope:after{background:#ce6489}
#gpanel .ll-table .ct-love-hand .ll-folded>*{visibility:hidden}
#gpanel .ll-table .ct-love-hand .ll-folded{background:repeating-linear-gradient(45deg,#eee1c5,#eee1c5 3px,#e4d3ae 3px,#e4d3ae 4px)}
#gpanel .ll-table .ll-folded:before{content:'✦';position:absolute;inset:6px;display:grid;place-items:center;border:3px double var(--rim);color:var(--accent);font-size:32px}
#gpanel .ll-table .ll-folded:after{content:'新摸牌';position:absolute;bottom:15px;left:0;right:0;color:var(--ink);font:12px/1.4 system-ui}
#gpanel .ll-campus .ct-love-hand .ll-folded{background:repeating-linear-gradient(-45deg,#f4d6dd,#f4d6dd 4px,#fbeaf0 4px,#fbeaf0 8px)}
"""
