"""Atelier: real strokes, private prompt card and tangible paint tools."""
from boardgames.arcade_halloween import art,box,text,hit

ATLAS='arcade-atelier.webp'
COLORS=('#222222','#c93649','#e4b52c','#34805a','#3979bf','#9059b3')
WIDTHS=(2,5,10)
INK,PAPER,EDGE='#46415c','#f6eff8','#cbbbd5'


def member(st,ui):
    room=ui.get('room') or {};me=ui.get('me')
    members=room.get('players',st.get('players') or [int(k) for k in st.get('scores',{})] or [st.get('drawer_uid')])
    return me is not None and me in members and me not in room.get('spectators',[])


def can_draw(st,ui):
    return (member(st,ui) and ui.get('connected',True) is not False
            and (ui.get('room') or {}).get('status','playing')=='playing'
            and st.get('status')=='drawing' and st.get('drawer_uid')==ui.get('me'))


def send_guess(ui,st,context,entry):
    if (ui.get('state') is not st or ui.get('_room_context')!=context
            or not member(st,ui) or st.get('drawer_uid')==ui.get('me')
            or st.get('status')!='drawing' or ui.get('connected',True) is False):return
    value=entry.get().strip()
    if 0<len(value)<=30:
        ui['submit']({'guess':value});entry.delete(0,'end')
    return 'break'


def paint(cv,st,me,nick,submit,repaint,ui,priv,w,h):
    context=(ui.get('_room_context'),st.get('round'),st.get('drawer_uid'))
    if ui.get('atelier_context')!=context:
        ui.pop('dg_last',None);ui['atelier_context']=context
        entry=getattr(cv,'_atelier_entry',None)
        if entry is not None and isinstance(getattr(cv,'_w',None),str):entry.delete(0,'end')
    ui['atelier_hits']=[];drawing=can_draw(st,ui);own=member(st,ui) and me==st.get('drawer_uid')
    box(cv,(0,0,w,h),PAPER,PAPER);box(cv,(0,0,w,78),'#e6dcef',EDGE)
    art(cv,ATLAS,0 if own else 1,2,2,(10,8,72,70))
    text(cv,82,20,'光影画社 / 你画我猜',12,INK,bold=True)
    text(cv,82,42,'画手 '+nick(st.get('drawer_uid'))+' · 第 '+str(st.get('round',1))+' 轮',9,INK)
    if st.get('status')=='round_end':label='答案：'+str(st.get('word') or '')+' · '+('猜中 +1分' if st.get('guessed_by') is not None else '本轮结束')
    elif own:label='你的词卡：'+str((priv or {}).get('word') or '等待私密词卡')
    else:label='旁观画板' if not member(st,ui) else '看画猜词 · 答案仅画手可见'
    text(cv,82,63,label,9,'#81528e',width=w-92)
    top,bottom=88,h-100;scale=max(.05,min((w-24)/400,(bottom-top)/300));dw,dh=400*scale,300*scale
    ox,oy=(w-dw)/2,top+max(0,(bottom-top-dh)/2)
    ui['dg_map']=(ox,oy,scale)
    box(cv,(ox-4,oy-4,ox+dw+4,oy+dh+4),'#dccba5','#ae976c',2)
    box(cv,(ox,oy,ox+dw,oy+dh),'#ffffff','#c1b590')
    for stroke in st.get('strokes') or []:
        if not isinstance(stroke,dict) or stroke.get('type')!='line':continue
        try:
            cv.create_line(ox+float(stroke['x1'])*scale,oy+float(stroke['y1'])*scale,
                           ox+float(stroke['x2'])*scale,oy+float(stroke['y2'])*scale,
                           fill=stroke.get('color') or '#222222',width=max(1,int(stroke.get('width') or 3)*scale),capstyle='round',tags='dg_ink')
        except (KeyError,TypeError,ValueError):continue
    y=h-81
    art(cv,ATLAS,2,2,2,(9,y-4,45,y+32),contain=True)
    for i,color in enumerate(COLORS):
        x=58+i*25;selected=ui.get('dg_color',COLORS[0])==color
        cv.create_oval(x-10,y+2,x+10,y+22,fill=color,outline='#9b6baf' if selected else '#ffffff',width=3 if selected else 1)
        if drawing:ui['atelier_hits'].append((x-12,y,x+12,y+25,'color',color))
    for i,width in enumerate(WIDTHS):
        x=w-111+i*20;r=width/2
        cv.create_oval(x-r,y+13-r,x+r,y+13+r,fill=INK,outline=INK)
        if ui.get('dg_width',5)==width:cv.create_oval(x-8,y+5,x+8,y+21,outline='#9b6baf',width=2)
        if drawing:ui['atelier_hits'].append((x-9,y,x+9,y+26,'width',width))
    art(cv,ATLAS,3,2,2,(w-47,y-4,w-11,y+32),contain=True)
    if drawing:ui['atelier_hits'].append((w-50,y-4,w-8,y+33,'clear',None))
    text(cv,14,h-36,'画笔颜色 / 粗细 / 擦净' if drawing else '积分 '+ '  '.join(nick(int(u))+' '+str(s) for u,s in st.get('scores',{}).items()),8,INK,width=w-20)
    guessing=member(st,ui) and not own and st.get('status')=='drawing' and ui.get('connected',True) is not False
    if guessing and isinstance(getattr(cv,'_w',None),str):
        entry=getattr(cv,'_atelier_entry',None)
        if entry is None:
            import tkinter as tk
            entry=cv._atelier_entry=tk.Entry(cv,font=('Microsoft YaHei UI',10))
        context=ui.get('_room_context');callback=lambda e=None:send_guess(ui,st,context,entry)
        entry.bind('<Return>',callback)
        cv.create_window(12,h-16,anchor='w',width=max(50,w-82),height=25,window=entry)
        box(cv,(w-64,h-29,w-12,h-3),'#80528e','#67417c')
        text(cv,w-38,h-16,'猜词',9,'#ffffff','center',True)
        ui['atelier_hits'].append((w-64,h-29,w-12,h-3,'guess',callback))
    else:
        recent=(st.get('guess_log') or [])[-1:]
        text(cv,14,h-15,('最近猜词：'+recent[0]['text'] if recent else '在白色画布按住拖动绘画' if drawing else '等待下一幅作品'),8,'#817187',width=w-24)


