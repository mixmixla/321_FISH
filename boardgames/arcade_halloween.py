"""Orchard club: a true-state fruit table for the existing slow-turn rules.

Every rule card contains ONE fruit. Five-slot tracks count the public area;
portraits are decorative player seats, never fruit values or private cards.
"""
from boardgames.card_table_tk import art as _base_art, box, text, hit

ATLAS = "arcade-orchard.webp"
FRUITS = ("🍓", "🍋", "🍊", "🍌", "🍎")
NAMES = ("草莓", "柠檬", "橙子", "香蕉", "苹果")
GOLD = "#bb914a"
INK, CREAM, GREEN, RED = "#264b42", "#fff5de", "#244e43", "#b94252"


def art(cv, filename, index, cols, rows, rect, contain=False):
    if filename == ATLAS and index == 8:
        canvas, scale = (cv.canvas, cv.scale) if isinstance(cv, _Scaled) else (cv, 1)
        if isinstance(getattr(canvas, '_w', None), str):
            from PIL import Image, ImageOps, ImageTk
            from boardgames.gallery import resource_path
            a, b, c, d = rect
            size = max(8, round(c-a)), max(8, round((d-b)*scale))
            cache = getattr(canvas, '_orchard_bell_cache', None)
            if cache is None: cache = canvas._orchard_bell_cache = {}
            if size not in cache:
                with Image.open(resource_path('arcade-bell.png')) as source:
                    pixels = ImageOps.contain(source.convert('RGBA'), size, Image.Resampling.LANCZOS)
                if len(cache)>8: cache.clear()
                cache[size] = ImageTk.PhotoImage(pixels, master=canvas)
            canvas.create_image((a+c)/2, (b+d)*scale/2, image=cache[size], tags='card-illustration')
            return True
    if isinstance(cv, _Scaled):
        a, b, c, d = rect
        return _base_art(cv.canvas, filename, index, cols, rows,
                         (a, b*cv.scale, c, d*cv.scale), contain)
    return _base_art(cv, filename, index, cols, rows, rect, contain)


class _Scaled:
    def __init__(self, canvas, scale):
        object.__setattr__(self, "canvas", canvas)
        object.__setattr__(self, "scale", scale)

    def __getattr__(self, name):
        if name.startswith("create_"):
            def draw(*args, **kwargs):
                coords = [a*self.scale if i%2 else a for i, a in enumerate(args)]
                if "font" in kwargs:
                    family, size, *rest = kwargs["font"]
                    kwargs["font"] = (family, max(7, round(size*self.scale)), *rest)
                return getattr(self.canvas, name)(*coords, **kwargs)
            return draw
        return getattr(self.canvas, name)

    def __setattr__(self, name, value):
        setattr(self.canvas, name, value)


def players(st):
    return st.get("players") or [int(u) for u in (st.get("score") or {})]


def allowed(st, me, room=None, connected=True):
    room = room or {}
    members = room.get("players", players(st))
    return (connected is not False and me is not None and me in members
            and me not in room.get("spectators", []) and st.get("turn") == me
            and st.get("status") != "ended" and st.get("winner_uid") is None
            and room.get("status", "playing") == "playing")


def _fruit(cv, f, rect):
    if f not in FRUITS:
        return
    i = FRUITS.index(f)
    if not art(cv, ATLAS, i+3, 3, 3, rect, contain=True):
        text(cv, (rect[0]+rect[2])/2, (rect[1]+rect[3])/2, NAMES[i], 9, INK, "center")


