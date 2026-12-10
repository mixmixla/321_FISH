"""Production matchpairs renderer and responsive tabletop styling."""
from boardgames.cards_pending_web import CARDS_PENDING_JS

WEB_CSS = r"""
body.hasBgArt #gpanel:has(.mp-table) > .card, #gpanel:has(.mp-table) > .card {width:min(960px,96vw); padding:10px}
#gpanel:has(.mp-table) > .card.full {width:min(1200px,98vw);height:auto}
#gpanel:has(.mp-table) #gmain {max-height:calc(91dvh - 60px);min-height:0;overflow:auto}
#gpanel:has(.mp-table) #glog,#gpanel:has(.mp-table) #gmain > .gsec {display:none}
.mp-table {--ink:#2e342e;--paper:#f4ecda;--accent:#97462e;--trim:#baa47e;--felt:#1b5146;--gold:#eddaae;
  box-sizing:border-box;color:var(--ink);background:var(--paper);border:1px solid var(--trim);border-radius:12px;overflow:hidden;
  font:14px/1.4 "Microsoft YaHei UI",system-ui,sans-serif}
.mp-table * {box-sizing:border-box}
.mp-title {position:relative;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:18px 24px;
  background:repeating-linear-gradient(2deg,#ffffff06 0 2px,transparent 3px 8px),linear-gradient(105deg,#493326,#6d4935);color:#fff2d3;border-bottom:3px double #be9663}
.mp-title h3 {margin:0;font:700 clamp(24px,3vw,36px)/1.25 Georgia,"Noto Serif CJK SC",serif;letter-spacing:.1em}
.mp-status {display:inline-block;padding:4px 10px;border:1px solid #cda779;border-radius:20px;font-size:13px}
.mp-seats {display:grid;grid-template-columns:repeat(var(--mp-seats),minmax(0,1fr));gap:8px;padding:12px 18px}
.mp-seat {min-width:0;display:flex;align-items:center;gap:8px;padding:5px 8px;border-bottom:2px solid var(--trim)}
.mp-seat.current {border-color:var(--accent);background:#ffffff73}
.mp-medal {font:italic 23px Georgia,serif;color:var(--accent)}
.mp-seat-info {min-width:0}
.mp-seat-name,.mp-seat-detail {display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mp-seat-name {font-size:13px;font-weight:700}
.mp-seat-detail {font-size:11px}
.mp-felt {margin:0 14px;display:grid;grid-template-columns:minmax(0,1fr) minmax(112px,20%);align-items:center;gap:16px;
  padding:18px;border:4px double #c6ad79;border-radius:13px;color:#fff7df;
  background:repeating-linear-gradient(30deg,#fff1 0 .5px,transparent .6px 4px),radial-gradient(ellipse at 40% 30%,var(--felt),#143a32);box-shadow:inset 0 2px 10px #0003}
.mp-label,.mp-note,.mp-feedback {margin:0}
.mp-label {font-size:14px;font-weight:700}
.mp-note,.mp-feedback,.mp-empty {font-size:12px}
.mp-draw {text-align:center;min-width:0}
.mp-note {color:var(--gold);min-height:16px}
.mp-card-row,.mp-pile {display:flex;align-items:center}
.mp-card-row {gap:6px;overflow-x:auto;min-width:0;padding:9px 4px;scrollbar-width:thin}
.mp-card-row:before,.mp-card-row:after {content:"";margin:auto}
.mp-table .mp-back,.mp-face {position:relative;display:block;flex:none;width:64px;height:87px;border-radius:6px}
#gpanel .mp-table .mp-back {padding:0;background:#763924;border:3px solid #f8e8bd;color:#ffe4a3;cursor:pointer;
  box-shadow:0 2px 3px #0006;transition:transform .14s}
#gpanel .mp-table .mp-back:disabled {opacity:1;cursor:default}
#gpanel .mp-back:not(:disabled):hover,#gpanel .mp-back:focus-visible,#gpanel .mp-back.mp-picked {transform:translateY(-4px);outline:2px solid #fff0ad;outline-offset:1px}
.mp-back-art {position:absolute;inset:2px;border:1px solid currentColor;display:grid;place-items:center;
  background:repeating-linear-gradient(45deg,transparent 0 4px,#ecc98045 4px 5px),repeating-linear-gradient(-45deg,transparent 0 4px,#ecc98045 4px 5px)}
.mp-back-center {display:grid;place-items:center;width:68%;aspect-ratio:3/4;border:3px double currentColor;border-radius:50%;background:#773c2b;font:26px Georgia,serif}
.mp-discard {text-align:center;border-left:1px solid #f3deb44d;padding:6px;min-width:0}
.mp-pile {justify-content:center;height:78px}
.mp-face {background:#fff9e9;color:#293537;border:1px solid #b09c7e;box-shadow:1px 2px 4px #0003}
.mp-face.red {color:#aa352c}
.mp-face-corner {position:absolute;left:5px;top:3px;display:grid;text-align:center;font:bold 17px/1 Georgia,serif}
.mp-face-corner small {font-size:10px}
.mp-face-suit {position:absolute;top:50%;left:50%;transform:translate(-50%,-42%);font:32px/1 Georgia,serif}
.mp-face:after {content:"";position:absolute;inset:4px;border-right:1px solid #bea4776b;border-bottom:1px solid #bea4776b;border-radius:3px}
.mp-pile .mp-face {width:39px;height:54px;transform:rotate(-8deg)}
.mp-pile .mp-face + .mp-face {margin-left:-7px;transform:rotate(8deg)}
.mp-pile .mp-face-suit {font-size:21px;top:57%}
.mp-pile .mp-face-corner {font-size:13px}
.mp-stack {width:39px;height:54px;border:3px double #f1deae;border-radius:4px;background:#925437;box-shadow:2px 2px #cbbba2,4px 4px #796652;transform:rotate(-8deg)}
.mp-hand {margin:12px 18px 0;padding:0 0 4px}
.mp-hand .mp-label {color:var(--ink);border-bottom:1px solid var(--trim);padding-bottom:4px}
.mp-feedback {background:#e6dac0;text-align:center;padding:5px;color:var(--ink)}
.mp-feedback:empty {display:none}
.mp-pile.arrived .mp-face,.mp-hand .arrived {animation:mp-deal .38s ease-out}
@keyframes mp-deal {from {opacity:.3;translate:-15px -8px}}
.mp-noir {--paper:#f1e7cf;--ink:#24233d;--accent:#a9303c;--trim:#b3a69f;--gold:#ffe29b;--felt:#393459;border:2px solid #24233d;border-radius:4px}
.mp-noir .mp-title {height:126px;padding:14px 22px;flex-direction:column;align-items:flex-end;justify-content:center;gap:5px;
  background:linear-gradient(90deg,transparent 215px,#19182d 515px),url('/game-art/matchpairs-rooftops.webp') left 69%/auto 210% no-repeat,#19182d;border-bottom:4px solid #222035}
.mp-noir .mp-title h3 {font-weight:900;font-style:italic;letter-spacing:.025em;text-shadow:2px 2px #8e2639}
.mp-noir .mp-status {border:0;border-radius:0;background:#ffda82;color:#24233d;transform:rotate(-2deg);font-weight:800}
.mp-noir .mp-medal {color:#a72832}
.mp-noir .mp-felt {border:2px solid #292438;border-radius:2px;background:radial-gradient(#b097b22e 1px,transparent 1.5px) 0 0/5px 5px,#393450;box-shadow:3px 3px #ba9ca5}
#gpanel .mp-noir .mp-back {border:2px solid #211e36;background:#e8c099;border-radius:3px;box-shadow:2px 3px #201e33}
.mp-noir .mp-back-art {border:1px solid #252036;background:repeating-linear-gradient(154deg,#e5bb89 0 12px,#f4dbae 13px 23px);color:#27223c}
.mp-noir .mp-back-center {position:relative;display:block;width:88%;aspect-ratio:1.3;border:0;border-radius:0;background:#28243c;clip-path:polygon(0 0,30% 18%,52% 22%,74% 18%,100% 0,95% 60%,69% 96%,50% 74%,29% 96%,5% 60%)}
.mp-noir .mp-back-center span {display:none}
.mp-noir .mp-back-center:before,.mp-noir .mp-back-center:after {content:"";position:absolute;top:42%;left:14%;width:27%;height:17%;background:#ffdf82;transform:skewY(16deg);border-radius:0 70%}
.mp-noir .mp-back-center:after {left:60%;transform:scaleX(-1) skewY(16deg)}
.mp-noir .mp-face {border:2px solid #352c42;border-radius:3px;box-shadow:2px 2px #a89591}
.mp-noir .mp-face:after {inset:auto 1px 1px auto;width:12px;height:12px;background:linear-gradient(135deg,transparent 48%,currentColor 50%);border:0}
.mp-noir .mp-stack {background:repeating-linear-gradient(154deg,#e5bb89 0 8px,#f4dbae 9px 15px);border:3px double #352c42;box-shadow:2px 2px #ebe2cd,4px 4px #252036}
.mp-noir .mp-discard .mp-label {display:inline-block;color:#31233e;background:#f9ce88;transform:rotate(-3deg);padding:1px 7px}
.mp-noir .mp-feedback {background:#302a41;color:#ffdf99}
.mp-noir .mp-pile.arrived .mp-face {animation:mp-catch .42s ease-out}
@keyframes mp-catch {from {opacity:0;translate:-24px -12px;rotate:-22deg} 75% {scale:1.13}}
@media(max-width:560px) {
  body.hasBgArt #gpanel:has(.mp-table) > .card,#gpanel:has(.mp-table) > .card {width:98vw;padding:5px}
  .mp-title {padding:10px 12px}.mp-noir .mp-title {height:93px;padding:8px 10px;background:linear-gradient(90deg,transparent 90px,#19182d 265px),url('/game-art/matchpairs-rooftops.webp') left 78%/auto 150% no-repeat,#19182d}
  .mp-noir .mp-title h3 {font-size:22px}
  .mp-seats {padding:6px;gap:3px}.mp-seat {padding:3px;display:block}.mp-medal {display:none}
  .mp-seat-name,.mp-seat-detail {font-size:10px}
  .mp-felt {margin:0 5px;grid-template-columns:minmax(0,1fr);gap:0;padding:8px}
  .mp-table .mp-back,.mp-face {width:46px;height:65px}.mp-face-suit {font-size:24px;top:55%}
  .mp-card-row {gap:4px}.mp-discard {display:flex;align-items:center;justify-content:center;gap:10px;border-left:0;border-top:1px solid #fff4;padding:6px 0 0}
  .mp-pile {height:48px}.mp-pile .mp-face,.mp-stack {width:31px;height:43px}
  .mp-hand {margin:8px 8px 0}.mp-note {font-size:11px}
}
@media(prefers-reduced-motion:reduce) {
  #gpanel .mp-table .mp-back {transition:none}
  .mp-table .mp-pile.arrived .mp-face,.mp-hand .arrived {animation:none}
}
"""