def click(ui,x,y):
    st=ui.get('state') or {}
    for rect in ui.get('atelier_hits',[]):
        if not hit(rect[:4],x,y):continue
        kind,value=rect[4:]
        if kind=='guess':value();return
        if not can_draw(st,ui):return
        if kind=='color':ui['dg_color']=value;ui['repaint']()
        elif kind=='width':ui['dg_width']=value;ui['repaint']()
        elif kind=='clear':ui['submit']({'clear':True})
        return


WEB_JS=r"""
const AtelierTable = (() => {
  const colors = [
    ['#222222','墨黑'], ['#c93649','朱红'], ['#e4b52c','鹅黄'],
    ['#34805a','松绿'], ['#3979bf','湖蓝'], ['#9059b3','藤紫']
  ];
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    node.className = cls || '';
    if (text != null) node.textContent = text;
    return node;
  };
  function button(cls, label) {
    const b = el('button', cls);
    b.type = 'button';
    b.title = label;
    b.setAttribute('aria-label', label);
    return b;
  }
  function isMember(room) {
    return room.players?.includes(state.uid) && !room.spectators?.includes(state.uid);
  }
  function live(view) {
    const {room, state:s} = state.gst || {};
    return room === view.room && s === view.snapshot && room?.status === 'playing'
      && room.game === 'drawguess' && room.room_id === view.roomId
      && state.groom === view.roomId && room.round === view.match && state.token === view.token
      && state.uid === view.uid && s.status === 'drawing' && isMember(room);
  }
  function action(view, data, quiet=false) {
    if (live(view)) return gameAPI('action', {room_id:view.roomId, action:data}, quiet);
  }
  function line(ctx, k) {
    if (k?.type !== 'line') return;
    ctx.strokeStyle = k.color || colors[0][0];
    ctx.lineWidth = k.width || 5;
    ctx.beginPath();
    ctx.moveTo(k.x1,k.y1);
    ctx.lineTo(k.x2,k.y2);
    ctx.stroke();
  }
  // A later mark or erasure must follow the preceding gesture. Segments of
  // one gesture have identical ink and can use the browser's HTTP concurrency.
  async function sendInk(view, mark) {
    view.outbox.push(mark);
    if (view.sending) return;
    view.sending=true;
    try {
      while (view.outbox.length && live(view)) {
        const next=view.outbox[0];
        if (next.clear) await action(view,{clear:true});
        else {
          for (let i=0; i<next.lines.length && live(view); i+=6) {
            const replies=await Promise.all(next.lines.slice(i,i+6).map(k=>action(view,{stroke:k},true)));
            const rejected=replies.find(reply=>reply && !reply.ok);
            if (rejected) {showStatus(rejected.error || '笔迹同步失败'); break;}
          }
        }
        view.outbox.shift();
      }
    } catch {
      if (live(view)) showStatus('笔迹同步中断，请核对画纸');
    } finally {
      view.outbox=[];
      view.sending=false;
    }
  }
  function setTools(view) {
    for (const b of view.tools.querySelectorAll('[data-color], [data-width]')) {
      const selected = b.dataset.color ? b.dataset.color === (state.atelierColor || colors[0][0])
        : Number(b.dataset.width) === (state.atelierWidth || 5);
      b.setAttribute('aria-pressed', String(selected));
    }
  }
  function drawTools(view) {
    const tray = el('div','atelier-tools'), palette = el('div','atelier-palette');
    const nibs = el('div','atelier-nibs');
    view.tools = tray;
    for (const [color,name] of colors) {
      const b = button('atelier-color', name+'画笔');
      b.style.setProperty('--pigment',color);
      b.dataset.color = color;
      b.onclick = () => {if (live(view)) {state.atelierColor=color; setTools(view);}};
      palette.append(b);
    }
    for (const width of [2,5,10]) {
      const b = button('atelier-width','笔宽 '+width);
      b.dataset.width = width;
      b.style.setProperty('--nib', width+'px');
      b.onclick = () => {if (live(view)) {state.atelierWidth=width; setTools(view);}};
      nibs.append(b);
    }
    const clear = button('atelier-clear','擦净画板');
    clear.append(el('i','atelier-rubber'));
    clear.onclick = () => {if (live(view)) sendInk(view,{clear:true});};
    tray.append(palette,nibs,clear);
    setTools(view);
    return tray;
  }
  function drawing(view) {
    const cv = view.canvas, ctx = view.ctx;
    const pos = e => {
      const b = cv.getBoundingClientRect();
      return [Math.max(0, Math.min(400,Math.round((e.clientX-b.left)*400/b.width))),
              Math.max(0, Math.min(300,Math.round((e.clientY-b.top)*300/b.height)))];
    };
    cv.onpointerdown = e => {
      if (view.pen || e.button !== 0 || !live(view)) return;
      e.preventDefault();
      cv.setPointerCapture(e.pointerId);
      view.pen = {id:e.pointerId, last:pos(e), segments:[]};
    };
    const move = e => {
      const pen = view.pen;
      if (pen?.id !== e.pointerId || !live(view)) return;
      const [x,y] = pos(e), [x1,y1] = pen.last;
      if (x===x1 && y===y1) return;
      const k = {type:'line',x1,y1,x2:x,y2:y,color:state.atelierColor||colors[0][0],width:state.atelierWidth||5};
      line(ctx,k);
      pen.segments.push(k);
      pen.last = [x,y];
    };
    cv.onpointermove = move;
    const finish = e => {
      if (view.pen?.id !== e.pointerId) return;
      if (e.type === 'pointerup') move(e);
      const {segments} = view.pen;
      view.pen = null;
      if (segments.length && live(view)) sendInk(view,{lines:segments});
    };
    cv.onpointerup = cv.onpointercancel = cv.onlostpointercapture = finish;
  }
  function guessForm(view) {
    const form = el('form','atelier-guess'), input = el('input'), send = button('atelier-send','提交猜词');
    input.placeholder = '写下你猜的词';
    input.setAttribute('aria-label','猜测的词');
    input.maxLength = 30;
    input.autocomplete = 'off';
    input.enterKeyHint = 'send';
    send.type = 'submit';
    send.append(el('i','atelier-plane'));
    form.append(input,send);
    form.onsubmit = e => {
      e.preventDefault();
      const guess = input.value.trim();
      if (guess && guess.length<=30 && live(view)) {
        action(view,{guess});
        input.value = '';
      }
    };
    return form;
  }
  function build(room,s) {
    const anime = gameAppearance() === 'anime', own = isMember(room) && state.uid === s.drawer_uid;
    const ended = s.status === 'round_end', active = room.status === 'playing' && !ended;
    const root = el('section','atelier-table'+(anime?' atelier-comic':''));
    const view = {root,anime,own,ended,roomId:state.groom,match:room.round,token:state.token,uid:state.uid,
                  outbox:[],sending:false,pen:null};
    const head = el('header','atelier-head'), title = el('div','atelier-title');
    const meta = el('p','atelier-meta','第 '+String(s.round).padStart(2,'0')+' 轮');
    meta.append(el('span','',gnick(s.drawer_uid)+' 执笔'));
    title.append(meta, el('h3','',anime?'放课后涂鸦赛':'纸上画室'));
    const art = el('img','atelier-print');
    art.src = '/game-art/drawguess-'+(anime?'inkrush':'paper')+'.webp';
    art.alt = '';
    head.append(title,art);
    head.setAttribute('aria-label','回合广播');
    const body = el('div','atelier-body'), paper = el('div','atelier-pad');
    const cv = view.canvas = el('canvas','atelier-canvas');
    cv.width=400; cv.height=300;
    cv.setAttribute('aria-label', own && active?'按住并拖动，在画纸上作画':'本轮同步画纸');
    paper.append(cv);
    const ctx = view.ctx = cv.getContext('2d');
    ctx.lineCap='round';
    const rail = el('aside','atelier-rail'), card = el('div','atelier-card');
    const stamp = el('div','atelier-card-label', ended?'本轮揭晓':own?'画手私词':isMember(room)?'你来猜':'观战席');
    view.word = el('strong','atelier-word');
    card.append(stamp, view.word);
    const feedback = el('div','atelier-feedback');
    feedback.append(el('h4','', anime?'场边速报':'猜词记录'));
    view.log = el('div','atelier-guesses');
    view.log.setAttribute('aria-live','polite');
    feedback.append(view.log);
    view.score = el('div','atelier-scores');
    rail.append(card,feedback);
    const controls = el('div','atelier-controls');
    if (active && own) {
      cv.classList.add('atelier-live-pen');
      controls.append(drawTools(view)); drawing(view);
    } else if (active && isMember(room)) {
      controls.append(guessForm(view));
    }
    body.append(paper,controls,rail);
    const foot = el('footer','atelier-foot');
    const history = button('atelier-history','回合广播');
    history.textContent='回合广播';
    history.setAttribute('aria-controls','glog');
    history.setAttribute('aria-expanded','false');
    history.onclick=() => history.setAttribute('aria-expanded',String(history.getAttribute('aria-expanded')!=='true'));
    foot.append(view.score,history);
    root.append(head,body,foot);
    return view;
  }
  function update(v,room,s) {
    v.room=room; v.snapshot=s;
    v.word.textContent = v.ended ? (s.word || '本轮结束')
      : v.own ? ((state.gpriv || {}).word || '正在发词…')
      : isMember(room) ? (v.anime?'抢答中！':'看画猜词') : '看画中';
    const log = s.guess_log || [], key = JSON.stringify([log.slice(-3),s.guessed_by,s.status]);
    if (key!==v.logKey) {
      v.logKey=key;
      v.log.replaceChildren();
      if (v.ended) {
        const result = s.guessed_by != null ? gnick(s.guessed_by)+' 猜中 · +1 分' : '时间到 · 无人猜中';
        v.log.append(el('b','atelier-result',result));
      }
      for (const g of log.filter(g=>!g.ok).slice(-3).reverse()) {
        const item = el('div','atelier-slip');
        item.append(el('small','',gnick(g.uid)+(v.anime?' · 挥空！':' · 未猜中')),
                    el('b','',g.text));
        v.log.append(item);
      }
      if (!log.length && !v.ended) v.log.append(el('span','atelier-empty','等待第一条猜词'));
    }
    const scores = Object.entries(s.scores||{}).map(([id,n])=>gnick(+id)+' '+n+' 分').join('　 /　');
    v.score.textContent='积分　'+scores;
    const strokes = s.strokes || [];
    v.ctx.clearRect(0,0,400,300);
    for (const stroke of strokes) line(v.ctx,stroke);
    for (const pending of v.outbox) {
      if (pending.clear) v.ctx.clearRect(0,0,400,300);
      else for (const stroke of pending.lines) line(v.ctx,stroke);
    }
    if (v.pen) for (const stroke of v.pen.segments) line(v.ctx,stroke);
  }
  function render(box,s) {
    const room = state.gst?.room;
    if (!room) return;
    // The common panel clears #gmain for every public and private frame. Keep this
    // game's canvas and IME input connected while the same round is on screen.
    let host = box;
    if (box.id === 'gmain') {
      box.append(el('span','atelier-anchor'));
      host = box.nextElementSibling;
      if (!host?.classList.contains('atelier-viewport')) {
        host = el('div','atelier-viewport');
        box.after(host);
        const watch = new MutationObserver(() => {
          if (!box.querySelector('.atelier-anchor')) {host.remove(); watch.disconnect();}
        });
        watch.observe(box,{childList:true});
      }
    }
    const key = JSON.stringify([state.groom,room.round,state.uid,state.token,s.round,s.drawer_uid,s.status,
                                room.status,isMember(room),gameAppearance()]);
    if (host.atelierKey !== key) {
      host.atelierKey=key;
      host.atelierView=build(room,s);
      host.replaceChildren(host.atelierView.root);
    }
    update(host.atelierView,room,s);
  }
  return {render};
})();
"""