def paint(cv, st, me, nick, submit, repaint, ui, priv, w, h):
    if h < 430:
        return _compact(cv, st, me, nick, submit, repaint, ui, priv, w, h)
    import math
    import time
    ui["orchard_hits"] = []
    if isinstance(getattr(cv, "_w", None), str):
        cv._orchard_ui = ui
        for key, op in (("f", "flip"), ("b", "slap"), ("p", "pass")):
            cv.bind("<KeyPress-"+key+">", lambda event, op=op: key_action(cv._orchard_ui, op))
    box(cv, (0, 0, w, h), CREAM, CREAM)
    box(cv, (0, 0, w, 54), GREEN, GREEN)
    text(cv, 14, 19, "果园社团 / 德国心脏病", 13, CREAM, bold=True)
    seats=players(st);room=ui.get("room") or {};ended=st.get("status")=="ended" or st.get("winner_uid") is not None
    observer=me not in seats or me in room.get("spectators",[])
    enabled=allowed(st,me,room,ui.get("connected",True))
    label=(nick(st["winner_uid"])+" 获胜" if st.get("winner_uid") is not None else "收牌同分 · 平局") if ended else ("轮到你" if enabled else "轮到 "+nick(st.get("turn")))
    text(cv,14,42,("旁观席 · " if observer else "")+label+" · 同类恰好5个拍铃",9,"#d7e7c9")
    sw=(w-24)/max(1,len(seats));seat_centers={}
    for i,uid in enumerate(seats):
        x=12+i*sw;size=min(45,sw-12);seat_centers[uid]=(x+sw/2,92)
        box(cv,(x,63,x+sw-5,133),"#e7edd9" if uid==st.get("turn") else "#f5e9d0",GOLD if uid==me else "#dac8a6",2 if uid==me else 1)
        art(cv,ATLAS,i%3,3,3,(x+4,66,x+4+size,66+size))
        tx=x+size+10 if sw>=150 else x+4;ty=81 if sw>=150 else 118
        text(cv,tx,ty,nick(uid)[:5]+("·我" if uid==me else ""),9,INK,bold=True)
        score=st.get('score',{}).get(str(uid),0)
        if sw>=150:text(cv,tx,ty+20,"得分 "+str(score),10,INK,bold=True)
        else:text(cv,x+sw-9,118,score,9,RED,"e",True)
        dx=x+sw-40 if sw>=150 else x+sw-30;dy=74 if sw>=150 else 79
        for shift in (3,1,0):box(cv,(dx+shift,dy+shift,dx+26+shift,dy+36+shift),"#d8b97d","#927343")
        box(cv,(dx+4,dy+4,dx+22,dy+32),GREEN,"#fff4d6")
        text(cv,dx+13,dy+17,"✦",11,CREAM,"center")
        text(cv,dx+13,dy+47,st.get('left',{}).get(str(uid),0),8,INK,"center")
        if uid==me and enabled and not st.get('flipped'):ui['orchard_hits'].append((dx-3,dy-3,dx+32,dy+54,'flip'))
    cy=(145+h-99)/2;bell=min(w*.31,(h-195)*.72,195);cx=w/2
    cv.create_oval(cx-bell*.67,cy-bell*.55,cx+bell*.67,cy+bell*.68,fill='#ebdbb8',outline='#d5bd86',width=2)
    # Public cards are grouped by the actual flipper, never guessed from position.
    cards=st.get('area_cards') or [{'fruit':f,'uid':None} for f in st.get('area',[])]
    groups=[(u,[c['fruit'] for c in cards if c.get('uid')==u]) for u in seats]
    unknown=[c['fruit'] for c in cards if c.get('uid') not in seats]
    if unknown:groups.append((None,unknown))
    rows=max(1,math.ceil(len(groups)/2));ph=min(104,(h-207)/rows-7);pw=min(74,w*.15)
    for i,(uid,fruits) in enumerate(groups):
        side=i%2;row=i//2;px=w*(.17 if side==0 else .83)-pw/2
        py=149+row*((h-211)/rows)+(h-211)/rows/2-ph/2
        if not fruits:
            cv.create_rectangle(px,py,px+pw,py+ph,outline='#d9c7a3',dash=(3,3))
        for j,f in enumerate(fruits[-3:]):
            xx=px+j*4;yy=py-j*4
            box(cv,(xx,yy,xx+pw,yy+ph),'#fffef5','#b39b70',1)
            _fruit(cv,f,(xx+4,yy+5,xx+pw-4,yy+ph-8))
        text(cv,px+pw/2,py+ph+14,('公共牌' if uid is None else nick(uid)[:6])+' · '+str(len(fruits))+'张',8,INK,'center')
    art(cv,ATLAS,8,3,3,(cx-bell/2,cy-bell/2,cx+bell/2,cy+bell/2),contain=True)
    text(cv,cx,cy+bell*.48,'拍铃收牌' if st.get('can_slap') else '拍铃',10,RED,'center',True)
    if enabled and st.get('flipped'):ui['orchard_hits'].append((cx-bell/2,cy-bell/2,cx+bell/2,cy+bell/2,'slap'))
    last=st.get('last_action') or {};signature=(last.get('op'),last.get('uid'),last.get('value'),tuple(st.get('area') or []),tuple((st.get('score') or {}).values()))
    if ui.get('orchard_last_signature')!=signature:
        ui['orchard_last_signature']=signature
        if last.get('op')=='slap_ok':ui['orchard_flight']={'start':time.monotonic(),'uid':last.get('uid'),'cards':(ui.get('orchard_previous_area') or [])[-3:]}
    ui['orchard_previous_area']=list(st.get('area') or [])
    if last.get('op') in ('slap_ok','slap_bad'):
        feedback=nick(last.get('uid'))+(' 收走 '+str(last.get('value'))+' 张！' if last.get('op')=='slap_ok' else ' 空拍 · 扣1分')
        text(cv,cx,151,feedback,10,RED,'center',True)
    flight=ui.get('orchard_flight')
    if flight:
        t=min(1,(time.monotonic()-flight['start'])/.7)
        if t<1:
            target=seat_centers.get(flight['uid'],(cx,90))
            for i,f in enumerate(flight['cards']):
                fx=cx+(target[0]-cx)*t+i*8;fy=cy+(target[1]-cy)*t-math.sin(t*math.pi)*40
                box(cv,(fx-15,fy-20,fx+15,fy+20),'#fffdf2','#c4973c');_fruit(cv,f,(fx-13,fy-18,fx+13,fy+18))
            schedule=ui.get('_schedule_repaint')
            if callable(schedule):schedule(40)
    py=h-82
    cv.create_oval(cx-17,py-15,cx+17,py+19,fill=GREEN if enabled and st.get('flipped') else '#d4d5c2',outline='#bba375',width=2)
    text(cv,cx,py+2,'→',18,CREAM,'center')
    text(cv,cx+26,py+2,'结束回合',8,INK)
    if enabled and st.get('flipped'):ui['orchard_hits'].append((cx-22,py-20,cx+78,py+23,'pass'))
    counts=st.get('counts') or {};cw=(w-24)/5
    for i,f in enumerate(FRUITS):
        x=12+i*cw;n=counts.get(f,0)
        if n==5:box(cv,(x,h-51,x+cw-4,h-11),'#f4dca0','#bb914a',2)
        _fruit(cv,f,(x+2,h-48,x+31,h-19));text(cv,x+37,h-33,n,13,RED if n==5 else INK,bold=True)
        text(cv,x+37,h-16,'/ 5',7,INK)
    text(cv,12,h-4,'每张1个水果 · F翻牌 / B拍铃 / P结束',7,'#768168')


