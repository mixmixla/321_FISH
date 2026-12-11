"""Four illustrated value cards and a tactile expression workbench."""
import re
from collections import Counter
from boardgames.arcade_halloween import art,box,text,hit

ATLAS='arcade-math.webp'
PAPER,INK,GREEN,GOLD='#f5edda','#253e4c','#3d695a','#b79656'
TOKENS=('+','-','*','/','(',')','⌫','C')


def allowed(st,ui):
    r=ui.get('room') or {};me=ui.get('me')
    return (ui.get('connected',True) is not False and me in r.get('players',st.get('players',[]))
            and me not in r.get('spectators',[]) and r.get('status','playing')=='playing'
            and st.get('status')=='answering' and st.get('solved_uid') is None)


def expression(ui):
    e=ui.get('calc_entry')
    value=e.get() if e is not None else ui.get('calc_expr','')
    if value!=ui.get('calc_generated',''):ui['calc_picked']=[]
    ui['calc_expr']=value
    return value


def used(cards,expr,picked=()):
    counts=Counter(int(n) for n in re.findall(r'\d+',expr));out=set()
    for i in list(picked)+list(range(len(cards))):
        if i not in out and i<len(cards) and counts[cards[i]]>0:out.add(i);counts[cards[i]]-=1
    return out


def edit(ui,value):
    ui['calc_expr']=ui['calc_generated']=value
    e=ui.get('calc_entry')
    if e is not None:e.delete(0,'end');e.insert(0,value)
    ui.get('repaint',lambda:None)()


def send(ui,st,context):
    if ui.get('state') is not st or ui.get('_room_context')!=context or not allowed(st,ui):return
    value=expression(ui).strip()
    if value:ui['submit']({'expr':value})
    return 'break'


def paint(cv,st,me,nick,submit,repaint,ui,priv,w,h):
    ctx=(ui.get('_room_context'),st.get('round'),me)
    real=isinstance(getattr(cv,'_w',None),str)
    if ui.get('calc_context')!=ctx:
        ui.update(calc_context=ctx,calc_expr='',calc_generated='',calc_picked=[])
        if ui.get('calc_entry') is not None:ui['calc_entry'].delete(0,'end')
    ui['calc_hits']=[];on=allowed(st,ui);expr=expression(ui);cards=st.get('cards') or [];taken=used(cards,expr,ui.get('calc_picked',()))
    box(cv,(0,0,w,h),PAPER,PAPER);box(cv,(0,0,w,52),INK,INK)
    text(cv,14,18,'星算社 / 24点',14,PAPER,bold=True)
    label='最终结算' if st.get('status')=='ended' else ('答对！ '+str(st.get('win_expr') or '')+' = 24' if st.get('solved_uid') is not None else '第 '+str(st.get('round',1))+' 轮 · 余 '+str(st.get('wait',0))+' 秒')
    text(cv,14,40,label,9,'#dec99b')
    members=st.get('players') or [];sw=(w-24)/max(1,len(members))
    for i,u in enumerate(members):
        score=(st.get('scores') or {}).get(u,(st.get('scores') or {}).get(str(u),0))
        text(cv,12+i*sw,68,nick(u)[:7]+('·我' if u==me else '')+' '+str(score)+'分',9,GREEN if u==me else INK,bold=u==me)
    cw=min(166,(w-30)/4-6);top=87;ch=min(cw+22,h-220)
    start=(w-4*cw-18)/2
    for i,value in enumerate(cards):
        x=start+i*(cw+6);y=top+(5 if i in taken else 0);rect=(x,y,x+cw,y+ch)
        box(cv,(x+2,y+3,x+cw+2,y+ch+3),'#c7b793','#c7b793')
        box(cv,rect,'#fffdf1',GREEN if i in taken else GOLD,3 if i in taken else 1)
        art(cv,ATLAS,i,2,2,(x+3,y+3,x+cw-3,y+ch-21))
        cv.create_oval(x+5,y+5,x+37,y+37,fill='#fff6db',outline=GOLD,width=2)
        text(cv,x+21,y+21,value,20,INK,'center',True)
        text(cv,x+cw/2,y+ch-10,'已用 ✓' if i in taken else '点击加入算式',8,GREEN if i in taken else INK,'center')
        if on and i not in taken:ui['calc_hits'].append((*rect,'card',i))
    fy=h-111
    text(cv,14,fy-18,'用四张牌各一次，四则运算凑出24',9,INK)
    if on and real:
        entry=getattr(cv,'_calc24_entry',None)
        if entry is None:
            import tkinter as tk
            entry=cv._calc24_entry=tk.Entry(cv,font=('Consolas',14),bg='#fffdf4',fg=INK,relief='flat')
        if ui.get('calc_entry') is not entry:
            ui['calc_entry']=entry;entry.delete(0,'end');entry.insert(0,expr)
        context=ui.get('_room_context');entry.bind('<Return>',lambda e:send(ui,st,context))
        cv.create_window(14,fy,anchor='w',height=30,width=w-104,window=entry)
    else:
        box(cv,(14,fy-16,w-89,fy+16),'#fffdf4',GOLD)
        text(cv,22,fy,st.get('win_expr') or expr or '…',14,INK)
    span=(w-110)/len(TOKENS)
    for i,token in enumerate(TOKENS):
        cx=14+(i+.5)*span;cy=h-52;r=min(18,span*.43)
        cv.create_oval(cx-r,cy-r,cx+r,cy+r,fill='#e3cf9d',outline='#ad8a4b',width=2)
        text(cv,cx,cy,{'*':'×','/':'÷'}.get(token,token),15,INK,'center',True)
        if on:ui['calc_hits'].append((cx-r,cy-r,cx+r,cy+r,'token',token))
    cx,cy=w-47,h-74
    cv.create_oval(cx-32,cy-32,cx+32,cy+32,fill='#a24958' if on else '#b6afa2',outline='#d5b879',width=3)
    text(cv,cx,cy,'24' if st.get('status')=='answering' else '✓',25,'#fff3d3','center',True)
    if on:ui['calc_hits'].append((cx-32,cy-32,cx+32,cy+32,'send',(st,ui.get('_room_context'))))
    text(cv,14,h-14,'点牌与运算筹片组合；也可直接输入表达式，Enter提交',8,'#7b806d')


