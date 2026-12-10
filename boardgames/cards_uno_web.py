"""UNO renderer body injected only in the existing UNO route."""
from boardgames.cards_pending_web import CARDS_PENDING_JS

WEB_CSS = r"""
#gpanel:has(.cu-table) > .card, body.hasBgArt #gpanel:has(.cu-table) > .card {
  width:min(960px,96vw);padding:12px;background:#f3efe2;color:#233a31;border:1px solid #b5ad96
}
#gpanel:has(.cu-table) #gmain{max-height:calc(90dvh - 60px);min-height:0;overflow:auto}
#gpanel:has(.cu-table) #glog{display:none}
#gpanel:has(.cu-table) #ghead{color:#263d35;font-size:12px;gap:5px;margin-bottom:7px}
#gpanel:has(.cu-table) #ghead .gbtn{background:#fffaf0;border:1px solid #bcb69f;color:#30463b}
.cu-table{
  --ink:#18382e;--paper:#f7f2e4;--metal:#cfb175;--line:#c8be9e;
  box-sizing:border-box;isolation:isolate;width:100%;min-width:0;color:var(--ink);background:var(--paper);
  border:1px solid var(--line);border-radius:11px;overflow:hidden;font:14px/1.35 system-ui,sans-serif
}
.cu-heading,.cu-seats,.cu-hand-title{padding-inline:clamp(12px,3%,28px)}
.cu-heading{display:flex;justify-content:space-between;align-items:center;padding-block:11px 5px}
.cu-title{display:flex;align-items:center;gap:12px}
.cu-title h3{margin:0;font:bold italic clamp(34px,5vw,53px)/1 Georgia,serif;letter-spacing:-.08em}
.cu-logo{width:32px;height:32px;transform:rotate(-14deg);border-radius:46% 5%;background:conic-gradient(#c54a42 25%,#dbaf52 0 50%,#287260 0 75%,#477c9d 0);border:2px solid var(--paper);outline:1px solid var(--line)}
.cu-turn-flag,.cu-seat{font-size:12px;font-weight:650}
.cu-turn-flag{background:#e6e1d2;border-radius:20px;padding:6px 12px}
.cu-your-turn{background:#245642;color:#fff7db}
.cu-seats{display:flex;align-items:center;gap:6px 16px;flex-wrap:wrap;margin:2px 0 10px}
.cu-seat{display:inline-flex;align-items:center;gap:5px;overflow-wrap:anywhere}
.cu-seat:before{content:"";width:7px;height:10px;background:#75857a;box-shadow:-2px -2px 0 var(--paper),-3px -3px 0 #75857a;transform:rotate(-9deg);margin-inline:3px}
.cu-seat.turn:before{background:#b08942}
.cu-center{position:relative;isolation:isolate;overflow:hidden;display:flex;align-items:center;justify-content:center;gap:clamp(34px,8%,80px);min-height:235px;
  color:#fff2ca;border-block:4px double var(--metal);
  background:repeating-linear-gradient(33deg,transparent 0 2px,#b4d1a809 2px 3px),radial-gradient(ellipse at center,#356951,#123b31 78%)}
.cu-center:before,.cu-center:after{content:"";position:absolute;z-index:-1;height:180%;aspect-ratio:1;top:-40%;border:5px double #ccae6d55;border-radius:50%;
  background:repeating-radial-gradient(circle at center,transparent 0 11px,#cfb17539 12px,transparent 13px 17px),repeating-conic-gradient(#d1b37d24 0deg 1deg,transparent 1deg 12deg);mask-image:radial-gradient(circle,transparent 19%,#000 20%)}
.cu-center:before{right:81%}.cu-center:after{left:81%}
.cu-print{display:none}
.cu-pile{text-align:center;position:relative}
.cu-card{display:inline-block;position:relative;box-sizing:border-box;width:82px;height:116px;border:4px solid #fffaea;border-radius:8px;
  padding:0;overflow:hidden;vertical-align:top;font:700 14px/1 system-ui,sans-serif;box-shadow:0 2px 4px #1b292444;isolation:isolate}
.cu-table button.cu-card{padding:0;border:4px solid #fff9e8;border-radius:8px}
.cu-card:before{content:"";position:absolute;inset:3px;border:1px solid #fff8;border-radius:3px;pointer-events:none}
.cu-card:not(:disabled){cursor:pointer}.cu-card:disabled{cursor:default}
.cu-oval{position:absolute;inset:22% 9%;display:grid;place-items:center;border-radius:50%;background:#fff5d9;transform:rotate(-32deg);color:var(--cu-face-ink,var(--cu-ink))}
.cu-face-value{transform:rotate(32deg);font:bold italic 39px/1 Georgia,serif}
.cu-wild .cu-oval{background:conic-gradient(#b83f50 25%,#c69a21 0 50%,#247759 0 75%,#376dc6 0);color:white;text-shadow:0 1px 3px #1a2148}
.cu-corner{position:absolute;top:4px;left:5px;font:bold italic 17px/1 Georgia,serif;color:#fff}
.cu-corner.bottom{inset:auto 5px 4px auto;transform:rotate(180deg)}
.cu-yellow .cu-corner{color:#423311}
.cu-table .cu-back{transform:rotate(-7deg);box-shadow:1px 2px #554f40,2px 4px #eee5c9,3px 5px #615b4d,4px 7px #ddd3b9,6px 10px 6px #121d1a6b}
.cu-back-mark{position:absolute;inset:4px;border:3px double #d6b26c;border-radius:3px;background:repeating-linear-gradient(45deg,transparent 0 4px,#d9bd7a26 4px 5px),#24463d;display:grid;place-items:center}
.cu-back-mark:after{content:"UNO";font:bold italic 23px Georgia,serif;letter-spacing:-.08em;color:#f8e4b0;border-block:1px solid #d6b26c;transform:rotate(-13deg)}
.cu-pile:nth-last-child(1) .cu-card{transform:rotate(6deg);box-shadow:-2px 3px #ece1c6,-3px 4px #4d503e,0 7px 9px #08151066}
.cu-caption{display:table;margin:15px auto 0;font-size:12px;font-weight:700}
.cu-swatch{display:inline-block;width:9px;height:9px;border-radius:50%;border:1px solid #fff9;vertical-align:baseline;margin-right:4px}
.cu-hand-title{display:flex;align-items:center;gap:9px;font-size:14px;margin:14px 0 0}
.cu-hand-title span{font:600 12px/1 ui-monospace,monospace;opacity:.7}
.cu-hand{display:flex;align-items:center;justify-content:safe center;overflow-x:auto;scroll-snap-type:x proximity;
  gap:7px;padding:15px 16px 18px;min-width:0;max-width:100%;box-sizing:border-box}
.cu-hand[hidden]{display:none}.cu-hand .cu-card{flex:none;scroll-snap-align:center}
.cu-hand .cu-locked{filter:saturate(.76)}
.cu-hand .cu-card:enabled{transform:translateY(-5px);box-shadow:0 3px 0 #b99c5f,0 5px 7px #29322140}
.cu-hand .cu-card:enabled:hover{transform:translateY(-8px)}
.cu-table button:focus-visible,.cu-table .cu-selected{outline:3px solid #99570c;outline-offset:2px}
.cu-picker{margin:0 12px 12px;padding:10px;background:#fff8e7;color:#302e4d;border:1px solid var(--line);border-radius:5px}
.cu-colors{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.cu-color{min-height:44px;min-width:44px;border:0;border-radius:7px;font-weight:bold;color:white;cursor:pointer}
.cu-cancel{color:#342f45;background:#e7e3de}
/* The manga page has an illustrated story panel, spot-ink emblems and paper cards. */
[data-game-appearance="anime"] .cu-table{
  --ink:#36293d;--paper:#fff3db;--line:#564455;--coral:#fa916d;
  --emblems:url('/game-art/uno-manga-emblems.webp');
  border:2px solid var(--ink);border-radius:4px;
}
[data-game-appearance="anime"] .cu-heading{
  border-top:5px solid var(--ink);
  background:linear-gradient(110deg,#fff3db 0 39%,transparent 69%),radial-gradient(#d1ab9c 1px,transparent 1px) 0 0/5px 5px;
}
[data-game-appearance="anime"] .cu-title h3{
  font:950 italic clamp(34px,5vw,53px)/1 system-ui,sans-serif;letter-spacing:-.095em;color:#392e47;text-shadow:2px 2px var(--coral)
}
[data-game-appearance="anime"] .cu-logo{
  width:30px;height:32px;border:2px solid var(--ink);border-radius:12px 5px 13px 4px;outline:0;
  background:var(--emblems) 0 center/600% 100% no-repeat,#9ad7b9;box-shadow:2px 2px var(--ink)
}
[data-game-appearance="anime"] .cu-turn-flag{
  position:relative;background:#fff9ea;color:var(--ink);border:2px solid var(--ink);
  border-radius:15px 14px 14px 3px;box-shadow:2px 2px var(--ink)
}
[data-game-appearance="anime"] .cu-turn-flag.cu-your-turn{background:#ffd079}
[data-game-appearance="anime"] .cu-center{
  align-items:flex-end;box-sizing:border-box;padding:0 0 13px;min-height:clamp(255px,31vw,310px);border-block:3px solid var(--ink);background:#b6d7b8
}
[data-game-appearance="anime"] .cu-center:before,[data-game-appearance="anime"] .cu-center:after{display:none}
[data-game-appearance="anime"] .cu-print{display:block;position:absolute;inset:0;z-index:-1;background:url('/game-art/uno-manga-club.webp') center center/cover no-repeat}
[data-game-appearance="anime"] .cu-caption{
  color:var(--ink);background:#fff6d9;border:1.5px solid var(--ink);border-radius:2px;
  padding:3px 8px;margin-top:12px;box-shadow:2px 2px var(--ink)
}
[data-game-appearance="anime"] .cu-table .cu-card{
  border:3px solid #fff1d4;border-radius:5px;outline:1px solid var(--ink);
  box-shadow:2px 3px 0 var(--ink)
}
[data-game-appearance="anime"] .cu-card:not(.cu-back):before{
  inset:2px;border:1px solid #35293c99;border-radius:2px;
  background:radial-gradient(#271e342d 1px,transparent 1.1px) 0 0/4px 4px,
    repeating-conic-gradient(from 28deg at 49% 55%,transparent 0 12deg,#fff5dd4d 12.3deg 13.8deg,transparent 14deg 23deg)
}
[data-game-appearance="anime"] .cu-oval{
  inset:19% 7%;transform:rotate(-9deg);border:2px solid var(--ink);border-radius:49% 52% 46% 36%;
  background:#fff3d7;color:#33243d;box-shadow:2px 2px var(--ink)
}
[data-game-appearance="anime"] .cu-oval:after{
  content:"";position:absolute;bottom:-3px;left:10%;width:9px;height:9px;transform:skew(-32deg,-16deg);
  background:#fff3d7;border-left:2px solid var(--ink);border-bottom:2px solid var(--ink)
}
[data-game-appearance="anime"] .cu-face-value{transform:rotate(9deg);font:950 italic 36px/1 system-ui,sans-serif;text-shadow:1px 2px #eab787}
[data-game-appearance="anime"] .cu-card[data-emblem] .cu-face-value{
  display:block;width:90%;aspect-ratio:1;font-size:0;text-shadow:none;
  background:var(--emblems) var(--slot) center/600% 100% no-repeat
}
[data-game-appearance="anime"] [data-emblem="skip"]{--slot:20%}
[data-game-appearance="anime"] [data-emblem="reverse"]{--slot:40%}
[data-game-appearance="anime"] [data-emblem="draw2"]{--slot:60%}
[data-game-appearance="anime"] [data-emblem="wild"]{--slot:80%}
[data-game-appearance="anime"] [data-emblem="wild4"]{--slot:100%}
[data-game-appearance="anime"] .cu-corner{font:bold italic 15px/1 system-ui,sans-serif}
[data-game-appearance="anime"] .cu-back-mark{
  inset:1px;border:2px solid var(--ink);border-radius:2px;background:repeating-conic-gradient(from 10deg at 50% 48%,#545675 0 14deg,#42344f 15deg 29deg)
}
[data-game-appearance="anime"] .cu-back-mark:before{
  content:"";position:absolute;inset:15% 6% 18%;clip-path:polygon(50% 0,61% 21%,83% 8%,78% 31%,100% 39%,82% 53%,96% 72%,72% 73%,69% 95%,50% 81%,30% 100%,29% 77%,5% 78%,16% 56%,0 43%,23% 35%,16% 12%,40% 23%);
  background:var(--emblems) 0 center/600% 100%,#ffb16d
}
[data-game-appearance="anime"] .cu-back-mark:after{
  content:"✦";position:absolute;bottom:0;right:3px;border:0;transform:none;color:#ffd879;font:15px/1.2 Georgia,serif
}
[data-game-appearance="anime"] .cu-table .cu-back{box-shadow:1px 2px #35263f,2px 4px #fff0d2,3px 5px #35263f,4px 7px #fff0d2,6px 9px #38263f99}
[data-game-appearance="anime"] .cu-hand-title{background:var(--ink);color:#fff4d7;margin:0;padding-block:6px}
[data-game-appearance="anime"] .cu-hand{
  background:repeating-linear-gradient(0deg,transparent 0 15px,#789b9a38 15px 16px),linear-gradient(90deg,transparent 12px,#eeac9b 13px,transparent 14px),#fff8e9
}
[data-game-appearance="anime"] .cu-hand .cu-card:enabled{box-shadow:1px 2px var(--ink),2px 5px #ef8564}
[data-game-appearance="anime"] .cu-table button:focus-visible,[data-game-appearance="anime"] .cu-table .cu-selected{outline:3px solid #763389;outline-offset:2px}
@media(max-width:520px){
  #gpanel:has(.cu-table) > .card,body.hasBgArt #gpanel:has(.cu-table) > .card{padding:6px;width:98vw}
  #gpanel:has(.cu-table) #ghead{flex-wrap:wrap;font-size:11px;gap:3px}
  .cu-center{min-height:201px}.cu-card{width:63px;height:91px}
  .cu-hand{gap:0;padding-inline:9px}.cu-hand .cu-card+.cu-card{margin-left:-16px}
  .cu-face-value{font-size:32px}.cu-corner{font-size:14px}
  [data-game-appearance="anime"] .cu-print{background-position:3% center}
  [data-game-appearance="anime"] .cu-center{min-height:245px;justify-content:flex-end;padding-right:6%}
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
    title.append(node('span','cu-logo'),node('h3','','UNO'));
    heading.append(title,node('b','cu-turn-flag'+(can?' cu-your-turn':''),can?'轮到你了':member?'等待 '+gnick(s.current_uid):'旁观中'));root.append(heading);
    const seats=node('div','cu-seats');for(const uid of s.players||[]){const seat=node('span','cu-seat'+(s.current_uid===uid?' turn':''),
      (uid===me?'我':gnick(uid))+' · '+((s.hand_counts||{})[uid]||0)+' 张　'+((s.scores||{})[uid]||0)+' 分');seats.append(seat);}root.append(seats);
    const pending=cardPendingFor('uno',{uid:me,roomId,round:roomRound,publicFrame:s,privateFrame:state.gpriv});
    let picker=null;
    const stillCurrent=()=>{const latest=(state.gst||{}).state;return can&&root.isConnected&&state.token===token&&state.gst===origin&&state.gst.room===room&&room.round===roomRound&&room.room_id===roomId&&room.game==='uno'&&room.status==='playing'&&(room.players||[]).includes(me)&&!(room.spectators||[]).includes(me)&&s.game==='uno'&&s.status==='playing'&&s.current_uid===me&&(s.players||[]).includes(me)&&state.groom===roomId&&(!latest||latest===s)&&state.uid===me&&(!state.gpriv||state.gpriv===pv);};
    const view=pending.attach(root,stillCurrent);
    const send=action=>{if(!stillCurrent())return;pending.submit(()=>{
      if(picker)picker.remove();return gameAPI('action',{room_id:roomId,action});});};
    const emblems={'跳过':'skip','反转':'reverse','+2':'draw2','万能':'wild','万能+4':'wild4'};
    function card(label,enabled,back){
      const c=node('button','cu-card');c.type='button';view.watch(c,enabled);c.setAttribute('aria-label',back?'摸一张牌':label);
      const color=Object.values(colors).find(v=>label.startsWith(v[0]));c.style.setProperty('--cu-ink',color?color[1]:'#383650');
      // Rule colors must outrank the app theme's general button decoration.
      if(color===colors.yellow){c.classList.add('cu-yellow');c.style.setProperty('--cu-face-ink','#795500');}
      c.style.background=color?color[1]:'#383650';c.style.color='#ffffff';c.style.opacity='1';
      if(back){c.classList.add('cu-back');c.style.background='#182b46';const mark=node('span','cu-back-mark');
        c.append(mark);}
      else{const value=color?label.slice(1):label,symbol=({'跳过':'⊘','反转':'⇄','万能':'✦','万能+4':'+4'})[value]||value;
        if(emblems[value])c.dataset.emblem=emblems[value];
        if(!color)c.classList.add('cu-wild');const oval=node('span','cu-oval');oval.append(node('b','cu-face-value',symbol));
        c.append(oval,node('b','cu-corner',symbol),node('b','cu-corner bottom',symbol));
      }
      return c;
    }
    const center=node('div','cu-center'),drawPile=node('div','cu-pile'),topPile=node('div','cu-pile');
    const draw=card('摸牌',can,true);draw.dataset.action='draw';draw.onclick=()=>send({draw:true});
    drawPile.append(draw,node('div','cu-caption','摸牌 · '+(s.deck_remaining==null?'?':s.deck_remaining)));
    const color=colors[s.top_color]||['?','#383650'];
    const caption=node('div','cu-caption'),swatch=node('i','cu-swatch');
    swatch.style.background=color[1];caption.append(swatch,node('span','',color[0]+'色 '+(s.direction||'→')));
    topPile.append(card(s.top||'?',false,false),caption);
    const print=node('span','cu-print');print.setAttribute('aria-hidden','true');
    center.append(print,drawPile,topPile);root.append(center);
    const handTitle=node('h4','cu-hand-title',member?'你的手牌':'旁观席');
    handTitle.append(node('span','',member?String(labels.length):''));root.append(handTitle);
    const hand=node('div','cu-hand');hand.setAttribute('aria-label','你的手牌');
    hand.hidden=!member;
    if(valid)labels.forEach((label,i)=>{
      const id=ids[i],legal=!Array.isArray(pv.playable_ids)||pv.playable_ids.includes(id),c=card(label,can&&legal,false);
      c.dataset.cardId=String(id);if(!can||!legal)c.classList.add('cu-locked');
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
