"""Illustrated Who Is the Spy tabletop on the production game panel."""

from boardgames.cards_pending_web import CARDS_PENDING_JS

WEB_JS = CARDS_PENDING_JS + r"""
const SpyWeb = (() => {
  const tables = new Map();
  const colors = ['#63ad9e', '#a88bd4', '#d6a55e', '#7fae82', '#79a6cb', '#cc8a9d'];
  const seatsPerPage = colors.length;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function button(className, text, label, click) {
    const node = element('button', className, text);
    node.type = 'button';
    if (label) node.setAttribute('aria-label', label);
    node.onclick = click;
    return node;
  }

  function validPrivate(frame, privateFrame) {
    const room = frame?.room;
    const publicFrame = frame?.state;
    const previous = state.gpriv;
    return Boolean(state.token && room?.game === 'spy' && room.room_id === state.groom
      && room.status === 'playing' && publicFrame?.status !== 'reveal'
      && room.players.includes(state.uid) && !room.spectators.includes(state.uid)
      && publicFrame?.alive.includes(state.uid) && privateFrame?.game === 'spy'
      && privateFrame.owner_uid === state.uid && privateFrame.round_key === publicFrame.round_key
      && Number.isInteger(privateFrame.revision) && privateFrame.revision <= publicFrame.revision
      && !(previous?.game === 'spy' && previous.round_key === privateFrame.round_key
        && previous.owner_uid === state.uid && previous.revision > privateFrame.revision)
      && ['civilian', 'spy'].includes(privateFrame.role) && typeof privateFrame.word === 'string');
  }

  function stalePublic(previous, next) {
    if (previous?.room?.game !== 'spy' || previous.room_id !== next.room_id) return false;
    if (previous.room.round !== next.room.round) return previous.room.round > next.room.round;
    if (previous.room.status === 'created' && next.room.status !== 'created') return true;
    if (previous.room.status === 'ended' && next.room.status === 'playing') return true;
    return previous.state?.round_key === next.state?.round_key
      && previous.state?.revision > next.state?.revision;
  }

  function ornament(className, text) {
    const mark = element('span', className, text);
    mark.setAttribute('aria-hidden', 'true');
    return mark;
  }

  function mount(main) {
    const root = element('section', 'spy-board');
    const stage = element('div', 'spy-stage');
    const seats = element('div', 'spy-seats');
    const paper = element('div', 'spy-paper');
    const copy = element('div', 'spy-paper-copy');
    const form = element('form', 'spy-compose');
    const input = element('input', 'spy-input');
    input.placeholder = '写下一句描述';
    input.setAttribute('aria-label', '描述你的词');
    input.maxLength = 200;
    input.autocomplete = 'off';
    const stamp = element('button', 'spy-seal', '发言');
    stamp.type = 'submit';
    stamp.setAttribute('aria-label', '发送描述');
    form.append(input, stamp);
    const feedback = element('div', 'spy-action-note');
    feedback.setAttribute('role', 'status');
    paper.append(copy, form, feedback);
    const rail = element('aside', 'spy-rail');
    const navigation = element('div', 'spy-seat-nav');
    stage.append(ornament('spy-dial'), paper, seats);
    root.append(stage, navigation, rail);
    main.replaceChildren(root);
    const view = {root, stage, seats, copy, form, input, stamp, feedback, rail, navigation, composing:false};
    input.addEventListener('compositionstart', () => { view.composing = true; });
    input.addEventListener('compositionend', () => { view.composing = false; });
    input.addEventListener('keydown', event => {
      if (event.key === 'Enter' && (event.isComposing || view.composing || event.keyCode === 229)) event.preventDefault();
    });
    return view;
  }

  // Clockwise pairs, with the case file in its own column even on narrow screens.
  function placeSeat(seat, index, total) {
    const left = Math.ceil(total / 2);
    const onLeft = index === 0 || index > total - left;
    const count = onLeft ? left : total - left;
    const row = onLeft ? (index === 0 ? 0 : total - index) : index - 1;
    const span = 6 / count;
    seat.style.gridColumn = onLeft ? '1' : '3';
    seat.style.gridRow = (1 + row * span) + ' / span ' + span;
  }

  function tableFor(room, publicFrame, uid, token) {
    const id = JSON.stringify([uid, room.room_id, room.round, publicFrame.round_key]);
    let table = tables.get(id);
    if (!table) {
      table = {page: 0, hidden: false, tab: 'clues', clue: null, view: null, token, revision: -1};
      if (tables.size >= 6) tables.delete(tables.keys().next().value);
      tables.set(id, table);
    }
    if (table.token !== token) {
      table.hidden = true;
      table.view = null;
      table.token = token;
    }
    return table;
  }

  function waiting(main, room) {
    const stage = element('section', 'spy-board spy-waiting');
    stage.append(ornament('spy-dial'));
    const paper = element('div', 'spy-paper');
    paper.append(element('h3', '', '等待入席'),
      element('p', '', room.players.length + ' 人入席 · 4 人即可开始'));
    const seated = element('div', 'spy-roll');
    room.players.forEach((person, index) => {
      const place = element('span', 'spy-place');
      place.append(ornament('spy-place-index', String(index + 1).padStart(2, '0')),
        element('span', '', gnick(person)));
      seated.append(place);
    });
    paper.append(seated);
    stage.append(paper);
    main.replaceChildren(stage);
  }

  function headerButton(envelope, op, label) {
    const room = envelope.room;
    const {token, uid, groom: roomId} = state;
    const round = room.round;
    const control = button('gbtn', label, null, () => {
      if (!control.isConnected || !token || state.token !== token || state.uid !== uid
          || state.groom !== roomId || state.gst !== envelope || envelope.room !== room
          || room.room_id !== roomId || room.round !== round || room.game !== 'spy') return;
      if (op === 'start' && (room.status !== 'created' || room.owner_uid !== uid)) return;
      if (!room.players.includes(uid) && !room.spectators.includes(uid)) return;
      gameAPI(op, {room_id:roomId}, op === 'leave').catch(() => showStatus('连接中断，请重试'));
    });
    return control;
  }

  function render(main, envelope) {
    const room = envelope.room;
    const uid = state.uid;
    const token = state.token;
    if (!token || room.room_id !== state.groom || envelope.room_id !== room.room_id
        || (!room.players.includes(uid) && !room.spectators.includes(uid))) {
      main.replaceChildren(element('p', 'spy-syncing', '正在同步牌桌…'));
      return;
    }
    let publicFrame = envelope.state;
    const live = room.status === 'playing';
    if (room.status === 'created') {
      const retained = [...tables.entries()].find(([id, table]) =>
        table.token === token && table.result
        && id === JSON.stringify([uid, room.room_id, room.round, table.result.round_key]));
      if (retained) publicFrame = retained[1].result;
      else {
        waiting(main, room);
        return;
      }
    }
    if (!publicFrame?.round_key) {
      main.replaceChildren(element('p', 'spy-syncing', '正在同步牌桌…'));
      return;
    }
    const table = tableFor(room, publicFrame, uid, token);
    const {status, revision, clue_round: clueRound, round_key: roundKey} = publicFrame;
    const roomId = room.room_id;
    const round = room.round;
    const privateFrame = state.gpriv;
    const hasWord = live && validPrivate(envelope, privateFrame);
    const present = publicFrame.players.includes(uid) && room.players.includes(uid)
      && !room.spectators.includes(uid);
    const alive = publicFrame.alive.includes(uid);
    const voted = publicFrame.voted.includes(uid);
    const ending = status === 'reveal' || !live;
    const speaking = !ending && status === 'describing' && publicFrame.speaker_uid === uid && present && alive;
    const choosing = !ending && status === 'voting' && present && alive && !voted;
    const phase = status + ':' + clueRound;
    if (revision > table.revision) {
      const invalidated = table.voted && !voted
        || table.slot?.target != null && !publicFrame.alive.includes(table.slot.target);
      if (!table.slot || table.phase !== phase || invalidated) {
        table.slot = {};
        table.clue = null;
      }
      table.phase = phase;
      table.revision = revision;
      table.voted = voted;
      if (status === 'reveal') table.result = publicFrame;
      if (publicFrame.last_ballot && table.ballotRound !== publicFrame.last_ballot.clue_round) {
        table.ballotRound = publicFrame.last_ballot.clue_round;
        table.tab = 'ballot';
      }
    }
    const slot = table.slot;
    if (!table.view?.root.isConnected || table.view.root.parentElement !== main) table.view = mount(main);
    const view = table.view;
    const paint = () => render(main, envelope);
    const focusKey = view.seats.contains(document.activeElement) ? document.activeElement.dataset.uid : null;
    const marker = element('div', 'spy-seat-layer');
    const validView = () => view.root.isConnected && marker.isConnected && state.token === token
      && state.uid === uid && state.groom === roomId && state.gst === envelope
      && envelope.room === room && room.room_id === roomId && room.round === round
      && room.game === 'spy' && envelope.state === publicFrame
      && publicFrame.round_key === roundKey && publicFrame.revision === revision
      && publicFrame.status === status && publicFrame.clue_round === clueRound && state.gpriv === privateFrame;
    const valid = () => validView() && room.status === 'playing' && hasWord
      && privateFrame.revision === revision && validPrivate(envelope, privateFrame);
    const pending = cardPendingFor('spy', {uid, roomId, round, publicFrame: slot, privateFrame: slot});
    const controls = pending.attach(marker, valid);
    const feedback = () => {
      if (slot.error && (speaking || choosing)) return slot.error;
      if (pending.isPending() && (speaking || choosing)) return slot.confirmed ? '已提交，等待牌桌同步' : '正在提交…';
      return '';
    };
    function send(action) {
      if (!valid() || pending.isPending()) return;
      if ('describe' in action && (publicFrame.speaker_uid !== uid || !speaking)) return;
      if ('vote' in action && (!choosing || publicFrame.voted.includes(uid)
          || action.vote === uid || !publicFrame.alive.includes(action.vote))) return;
      slot.error = '';
      slot.target = action.vote ?? null;
      slot.confirmed = false;
      view.feedback.textContent = '正在提交…';
      if (slot.target != null) {
        const seat = [...marker.children].find(node => Number(node.dataset.uid) === slot.target);
        seat?.querySelector('.spy-portrait')?.append(element('b', 'spy-mark spy-mark-pending', '待'));
      }
      pending.submit(() => {
        const sameRoom = () => state.token === token && state.uid === uid && state.groom === roomId
          && state.gst?.room?.room_id === roomId && state.gst.room.round === round
          && state.gst.state?.round_key === roundKey;
        function failed(message, refresh) {
          slot.target = null;
          slot.error = message;
          if (sameRoom() && table.slot === slot) {
            table.view.refreshFeedback();
            table.view.seats.querySelectorAll('.spy-mark-pending').forEach(mark => mark.remove());
            if (refresh) gameAPI('sync', {room_id:roomId}, true).catch(() => {});
          }
          return {ok:false};
        }
        return gameAPI('action', {room_id:roomId,
          action:{...action, spy_context:{round_key:roundKey, clue_round:clueRound}}}, true)
          .then(reply => {
            if (reply?.ok !== true) return failed(reply?.error || '提交失败，请重试', reply?.refresh);
            slot.confirmed = true;
            if (sameRoom() && table.slot === slot) table.view.refreshFeedback();
            return reply;
          }, () => failed('连接中断，请重试', true));
      });
    }

    const allSeats = publicFrame.seat_order;
    const pageCount = Math.ceil(allSeats.length / seatsPerPage);
    if (table.speaker !== publicFrame.speaker_uid) {
      const seat = allSeats.indexOf(publicFrame.speaker_uid);
      if (seat >= 0) table.page = Math.floor(seat / seatsPerPage);
      table.speaker = publicFrame.speaker_uid;
    }
    const start = table.page * seatsPerPage;
    const displayed = allSeats.slice(start, start + seatsPerPage);
    marker.dataset.seatCount = String(displayed.length);
    const votes = publicFrame.last_ballot?.counts || {};
    const tally = Boolean(publicFrame.last_ballot && (table.tab === 'ballot' || ending));
    displayed.forEach((player, index) => {
      const seatNumber = start + index;
      const currentSpeaker = !ending && publicFrame.speaker_uid === player;
      const out = !publicFrame.alive.includes(player);
      const left = !publicFrame.players.includes(player);
      const canVote = choosing && player !== uid && !out;
      const label = gnick(player);
      const detail = left ? '离席' : out ? '出局' : currentSpeaker ? '发言中'
        : publicFrame.voted.includes(player) && !ending ? '已投' : '';
      const ballotCount = tally && votes[player]
        ? (publicFrame.last_ballot.clue_round < clueRound ? '上轮' : '') + votes[player] + '票' : '';
      const seat = button('spy-seat', null, [label, player === uid ? '你' : '', detail, ballotCount,
        canVote ? '投票' : ''].filter(Boolean).join(' · '), () => {
        if (seat.isConnected && canVote) send({vote:player});
      });
      seat.classList.toggle('spy-speaking', currentSpeaker);
      seat.classList.toggle('spy-out', out);
      seat.dataset.uid = player;
      seat.title = seat.getAttribute('aria-label');
      seat.style.setProperty('--spy-seat-color', colors[seatNumber % seatsPerPage]);
      placeSeat(seat, index, displayed.length);
      const portrait = element('span', 'spy-portrait');
      portrait.append(ornament('spy-seat-number', String(seatNumber + 1).padStart(2, '0')));
      if (status === 'reveal' && publicFrame.spy_uid === player) portrait.append(element('b', 'spy-mark', '卧底'));
      else if (hasWord && privateFrame.revision === revision && voted && privateFrame.own_vote === player) {
        portrait.append(element('b', 'spy-mark', '票'));
      } else if (pending.isPending() && slot.target === player && choosing) {
        portrait.append(element('b', 'spy-mark spy-mark-pending', '待'));
      }
      const name = element('span', 'spy-seat-name', label);
      if (player === uid) name.append(element('small', '', '你'));
      seat.append(portrait, name);
      if (detail || ballotCount) {
        const caption = element('span', 'spy-seat-status');
        if (detail) caption.append(element('span', '', detail));
        if (ballotCount) caption.append(element('span', 'spy-seat-count', ballotCount));
        seat.append(caption);
      }
      marker.append(seat);
      controls.watch(seat, canVote && hasWord && privateFrame.revision === revision);
    });
    view.seats.replaceChildren(marker);
    if (focusKey) {
      const same = [...marker.children].find(seat => seat.dataset.uid === focusKey && !seat.disabled);
      same?.focus({preventScroll:true});
    }
    view.navigation.replaceChildren();
    if (pageCount > 1) {
      function turnPage(delta) {
        if (!marker.isConnected || state.token !== token || state.gst !== envelope || state.groom !== roomId) return;
        table.page = (table.page + delta + pageCount) % pageCount;
        paint();
      }
      view.navigation.append(button('spy-page-button', '‹', '上一页席位', () => turnPage(-1)),
        element('span', '', '席位 ' + (start + 1) + '–' + (start + displayed.length) + ' / ' + allSeats.length),
        button('spy-page-button', '›', '下一页席位', () => turnPage(1)));
    }

    view.copy.replaceChildren();
    const title = ending ? (status !== 'reveal' ? '对局中止' : publicFrame.winner_uid == null ? '平民胜' : '卧底胜')
      : status === 'voting' ? '票投给谁？' : speaking ? '轮到你发言' : gnick(publicFrame.speaker_uid) + ' 发言中';
    const roundLabel = '第 ' + clueRound + ' 轮';
    const paperLabel = status === 'reveal' ? '揭晓'
      : ending ? roundLabel : roundLabel + ' · ' + (status === 'voting' ? '投票' : '发言');
    view.copy.append(element('div', 'spy-paper-label', paperLabel),
      element('h3', 'spy-paper-title', title));
    if (status === 'reveal') {
      view.copy.append(element('p', 'spy-public-reveal', '卧底是 ' + gnick(publicFrame.spy_uid)));
      if (publicFrame.reveal_words) {
        const words = element('div', 'spy-reveal-words');
        for (const [role, label] of [['civilian','平民'], ['spy','卧底']]) {
          const word = element('div', 'spy-reveal-word');
          word.append(element('small','',label), element('strong','',publicFrame.reveal_words[role]));
          words.append(word);
        }
        view.copy.append(words);
      }
    } else if (ending) {
      const prefix = '🏁 本局结束：';
      const result = (envelope.events || []).findLast(line => typeof line === 'string' && line.startsWith(prefix));
      if (result) table.abortReason = result.slice(prefix.length).replace(/，对局中止$/, '');
      const minimum = state.gmeta.spy?.min ?? 4;
      const headcount = room.players.length < minimum
        ? '当前 ' + room.players.length + ' 人，至少需要 ' + minimum + ' 人' : '';
      const reason = [table.abortReason, headcount].filter(Boolean).join(' · ');
      if (reason) view.copy.append(element('p', 'spy-paper-detail', reason));
    } else if (status === 'voting') {
      const note = element('p', 'spy-paper-detail', voted ? '已投票，等待其他玩家'
        : choosing ? '点一位存活玩家投票' : '等待玩家投票');
      note.append(element('span', 'spy-vote-progress',
        publicFrame.voted.length + ' / ' + publicFrame.alive.length));
      view.copy.append(note);
    }
    const ballot = publicFrame.last_ballot;
    const statements = publicFrame.describes;
    if (ballot && (tally || ending)) {
      const result = ballot.tie ? '最高票平票 · 无人出局'
        : ballot.eliminated_uid == null ? '无人出局'
        : gnick(ballot.eliminated_uid) + ' · ' + ballot.counts[ballot.eliminated_uid] + ' 票出局';
      view.copy.append(element('p', 'spy-ballot-result', '第 ' + ballot.clue_round + ' 轮唱票 · ' + result));
    }
    if (!ending && !tally && statements.length) {
      const index = Math.min(table.clue ?? statements.length - 1, statements.length - 1);
      const clue = statements[index];
      const quote = element('div', 'spy-quote');
      quote.append(element('span', 'spy-quote-name', gnick(clue.uid)), element('span', 'spy-quote-text', clue.text));
      const pager = element('div', 'spy-clue-nav');
      const prev = button('spy-clue-button', '‹', '上一条发言', () => {if (marker.isConnected) {table.clue = index - 1; paint();}});
      const next = button('spy-clue-button', '›', '下一条发言', () => {if (marker.isConnected) {table.clue = index + 1; paint();}});
      prev.disabled = index === 0;
      next.disabled = index === statements.length - 1;
      pager.append(prev, element('span', '', (index + 1) + ' / ' + statements.length), next);
      view.copy.append(quote, pager);
    }
    if (!ending && ballot) {
      view.copy.append(button('spy-switch', tally ? '查看本轮发言' : '上轮唱票', null, () => {
        if (!marker.isConnected || state.gst !== envelope || state.token !== token || state.groom !== roomId) return;
        table.tab = tally ? 'clues' : 'ballot';
        paint();
      }));
    }
    if (view.formPhase !== phase || !speaking) {
      view.input.value = '';
      view.formPhase = phase;
      view.composing = false;
    }
    view.form.hidden = !speaking;
    view.form.onsubmit = event => {
      event.preventDefault();
      const value = view.input.value.trim();
      if (view.composing || !value || !speaking) return;
      if (Array.from(value).length > 100) {
        view.feedback.textContent = '描述最多 100 个字符';
        return;
      }
      send({describe:value});
    };
    controls.watch(view.stamp, speaking && hasWord && privateFrame.revision === revision);
    view.refreshFeedback = () => { view.feedback.textContent = feedback(); };
    view.refreshFeedback();
    view.rail.replaceChildren();
    if (hasWord) {
      const hand = button('spy-word-card', null, table.hidden ? '翻开私密词卡' : '遮住私密词卡', () => {
        if (!hand.isConnected || !validView() || !validPrivate(envelope, privateFrame)) return;
        table.hidden = !table.hidden;
        paint();
        view.rail.querySelector('button')?.focus({preventScroll:true});
      });
      // All three illustrations share a single sheet. A covered card has no role-specific class.
      const art = ornament('spy-word-art');
      art.classList.add(table.hidden ? 'spy-covered' : privateFrame.role === 'spy' ? 'spy-agent' : 'spy-witness');
      hand.append(art);
      const label = element('span', 'spy-hand-copy');
      label.append(element('small', '', table.hidden ? '词卡已遮住' : privateFrame.role === 'spy' ? '卧底 · 私密词' : '平民 · 私密词'),
        element('strong', '', table.hidden ? '翻开词卡' : privateFrame.word));
      if (!table.hidden) label.append(element('span', 'spy-hand-hide', '点卡遮住'));
      hand.append(label);
      view.rail.append(hand);
    } else {
      const text = ending ? '本局已结束' : present && !alive ? '你已出局'
        : !present ? '观战席' : '词卡同步中';
      view.rail.append(element('div', 'spy-no-word', text));
    }
    controls.refresh();
  }

  return {render, validPrivate, stalePublic, headerButton, reset: () => tables.clear()};
})();
"""

