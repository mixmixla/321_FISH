"""UNO renderer body injected only in the existing UNO route."""
from boardgames.cards_pending_web import CARDS_PENDING_JS

WEB_CSS = r"""
body.hasBgArt #gpanel:has(.cu-table) > .card, #gpanel:has(.cu-table) > .card {width:min(920px,96vw);padding:12px;background:#f7f9f7;background-image:none}
#gpanel:has(.cu-table) #gmain {max-height:calc(90dvh - 56px);min-height:0;overflow:auto}
#gpanel:has(.cu-table) #glog {display:none}
.cu-table{
  --cu-surface:#f6f8f5;--cu-text:#1b3329;--cu-muted:#4b6659;--cu-border:#c5d6cb;
  --cu-board:#e8f0e9;--cu-panel:#fff;--cu-accent:#2d6b55;--cu-inverse:#fff;
  box-sizing:border-box;min-width:0;width:100%;padding:clamp(12px,2.5vw,24px);
  border:1px solid var(--cu-border);border-radius:14px;background:var(--cu-surface);color:var(--cu-text);
  font:14px/1.36 system-ui,"Microsoft YaHei UI",sans-serif;
}
.cu-heading{display:flex;justify-content:space-between;gap:12px;align-items:center;margin-bottom:14px}
.cu-heading h3{margin:1px 0 0;font-size:clamp(22px,3.2vw,32px);letter-spacing:.02em}
.cu-kicker{font-size:11px;letter-spacing:.15em;color:var(--cu-muted);font-weight:750}
.cu-turn-flag{border:1px solid var(--cu-border);border-radius:7px;background:var(--cu-panel);padding:6px 10px;font-size:12px}
.cu-turn-flag.cu-your-turn{background:var(--cu-accent);color:var(--cu-inverse);border-color:transparent}
.cu-seats{display:flex;gap:6px;flex-wrap:wrap}
.cu-seat{border:1px solid var(--cu-border);background:var(--cu-panel);padding:5px 9px;border-radius:7px;font-size:12px}
.cu-seat.turn{outline:1px solid var(--cu-accent);border-color:var(--cu-accent);font-weight:750}
.cu-center{position:relative;isolation:isolate;display:flex;justify-content:center;align-items:flex-start;
  gap:clamp(20px,6vw,64px);margin:14px 0 12px;padding:18px 10px 12px;
  border:1px solid var(--cu-border);border-radius:12px;background:var(--cu-board)}
.cu-pile{text-align:center;position:relative;z-index:1}
.cu-pile-label{color:var(--cu-muted);font-size:11px;font-weight:800;letter-spacing:.09em;margin-bottom:7px}
.cu-card{position:relative;display:inline-block;box-sizing:border-box;width:76px;height:112px;padding:4px;
  border:3px solid #fffaf0;border-radius:9px;box-shadow:0 3px 7px #07192335;
  vertical-align:top;overflow:hidden;color:#fff;font:700 14px system-ui,sans-serif;isolation:isolate}
.cu-card:not(:disabled){cursor:pointer}.cu-card:disabled{opacity:1;cursor:default}
.cu-card.cu-locked{filter:saturate(.72)}.cu-card.cu-yellow .cu-corner,.cu-card.cu-yellow .cu-action-name{color:#372701;text-shadow:none}.cu-card:focus-visible{outline:3px solid #e6a343;outline-offset:2px}
.cu-card.cu-selected{outline:3px solid #dba441}
.cu-corner{position:absolute;left:4px;top:1px;font-size:16px;line-height:20px;text-shadow:0 1px 2px #0009}
.cu-corner.bottom{left:auto;top:auto;right:4px;bottom:1px;transform:rotate(180deg)}
.cu-oval{position:absolute;inset:22% 12%;display:grid;place-items:center;background:#fff9e9;border-radius:50%;
  transform:rotate(-25deg);color:var(--cu-face-ink,var(--cu-ink));font-size:37px;font-weight:900;line-height:1}
.cu-face-value{transform:rotate(25deg)}
.cu-wild .cu-oval{background:conic-gradient(#c43848 0 25%,#e0b82f 25% 50%,#247759 50% 75%,#376dc6 75%);
  color:#fff;font-size:28px;border:1px solid #fff9e9}
.cu-action-name{position:absolute;bottom:10px;left:0;right:0;text-align:center;font-size:10px;text-shadow:0 1px 2px #000a}
.cu-back-mark{position:absolute;inset:16px 13px 23px;background:#f7ecd0;transform:rotate(-20deg);
  border:2px solid #fff9e9;border-radius:50%;display:flex;align-items:center;justify-content:center;gap:2px}
.cu-back-bars{width:7px;height:25px;border:1px solid #fff}.cu-back .cu-label{position:absolute;bottom:4px;left:2px;right:2px;color:#fff;text-align:center}
.cu-caption{font-size:12px;color:var(--cu-muted);margin:7px 0 0}
.cu-hand-title{margin:0 0 6px;font-size:14px}.cu-hand-title span{font-size:12px;font-weight:400;color:var(--cu-muted);margin-left:8px}
.cu-hand{box-sizing:border-box;min-width:0;max-width:100%;display:flex;align-items:flex-start;gap:8px;
  overflow-x:auto;padding:10px;min-height:134px;border:1px solid var(--cu-border);
  border-radius:10px;background:var(--cu-panel);scroll-snap-type:x proximity}
.cu-hand[hidden]{display:none}.cu-hand .cu-card{flex:0 0 76px;scroll-snap-align:center}.cu-hand .cu-card:hover:not(:disabled){transform:translateY(-3px)}
.cu-picker{padding:12px;background:#fff8e7;color:#302e4d;border:2px solid #c29649;border-radius:9px;margin:8px 0}
.cu-colors{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.cu-color{min-height:44px;min-width:52px;border:0;border-radius:7px;font-weight:bold;color:white;padding:7px 14px;cursor:pointer}
.cu-cancel{background:#e0dbe9;color:#302e4d}
.cu-print{display:none;position:absolute;inset:0;pointer-events:none;overflow:hidden;border-radius:inherit;z-index:-1}
.cu-print::before,.cu-print::after{position:absolute;top:50%;transform:translateY(-50%) rotate(-12deg);font:900 clamp(42px,8vw,94px)/1 ui-monospace,monospace;color:#dcbe8f43}
.cu-print::before{content:"01";left:6%}.cu-print::after{content:"04";right:6%;transform:translateY(-50%) rotate(12deg)}
body.hasBgArt[data-game-appearance="anime"] #gpanel:has(.cu-table) > .card, body[data-game-appearance="anime"] #gpanel:has(.cu-table) > .card {background:#22273b;color:#f7e9d1;border-color:#837254}
body[data-game-appearance="anime"] #gpanel:has(.cu-table) #ghead {color:#f7e9d1}
body[data-game-appearance="anime"] .cu-table{
  --cu-surface:#1e2439;--cu-text:#fff3db;--cu-muted:#ddc9a8;--cu-border:#857358;
  --cu-board:#2e3050;--cu-panel:#2a3048;--cu-accent:#efbf70;--cu-inverse:#282239;
}
body[data-game-appearance="anime"] .cu-center{
  border-color:#a88b64;border-radius:26px;
  background:radial-gradient(ellipse at 50% 32%,#555076,#313451 57%,#232a43);
  box-shadow:inset 0 0 0 5px #dbc39120;
}
body[data-game-appearance="anime"] .cu-print{display:block;background:
  radial-gradient(ellipse,#e3ba7850 0 1px,transparent 2px) 10px 9px/26px 26px,
  repeating-linear-gradient(126deg,#ffd49511 0 1px,transparent 1px 14px);
  mask-image:linear-gradient(90deg,#000,transparent 38%,transparent 62%,#000);
}
body[data-game-appearance="anime"] .cu-hand{background:#1a2035}
body[data-game-appearance="anime"] .cu-hand .cu-card{transform:rotate(var(--cu-tilt,0deg));transform-origin:50% 90%}
body[data-game-appearance="anime"] .cu-hand .cu-card:hover:not(:disabled){transform:translateY(-4px)}
@media(max-width:440px){
  #gpanel:has(.cu-table) > .card{padding:6px}
  .cu-table{padding:10px}.cu-heading{margin-bottom:9px}.cu-center{margin-top:10px;padding-top:12px}
  .cu-card{width:65px;height:97px}.cu-hand .cu-card{flex-basis:65px}
  .cu-oval{font-size:31px}.cu-wild .cu-oval{font-size:25px}.cu-corner{font-size:14px}
  .cu-hand{min-height:118px;gap:6px}.cu-action-name{bottom:6px}
}
"""