def click(ui,x,y):
    st=ui.get('state') or {}
    if not allowed(st,ui):return
    for rect in ui.get('calc_hits',[]):
        if not hit(rect[:4],x,y):continue
        kind,value=rect[4:];expr=expression(ui)
        if kind=='card':
            cards=st.get('cards') or []
            if value in used(cards,expr,ui.get('calc_picked',())):return
            ui.setdefault('calc_picked',[]).append(value)
            edit(ui,expr+('*' if expr and (expr[-1].isdigit() or expr[-1]==')') else '')+str(cards[value]))
        elif kind=='token':edit(ui,'' if value=='C' else expr[:-1] if value=='⌫' else expr+value)
        elif kind=='send':send(ui,*value)
        return


WEB_JS = r"""
const MathTable = (() => {
  function el(tag, cls, value) {
    const node = document.createElement(tag);
    node.className = cls || '';
    if (value != null) node.textContent = value;
    return node;
  }

  // One slot per character. Keep the identity of surviving digits across edits,
  // including when a player taps the second of two equal cards first.
  function assignCards(cards, value, identities) {
    const used = new Set(identities.filter(i => i != null));
    for (let pos = 0; pos < value.length; pos++) {
      if (identities[pos] != null || !/[1-9]/.test(value[pos])) continue;
      const index = cards.findIndex((n, i) => String(n) === value[pos] && !used.has(i));
      if (index >= 0) {
        identities[pos] = index;
        used.add(index);
      }
    }
    return used;
  }

  function render(box, s) {
    const room = state.gst.room, uid = state.uid, rid = state.groom, token = state.token;
    const context = JSON.stringify([rid, room.round, s.round, uid, token]);
    if (state.calcDesk?.context !== context) state.calcDesk = {context, value:'', ids:[]};
    const draft = state.calcDesk, cards = s.cards || [];
    const on = room.status === 'playing' && s.status === 'answering' && s.solved_uid == null
      && (room.players || s.players || []).includes(uid) && !(room.spectators || []).includes(uid);
    function current() {
      return on && root.isConnected && state.gst?.room === room && state.gst?.state === s
        && state.uid === uid && state.token === token && state.groom === rid;
    }
    const anime = gameAppearance() === 'anime';
    const root = el('section', 'calc-table' + (anime ? ' calc-club' : ''));
    const hero = el('header','calc-hero');
    const title = el('div', 'calc-title');
    title.append(el('span', '', anime ? '放学后算式社' : '方格演算簿'), el('h3', '', '24 点'));
    hero.append(title);
    const desk = el('div','calc-desk');
    const strip = el('div','calc-strip');
    strip.append(el('strong','calc-round', '第 ' + s.round + ' 轮'));
    const scores = el('div','calc-scores');
    for (const u of s.players || []) {
      const score = el('span', u === uid ? 'mine' : '');
      score.append(el('span','',gnick(u)), el('b','', String(s.scores?.[u] || 0)));
      score.title = gnick(u) + (u === uid ? '（我）' : '') + ' · ' + (s.scores?.[u] || 0) + ' 分';
      scores.append(score);
    }
    const clock = el('div','calc-clock');
    const dial = el('i','calc-dial'), seconds = el('b');
    clock.append(dial, seconds);
    if (draft.frame !== s) {
      draft.frame = s;
      draft.deadline = performance.now() + 1000 * (s.wait || 0);
    }
    function tick() {
      const left = Math.max(0, Math.ceil((draft.deadline - performance.now()) / 1000));
      seconds.textContent = s.status === 'answering' ? left + 's' : '停';
      clock.setAttribute('aria-label', s.status === 'answering' ? '剩余 ' + left + ' 秒' : '计时结束');
      dial.style.setProperty('--angle', (left * 6) + 'deg');
      if (left && s.status === 'answering') setTimeout(() => { if (root.isConnected) tick(); }, 200);
    }
    tick();
    strip.append(scores, clock);
    const row = el('div','calc-cards'), buttons = [];
    const form = el('form','calc-workbench'), writing = el('div','calc-writing');
    const input = el('input');
    input.type = 'text';
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.setAttribute('aria-label','凑24的表达式');
    input.placeholder = on ? '写下算式…' : '…';
    const timedOut = s.status === 'revealed' && s.solved_uid == null;
    if (timedOut) {
      const event = (state.gst.events || []).find(msg => msg.includes('参考解：'));
      if (event) draft.hint = event.split('参考解：').pop();
    }
    input.value = s.win_expr || (timedOut ? draft.hint || '' : draft.value);
    input.disabled = !on;

    function syncCards() {
      const value = input.value;
      const ids = value === draft.value ? draft.ids : Array(value.length).fill(null);
      const used = assignCards(cards, value, ids);
      buttons.forEach((button, i) => {
        const taken = used.has(i);
        button.disabled = !on || taken;
        button.classList.toggle('used', taken);
        button.setAttribute('aria-label', '第 ' + (i+1) + ' 张数字牌 ' + cards[i] + (taken ? ' 已入槽' : ' 加入算式'));
      });
    }
    // For handwritten input use the browser's edit range to disambiguate equal
    // digits. Pasted text and input methods can replace any part of the line.
    let editRange;
    input.onbeforeinput = event => {
      let start = input.selectionStart, end = input.selectionEnd;
      if (start === end && event.inputType === 'deleteContentBackward') start = Math.max(0,start-1);
      if (start === end && event.inputType === 'deleteContentForward') end = Math.min(input.value.length,end+1);
      editRange = [start,end];
    };
    input.oninput = () => {
      if (!current()) return;
      const old = draft.value, next = input.value;
      let prefix = 0, suffix = 0;
      while (prefix < (editRange?.[0] ?? old.length) && prefix < next.length && old[prefix] === next[prefix]) prefix++;
      while (suffix < old.length - Math.max(prefix, editRange?.[1] ?? prefix)
          && suffix < next.length-prefix && old[old.length-1-suffix] === next[next.length-1-suffix]) suffix++;
      draft.ids = draft.ids.slice(0,prefix).concat(Array(next.length-prefix-suffix).fill(null),
        draft.ids.slice(old.length-suffix));
      draft.value = next;
      editRange = null;
      syncCards();
    };

    function write(start, end, text, cardIndex) {
      const ids = Array(text.length).fill(null);
      if (cardIndex != null) ids[ids.length-1] = cardIndex;
      draft.ids.splice(start, end-start, ...ids);
      draft.value = draft.value.slice(0,start) + text + draft.value.slice(end);
      input.value = draft.value;
      syncCards();
    }
    const marks = ['◆','●','▲','■'];
    cards.forEach((v,i) => {
      const button = el('button','calc-card');
      button.type = 'button';
      button.dataset.index = i;
      button.dataset.value = v;
      const mark = el('span','calc-mark',marks[i]);
      const value = el('b','calc-value',String(v));
      const dots = el('span','calc-pips');
      for (let j=0; j<v; j++) dots.append(el('i'));
      button.append(mark, value, dots, el('span','calc-check','✓'));
      button.onclick = () => {
        if (!current() || draft.ids.includes(i)) return;
        write(draft.value.length, draft.value.length, (/[\d)]\s*$/.test(draft.value) ? '*' : '') + v, i);
      };
      buttons.push(button);
      row.append(button);
    });
    syncCards();
    const tokens = el('div','calc-tokens');
    for (const t of ['+','-','*','/','(',')','⌫','C']) {
      const glyph = {'*':'×','/':'÷','-':'−','C':'↺'}[t] || t;
      const button = el('button','calc-token',glyph);
      button.type = 'button';
      button.dataset.token = t;
      button.disabled = !on;
      button.title = t === '⌫' ? '撤回一字' : t === 'C' ? '清空表达式' : '运算 ' + glyph;
      button.setAttribute('aria-label',button.title);
      button.onclick = () => {
        if (!current()) return;
        const end = draft.value.length;
        if (t === 'C') write(0,end,'');
        else if (t === '⌫') write(Math.max(0,end-1),end,'');
        else write(end,end,t);
      };
      tokens.append(button);
    }
    let caption = '每张牌用一次';
    if (s.status === 'ended') caption = '最终得分';
    else if (s.solved_uid != null) caption = gnick(s.solved_uid) + ' · 答对 +1';
    else if (timedOut) caption = draft.hint ? '时间到 · 参考解' : '时间到 · 本轮无人得分';
    const note = el('label','calc-caption',caption);
    note.htmlFor = input.id = 'calc24-expression';
    const seal = el('button','calc-seal',on ? '✓' : (s.win_expr || draft.hint ? '=24' : '24'));
    seal.type = 'submit';
    seal.title = '提交表达式凑24';
    seal.setAttribute('aria-label', seal.title);
    seal.disabled = !on;
    note.setAttribute('aria-live','polite');
    form.onsubmit = async event => {
      event.preventDefault();
      const expr = input.value.trim();
      if (!current() || !expr) return;
      try {
        const reply = await gameAPI('action',{room_id:rid,action:{expr}});
        if (current() && !reply.ok && expr === input.value.trim()) note.textContent = reply.error || '提交失败';
      } catch {
        if (current()) note.textContent = '提交失败，请重试';
      }
    };
    writing.append(note,input);
    form.append(writing,seal,tokens);
    desk.append(strip,row,form);
    root.append(hero, desk);
    box.append(root);
  }
  return {render};
})();
"""