def click(ui, x, y):
    if not allowed(ui.get("state") or {}, ui.get("me"), ui.get("room"), ui.get("connected", True)):
        return
    for rect in ui.get("orchard_hits", []):
        if hit(rect[:4], x, y):
            op = rect[4]
            flipped = bool((ui.get("state") or {}).get("flipped"))
            if (op == "flip" and not flipped) or (op in ("slap", "pass") and flipped):
                ui["submit"]({"op": op})
            return


def key_action(ui, op):
    if ui.get("game") != "halloween":
        return
    for rect in ui.get("orchard_hits", []):
        if rect[-1] == op:
            click(ui, (rect[0]+rect[2])/2, (rect[1]+rect[3])/2)
            return "break"


def _compact(cv, st, me, nick, submit, repaint, ui, priv, w, h):
    """A proxy maps only Y coordinates; artwork is decoded at physical size."""
    # art() uses the mapped image rectangle size, so scale it before decoding.
    proxy = _Scaled(cv, h/430)
    paint(proxy, st, me, nick, submit, repaint, ui, priv, w, 430)
    ui["orchard_hits"] = [(a, b*h/430, c, d*h/430, op) for a, b, c, d, op in ui["orchard_hits"]]


WEB_JS = r"""
const OrchardTable=(()=>{
 const fruits=['🍓','🍋','🍊','🍌','🍎'],names=['草莓','柠檬','橙子','香蕉','苹果'];
 function el(tag,cls,label){const e=document.createElement(tag);e.className=cls||'';if(label!=null)e.textContent=label;return e;}
 function art(i,label){const e=el('span','orch-art');e.style.backgroundPosition=(i%3*50)+'% '+(Math.floor(i/3)*50)+'%';e.setAttribute('role','img');e.setAttribute('aria-label',label);e.dataset.art=i;if(i>=3&&i<8)e.style.setProperty('--fruit-x',((i-3)*25)+'%');return e;}
 function members(s){return s.players||Object.keys(s.score||{}).map(Number);}
 function allowed(s){const r=state.gst&&state.gst.room||{};return state.uid!=null&&(r.players||members(s)).includes(state.uid)&&!(r.spectators||[]).includes(state.uid)&&s.turn===state.uid&&s.winner_uid==null&&s.status!=='ended'&&r.status==='playing';}
 function card(f){const e=el('span','orch-card'),i=fruits.indexOf(f);e.dataset.fruit=f;if(i>=0)e.append(art(i+3,names[i]));return e;}
 function render(box,s){
  const captured={room:state.gst&&state.gst.room,round:state.gst&&state.gst.room&&state.gst.room.round,uid:state.uid,token:state.token,rid:state.groom};const current=()=>state.gst&&state.gst.room===captured.room&&state.gst.state===s&&state.gst.room.round===captured.round&&state.uid===captured.uid&&state.token===captured.token&&state.groom===captured.rid;
  const root=el('section','orch-table'),on=allowed(s),people=members(s),last=s.last_action||{},ended=s.status==='ended';
  // Keep the factual flip/count log; the extra verdict would reveal the decision.
  for(const line of document.querySelectorAll('#glog .glogl')){
    if(line.textContent==='🔔 桌上有凑齐 5 个的水果！可拍铃收牌！')line.remove();
  }
  const header=el('header','orch-header'),heading=el('div','orch-heading');
  heading.append(el('h3','orch-title-plain','德国心脏病'),el('h3','orch-title-anime','水果擂台'),
    el('p','orch-hint',ended?(s.winner_uid!=null?gnick(s.winner_uid)+' 获胜':'收牌同分 · 平局'):
      (people.includes(state.uid)?'轮到 '+gnick(s.turn):'旁观席')+' · 同类恰好5个拍铃'));
  const print=el('div','orch-print');print.setAttribute('aria-hidden','true');
  print.append(card('🍋'),card('🍓'));header.append(heading,print);root.append(header);
  function action(op,label){
    const b=el('button','orch-action');b.type='button';b.dataset.op=op;b.setAttribute('aria-label',label);
    b.disabled=!on||(op==='flip'?!!s.flipped:!s.flipped);
    b.onclick=()=>{if(current()&&allowed(s)&&((op==='flip'&&!s.flipped)||(op!=='flip'&&s.flipped)))gameAPI('action',{room_id:state.groom,action:{op}});};
    return b;
  }
  const seats=el('div','orch-seats');
  people.forEach((u,i)=>{
    const seat=el('article','orch-seat'+(u===s.turn?' orch-turn':''));
    const info=el('div','orch-player');
    info.append(el('b','',gnick(u)+(u===state.uid?' · 我':'')),el('small','','得分 '+((s.score||{})[u]||0)));
    const deck=u===state.uid?action('flip','翻开自己的牌堆'):el('div','orch-deck');
    deck.classList.add('orch-deck');
    deck.append(el('i','orch-deck-back'),el('small','','余 '+((s.left||{})[u]||0)));
    seat.append(info,deck);seats.append(seat);
  });root.append(seats);
  const stage=el('div','orch-stage');stage.setAttribute('aria-label','中央桌铃与各家真实翻牌堆');
  const area=s.area_cards||((s.area||[]).map(f=>({fruit:f,uid:null}))),groups=people.map(u=>({u,items:area.filter(c=>c.uid===u).map(c=>c.fruit)})),unknown=area.filter(c=>!people.includes(c.uid)).map(c=>c.fruit);if(unknown.length)groups.push({u:null,items:unknown});const rows=Math.max(1,Math.ceil(groups.length/2));
  stage.style.setProperty('--rows',rows);
  groups.forEach((g,i)=>{
    const pile=el('div','orch-pile');pile.dataset.owner=g.u==null?'public':g.u;
    pile.style.gridColumn=i%2?'3':'1';pile.style.gridRow=Math.floor(i/2)+1;
    const stack=el('div','orch-stack');
    g.items.slice(-3).forEach((f,j)=>{const c=card(f);c.style.setProperty('--layer',j);stack.append(c);});
    if(!g.items.length)stack.classList.add('empty');
    pile.append(stack,el('small','',(g.u==null?'公共牌':gnick(g.u))+' · '+g.items.length+'张'));stage.append(pile);
  });
  const bell=action('slap','拍中央桌铃');bell.classList.add('orch-bell');
  bell.append(art(8,'实体桌铃'),el('b','','拍铃'));stage.append(bell);
  if(last.op==='slap_ok'||last.op==='slap_bad')root.append(el('strong','orch-feedback',gnick(last.uid)+(last.op==='slap_ok'?' 收走 '+last.value+' 张！':' 空拍 · 扣1分')));
  const sig=JSON.stringify([state.groom,last,s.score,s.area]);if(state.orchardSig!==sig){if(last.op==='slap_ok'){state.orchardFlight={until:Date.now()+800,cards:(state.orchardPrev||[]).slice(-3)};}state.orchardSig=sig;}state.orchardPrev=s.area||[];
  if(state.orchardFlight&&Date.now()<state.orchardFlight.until)state.orchardFlight.cards.forEach((f,i)=>{const c=card(f);c.classList.add('orch-flight');c.style.animationDelay=(i*.04)+'s';stage.append(c);});
  root.append(stage);const pass=action('pass','结束本回合');pass.classList.add('orch-pass');pass.append(el('i','','→'),el('small','','结束回合'));
  const counts=el('div','orch-counts');fruits.forEach((f,i)=>{const n=Number((s.counts||{})[f])||0,t=el('div','orch-count');t.dataset.fruit=f;t.dataset.count=n;t.append(art(i+3,names[i]),el('b','',String(n)),el('small','','/5'));counts.append(t);});root.append(counts,pass,el('small','orch-rule','每张1个水果 · 点自己的牌堆翻牌，点中央桌铃收牌'));box.append(root);
 }
 return {render};
})();
"""