WEB_JS = CARDS_PENDING_JS + r"""
  const envelope = state.gst;
  const room = envelope && envelope.room;
  const uid = state.uid;
  const token = state.token;
  const roomId = state.groom;
  const round = room && room.round;
  const roundKey = s.round_key;
  const seq = s.seq;
  const privateFrame = state.gpriv;
  const target = s.draw_from_uid;
  const make = (tag, className, label) => {
    const element = document.createElement(tag);
    element.className = className;
    if (label != null) element.textContent = label;
    return element;
  };
  const noir = gameAppearance() === 'anime';
  const root = make('section', noir ? 'mp-table mp-noir' : 'mp-table');
  root.dataset.game = 'matchpairs';
  box.append(root);
  if (!room || room.game !== 'matchpairs' || room.room_id !== roomId || envelope.state !== s
      || !roundKey || !Number.isInteger(seq)) {
    root.append(make('p', 'mp-empty', '正在同步牌桌…'));
    return;
  }

  // Duplicate sync messages carry the same authoritative revision. Keep the
  // pending latch and selection through redraws and repeated copies of it.
  let table = state.matchpairsTable;
  if (!table || table.roomId !== roomId || table.round !== round
      || table.roundKey !== roundKey || table.uid !== uid) {
    table = state.matchpairsTable = {roomId, round, roundKey, uid, seq, frame:{}, selection:null, animatedPair:0, animatedHand:0};
  }
  if (seq < table.seq) {
    root.append(make('p', 'mp-empty', '正在同步牌桌…'));
    return;
  }
  if (seq > table.seq) {
    table.seq = seq;
    table.frame = {};
    table.selection = null;
  }
  const members = s.players || [];
  const member = () => members.includes(uid) && (room.players || []).includes(uid)
    && !(room.spectators || []).includes(uid);
  const matchingPrivate = member() && privateFrame && privateFrame.owner_uid === uid
    && privateFrame.round_key === roundKey && privateFrame.seq === seq
    && Array.isArray(privateFrame.hand);
  const hand = matchingPrivate ? privateFrame.hand : [];
  const safe = s.safe || [];
  const loser = s.loser_uid;
  const ended = room.status === 'ended' || loser != null;
  const count = Number((s.hand_size || {})[target]) || 0;
  const actionable = () => room.status === 'playing' && s.status === 'playing'
    && member() && matchingPrivate && s.loser_uid == null && s.turn_uid === uid
    && members.includes(target) && target !== uid && count > 0;
  const valid = () => actionable() && root.isConnected && state.token === token && state.uid === uid
    && state.groom === roomId && state.gst === envelope && envelope.room === room
    && room.room_id === roomId && room.round === round && room.game === 'matchpairs'
    && envelope.state === s && s.game === 'matchpairs' && s.seq === seq && s.round_key === roundKey
    && state.gpriv === privateFrame && s.draw_from_uid === target
    && state.matchpairsTable === table && table.seq === seq;
  const pending = cardPendingFor('matchpairs', {uid, roomId, round, publicFrame:table.frame, privateFrame:table.frame});
  const view = pending.attach(root, valid);
  const header = make('header', 'mp-title');
  const status = ended ? (loser != null ? gnick(loser) + ' 落单' : '本局结束')
    : !member() ? '观战中' : s.turn_uid === uid ? '轮到你' : '轮到 ' + gnick(s.turn_uid);
  header.append(make('h3', '', noir ? '被偷走的一张牌' : '抽牌配对'), make('b', 'mp-status', status));
  root.append(header);

  const seats = make('div', 'mp-seats');
  seats.style.setProperty('--mp-seats', Math.max(1, members.length));
  members.forEach((player, index) => {
    const isSafe = safe.includes(player);
    const current = !ended && player === s.turn_uid;
    const next = !ended && player === target;
    const seat = make('div', 'mp-seat' + (current ? ' current' : next ? ' target' : isSafe ? ' safe' : player === loser ? ' loser' : ''));
    const name = gnick(player);
    const detail = isSafe ? '安全' : ((s.hand_size || {})[player] || 0) + ' 张'
      + (current ? ' · 行动' : next ? ' · 下家' : '');
    seat.title = name + ' · ' + detail;
    const info = make('div', 'mp-seat-info');
    info.append(make('span','mp-seat-name', player === uid ? '你 · ' + name : name), make('span','mp-seat-detail',detail));
    seat.append(make('span','mp-medal',index+1), info);
    seats.append(seat);
  });
  root.append(seats);

  function face(label, extra = '') {
    if (typeof label !== 'string' || !/^(10|[2-9AJQK])[♠♥♦♣]$/.test(label)) return null;
    const suit = label.slice(-1);
    const card = make('div', 'mp-face' + ('♥♦'.includes(suit) ? ' red' : '') + extra);
    card.setAttribute('role','img');
    card.setAttribute('aria-label',label);
    const corner = make('span','mp-face-corner',label.slice(0,-1));
    corner.append(make('small','',suit + '\uFE0E'));
    card.append(corner,make('span','mp-face-suit',suit + '\uFE0E'));
    return card;
  }

  const felt = make('div','mp-felt');
  const draw = make('section','mp-draw');
  draw.append(make('h4','mp-label',target != null ? gnick(target) + ' 的手牌'
    : loser != null ? '最后一张牌' : '抽牌结束'));
  const pulling = noir ? '抽牌中，怪盗正在逃走…' : '正在抽牌…';
  const hint = make('p','mp-note',table.selection != null ? pulling
    : actionable() ? '点一张牌背抽取' : ended ? '' : member() && s.turn_uid === uid ? '等待手牌同步' : '等待行动');
  draw.append(hint);
  const fan = make('div','mp-card-row mp-fan');
  fan.setAttribute('aria-label','下家牌背');
  function send(index, button) {
    if (!button.isConnected || !valid() || pending.isPending() || index >= count) return;
    table.selection = index;
    button.classList.add('mp-picked');
    button.scrollIntoView({block:'nearest',inline:'nearest'});
    hint.textContent = pulling;
    pending.submit(() => {
      const failed = () => {
        if (state.matchpairsTable === table && table.seq === seq) {
          table.selection = null;
          const active = document.querySelector('#gmain .mp-table');
          if (active) {
            active.querySelector('.mp-picked')?.classList.remove('mp-picked');
            const activeHint = active.querySelector('.mp-draw .mp-note');
            if (activeHint) activeHint.textContent = '抽取失败，可重新选牌';
          }
        }
        return {ok:false};
      };
      return gameAPI('action',{room_id:roomId,action:{op:'draw',target,index,round_key:roundKey,seq}})
        .then(reply => {
          if (reply?.refresh && state.matchpairsTable === table && table.seq === seq
              && state.token === token && state.uid === uid && state.groom === roomId
              && state.gst?.room?.room_id === roomId && state.gst.room.round === round
              && state.gst.state?.round_key === roundKey) {
            gameAPI('sync',{room_id:roomId},true).catch(()=>{});
          }
          return reply && reply.ok === false ? failed() : reply;
        }, failed);
    });
  }
  function back(className = '') {
    const button = make('button','mp-back' + className);
    button.type = 'button';
    const art = make('span','mp-back-art');
    art.setAttribute('aria-hidden','true');
    const mark = make('span','mp-back-center');
    mark.append(make('span','','♧'));
    art.append(mark);
    button.append(art);
    return button;
  }
  for (let index=0; index<count && index<13; index++) {
    const button = back(table.selection === index ? ' mp-picked' : '');
    button.dataset.index = index;
    button.setAttribute('aria-label', '从 ' + gnick(target) + ' 抽第 ' + (index+1) + ' 张牌');
    view.watch(button, actionable());
    button.onclick = () => send(index, button);
    fan.append(button);
  }
  if (ended && loser != null && (s.hand_size || {})[loser] === 1) {
    const lastBack = back(' mp-last-back');
    lastBack.disabled = true;
    lastBack.setAttribute('aria-label','最后一张未配对的牌背');
    fan.append(lastBack);
  } else if (!count) {
    fan.append(make('p','mp-empty',ended ? '本局已结束' : '等待发牌'));
  }
  draw.append(fan);

  const discard = make('section','mp-discard');
  discard.append(make('h4','mp-label',noir ? '追回的牌对' : '弃对堆'));
  const pile = make('div','mp-pile');
  const pair = s.last_pair;
  if (pair && Array.isArray(pair.cards)) {
    if (pair.seq > table.animatedPair) {
      if (pair.seq === seq && s.last_draw && s.last_draw.paired) pile.classList.add('arrived');
      table.animatedPair = pair.seq;
    }
    for (const label of pair.cards) {
      const card = face(label);
      if (card) pile.append(card);
    }
  } else if (s.discarded_pairs > 0) {
    pile.append(make('span','mp-stack'));
  }
  discard.append(pile,make('p','mp-note',(s.discarded_pairs || 0) + ' 对'));
  felt.append(draw,discard);
  root.append(felt);

  const own = make('section','mp-hand');
  own.append(make('h4','mp-label',member() ? '我的手牌' : '玩家手牌未公开'));
  const row = make('div','mp-card-row mp-hand-row');
  const drawn = matchingPrivate ? privateFrame.drawn_card : null;
  const animateDraw = drawn && s.last_draw && s.last_draw.uid === uid && seq > table.animatedHand;
  hand.forEach(label => {
    const card = face(label, animateDraw && label === drawn ? ' arrived' : '');
    if (card) row.append(card);
  });
  if (animateDraw) table.animatedHand = seq;
  if (hand.length) own.append(row);
  else if (member()) own.append(make('p','mp-empty',safe.includes(uid) ? '手牌配完，已安全'
    : loser === uid ? '最后一张留在你手里' : ended ? '本局已结束' : '等待手牌'));
  root.append(own);
  const last = s.last_draw;
  const feedback = ended && loser != null ? gnick(loser) + ' 留下了最后一张牌'
    : last && last.paired && pair ? gnick(last.uid) + (noir ? ' 追回了一对 ' : ' 配成一对 ') + pair.cards[0].slice(0,-1)
    : drawn ? '你抽到了 ' + drawn : last ? gnick(last.uid) + ' 抽了一张牌' : '';
  const message = make('p','mp-feedback',feedback);
  message.setAttribute('role','status');
  root.append(message);
  view.refresh();
"""