WEB_CSS=r"""
#gmain:has(>.atelier-anchor){display:none}
.atelier-viewport{display:none;min-height:0;overflow:auto;overscroll-behavior:contain}
#gmain:has(>.atelier-anchor)+.atelier-viewport{display:block}
.atelier-table{
 --ink:#263d35;--muted:#55645a;--rule:#ada994;--paper:#fbf7e9;--accent:#245443;
 color:var(--ink);background:#e9e5d4;border:1px solid #9b9b83;border-radius:9px;overflow:hidden;
 font:14px/1.45 "Noto Sans CJK SC","Microsoft YaHei",sans-serif;isolation:isolate
}
.atelier-table *{box-sizing:border-box}
.atelier-head{
 display:flex;align-items:center;position:relative;overflow:hidden;min-height:88px;
 background:repeating-linear-gradient(0deg,transparent 0 22px,#6d81691c 22px 23px),#f3edda;
 border-bottom:1px solid var(--rule)
}
.atelier-title{position:relative;z-index:1;padding:13px 22px;width:70%}
.atelier-title h3{font:700 clamp(25px,4vw,37px)/1.15 "Noto Serif CJK SC",SimSun,serif;letter-spacing:.08em;color:inherit;margin:4px 0 0}
.atelier-meta{display:flex;align-items:center;gap:9px;margin:0;font-size:12px;font-weight:650;letter-spacing:.06em}
.atelier-meta span{border-left:1px solid currentColor;padding-left:9px;max-width:70%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.atelier-print{position:absolute;inset:0 0 0 auto;width:35%;height:100%;object-fit:cover;object-position:48% 53%;clip-path:polygon(13% 0,100% 0,100% 100%,0 100%);mix-blend-mode:multiply}
.atelier-body{
 display:grid;grid-template-columns:minmax(0,3fr) minmax(135px,1fr);grid-template-areas:"paper rail" "controls rail";
 align-items:start;gap:12px 16px;padding:18px 16px 12px
}
.atelier-pad{
 grid-area:paper;min-width:0;position:relative;background:white;border:1px solid #b7b29e;
 box-shadow:1px 3px #f8f5e9,2px 4px #b7b29e,3px 6px #f8f5e9,4px 7px 6px #4a4a353b
}
.atelier-pad:before,.atelier-pad:after{content:"";width:43px;height:13px;position:absolute;top:-6px;background:#d7ba79a8;transform:rotate(-7deg);pointer-events:none;z-index:1}
.atelier-pad:before{left:5%}.atelier-pad:after{right:5%;transform:rotate(6deg)}
.atelier-canvas{display:block;width:100%;height:auto;aspect-ratio:4/3;background:white;touch-action:pan-y}
.atelier-live-pen{touch-action:none;cursor:crosshair}
.atelier-rail{grid-area:rail;display:grid;min-width:0;gap:16px}
.atelier-card{background:var(--paper);border:1px solid var(--rule);padding:12px 13px 15px;box-shadow:2px 3px 0 #615d4023;position:relative}
.atelier-card-label,.atelier-feedback h4{font-size:12px;font-weight:700;letter-spacing:.08em;color:var(--muted);margin:0}
.atelier-card-label:before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;background:#b9563c;margin-right:7px;box-shadow:inset -2px -2px #0002}
.atelier-word{display:block;margin-top:6px;color:var(--ink);font:700 23px/1.4 "Noto Serif CJK SC",SimSun,serif;overflow-wrap:anywhere}
.atelier-feedback h4{border-bottom:1px solid var(--rule);padding-bottom:4px}
.atelier-slip{padding:7px 0;border-bottom:1px dashed var(--rule);overflow-wrap:anywhere}
.atelier-slip small,.atelier-empty{display:block;color:var(--muted);font-size:12px}
.atelier-slip b{display:block;font-size:15px}
.atelier-empty{margin-top:8px}
.atelier-result{display:block;margin:8px 0 2px;color:var(--accent);font-size:16px}
.atelier-controls{grid-area:controls;min-width:0}.atelier-controls:empty{display:none}
.atelier-tools,.atelier-guess{display:flex;align-items:center;gap:5px}
.atelier-tools{background:#d8d0b8;border:1px solid #a7a086;border-radius:8px;padding:3px 4px;box-shadow:inset 0 2px 4px #5c573b1f;flex-wrap:wrap}
.atelier-palette,.atelier-nibs{display:flex;align-items:center;justify-content:space-evenly}
.atelier-palette{flex:1}.atelier-nibs{border-left:1px solid #9c947a;padding-left:4px}
#gpanel .atelier-viewport .atelier-table button{cursor:pointer;color:var(--ink);border:0;box-shadow:none;padding:0;margin:0;background:transparent;display:grid;place-items:center;position:relative;touch-action:manipulation}
.atelier-table button:focus-visible{outline:3px solid var(--accent);outline-offset:-2px}
.atelier-color,.atelier-width,.atelier-clear{width:33px;height:40px;border-radius:5px}
.atelier-color:before{content:"";width:23px;height:21px;border-radius:45% 55% 48% 52%;background:radial-gradient(ellipse at 30% 22%,#fff5,transparent 48%),var(--pigment);box-shadow:0 0 0 2px #f7f1dc,0 0 0 3px #7a735a,inset 0 -3px 3px #0003}
.atelier-color[aria-pressed=true]:after{content:"";width:7px;height:4px;border:solid white;border-width:0 0 2px 2px;transform:rotate(-45deg);position:absolute;filter:drop-shadow(0 1px 1px #333)}
.atelier-width:before{content:"";width:var(--nib);height:21px;background:var(--ink);border-radius:80% 30% 70% 30%;transform:rotate(34deg)}
#gpanel .atelier-viewport .atelier-tools .atelier-width[aria-pressed=true]{background:#fbf4df;box-shadow:inset 0 0 0 1px #a69b7f}
.atelier-rubber{display:block;width:22px;height:15px;background:linear-gradient(90deg,#e3a496 0 37%,#eacbb3 37% 48%,#86a193 48%);border:1.5px solid #5e6352;border-radius:3px;transform:rotate(-32deg);box-shadow:0 2px 0 #9e967a}
.atelier-guess{padding:4px 5px 4px 12px;background:var(--paper);border:1px solid var(--rule);border-radius:6px}
.atelier-guess:focus-within{outline:2px solid var(--accent)}
.atelier-guess input{font:inherit;font-size:16px;min-width:0;width:100%;background:transparent;color:var(--ink);outline:0;border:0;padding:8px 0}
.atelier-guess input::placeholder{color:var(--muted)}
#gpanel .atelier-viewport .atelier-guess .atelier-send{background:var(--accent);width:44px;height:40px;flex:none;border-radius:4px}
.atelier-plane{width:24px;height:22px;background:#fff9e9;clip-path:polygon(0 40%,100% 0,77% 97%,48% 65%,35% 88%,35% 57%,82% 17%,28% 51%);display:block}
.atelier-foot{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 12px;background:var(--paper);border-top:1px solid var(--rule)}
.atelier-scores{color:var(--muted);font-size:12px;font-weight:600;overflow-wrap:anywhere}
#gpanel .atelier-viewport .atelier-foot .atelier-history{display:flex;align-items:center;gap:6px;min-height:32px;flex:none;background:transparent;border:0;box-shadow:none;font-family:inherit;font-size:12px;font-weight:600;line-height:1.3;color:var(--ink)}
.atelier-history:after{content:"";width:6px;height:6px;border:solid currentColor;border-width:0 1.5px 1.5px 0;transform:rotate(45deg) translateY(-2px)}
.atelier-history[aria-expanded=true]:after{transform:rotate(225deg)}
#gpanel .card:has(.atelier-anchor):not(:has(.atelier-history[aria-expanded=true])) #glog{display:none}
#gpanel .card:has(.atelier-anchor) #glog{max-height:12vh;overflow:auto}
.atelier-comic{
 --ink:#19223b;--muted:#34415a;--rule:#252c43;--accent:#253eaa;--paper:#fffae9;
 border:2px solid var(--ink);border-radius:2px;background:radial-gradient(#32538435 .9px,transparent 1.2px) 0 0/5px 5px,#c9e5e1
}
.atelier-comic .atelier-head{background:repeating-linear-gradient(-65deg,transparent 0 12px,#15268c50 12px 15px),#233fa8;color:white;border-bottom:3px solid var(--ink)}
.atelier-comic .atelier-title h3{font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;font-weight:1000;letter-spacing:-.035em;transform:skew(-8deg);text-shadow:2px 2px 0 #17223a,4px 4px 0 #ed715a}
.atelier-comic .atelier-meta{color:#ffea88}.atelier-comic .atelier-print{mix-blend-mode:normal;width:36%;object-position:55% 49%}
.atelier-comic .atelier-pad{border:2px solid var(--ink);box-shadow:4px 4px var(--ink)}
.atelier-comic .atelier-pad:before,.atelier-comic .atelier-pad:after{width:27px;height:18px;background:#ffdf52;clip-path:polygon(0 70%,37% 0,45% 52%,100% 30%,55% 100%);top:-10px}
.atelier-comic .atelier-card{border:2px solid var(--ink);background:#ffe56f;transform:rotate(-1deg);box-shadow:3px 3px var(--ink)}
.atelier-comic .atelier-word{font-family:inherit;font-weight:900}
.atelier-comic .atelier-card-label:before{border-radius:0;box-shadow:none;transform:skew(-15deg);background:var(--ink)}
.atelier-comic .atelier-feedback h4{display:inline-block;background:var(--ink);color:#fff;padding:2px 9px;transform:skew(-6deg)}
.atelier-comic .atelier-slip,.atelier-comic .atelier-result{padding:7px 10px;background:var(--paper);border:1.5px solid var(--ink);border-radius:10px 10px 10px 0;margin-top:7px;box-shadow:2px 2px var(--ink)}
.atelier-comic .atelier-result{background:#ffe56f;transform:rotate(-1deg)}
.atelier-comic .atelier-tools,.atelier-comic .atelier-guess{background:#fffae9;border:2px solid var(--ink);border-radius:2px;box-shadow:3px 3px var(--ink)}
.atelier-comic .atelier-color:before{border-radius:3px;width:21px;height:23px;transform:skew(-9deg);box-shadow:inset 0 -5px #0003,2px 2px var(--ink),0 0 0 1px var(--ink)}
#gpanel .atelier-viewport .atelier-comic .atelier-width[aria-pressed=true]{background:#ffe56f;box-shadow:inset 0 0 0 1px var(--ink)}
.atelier-comic .atelier-rubber{border-color:var(--ink);background:linear-gradient(90deg,#ff8468 0 46%,#fff4c3 46% 54%,#516dcc 54%);box-shadow:1px 2px var(--ink)}
.atelier-comic .atelier-foot{border-top:2px solid var(--ink)}
@media(prefers-reduced-motion:no-preference){.atelier-comic .atelier-title{animation:atelier-arrive .22s ease-out}.atelier-comic .atelier-result{animation:atelier-arrive .16s ease-out}}
@keyframes atelier-arrive{from{transform:translateX(-7px);opacity:.65}to{transform:translateX(0);opacity:1}}
@media(max-width:690px){
 .atelier-title{padding:10px 12px}.atelier-head{min-height:68px}.atelier-title h3{font-size:25px}
 .atelier-body{grid-template-columns:minmax(0,1fr);grid-template-areas:"note" "paper" "controls" "feedback";gap:9px;padding:10px}
 .atelier-rail{display:contents}.atelier-card{grid-area:note;display:flex;align-items:center;gap:12px;padding:4px 9px;min-width:0}
 .atelier-word{font-size:18px;margin:0}.atelier-comic .atelier-card{transform:none}
 .atelier-feedback{grid-area:feedback;min-width:0}.atelier-feedback h4{font-size:11px}
 .atelier-guesses{display:flex;align-items:flex-start;flex-wrap:wrap;gap:4px 8px}
 .atelier-slip,.atelier-comic .atelier-slip,.atelier-comic .atelier-result{display:flex;align-items:baseline;gap:5px;padding:3px 6px;margin:3px 0 0;max-width:100%}
 .atelier-empty{margin:3px 0 0}.atelier-foot{padding:0 9px}
 .atelier-tools{display:grid;grid-template-columns:1fr 44px;gap:0;padding:2px 5px}
 .atelier-palette{grid-column:1/-1;justify-content:space-around;border-bottom:1px solid #a9a28a}
 .atelier-nibs{border:0;padding:0;justify-content:space-evenly}
 .atelier-table .atelier-color,.atelier-table .atelier-width,.atelier-table .atelier-clear,.atelier-table .atelier-send{height:44px;width:44px}
 .atelier-table .atelier-width{width:30%}
}
@media(min-width:691px){.atelier-viewport{max-width:1050px;width:100%;align-self:center}.atelier-pad{max-height:56vh;width:min(100%,74.667vh);justify-self:center}}
"""