WEB_CSS = r"""
#gmain:has(.orch-table){max-height:calc(90vh - 132px)}
.orch-table{--ink:#193f34;--paper:#f8f4e8;--trim:#c9bfa7;--cloth:#245949;--gold:#d8be81;color:var(--ink);background:var(--paper);border:1px solid var(--trim);padding:10px;border-radius:10px;container-type:inline-size}
.orch-header{position:relative;isolation:isolate;overflow:hidden;display:flex;align-items:center;min-height:96px;border:1px solid #acaa87;background:repeating-linear-gradient(0deg,transparent 0 3px,#bda67312 4px),#eae5cd}
.orch-heading{z-index:1;padding:12px 5%;border-left:5px solid #a74f35;margin-left:12px}
.orch-header h3{font:900 clamp(25px,5cqw,38px)/1.15 "Noto Serif CJK SC",SimSun,serif;letter-spacing:.06em;color:var(--ink);margin:0}
.orch-header .orch-title-anime{display:none}.orch-hint{margin:6px 0 0;font-size:12px;font-weight:650}
.orch-art{display:block;background-image:url('/game-art/arcade-orchard.webp');background-size:300% 300%;aspect-ratio:1;flex-shrink:0}
.orch-print{position:absolute;right:7%;width:140px;top:20px;transform:rotate(13deg)}
.orch-print .orch-card{width:70px;height:94px;transform:rotate(-25deg)}.orch-print .orch-card+.orch-card{left:55px;top:-8px;transform:rotate(7deg)}
.orch-seats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(135px,45%),1fr));gap:6px;margin:8px 0}
.orch-seat{min-width:0;display:flex;align-items:center;justify-content:space-between;border:1px solid var(--trim);border-left:4px solid var(--trim);background:#fffaf0;padding:3px 10px;gap:4px;border-radius:4px}.orch-turn{border-left-color:#a55136}
.orch-player{overflow:hidden}.orch-player b,.orch-player small,.orch-deck small,.orch-pile small{display:block}.orch-player b,.orch-pile small{white-space:nowrap;text-overflow:ellipsis;overflow:hidden}.orch-player b{font-size:14px}.orch-player small,.orch-deck small{font-size:11px;font-variant-numeric:tabular-nums}
#gmain .orch-action,.orch-deck{background:transparent;border:0;box-shadow:none;padding:0;color:inherit;line-height:1.25;font-family:inherit;touch-action:manipulation}
#gmain .orch-action{cursor:pointer}#gmain .orch-action:disabled{opacity:1;cursor:default}
.orch-deck{display:grid;justify-items:center;align-content:center;gap:4px;min-width:48px;min-height:56px;text-align:center}
.orch-deck-back{position:relative;display:grid;place-items:center;width:25px;height:33px;background:repeating-linear-gradient(45deg,#33594c 0 2px,#214638 2px 5px);border:3px double #e9d8a8;border-radius:3px;box-shadow:1px 2px #f7f1dd,2px 3px #817657,3px 4px #e9d6af}.orch-deck-back:after{content:"";width:13px;height:13px;border:1px solid #eed9a0;border-radius:50%;background:repeating-conic-gradient(#e8d5a2 0 8deg,transparent 9deg 54deg)}
.orch-stage{position:relative;isolation:isolate;display:grid;grid-template-columns:minmax(0,1fr) 36% minmax(0,1fr);align-items:center;gap:14px 0;padding:22px 6%;border:5px solid #865f40;border-radius:21px;box-shadow:inset 0 0 0 1px #d3bd84,inset 0 0 20px #0a241c99;background:radial-gradient(ellipse at 50% 40%,#386e58,transparent 76%),repeating-linear-gradient(53deg,#ffffff05 0 1px,transparent 2px 4px),var(--cloth);color:#fff7dc}
.orch-stage:before{content:"";position:absolute;inset:10px;border:1px dashed #dbc9906b;border-radius:12px;pointer-events:none;z-index:-1}
.orch-pile{text-align:center;min-width:0}.orch-stack,.orch-card{width:clamp(53px,12cqw,78px);aspect-ratio: .72}.orch-stack{position:relative;margin:auto}
.orch-stack.empty{border:1px solid #d9d1af66;border-radius:5px;background:#103e3429}
.orch-card{position:absolute;display:grid;place-items:center;background:#fcf8ed;border:1px solid #c7bda6;border-radius:6px;box-shadow:1px 3px 5px #14251952;box-sizing:border-box;transform:translate(calc(var(--layer,0)*2px),calc(var(--layer,0)*-2px)) rotate(calc((var(--layer,0) - 1)*3deg))}
.orch-card:before,.orch-card:after{content:"";position:absolute;width:6px;height:6px;border-color:#ad8150;border-style:solid}.orch-card:before{left:4px;top:4px;border-width:1px 0 0 1px}.orch-card:after{right:4px;bottom:4px;border-width:0 1px 1px 0}.orch-card .orch-art{width:88%;mix-blend-mode:multiply}
.orch-pile small{font-size:11px;margin-top:8px}
#gmain .orch-bell{grid-column:2;grid-row:1 / span var(--rows);position:relative;width:100%;max-width:170px;justify-self:center;color:inherit;text-align:center}
.orch-bell .orch-art{width:100%;background:url('/game-art/arcade-bell.png') center/contain no-repeat!important;filter:drop-shadow(0 5px 2px #09261a80)}.orch-bell b{display:block;font-size:13px;letter-spacing:.15em}
.orch-feedback{display:block;background:#efe2c5;border-left:4px solid #a15134;padding:4px 10px;font-size:13px;margin:6px 0}
.orch-counts{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));border-block:1px solid var(--trim);margin:8px 0 4px}
.orch-count{display:flex;align-items:center;justify-content:center;gap:3px;min-height:48px}.orch-count+.orch-count{border-left:1px solid var(--trim)}
.orch-count .orch-art{width:clamp(21px,6cqw,34px);mix-blend-mode:multiply}.orch-count b{font:700 21px/1 Georgia,serif}.orch-count small{font-size:10px}
#gmain .orch-pass{display:flex;gap:9px;align-items:center;justify-content:center;min-height:44px;margin:auto;color:var(--ink);font-weight:bold}.orch-pass i{font:700 18px/1 sans-serif}.orch-pass small{font-size:13px}#gmain .orch-pass:disabled{opacity:.55}.orch-rule{display:block;text-align:center;font-size:11px;color:var(--ink)}
#gmain .orch-action:focus-visible{outline:3px solid #e99e31;outline-offset:2px}
.orch-flight{left:46%;top:45%;width:36px;animation:orchard-take .7s ease-out forwards;pointer-events:none}@keyframes orchard-take{from{transform:translate(0,0) rotate(-12deg)}to{transform:translate(-70px,-130px) rotate(24deg);opacity:0}}
body[data-game-appearance="anime"] .orch-table{--ink:#191b29;--paper:#fff4cb;--trim:#232332;--cloth:#fcdd67;border:2px solid var(--ink);border-radius:2px;background:radial-gradient(#ddbd7744 .8px,transparent 1px) 0 0/5px 5px,var(--paper)}
body[data-game-appearance="anime"] .orch-header{border:2px solid var(--ink);min-height:110px;background:#fff2c2 url('/game-art/halloween-ring.webp') right 42%/72% auto no-repeat}
body[data-game-appearance="anime"] .orch-heading{align-self:stretch;display:grid;align-content:center;margin:0;padding:9px 11% 9px 3%;border:0;background:#ffe16c;clip-path:polygon(0 0,100% 0,84% 100%,0 100%)}
body[data-game-appearance="anime"] .orch-title-plain,body[data-game-appearance="anime"] .orch-print{display:none}
body[data-game-appearance="anime"] .orch-title-anime{display:block;font-family:"Noto Sans CJK SC",sans-serif;font-weight:1000;transform:skew(-8deg);text-shadow:2px 2px #fff,3px 3px #e75942}
body[data-game-appearance="anime"] .orch-seat{border:2px solid var(--ink);border-radius:0;box-shadow:2px 2px var(--ink);background:#fffbed}
body[data-game-appearance="anime"] .orch-turn{background:linear-gradient(108deg,#c5e9f4 76%,#fffbed 76%)}
body[data-game-appearance="anime"] .orch-deck-back{border:2px solid #232333;background:repeating-linear-gradient(-50deg,#264d96 0 4px,#3269ac 4px 7px);box-shadow:2px 2px #fcdf71,3px 3px #222}
body[data-game-appearance="anime"] .orch-deck-back:after{width:16px;height:22px;border:0;border-radius:0;background:#ffdc67;clip-path:polygon(52% 0,95% 0,65% 37%,96% 37%,10% 100%,32% 56%,4% 56%)}
body[data-game-appearance="anime"] .orch-stage{color:var(--ink);border:3px solid var(--ink);border-radius:0;box-shadow:2px 3px var(--ink);background:linear-gradient(177deg,transparent 0 12%,#212336 12% 13%,#ff6451 13% 15%,#222638 15% 16%,transparent 16% 80%,#222638 80% 81%,#fff 81% 83%,#222638 83% 84%,transparent 84%),radial-gradient(#b88339 1px,transparent 1.5px) 0 0/6px 6px,#ffe596}
body[data-game-appearance="anime"] .orch-stage:before{inset:0;border:none;background:repeating-conic-gradient(from 8deg at 50% 55%,transparent 0 12deg,#242238 12.6deg 13deg,transparent 13.3deg 20deg);mask-image:radial-gradient(ellipse,transparent 39%,black 100%)}
body[data-game-appearance="anime"] .orch-table .orch-art[data-art]:not([data-art="8"]){background-image:url('/game-art/halloween-fruits.webp');background-size:500% 100%;background-position:var(--fruit-x) center!important;mix-blend-mode:normal}
body[data-game-appearance="anime"] .orch-card{border:2px solid var(--ink);border-radius:1px;box-shadow:3px 3px var(--ink);background:linear-gradient(130deg,#ffcf59 0 13%,#202131 13% 15%,#fff9e9 15% 86%,#202131 86% 88%,#ee6451 88%)}body[data-game-appearance="anime"] .orch-card:before,body[data-game-appearance="anime"] .orch-card:after{display:none}
body[data-game-appearance="anime"] .orch-stack.empty{border:2px dashed #574d38;background:#fff8dc99;border-radius:0}
body[data-game-appearance="anime"] .orch-pile small,body[data-game-appearance="anime"] .orch-bell b{width:fit-content;max-width:100%;padding:1px 6px;margin-inline:auto;background:#fffbed;border:1px solid var(--ink);font-weight:800}
body[data-game-appearance="anime"] .orch-bell .orch-art{background-image:url('/game-art/halloween-gong.webp')!important}
body[data-game-appearance="anime"] .orch-counts{background:#fffbed;border:2px solid var(--ink)}body[data-game-appearance="anime"] .orch-count b{font-family:Impact,"Arial Black",sans-serif;font-style:italic}
body[data-game-appearance="anime"] .orch-feedback{background:#ffda62;border:2px solid var(--ink);transform:rotate(-.5deg)}
@container(max-width:440px){.orch-heading{padding:7px 2%;margin-left:6px}.orch-print{right:0;transform:scale(.78) rotate(13deg);transform-origin:right top}.orch-header{min-height:77px}.orch-stage{padding:21px 4%}.orch-count{gap:1px}.orch-count small{font-size:9px}.orch-count b{font-size:18px}body[data-game-appearance="anime"] .orch-header{min-height:82px}body[data-game-appearance="anime"] .orch-heading{padding-right:7%}.orch-hint{font-size:10px}}
@media(prefers-reduced-motion:reduce){.orch-flight{display:none}}
"""
