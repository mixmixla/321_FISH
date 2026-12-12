"""Real blackjack objects mounted in the production blackjack route."""
from boardgames.cards_pending_web import CARDS_PENDING_JS
from boardgames.cards_blackjack_deck_web import DECK_CSS, DECK_JS
WEB_CSS = DECK_CSS + r"""
.bc-table{--ivory:#fff9e4;--brass:#e9ce89;--ink:#223b42;--ruby:#a52e3b;--size:76px;position:relative;isolation:isolate;box-sizing:border-box;display:grid;grid-template-columns:1fr 1fr;grid-template-areas:"away dealer" "home home";gap:0 4%;align-content:space-around;min-width:0;min-height:414px;padding:34px 7% 32px;color:var(--ivory);background:#223e46;border-radius:19px;overflow:hidden;font:14px/1.2 system-ui,sans-serif}
.bc-table *{box-sizing:border-box}.bc-shoe img{width:100%;height:100%;object-fit:contain;filter:drop-shadow(1px 3px 2px #0b132188)}.bc-portrait{position:absolute;inset:0;z-index:-2;background:url(/game-art/blackjack-walnut-arc.webp) center/100% 100% no-repeat;pointer-events:none}
.bc-dealer-hand{grid-area:dealer;align-self:start;justify-self:start}.bc-away{grid-area:away;min-width:0;display:flex;overflow-x:auto;align-items:start;align-self:end;padding-top:40px;scroll-snap-type:x proximity}
.bc-away .bc-place{min-width:0;flex:0 0 100%;scroll-snap-align:start}
.bc-place{position:relative;min-width:0;width:100%;text-align:center}.bc-place header{display:flex;align-items:center;justify-content:center;gap:6px;min-width:0;position:relative;z-index:1}
.bc-name{display:inline-flex;align-items:center;gap:5px;max-width:72%;padding:4px 10px;border-radius:14px;color:#f8e7c1;background:#283634eb;border:1px solid #bfa57e;font:600 12px/1.25 system-ui,sans-serif;text-shadow:0 1px #28221b;overflow-wrap:anywhere}
.bc-score{font:600 10px/1 Georgia,serif;color:#ffe5a0;white-space:nowrap}.bc-place.current .bc-name{background:#f8e6bb;color:#443c2b;text-shadow:none;box-shadow:0 0 0 2px #624f30}.bc-place.current .bc-score{color:#6d572e}
.bc-place.current .bc-name:before{content:"";width:7px;height:7px;flex:none;transform:rotate(45deg);background:#a94727}
.bc-total{position:relative;display:inline-grid;place-items:center;flex:none;width:35px;height:32px;border-radius:50%;isolation:isolate;box-shadow:0 2px #1c292b,0 3px 4px #16181a99;color:#243f45;font:bold 18px Georgia,serif;background:repeating-conic-gradient(#dac494 0 16deg,#486264 16deg 45deg)}
.bc-total:before{content:"";position:absolute;z-index:-1;inset:4px;border:1px solid #657674;border-radius:50%;background:#f2e4bf}
.bc-row .bc-card+.bc-card{margin-left:clamp(calc(var(--size)*-.68),calc((100% - 4px - var(--hand-count)*var(--size))/var(--intervals)),-5px)}
.bc-row{display:flex;align-items:center;justify-content:safe center;min-width:0;overflow-x:auto;padding:6px 3px 8px;scrollbar-width:thin;isolation:isolate}
.bc-home{grid-area:home;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:6px;padding:10px 4% 7px;border-block:1px solid #e4c38b77;border-radius:55% 55% 24% 24% / 19% 19% 13% 13%;background:linear-gradient(100deg,#1c303b55,#142a3270);box-shadow:0 2px 0 #17191933}.bc-home .bc-place{--size:86px}
.bc-tools{display:flex;align-items:center;gap:4px;justify-content:center}.bc-table button{touch-action:manipulation}
#gpanel .bc-table button.bc-object,.bc-table button.bc-object{appearance:none;display:grid;place-items:center;padding:0;border:0;background:transparent;box-shadow:none;border-radius:7px;cursor:pointer}
.bc-object svg{width:100%;height:100%;overflow:visible;filter:drop-shadow(1px 3px 2px #0b132199)}.bc-shoe{width:85px;height:70px;--wood:#9b5f3f;--edge:#3f2c29;--trim:#c49b61;--pack:#2d5359}.bc-stop{width:56px;height:56px;--trim:#ebc681;--edge:#522a26;--face:#ac2936;--mark:#fff5d6}
#gpanel .bc-table button.bc-object:disabled{opacity:.74;filter:saturate(.52);cursor:default}.bc-table button:focus-visible,.bc-table summary:focus-visible{outline:3px solid #ffe17c;outline-offset:1px}
@media(hover:hover){.bc-object:enabled:hover :is(svg,img){transform:translateY(-2px)}}
.bc-object:enabled:active :is(svg,img){transform:translateY(2px)}
.bc-seal{display:inline-block;flex:none;padding:3px 5px;border:3px double #d3ab6c;background:#542f34;color:#fff1cc;transform:rotate(-7deg);font:700 14px/1 serif}.bc-place.winner .bc-name{background:#f0cd79;color:#392e21;text-shadow:none}.bc-place.winner .bc-score{color:#492d0e}
.bc-help{position:absolute;top:8px;right:10px;z-index:4}.bc-help summary{display:grid;place-items:center;width:31px;height:31px;border-radius:50%;list-style:none;background:#253339;color:#f8edc9;border:1px solid #c4ab75;font:italic bold 16px Georgia,serif;cursor:pointer}.bc-help summary::-webkit-details-marker{display:none}.bc-help section{position:absolute;right:0;width:225px;max-height:220px;overflow:auto;margin-top:4px;padding:12px;border:1px solid #b89c75;border-radius:5px;background:#222c30;color:#fff6df;font:13px/1.45 system-ui}.bc-help p{margin:0 0 6px}.bc-help ol{padding-left:20px;margin:0}
.bc-switch{display:flex;align-items:center;justify-content:center;gap:7px}.bc-table .bc-switch button{padding:3px 10px;min-height:32px;color:#fff4d5;border:1px solid #c8b28b;background:#27373b;border-radius:7px}.bc-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
body[data-game-appearance=anime] .bc-table{--brass:#f8bf84;--ruby:#b63849;grid-template-areas:"away dealer" "home home";grid-template-columns:53% 1fr;align-content:start;gap:0;min-height:430px;padding:34px 6% 15px;border-radius:3px;border:3px solid #211d31;background:#262337}
body[data-game-appearance=anime] .bc-portrait{background-image:url(/game-art/blackjack-scarlet-duel.webp);background-size:100% 100%}
body[data-game-appearance=anime] .bc-away{width:53%;margin-left:auto;padding:0;--size:73px}
body[data-game-appearance=anime] .bc-dealer-hand{align-self:end;transform:rotate(3deg)}
body[data-game-appearance=anime] .bc-home{transform:rotate(-1deg);grid-template-columns:auto minmax(0,1fr);border:0;border-radius:0;background:transparent;box-shadow:none;padding:9px 2% 4px}
body[data-game-appearance=anime] .bc-tools{grid-row:1;grid-column:1}body[data-game-appearance=anime] .bc-home .bc-place{grid-column:2}
body[data-game-appearance=anime] .bc-name{border:2px solid #252032;transform:skew(-6deg);border-radius:0;background:#f0d9b9;color:#302338;text-shadow:none;box-shadow:2px 2px #1d1a2b}body[data-game-appearance=anime] .bc-score{color:#723646}
body[data-game-appearance=anime] .bc-place.current .bc-name{background:#a32846;color:white}body[data-game-appearance=anime] .bc-place.current .bc-name:before{background:#fbd29b}body[data-game-appearance=anime] .bc-place.current .bc-score{color:#ffdbb4}
body[data-game-appearance=anime] .bc-total{background:repeating-conic-gradient(#31243b 0 20deg,#bd504e 20deg 45deg)}body[data-game-appearance=anime] .bc-shoe{--wood:#98354b;--trim:#e7b47d;--edge:#251b34;--pack:#473148}
body[data-game-appearance=anime] .bc-stop{--trim:#ffcb97;--edge:#261936;--face:#d53249;--mark:#fff0cd}body[data-game-appearance=anime] .bc-seal{background:#ac3044;color:#fff3d2;border-color:#f2cc94;box-shadow:2px 2px #241c2d;transform:rotate(7deg)}
@media(prefers-reduced-motion:no-preference){.bc-card.dealt{animation:bc-deal .32s ease-out}.bc-card.reveal{animation:bc-turn .36s ease-out}body[data-game-appearance=anime] .bc-card.dealt{animation:bc-sweep .33s ease-out}body[data-game-appearance=anime] .bc-seal{animation:bc-stamp .27s ease-out}@keyframes bc-deal{from{opacity:.3;transform:translate(48px,-22px) rotate(-16deg)}}@keyframes bc-turn{from{transform:perspective(220px) rotateY(86deg)}}@keyframes bc-sweep{from{opacity:.35;transform:translate(-50px,-15px) rotate(-17deg);box-shadow:-10px 3px #e6bf8e}}@keyframes bc-stamp{from{transform:rotate(-9deg) scale(1.3)}}}
#gpanel:has(.bc-table) #gmain{max-height:calc(92dvh - 116px)}#gpanel:has(.bc-table) #glog{display:none}
@media(max-width:580px){.bc-table{min-height:370px;--size:55px;gap:0 4px;padding:28px 4% 23px}.bc-home{padding:12px 3px 9px;gap:0;grid-template-columns:minmax(0,1fr) 86px}.bc-home .bc-place{--size:64px}.bc-tools{gap:6px;flex-wrap:wrap}.bc-stop{width:46px;height:46px}.bc-shoe{width:65px;height:56px}.bc-place header{gap:3px}.bc-name{padding:3px 5px;font-size:11px}.bc-total{width:29px;height:27px;font-size:16px}.bc-score{font-size:9px}.bc-card+.bc-card{margin-left:-5px}.bc-seal{font-size:11px;padding:2px}.bc-help{right:5px;top:4px}.bc-help summary{width:26px;height:26px}
body[data-game-appearance=anime] .bc-table{min-height:390px;padding:46px 3% 12px;grid-template-columns:56% 1fr;align-content:space-between}body[data-game-appearance=anime] .bc-away{--size:53px;width:52%}body[data-game-appearance=anime] .bc-home{grid-template-columns:86px minmax(0,1fr)}body[data-game-appearance=anime] .bc-portrait{background-size:auto 100%;background-position:65% center}}
body[data-game-appearance=anime] .bc-table{grid-template-columns:1fr 1fr;grid-template-areas:"away dealer" "home home";min-height:480px;padding-top:22%;align-content:end;row-gap:16px}
body[data-game-appearance=anime] .bc-away{width:100%;padding-top:0;align-self:end;transform:rotate(-3deg)}
@media(max-width:580px){body[data-game-appearance=anime] .bc-table{min-height:391px;padding-top:76px;row-gap:8px}body[data-game-appearance=anime] .bc-away{padding-top:0}}
"""