WEB_CSS = r"""
#gmain:has(.calc-table){max-height:calc(90dvh - 82px)}
#gpanel .card:has(.calc-table) #glog{display:none}
body:has(.calc-table) #status:not(:empty){
  z-index:1001;padding:5px 10px;background:#fff8e8;color:#462f23;border:1px solid #997e5b;
}
.calc-table{
  --ink:#223f3b;--accent:#975632;--edge:#81938a;--paper:#faf4e5;--grid:#abb6a633;
  color:var(--ink);background:var(--paper);border:1px solid var(--edge);overflow:hidden;
  font:15px/1.3 system-ui,sans-serif;color-scheme:light;
}
.calc-table.calc-club{
  --ink:#092e50;--accent:#bb391d;--edge:#17405c;--paper:#fff1d2;--grid:#ce613320;
  border:2px solid var(--ink);
}
.calc-table *{box-sizing:border-box}
.calc-hero{
  min-height:104px;height:clamp(110px,19vw,184px);display:flex;align-items:center;
  padding:12px 5%;border-bottom:2px solid var(--ink);
  background:#eee3c8 url('/game-art/calc24-drafting.webp') center 48% / cover no-repeat;
}
.calc-club .calc-hero{background-image:url('/game-art/calc24-club.webp');border-bottom-width:4px}
.calc-title{color:var(--ink);transform:rotate(-2deg)}
.calc-title span{font-size:clamp(12px,2vw,17px);font-weight:750;letter-spacing:.14em}
.calc-title h3{font:italic bold clamp(38px,6.5vw,70px)/1.05 Georgia,serif;color:inherit;margin:2px 0 0}
.calc-club .calc-title h3{font-weight:1000;font-family:system-ui,sans-serif;text-shadow:2px 2px #fff1d2,4px 4px #e3663e}
.calc-desk{
  padding:0 clamp(12px,3.5vw,32px) clamp(14px,2.5vw,24px);
  background:linear-gradient(var(--grid) 1px, transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px),var(--paper);
  background-size:16px 16px;
}
.calc-club .calc-desk{background-image:radial-gradient(var(--grid) 1px,transparent 1px);background-size:5px 5px}
.calc-strip{display:flex;align-items:center;gap:12px;padding:12px 0;font-size:13px}
.calc-round{white-space:nowrap;border-bottom:2px solid var(--accent)}
.calc-scores{flex:1;min-width:0;display:flex;gap:3px 12px;flex-wrap:wrap}
.calc-scores>span{display:inline-flex;align-items:baseline;gap:4px;max-width:100%}
.calc-scores span span{max-width:8em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.calc-scores b{font:700 16px Georgia,serif}
.calc-scores .mine{color:var(--accent)}
.calc-clock{display:inline-flex;align-items:center;gap:5px;white-space:nowrap;font:700 15px monospace}
.calc-dial{position:relative;width:29px;height:29px;border-radius:50%;border:2px solid var(--ink);background:
 radial-gradient(circle,var(--paper) 58%,transparent 61%),repeating-conic-gradient(var(--edge) 0 3deg,var(--paper) 3deg 30deg);box-shadow:1px 1px 0 var(--edge)}
.calc-dial:after{content:'';position:absolute;width:2px;left:calc(50% - 1px);height:40%;bottom:50%;background:var(--accent);transform-origin:bottom;transform:rotate(var(--angle))}
.calc-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:clamp(6px,2vw,17px);align-items:center;padding:4px 2px 15px}
#gmain .calc-card{
  width:100%;height:clamp(92px,20vw,149px);padding:0;position:relative;
  border:1px solid var(--edge);border-radius:6px;color:var(--ink);
  box-shadow:0 2px 0 #ebe1ce,0 3px 0 var(--edge),1px 5px 6px #352a202e;
  background:linear-gradient(122deg,#fffdf2,#f0e8d6);cursor:pointer;opacity:1;
}
#gmain .calc-card:before{content:'';position:absolute;inset:5px;border:1px solid #a6afa3;border-radius:3px}
#gmain .calc-card:nth-child(odd){transform:rotate(-1.8deg)}
#gmain .calc-card:nth-child(even){transform:rotate(1.2deg)}
.calc-mark{position:absolute;top:9%;left:11%;font:700 clamp(10px,2vw,16px)/1 Georgia,serif}
.calc-card:nth-child(even) .calc-mark{color:var(--accent)}
.calc-value{display:block;font:italic 700 clamp(38px,8vw,73px)/1 Georgia,serif}
.calc-pips{position:absolute;bottom:11%;left:8%;width:84%;display:flex;justify-content:center;gap:2px}
.calc-pips i{width:clamp(3px,.62vw,7px);aspect-ratio:1;background:currentColor;border-radius:50%}
.calc-check{display:none}
#gmain .calc-card.used{
  background:repeating-linear-gradient(45deg,#ffffff15 0 1px,transparent 1px 5px),var(--ink);
  color:#fff5dc;transform:translateY(4px);box-shadow:inset 1px 3px 4px #0004;
}
.calc-card.used .calc-pips,.calc-card.used .calc-mark{display:none}
.calc-card.used .calc-value{position:absolute;top:9%;left:11%;font-size:clamp(15px,3vw,24px)}
.calc-card.used .calc-check{display:block;font:bold clamp(30px,6vw,56px)/1 system-ui}
#gmain .calc-club .calc-card{border:2px solid var(--ink);border-radius:2px;background:#fff8dc;box-shadow:3px 4px 0 var(--ink)}
#gmain .calc-club .calc-card:before{border:0;border-bottom:3px solid var(--accent);border-radius:0}
.calc-club .calc-value{font-family:system-ui,sans-serif;font-weight:1000;text-shadow:2px 2px #efab81}
#gmain .calc-club .calc-card.used{background:repeating-linear-gradient(-45deg,#ffffff1b 0 2px,transparent 2px 7px),var(--ink);box-shadow:1px 1px var(--ink)}
.calc-club .used .calc-value{text-shadow:none}
.calc-workbench{
  margin:4px 0 0;padding:10px clamp(8px,2vw,18px) 12px;display:grid;
  grid-template-columns:minmax(0,1fr) auto;gap:9px 10px;align-items:center;background:#fffbed;
  border-left:3px double var(--edge);box-shadow:0 2px 3px #312d233b;
  background-image:repeating-linear-gradient(0deg,transparent 0 23px,#aebbad54 23px 24px);
}
.calc-club .calc-workbench{border:2px solid var(--ink);box-shadow:3px 3px var(--ink)}
.calc-writing{min-width:0}
.calc-caption{display:block;color:var(--accent);font-size:12px;font-weight:700}
#gmain .calc-writing input{
  width:100%;height:40px;border:0;border-bottom:1px solid var(--ink);border-radius:0;background:transparent;color:var(--ink);opacity:1;
  font:italic 600 clamp(18px,3.5vw,28px)/1.2 Georgia,serif;padding:2px 3px;letter-spacing:.03em;
}
.calc-writing input::placeholder{font:italic 16px Georgia,serif;color:#626d67}
#gmain .calc-seal{
  width:52px;height:52px;border:4px double currentColor;border-radius:50%;
  background:#fff6e4;color:var(--accent);transform:rotate(-7deg);font:900 29px/1 Georgia,serif;
  box-shadow:1px 2px 0 #8a65404d;padding:0;cursor:pointer;
}
#gmain .calc-seal:disabled{opacity:.85;font-size:17px}
.calc-tokens{grid-column:1/-1;display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:clamp(2px,1vw,8px)}
#gmain .calc-token{
  position:relative;isolation:isolate;min-width:0;height:44px;padding:0;border:0;color:var(--ink);
  border-radius:0;background:transparent;box-shadow:none;font:700 23px/1 Georgia,serif;cursor:pointer;
}
#gmain .calc-token:before{
  content:'';position:absolute;z-index:-1;inset:4px 1px;border:1px solid #b99e78;border-radius:4px;
  background:linear-gradient(150deg,#ffeed0,#e6d1ac);box-shadow:0 2px 0 #a58c67;
}
#gmain .calc-club .calc-token:before{border:1.5px solid var(--ink);background:#f6cb9e;box-shadow:2px 2px 0 var(--ink);transform:skew(-5deg)}
#gmain .calc-token:nth-last-child(-n+2):before{background:#f2ddcf}
#gmain .calc-table button:disabled{cursor:default}
#gmain .calc-table :is(button,input):focus-visible{outline:3px solid #18698f;outline-offset:2px}
@media(max-width:480px){
  .calc-strip{gap:8px;font-size:12px}
  .calc-desk{padding-inline:9px}
  .calc-workbench{gap:6px;padding-inline:6px}
  .calc-tokens{gap:2px 6px;grid-template-columns:repeat(4,minmax(0,1fr))}
  .calc-seal{justify-self:end}
}
"""