WEB_CSS = r"""
#gpanel.spy-room { background: #20151bbd; backdrop-filter: blur(2px); }
body.hasBgArt #gpanel.spy-room > .card,
#gpanel.spy-room > .card {
  width: min(1040px, 97vw); max-height: 96dvh; padding: 12px; gap: 8px;
  background: #231b22; background-image: none; color: #f4e6cf;
  border: 1px solid #8e6a4d; box-shadow: 0 18px 65px #150c13bd;
}
#gpanel.spy-room > .card.full { width: min(1180px, 98vw); height: auto; }
#gpanel.spy-room #ghead { color: #ead8ba; font-size: 13px; gap: 6px; }
#gpanel.spy-room #ghead > span:first-child { min-width: 0; }
#gpanel.spy-room #ghead .gbtn {
  color: #f2e1c3; background: #45313a; border-color: #795b50; flex: none; padding: 6px 9px;
}
#gpanel.spy-room #ghead .gbtn:hover { background: #604238; }
#gpanel.spy-room #glog { display: none; }
#gpanel.spy-room #gmain { min-height: 0; max-height: calc(96dvh - 64px); overflow-x: hidden; }
.spy-board {
  display: grid; grid-template-columns: minmax(0, 1fr) 180px;
  grid-template-areas: "stage rail" "navigation rail"; align-items: center; gap: 0 10px;
  padding: 6px; background: radial-gradient(ellipse at 45% 38%, #3d2a28, #241b21 78%);
  border: 1px solid #795b48; border-radius: 13px; color: #f4e7d0; min-width: 0;
  font: 14px/1.35 "Microsoft YaHei UI", sans-serif;
}
/* Each player has a separate cell around the central case file. Long clues
   scroll inside the file and never cover a voting target. */
.spy-stage {
  grid-area: stage; position: relative; isolation: isolate; min-width: 0;
  display:grid; grid-template-columns:23% minmax(0,1fr) 23%; grid-template-rows:repeat(6, minmax(0,1fr));
  height:clamp(490px,66dvh,650px); align-items:center; border-radius:9px;
  background:#251812; overflow:hidden;
}
body[data-game-appearance="plain"] .spy-stage::before {
  content:""; position:absolute; z-index:-1; top:0; height:100%; aspect-ratio:1; left:50%;
  transform:translateX(-50%); background:url("/game-art/spy-roundtable.webp") no-repeat center/cover;
  mask-image:linear-gradient(to right,transparent,#000 10% 90%,transparent);
}
.spy-dial { display:none; }
.spy-seats, .spy-seat-layer { display:contents; }
#gpanel .spy-seat {
  --spy-portrait-size:clamp(65px,7vw,92px);
  justify-self:center; position:relative;
  width:min(94%,132px); min-width:0; display:flex; flex-direction:column; align-items:center;
  gap:4px; padding:0; background:none; border:0; box-shadow:none; color:#fff0d7;
  text-align:center; font:inherit; touch-action:manipulation;
}
#gpanel .spy-seat:disabled { opacity: 1; }
#gpanel .spy-seat:enabled { cursor: pointer; }
/* Turned brass counters and an inset inked index for the public seat number. */
.spy-portrait {
  position:relative; width:var(--spy-portrait-size); max-width:96%; aspect-ratio:1;
  border-radius:50%; display:grid; place-items:center; color:#ffe4a4;
  background:repeating-conic-gradient(#3a210950 0 1deg,transparent 1deg 6deg),
    conic-gradient(#f1cc8c,#9a5927,#f2c572,#fff1bd,#9b642e,#e7b869,#f1cc8c);
  box-shadow:inset 0 0 0 2px #f9dda3,0 3px 0 #74472a,0 6px 10px #100909aa;
}
.spy-seat-number {
  display:grid; place-items:center; width:80%; aspect-ratio:1; border-radius:50%;
  font:700 calc(var(--spy-portrait-size)*.42)/1 Georgia,serif;
  background:linear-gradient(135deg,#395758,#0e2729); border:3px double #f3ca84;
  box-shadow:inset 0 3px 6px #0008; text-shadow:0 2px #0009;
}
.spy-speaking .spy-seat-number {background:linear-gradient(135deg,#b9483e,#681c28);}
.spy-out .spy-portrait { filter:grayscale(1); opacity:.67; }
.spy-seat:enabled .spy-portrait {outline:3px solid #ffd766;outline-offset:2px}
.spy-seat:enabled:hover .spy-portrait {outline-color:white;transform:translateY(-2px)}
.spy-seat:enabled .spy-portrait:not(:has(.spy-mark))::after {
  content:"投票"; position:absolute; right:-4px; bottom:-4px; color:#431625; background:#ffe588;
  padding:3px 5px; box-shadow:1px 2px 0 #3c1523; font:800 12px/1.15 sans-serif; border-radius:4px;
}
.spy-seat-name {
  display: block; max-width: 100%; padding: 3px 9px; border-radius: 5px;
  background: #2d2023ed; border: 1px solid var(--spy-seat-color); color: #fff0d7;
  font-weight: 700; line-height: 1.25; white-space: nowrap; text-overflow: ellipsis; overflow: hidden;
}
.spy-seat-name small { margin-left: 5px; color: #e4c792; }
.spy-seat-status {
  display: flex; align-items: center; gap: 4px; white-space: nowrap; padding: 2px 6px; border-radius: 6px;
  background: #322526; color: #f2d39b; font-size: 11px; font-weight: 700;
}
.spy-speaking .spy-seat-status { color: #301b20; background: #eed096; }
.spy-vote-progress { display: inline-block; margin-left: 7px; white-space: nowrap; font-size: .86em; }
.spy-mark {
  position: absolute; right: -7px; bottom: 0; min-width: 29px; min-height: 29px;
  display: grid; place-items: center; padding: 1px 3px; background: #823f4d; color: #ffe1a4;
  border: 3px double #e5aa86; border-radius: 50%; font-size: 11px; transform: rotate(-12deg);
}
.spy-mark-pending { background: #665444; }
.spy-paper {
  position:relative; grid-column:2; grid-row:1/-1; justify-self:center;
  width:min(99%,385px); max-height:94%; overflow:auto; box-sizing:border-box; padding:15px;
  background:repeating-linear-gradient(#a7783716 0 1px,transparent 1px 23px),linear-gradient(130deg,#fffae6,#f7e6c0);
  color: #32232c; border: 1px solid #bc9561; border-radius: 8px;
  box-shadow:inset 0 0 0 3px #e2cba2,1px 4px #cab68f,-2px 7px #82603c,0 10px 14px #180f19aa;
}
.spy-paper-label {
  color:#743f2a; font-weight:700; font-size:12px; padding-bottom:4px; border-bottom:1px solid #b99e77;
}
.spy-paper-label::after {
  content:""; float:right; width:18px; height:6px; margin-top:5px;
  border:2px solid #907d60; border-left:0; border-radius:0 6px 6px 0;
}
.spy-paper-title { color: #3b2634; font-size: clamp(17px, 2.1vw, 25px); margin: 3px 0 7px; line-height: 1.25; overflow-wrap: anywhere; }
.spy-paper-detail,.spy-public-reveal,.spy-ballot-result { margin: 5px 0; overflow-wrap: anywhere; }
.spy-ballot-result { font-size: 12px; font-weight: 700; color: #6e3341; }
.spy-quote {
  display: grid; grid-template-columns: 65px minmax(0, 1fr); gap: 6px; align-items: start;
  border-top: 1px solid #b89a6e; padding-top: 6px; margin-top: 8px;
}
.spy-quote-name { color: #634143; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.spy-quote-text { max-height: 58px; overflow: auto; overflow-wrap: anywhere; }
.spy-clue-nav { display: flex; align-items: center; justify-content: flex-end; gap: 7px; font-size: 11px; }
#gpanel .spy-clue-button, #gpanel .spy-switch {
  border: 0; background: none; color: #633645; box-shadow: none; min-height: 30px;
  padding: 3px 8px; font: inherit; cursor: pointer; text-decoration: underline;
}
#gpanel .spy-clue-button:disabled { color: #8e766b; cursor: default; }
.spy-compose { display: flex; align-items: center; gap: 8px; margin-top: 7px; }
.spy-compose[hidden] { display: none; }
#gpanel .spy-input {
  width: 100%; min-width: 0; min-height: 41px; padding: 7px 9px; font: inherit;
  color: #32232c; background: #fff4d9; border: 1px solid #a4825b; border-radius: 5px;
}
#gpanel .spy-seal {
  flex: 0 0 44px; width: 44px; height: 44px; padding: 0; border: 3px double #e6b788;
  color: #fff1c9; background: #824553; border-radius: 50%; box-shadow: 0 2px 3px #512c3f77;
  font-weight: 800; cursor: pointer;
}
#gpanel .spy-seal:disabled { background: #725d55; color: #eddfc1; cursor: default; }
.spy-action-note { min-height: 0; color: #703745; font-size: 12px; }
.spy-action-note:not(:empty) { margin-top: 6px; }
.spy-rail { grid-area: rail; min-width: 0; }
#gpanel .spy-word-card {
  display: flex; flex-direction: column; width: 100%; padding: 8px; gap: 8px; text-align: left;
  color: #f7e6c8; background: #3c2a37; border: 1px solid #bd9365; border-radius: 9px;
  box-shadow: inset 0 0 0 3px #59413f, 0 7px 18px #160e16a6; cursor: pointer;
}
/* Sealed envelope or an open case folder in the non-illustrated room. */
.spy-word-art {
  display:grid; place-items:center; position:relative; width:100%; aspect-ratio:1.28;
  border-radius:4px; border:1px solid #ab7b47;
  background:linear-gradient(153deg,#0000 48%,#81563380 49%,#f1d19b 50%) left/50% 100% no-repeat,
    linear-gradient(207deg,#0000 48%,#81563380 49%,#e6c590 50%) right/50% 100% no-repeat,
    linear-gradient(#ffe7be,#dbb077);
  box-shadow:inset 0 0 0 2px #ffebb64a,0 3px 3px #1b0d09a0;
}
.spy-word-art::before {
  content:"✧"; width:40%; aspect-ratio:1; border-radius:50%; background:radial-gradient(at 32% 27%,#db7260,#851f25 73%);
  display:grid; place-items:center; font:700 clamp(15px,2.5vw,34px)/1 Georgia,serif;
  color:#ffd397; text-shadow:1px 1px #6d1019;
  box-shadow:inset 0 0 0 2px #ba473d,inset 0 0 0 3px #711827,0 2px 3px #683026aa;
}
.spy-word-art:not(.spy-covered)::after {
  content:""; position:absolute; width:75%; height:53%; top:-12%; left:10%; transform:rotate(-7deg);
  background:repeating-linear-gradient(#ab784645 0 1px,transparent 1px 7px),#fff9d9;
  border:1px solid #be9462; box-shadow:0 3px 6px #44140a50;
}
.spy-word-art:not(.spy-covered)::before { position:relative; z-index:1; transform:translateY(37%) }
.spy-hand-copy { display: flex; flex-direction: column; gap: 3px; padding: 2px 4px; min-width: 0; }
.spy-hand-copy small, .spy-hand-hide { font-size: 12px; color: #e5c89f; }
.spy-hand-copy strong { font-size: 25px; line-height: 1.15; overflow-wrap: anywhere; }
.spy-no-word { color: #e5c89f; text-align: center; padding: 9px; }
.spy-seat-nav { grid-area: navigation; display: flex; justify-content: center; align-items: center; gap: 10px; color: #e4c699; }
.spy-seat-nav:empty { display: none; }
#gpanel .spy-page-button { min-width: 44px; min-height: 36px; border: 1px solid #9d7758; color: #ffe6ad; background: #4d343d; border-radius: 5px; cursor: pointer; }
.spy-reveal-words { display: flex; gap: 8px; margin: 8px 0; }
.spy-reveal-word { flex: 1; min-width: 0; padding: 4px 6px; border: 1px solid #b59772; border-radius: 4px; }
.spy-reveal-word > small, .spy-reveal-word > strong { display: block; overflow-wrap: anywhere; }
.spy-reveal-word > small { color: #6f4d4c; }
.spy-waiting {
  position:relative; display:flex; justify-content:center;
  min-height:300px; padding:25px 10px; isolation:isolate;
  background:#291c18 url("/game-art/spy-roundtable.webp") no-repeat center/cover;
}
.spy-waiting .spy-paper { max-height:none; text-align:center; }
.spy-waiting h3 { margin:0; }
.spy-waiting p { margin:6px 0; }
.spy-roll { display:flex; gap:5px; flex-wrap:wrap; justify-content:center; }
.spy-place { display:flex; align-items:center; gap:5px; min-width:0; font-weight:bold; }
.spy-place > span:last-child { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:9em; }
.spy-place-index {
  padding:6px; background:#163639; color:#ffe5a7; border:3px double #e0b679;
  border-radius:50%; font:700 14px/1 Georgia,serif;
}
.spy-syncing { color: #f0d6b1; padding: 16px; }
#gpanel .spy-board button:focus-visible, #gpanel .spy-input:focus-visible { outline: 3px solid #edb75d; outline-offset: 2px; }
@media (max-width: 780px) {
  body.hasBgArt #gpanel.spy-room > .card,
  #gpanel.spy-room > .card { width: 98vw; padding: 6px; gap: 5px; }
  #gpanel.spy-room #ghead { font-size: 12px; gap: 4px; }
  #gpanel.spy-room #ghead .gbtn { padding: 5px 6px; }
  .spy-board { grid-template-columns: minmax(0, 1fr); grid-template-areas: "stage" "navigation" "rail"; padding: 4px; gap: 5px; }
  .spy-stage { height:clamp(370px,103vw,480px); }
  #gpanel .spy-seat { --spy-portrait-size: 56px; width:min(94%,82px); gap: 2px; font-size: 12px; }
  .spy-portrait { border-width: 2px; }
  .spy-seat-name { padding: 3px 5px; }
  .spy-seat-status { font-size:10px; padding:2px 3px; gap:2px; flex-wrap:wrap; justify-content:center; }
  .spy-seat-count { font-size:10px; }
  .spy-paper { padding:9px; }
  .spy-paper-title { font-size: 16px; margin-bottom: 4px; }
  .spy-paper-label, .spy-ballot-result, .spy-quote { font-size:12px; }
  .spy-quote { display: block; }
  .spy-quote-name { display: block; }
  .spy-quote-text { display: block; max-height: 46px; }
  .spy-compose { gap: 5px; }
  #gpanel .spy-input { padding: 6px 4px; font-size: 16px; }
  #gpanel .spy-seal { flex-basis: 43px; width: 43px; }
  #gpanel .spy-word-card { flex-direction: row; align-items: center; padding: 5px; gap: 9px; }
  .spy-word-art { flex: 0 0 58px; width: 58px; }
  .spy-hand-copy { flex:1; display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; }
  .spy-hand-copy strong { font-size:22px; grid-column:1; }
  .spy-hand-hide {
    grid-column:2; grid-row:1/3; margin-left:4px; padding:7px 8px; border:1px solid currentColor;
    border-radius:5px; white-space:nowrap; font-weight:700;
  }
  .spy-waiting .spy-paper { width:min(88%,385px); }
}
@media (max-width: 370px) {
  #gpanel .spy-seat { --spy-portrait-size:48px; }
  .spy-paper { padding:7px; }
  #gpanel .spy-input { font-size:14px; }
}
/* Midnight mystery club. Portraits follow the public seating order alone. */
body[data-game-appearance="anime"] #gpanel.spy-room > .card {
  background:#201c35; border-color:#77749d; color:#f9f3fa;
}
body[data-game-appearance="anime"] #gpanel.spy-room #ghead { color:#f4efff; }
body[data-game-appearance="anime"] #gpanel.spy-room #ghead .gbtn,
body[data-game-appearance="anime"] #gpanel .spy-page-button {
  background:#443761; color:#fff4ee; border-color:#9682ad;
}
body[data-game-appearance="anime"] .spy-board { background:#221e36; border-color:#68608a; }
body[data-game-appearance="anime"] :is(.spy-stage,.spy-waiting) {
  background:radial-gradient(#bfcffc38 .7px,transparent 1px) 0 0/5px 5px,
    linear-gradient(122deg,transparent 43%,#7d60da38 43% 56%,transparent 56%),
    linear-gradient(154deg,#463862,#1d1c39 48%,#373055);
}
body[data-game-appearance="anime"] .spy-dial {
  display:block; position:absolute; z-index:-1; left:50%; top:50%; transform:translate(-50%,-50%);
  width:min(95%,540px); aspect-ratio:1; border:4px double #a298d6; border-radius:50%;
  background:repeating-conic-gradient(#c9aff4 0deg 1deg,transparent 1deg 10deg),#52467a;
  box-shadow:0 0 0 7px #cdb4ff30,0 0 0 12px #12142799; pointer-events:none;
}
body[data-game-appearance="anime"] .spy-dial::before {
  content:""; position:absolute; inset:4%; border-radius:50%; border:1px solid #b5c0f348;
  background:radial-gradient(circle at 15% 36%,#e9d6f8 0 1px,transparent 2px),
    radial-gradient(circle at 74% 15%,#e9d6f8 0 1px,transparent 2px),
    radial-gradient(circle at 34% 86%,#a09fee 0 1px,transparent 2px),
    radial-gradient(circle at 70% 91%,#ffe297 0 1px,transparent 2px),
    radial-gradient(ellipse at center,#372d52,#231f3d);
}
body[data-game-appearance="anime"] .spy-dial::after {
  content:""; position:absolute; left:44%; top:11%; width:12%; aspect-ratio:1; border-radius:50%;
  background:radial-gradient(circle at 68% 32%,transparent 0 43%,#ffda95 45%);
  filter:drop-shadow(0 0 9px #ffdc9e66);
}
body[data-game-appearance="anime"] .spy-waiting { overflow:hidden; }
body[data-game-appearance="anime"] .spy-place-index {
  background:#443761; color:#fff8ec; border:1px solid #160d2c; border-radius:4px;
  box-shadow:2px 2px #f297a5;
}
body[data-game-appearance="anime"] .spy-portrait {
  background:#373057 var(--spy-guest) center/cover; border:2px solid #fff1d8; border-radius:7px;
  box-shadow:-2px 3px #151024,0 0 0 4px #18122c; transform:rotate(-3deg);
}
.spy-seat:nth-child(1) { --spy-guest:url("/game-art/spy-seat-6.webp") }
.spy-seat:nth-child(2) { --spy-guest:url("/game-art/spy-seat-3.webp") }
.spy-seat:nth-child(3) { --spy-guest:url("/game-art/spy-seat-4.webp") }
.spy-seat:nth-child(4) { --spy-guest:url("/game-art/spy-seat-2.webp") }
.spy-seat:nth-child(5) { --spy-guest:url("/game-art/spy-seat-1.webp") }
.spy-seat:nth-child(6) { --spy-guest:url("/game-art/spy-seat-5.webp") }
body[data-game-appearance="anime"] .spy-seat:nth-child(even) .spy-portrait { transform:rotate(3deg) }
body[data-game-appearance="anime"] .spy-seat-number {
  position:absolute; top:-6px; left:-6px; width:auto; aspect-ratio:auto; border:1px solid #1a112c;
  font:900 clamp(11px,1vw,14px)/1 monospace; padding:3px; border-radius:3px;
  color:#1d1634; background:#f9efe2; box-shadow:1px 1px #211126; text-shadow:none;
}
body[data-game-appearance="anime"] .spy-seat-name { background:#231f3b; color:#ffffff; z-index:1; }
body[data-game-appearance="anime"] .spy-speaking .spy-portrait {
  border-color:#ffe590; box-shadow:0 0 0 4px #ed9c46,0 0 24px #facf7488;
}
body[data-game-appearance="anime"] .spy-paper {
  background:radial-gradient(#6940d416 .7px,transparent 1px) 0 0/4px 4px,#fff8ec;
  border:2px solid #190f2b; border-radius:5px; box-shadow:3px 4px #f297a5,5px 6px #170d2c;
}
body[data-game-appearance="anime"] .spy-paper-label {
  color:#fffdf1; background:#473866; border:0; padding:4px 7px; transform:skew(-6deg); margin-bottom:6px;
}
body[data-game-appearance="anime"] .spy-paper-label::after {
  border:none; border-radius:0; width:30px; height:9px; margin-top:3px;
  background:repeating-linear-gradient(120deg,#ffbe81 0 4px,transparent 4px 7px);
}
body[data-game-appearance="anime"] #gpanel .spy-input { background:#fff; border-color:#8676a3; }
body[data-game-appearance="anime"] #gpanel .spy-seal {
  background:#ffcd77; color:#1c1436; border:2px solid #211633; border-radius:6px 11px 6px 11px; box-shadow:2px 2px #251338;
}
body[data-game-appearance="anime"] #gpanel .spy-seal:disabled { background:#c1b9c8; }
body[data-game-appearance="anime"] #gpanel .spy-word-card {
  background:linear-gradient(115deg,#3e3558,#24243e); color:#fff1e6; border-color:#aea2d0;
  box-shadow:inset 0 0 0 3px #4f4c7150,0 7px 18px #111123a0;
}
body[data-game-appearance="anime"] .spy-word-art {
  background:#373150 url("/game-art/spy-word-cards.webp") no-repeat 50% 50% / 300% 100%;
  aspect-ratio:4/5; border-color:#d7c29d;
}
body[data-game-appearance="anime"] .spy-word-art.spy-agent { background-position:0 50%; }
body[data-game-appearance="anime"] .spy-word-art.spy-covered { background-position:100% 50%; }
body[data-game-appearance="anime"] .spy-word-art::before,
body[data-game-appearance="anime"] .spy-word-art::after { display:none; }
body[data-game-appearance="anime"] .spy-hand-copy small,
body[data-game-appearance="anime"] .spy-hand-hide,
body[data-game-appearance="anime"] .spy-seat-nav,
body[data-game-appearance="anime"] .spy-no-word { color:#e3d7fa; }
"""