WEB_JS = CARDS_PENDING_JS + r"""
    const node=(tag,cls,value)=>{const e=document.createElement(tag);e.className=cls||'';if(value!=null)e.textContent=value;return e;};
    const me=state.uid,origin=state.gst,roomId=state.groom,room=(state.gst||{}).room||{},member=(s.players||[]).includes(me)&&!(room.spectators||[]).includes(me)&&(room.players||s.players||[]).includes(me);
    const token=state.token,roomRound=room.round;
    const can=member&&s.game==='blackjack'&&s.status==='playing'&&s.current_uid===me&&room.status==='playing'&&room.game==='blackjack'&&room.room_id===roomId;
    const table=node('section','bc-table');table.dataset.game='blackjack';table.setAttribute('aria-label','21 点牌桌');
    const privateFrame=state.gpriv;
    const pending=cardPendingFor('blackjack',{uid:me,roomId,round:roomRound,publicFrame:s,privateFrame});
    const stillCurrent=()=>can&&table.isConnected&&state.token===token&&state.uid===me&&state.gst===origin&&state.gst.room===room&&room.round===roomRound&&room.room_id===roomId&&room.game==='blackjack'&&room.status==='playing'&&(room.players||[]).includes(me)&&!(room.spectators||[]).includes(me)&&s.game==='blackjack'&&s.status==='playing'&&s.current_uid===me&&(s.players||[]).includes(me)&&state.groom===roomId&&(state.gst||{}).state===s&&state.gpriv===privateFrame;
    const view=pending.attach(table,stillCurrent);
    const send=action=>{if(!stillCurrent())return;pending.submit(()=>gameAPI('action',{room_id:roomId,action}));};
    const scene=node('div','bc-portrait');scene.setAttribute('aria-hidden','true');table.append(scene);
    const players=s.players||[],front=member?me:players[0];
    const others=players.filter(uid=>uid!==front);
    const historyKey=roomId+'/'+roomRound+'/'+s.round+'/'+me;
    const previous=state.blackjackTableFrame;
    const prior=previous?.key===historyKey?previous:null;
    const counts=Object.fromEntries(players.map(uid=>[uid,(s.hands?.[uid]||[]).length]));
    // Retain only public counts for motion, never card identities.
    state.blackjackTableFrame={key:historyKey,counts,hidden:s.dealer_hidden,opponent:prior?.opponent};
""" + DECK_JS + r"""
    function place(uid,dealer=false){
      const current=!dealer&&uid===s.current_uid;
      const value=dealer?s.dealer_value:s.hand_values?.[uid];
      const result=dealer?null:s.results?.[uid];
      const label=dealer?'庄家':uid===me?'我':gnick(uid);
      const el=node('section','bc-place'+(dealer?' bc-dealer-hand':'')+(current?' current':'')+(result==='win'?' winner':''));
      el.setAttribute('aria-label',label+(dealer?'牌':'的公开手牌'));
      if(!dealer)el.dataset.player=String(uid);
      const head=node('header',''),name=node('span','bc-name',label);
      if(!dealer){
        name.append(node('span','bc-score',(s.scores?.[uid]||0)+'分'));
        if(current){name.setAttribute('aria-current','true');name.title='当前行动';}
      }
      const total=node('span','bc-total',value??0);
      total.setAttribute('role','img');total.setAttribute('aria-label',(dealer?(s.dealer_hidden?'庄家明牌':'庄家合计'):'手牌合计')+' '+(value??0)+' 点');
      head.append(name,total);
      const stamp=value>21?'爆牌':({win:'胜 +1',lose:'负',push:'平',blackjack:'21点'}[result]||(!dealer&&s.stand?.includes(uid)?'已停':''));
      if(stamp)head.append(node('b','bc-seal',stamp));
      const row=node('div','bc-row'),cards=dealer?s.dealer||[]:s.hands?.[uid]||[];
      row.style.setProperty('--hand-count',cards.length);
      row.style.setProperty('--intervals',Math.max(1,cards.length-1));
      for(const [i,label] of cards.entries()){
        const added=!dealer&&prior&&i>=(prior.counts[uid]??cards.length);
        const reveal=dealer&&i===0&&prior?.hidden&&!s.dealer_hidden;
        row.append(card(label,added?'dealt':reveal?'reveal':''));
      }
      el.append(head,row);return el;
    }
    table.append(place(null,true));
    const away=node('div','bc-away');
    let opposing=others.includes(s.current_uid)?s.current_uid:others.includes(prior?.opponent)?prior.opponent:others[0];
    function showOpponent(uid){
      opposing=uid;state.blackjackTableFrame.opponent=uid;away.replaceChildren();
      if(uid==null)return;
      const seat=place(uid);
      if(others.length>1){
        const nav=node('div','bc-switch');
        for(const step of [-1,1]){
          const b=node('button','',step<0?'‹':'›');b.type='button';b.setAttribute('aria-label',step<0?'查看上一席明牌':'查看下一席明牌');
          b.onclick=()=>showOpponent(others[(others.indexOf(opposing)+step+others.length)%others.length]);nav.append(b);
        }
        seat.append(nav);
      }
      away.append(seat);
    }
    showOpponent(opposing);table.append(away);
    function object(action,cls,label,svg){
      const b=node('button','bc-object '+cls);b.type='button';b.dataset.action=action;b.setAttribute('aria-label',label);b.title=label;b.innerHTML=svg;
      view.watch(b,can);b.onclick=()=>send({action});return b;
    }
    const shoe=object('hit','bc-shoe','从牌靴要牌',`<svg viewBox="0 0 100 78" aria-hidden="true">
      <path fill="var(--edge)" d="m9 45 45-39 40 5-3 40-45 22-36-9z"/>
      <path fill="var(--wood)" stroke="var(--edge)" stroke-width="2" d="m13 41 40-35 37 6-43 42z"/>
      <path fill="#f4e6c6" d="m23 39 32-28 28 4-32 31z"/>
      <path fill="none" stroke="#938674" stroke-width="1.4" d="m29 37 23 6m-18-11 24 6m-18-11 24 6m-18-11 24 6m-17-11 23 5"/>
      <path fill="var(--wood)" stroke="var(--edge)" stroke-width="2" d="m47 48 43-39 4 4-3 36-44 22-1-12z"/>
      <path fill="var(--trim)" d="m10 43 38 7-2 15-37-7z"/><path fill="var(--edge)" d="m15 52 27 5-1 6-28-6z"/>
      <path fill="var(--pack)" stroke="#f3e3bd" stroke-width="2" d="m15 54 25 5-11 15-26-6z"/><path fill="#ead0a0" d="m21 58 4 5-6 3-3-4z"/>
    </svg>`);
    if(gameAppearance()==='plain'){
      const rack=node('img','');rack.src='/game-art/blackjack-brass-shoe.webp';rack.alt='';shoe.replaceChildren(rack);
    }
    const stop=object('stand','bc-stop','停牌，结束自己的行动',`<svg viewBox="0 0 60 62" aria-hidden="true">
      <path fill="var(--edge)" d="M17 1h26l16 16v28L43 61H17L1 45V17z"/>
      <path fill="var(--trim)" d="M18 2h24l16 16v23L42 57H18L2 41V18z"/>
      <path fill="var(--face)" d="M19 5h22l14 14v21L41 54H19L5 40V19z"/>
      <path fill="var(--mark)" d="M21 10h18l11 11v17L39 49H21L10 38V21z"/>
      <g transform="rotate(-9 30 29)">
        <rect x="18" y="12" width="24" height="34" rx="3" fill="#fff" stroke="var(--edge)" stroke-width="3"/>
        <path fill="var(--edge)" d="m36 15 4 5-4 5-4-5zM24 33l4 5-4 5-4-5z"/>
      </g>
      <path d="m12 12 36 35" stroke="var(--face)" stroke-width="7"/>
    </svg>`);
    const home=node('div','bc-home'),tools=node('div','bc-tools');tools.append(shoe,stop);
    if(front!=null)home.append(place(front));home.append(tools);table.append(home);
    const help=node('details','bc-help'),toggle=node('summary','','?'),rules=node('section','');
    toggle.setAttribute('aria-label','本局说明与日志');
    rules.append(node('p','','第 '+s.round+' 局 · 固定 1 分 · 牌靴余 '+(s.deck_remaining??'—')+' 张。'),
      node('p','','点牌靴要牌；点划掉纸牌的红色八角章停牌。座位上的菱形标明行动者。'));
    const log=node('ol','');
    for(const line of (state.glog||[]).slice(-8))log.append(node('li','',line));
    if(log.children.length)rules.append(log);
    help.append(toggle,rules);table.append(help);
    const status=node('div','bc-sr',s.status==='round_end'?'本轮结算':!member?'旁观中':can?'轮到你行动':s.current_uid!=null?'轮到'+gnick(s.current_uid)+'行动':'准备发牌');
    status.setAttribute('role','status');table.append(status);box.append(table);view.refresh();
"""