WEB_JS = CARDS_PENDING_JS + r"""
    const node=(tag,cls,value)=>{const e=document.createElement(tag);e.className=cls||'';if(value!=null)e.textContent=value;return e;};
    const colors={red:['红','#c43848'],yellow:['黄','#e0b82f'],green:['绿','#247759'],blue:['蓝','#376dc6']};
    const me=state.uid,origin=state.gst,roomId=state.groom,room=(state.gst||{}).room||{},member=(s.players||[]).includes(me)&&!(room.spectators||[]).includes(me)
      &&(!room.players||(room.players||[]).includes(me));
    const token=state.token,roomRound=room.round;
    const can=member&&s.game==='uno'&&s.status==='playing'&&s.current_uid===me&&room.status==='playing'&&room.game==='uno'&&room.room_id===roomId;
    const pv=member?(state.gpriv||{}):{},labels=pv.hand||[],ids=pv.hand_ids||[];
    const valid=Array.isArray(labels)&&Array.isArray(ids)&&labels.length===ids.length&&new Set(ids).size===ids.length
      &&ids.every(id=>Number.isInteger(id)&&id>=0&&id<108)&&labels.every(v=>typeof v==='string');
    const root=node('section','cu-table'),heading=node('header','cu-heading');root.dataset.game='uno';
    const title=node('div','cu-title');
    title.append(node('span','cu-kicker','四色桌游'),node('h3','','UNO'));
    heading.append(title,node('b','cu-turn-flag'+(can?' cu-your-turn':''),can?'轮到你了':member?'等待 '+gnick(s.current_uid):'旁观中'));root.append(heading);
    const seats=node('div','cu-seats');for(const uid of s.players||[]){const seat=node('span','cu-seat'+(s.current_uid===uid?' turn':''),
      (uid===me?'我':gnick(uid))+' · '+((s.hand_counts||{})[uid]||0)+' 张 · '+((s.scores||{})[uid]||0)+' 分');seats.append(seat);}root.append(seats);
    const pending=cardPendingFor('uno',{uid:me,roomId,round:roomRound,publicFrame:s,privateFrame:state.gpriv});
    let picker=null;
    const stillCurrent=()=>{const latest=(state.gst||{}).state;return can&&root.isConnected&&state.token===token&&state.gst===origin&&state.gst.room===room&&room.round===roomRound&&room.room_id===roomId&&room.game==='uno'&&room.status==='playing'&&(room.players||[]).includes(me)&&!(room.spectators||[]).includes(me)&&s.game==='uno'&&s.status==='playing'&&s.current_uid===me&&(s.players||[]).includes(me)&&state.groom===roomId&&(!latest||latest===s)&&state.uid===me&&(!state.gpriv||state.gpriv===pv);};
    const view=pending.attach(root,stillCurrent);
    const send=action=>{if(!stillCurrent())return;pending.submit(()=>{
      if(picker)picker.remove();return gameAPI('action',{room_id:roomId,action});});};
    function card(label,enabled,back){
      const c=node('button','cu-card');c.type='button';view.watch(c,enabled);c.setAttribute('aria-label',back?'摸一张牌':label);
      const color=Object.values(colors).find(v=>label.startsWith(v[0]));c.style.setProperty('--cu-ink',color?color[1]:'#383650');
      // Rule colors must outrank the app theme's general button decoration.
      if(color===colors.yellow){c.classList.add('cu-yellow');c.style.setProperty('--cu-face-ink','#795500');}
      c.style.background=color?color[1]:'#383650';c.style.color='#ffffff';c.style.opacity='1';
      if(back){c.classList.add('cu-back');c.style.background='#182b46';const mark=node('span','cu-back-mark');
        for(const [,ink] of Object.values(colors)){const bar=node('i','cu-back-bars');bar.style.background=ink;mark.append(bar);}c.append(mark,node('span','cu-label','摸牌'));}
      else{const value=color?label.slice(1):label,symbol=({'跳过':'⊘','反转':'⇄','万能':'✦','万能+4':'+4'})[value]||value;
        if(!color)c.classList.add('cu-wild');const oval=node('span','cu-oval');oval.append(node('b','cu-face-value',symbol));
        c.append(oval,node('b','cu-corner',symbol),node('b','cu-corner bottom',symbol));
        if(!/^\d+$/.test(value))c.append(node('small','cu-action-name',value));}
      return c;
    }
    const center=node('div','cu-center'),drawPile=node('div','cu-pile'),topPile=node('div','cu-pile');
    const draw=card('摸牌',can,true);draw.dataset.action='draw';draw.onclick=()=>send({draw:true});
    drawPile.append(node('div','cu-pile-label','摸牌堆'),draw,node('div','cu-caption','剩余 '+(s.deck_remaining==null?'?':s.deck_remaining)));
    const color=colors[s.top_color]||['?','#383650'];
    topPile.append(node('div','cu-pile-label','弃牌堆'),card(s.top||'?',false,false),node('div','cu-caption','当前 '+color[0]+'色 '+(s.direction||'→')));
    const print=node('span','cu-print');print.setAttribute('aria-hidden','true');
    center.append(print,drawPile,topPile);root.append(center);
    const handTitle=node('h4','cu-hand-title',member?'你的手牌':'旁观席');
    handTitle.append(node('span','',member?'点牌出牌 · 万能牌可选下一色':'只显示公开牌数'));root.append(handTitle);
    const hand=node('div','cu-hand'+(labels.length<=6?' cu-fan-short':''));hand.setAttribute('aria-label','你的手牌');
    hand.hidden=!member;
    if(valid)labels.forEach((label,i)=>{
      const id=ids[i],legal=!Array.isArray(pv.playable_ids)||pv.playable_ids.includes(id),c=card(label,can&&legal,false);
      c.dataset.cardId=String(id);if(!can||!legal)c.classList.add('cu-locked');
      c.style.setProperty('--cu-tilt',Math.max(-7,Math.min(7,(i-(labels.length-1)/2)*2))+'deg');
      c.title=label+(can?(legal?' · 点击出牌':' · 当前不能出'):' · 等待你的回合');
      c.onclick=()=>{
        if(!stillCurrent()||pending.isPending())return;
        if(!label.startsWith('万能')){send({card:id});return;}
        if(picker)picker.remove();hand.querySelectorAll('.cu-selected').forEach(e=>e.classList.remove('cu-selected'));c.classList.add('cu-selected');
        picker=node('div','cu-picker');picker.setAttribute('role','group');picker.setAttribute('aria-label','万能牌选颜色');
        picker.append(node('b','','万能牌 · 选择下一种颜色'));const row=node('div','cu-colors');
        for(const [key,[name,ink]] of Object.entries(colors)){const b=node('button','cu-color',name);b.type='button';b.style.background=ink;
          if(key==='yellow')b.style.color='#302e4d';b.dataset.color=key;view.watch(b,can);b.onclick=()=>send({card:id,color:key});row.append(b);}
        const cancel=node('button','cu-color cu-cancel','取消');cancel.type='button';cancel.onclick=()=>{picker.remove();picker=null;c.classList.remove('cu-selected');};
        row.append(cancel);picker.append(row);root.append(picker);view.refresh();picker.querySelector('button').focus();
      };hand.append(c);
    });root.append(hand);
    if(s.winner_uid!=null)root.append(node('b','',gnick(s.winner_uid)+' 出完手牌'+(s.match_winner!=null?' · 比赛冠军':'')));
    box.append(root);view.refresh();
"""
