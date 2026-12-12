"""Responsive shared table for multiplayer and solo, using only server state for scores."""
import json

from boardgames.jokers.catalog import JOKERS
from games_pkg.balatro import (
    CONS_DEFS, DISCARD_MAX, HAND_CN, JOKER_DEFS, JOKER_RARITY, RARITY_CH,
    SOLO_CONS_SLOTS, SOLO_MAX_JOKERS,
)

_CATALOG = {
    "jokers": {key: {"name": value[0], "desc": value[1], "rarity": RARITY_CH[JOKER_RARITY[key]],
                     **JOKERS.get(key, {})} for key, value in JOKER_DEFS.items()},
    "items": {key: {"name": value[0], "category": value[1], "desc": value[2], "op": value[3]["op"]}
              for key, value in CONS_DEFS.items()},
    "hands": HAND_CN, "maxJ": SOLO_MAX_JOKERS, "maxC": SOLO_CONS_SLOTS, "discards": DISCARD_MAX,
}

WEB_JS = r"""
const JokerTableWeb=(()=>{
  const data=__CATALOG__,defs=data.jokers,suits={h:'♥',s:'♠',d:'♦',c:'♣'};
  function node(tag,cls,label){const e=document.createElement(tag);if(cls)e.className=cls;if(label!=null)e.textContent=String(label);return e;}
  function button(cls,label,action,disabled=false){
    const b=node('button','jt-'+cls);b.type='button';b.setAttribute('aria-label',label);b.title=label;
    b.disabled=disabled;b.onclick=action;return b;
  }
  const icons={
    deck:'<path d="M8 11L27 5L34 31L15 37Z" fill="#feefbb"/><rect x="18" y="10" width="21" height="29" rx="3" fill="#b04746" stroke="#fff8d6" stroke-width="2"/><path d="M24 22L29 27L34 22M29 16V27" fill="none" stroke="#fff6ce" stroke-width="3"/>',
    chip:'<circle cx="22" cy="22" r="20" fill="#8c3433" stroke="#ffefbb" stroke-width="2"/><circle cx="22" cy="22" r="17" stroke="#fff7e5" stroke-width="5" stroke-dasharray="7 6.35" fill="none"/><circle cx="22" cy="22" r="12" fill="#fff2ca"/><path d="M19 14L30 22L19 30Z" fill="#8c3433"/>',
    gem:'<path d="M2 15L12 4H32L42 15L22 40Z" fill="#54e5eb" stroke="#fff7ef" stroke-width="2"/><path d="M2 15H42L22 40ZM12 4L22 15L32 4L36 15H8Z" fill="#9971f9"/><path d="M18 11L31 19L18 29Z" fill="white" transform="translate(0 2)"/>',
    bag:'<path d="M7 15H37L40 40H4Z" fill="#ffe098" stroke="#683523" stroke-width="2"/><path d="M14 19V12a8 8 0 1 1 16 0V19M14 27L20 33L31 22" fill="none" stroke="#683523" stroke-width="4"/>',
    coin:'<circle cx="22" cy="22" r="19" fill="#ffda74" stroke="#a66223" stroke-width="3"/><circle cx="22" cy="22" r="14" stroke="#db912f" stroke-width="2" fill="none"/><path d="M22 9L26 18L35 22L26 26L22 35L18 26L9 22L18 18Z" fill="#9a571f"/>',
    bottle:'<path d="M16 5H28V17C48 28 35 41 22 41S-4 28 16 17Z" fill="#9ce5e0" stroke="#fef4ce" stroke-width="2"/><path d="M10 26Q19 21 22 25T34 24C37 41 8 41 10 26" fill="#b44580"/><path d="M14 6H30" stroke="#e3a350" stroke-width="7"/>',
    planet:'<circle cx="22" cy="22" r="15" fill="#a890ff"/><path d="M6 22Q-6 40 25 26T35 13" fill="none" stroke="#ffeba8" stroke-width="4"/>',
    scroll:'<path d="M9 7H34L37 35H12Z" fill="#fff4c3"/><path d="M8 7H36M11 36H39" stroke="#bd8042" stroke-width="6" stroke-linecap="round"/><path d="M22 12L25 19L32 21L25 23L22 30L19 23L12 21L19 19Z" fill="#ba4759"/>',
    prism:'<path d="M22 2L39 13L35 32L22 42L6 30L4 13Z" fill="#78e4f6" stroke="#fbebcb" stroke-width="2"/><path d="M4 13L22 19L39 13L22 42Z" fill="#9965e8"/><path d="M22 2L22 19L39 13Z" fill="#ff99c9"/><path d="M10 14L16 9L19 15Z" fill="white"/>',
    wings:'<path d="M20 26L2 9Q1 23 11 24L6 25Q11 34 20 32M24 26L42 9Q43 23 33 24L38 25Q33 34 24 32" fill="#fff5da" stroke="#d69bf4" stroke-width="1.3"/>'
  };
  function icon(key){
    const e=node('span','jt-icon');e.setAttribute('aria-hidden','true');
    e.innerHTML='<svg viewBox="0 0 44 44" focusable="false">'+icons[key]+'</svg>';return e;
  }
  function poker(card,action,selected,verb){
    const rank=card.c==='T'?'10':card.c,suit=suits[card.s]||'?';
    const badges=[{foil:'箔饰',holo:'全息',poly:'多彩'}[card.edt],{bonus:'宝珠',mult:'曙光',face:'节庆',glass:'琉璃',steel:'钢印',stone:'磐石'}[card.enh],{red:'赤印',gold:'金印',purple:'紫印'}[card.seal]].filter(Boolean);
    const label=[{h:'红桃',d:'方块',c:'梅花',s:'黑桃'}[card.s]+' '+rank,...badges,verb].filter(Boolean).join('，');
    const e=action?button('poker',label,action):node('div','jt-poker');
    e.setAttribute('aria-label',label);if(action)e.setAttribute('aria-pressed',String(!!selected));
    if(selected)e.className+=' is-selected';
    e.dataset.cid=String(card.id);e.dataset.rank=String(card.c);e.dataset.suit=String(card.s);
    e.style.setProperty('--suit',card.s==='h'||card.s==='d'?'#ae293a':'#173538');
    e.append(node('b','jt-rank',rank),node('span','jt-suit',suit),icon('wings'),node('strong','jt-pip',suit));
    if(badges.length)e.append(node('small','jt-card-badges',badges.join(' ')));
    return e;
  }
  const marks={pair:'AA',triple:'333',flush:'♥♥',straight:'345',sf:'♠↑',full:'3+2',four:'4K',
    heart_x:'♥×',spade_x:'♠×',diamond_x:'♦×',club_x:'♣×',heart:'♥+',spade:'♠+',pairadd:'2+',flushadd:'♦+',
    straightadd:'↑+',face:'K',xmult:'×1.5',growth:'↗',discard:'↺',highcard:'A',random:'⚄'};
  function illustration(id,anime){
    const def=defs[id]||data.items[id],a=node('div','jt-joker-art');
    a.setAttribute('role','img');a.setAttribute('aria-label',def.name);
    if(anime&&def.file){
      a.dataset.art=String(def.index);a.dataset.artFile=def.file;
      a.style.backgroundImage='url("/game-art/'+def.file+'?v=anime-jokers-v1")';a.style.backgroundSize='400% 200%';
      a.style.backgroundPosition=(def.index%4*100/3)+'% '+Math.floor(def.index/4)*100+'%';
    }else if(def.category){
      a.dataset.kind=def.category;
      const art={ct_glass:'bottle',ct_holo:'prism',ct_foil:'coin',ct_bonus:'gem',ct_mult:'chip'};
      a.append(icon(art[id]||{'塔罗':'scroll','星球':'planet','灵体':'bottle'}[def.category]));
    }else{
      if(anime){
        a.dataset.family=id.split('_')[0];
        a.append(icon(id==='diamond_x'?'prism':id==='highcard'?'deck':'wings'));
      }
      a.append(node('b','jt-mark',marks[id]));
    }
    return a;
  }
  function paint(box,s){
    const room=state.gst?.room,game=s.game,solo=game==='balatro_solo';
    if(!room||room.game!==game||(!solo&&game!=='balatro'))return;
    const anime=typeof gameAppearance==='function'&&gameAppearance()==='anime';
    const uid=state.uid,rid=room.room_id,token=state.token,pv0=state.gpriv;
    const member=room.players.includes(uid)&&s.players.includes(uid)&&!room.spectators?.includes(uid);
    const finished=s.done||room.status==='ended',shop=solo&&s.shop_phase&&s.shop&&!finished;
    const pv=member&&room.status==='playing'&&!finished&&pv0&&
      (solo?Array.isArray(pv0.cons)&&(!pv0.game||pv0.game===game)&&(pv0.owner_uid==null||pv0.owner_uid===uid):
        pv0.game===game&&pv0.owner_uid===uid)?pv0:{};
    let move=state.jokerView;
    if(!move||move.uid!==uid||move.rid!==rid||move.round!==room.round||move.token!==token||move.game!==game){
      move={uid,rid,round:room.round,token,game};state.jokerView=move;
    }
    if(move.busy&&move.busy.private!==pv0)move.busy=null;
    const phase=finished?'end':shop?'shop':'play';
    if(move.phase!==phase||move.blind!==s.blind||move.turn!==s.turn_uid){
      Object.assign(move,{phase,blind:s.blind,turn:s.turn_uid,discard:false,inspect:null,item:null,offer:null});
    }
    const root=node('section','jt-table'+(anime?' jt-anime':'')+(solo?' jt-solo':''));
    root.dataset.phase=phase;box.appendChild(root);
    const current=()=>state.jokerView===move&&state.uid===uid&&state.token===token&&state.groom===rid
      &&state.gst?.room===room&&room.round===move.round&&state.gst?.state===s&&state.gpriv===pv0&&root.isConnected;
    const active=()=>current()&&member&&room.status==='playing'&&s.turn_uid===uid&&s.alive.includes(uid)
      &&!finished&&s.winner==null&&Array.isArray(pv.hand)&&!move.busy&&!move.inspect;
    const myTurn=()=>active()&&!shop;
    function refresh(){if(current())renderGamePanel();}
    const hand=pv.hand||[],sel=pv.sel||[],selected=hand.filter(c=>sel.includes(c.id));
    const owned=member?s.jokers[uid]||[]:[],items=pv.cons||[];
    const item=data.items[items[move.item]],needsCard=item&&!['level','destroy_cash'].includes(item.op);
    const left=s.discards_left?.[uid];
    function send(action){
      const {cid,op}=action;
      if(!active()||!!shop!==['buy','reroll','next'].includes(op))return;
      if(['select','unselect','discard'].includes(op)&&!hand.some(c=>c.id===cid))return;
      if(op==='select'&&(sel.includes(cid)||sel.length>=5))return;
      if(op==='unselect'&&!sel.includes(cid))return;
      if(op==='discard'&&(sel.includes(cid)||left===0))return;
      if(op==='play'&&!sel.length)return;
      const pending={private:pv0};
      Object.assign(move,{busy:pending,discard:false,item:null,offer:null});refresh();
      function retry(){
        if(state.jokerView===move&&move.busy===pending&&state.uid===uid&&state.token===token&&state.groom===rid){
          move.busy=null;renderGamePanel();
        }
      }
      gameAPI('action',{room_id:rid,action}).then(reply=>{if(reply?.ok===false)retry();},retry);
      // Rule rejections arrive on the room stream before any new hand is dealt.
      const stream=state.es;
      if(stream){
        const release=()=>{stream.removeEventListener('message',receive);clearTimeout(timer);};
        function receive(event){
          const frame=JSON.parse(event.data);
          if(frame.t==='game_private'&&frame.room_id===rid)release();
          if(frame.t==='error'&&frame.code==='game'){release();retry();}
        }
        const timer=setTimeout(()=>{release();retry();},8000);
        stream.addEventListener('message',receive);
      }
    }
    const header=node('header','jt-head'),player=solo?s.players[0]:uid;
    header.setAttribute('role','status');
    const title=solo?s.blind_layer+' '+s.blind+'/'+s.max_blind:'第 '+s.blind+' 盲注';
    header.append(node('strong','',finished?'本局结束':shop?'过关商店':title));
    if(solo){
      const money=node('b','jt-money',s.dollars);money.setAttribute('aria-label',s.dollars+' 金币');
      header.append(node('span','jt-lives','♥ '+s.lives),icon('coin'),money);
    }else header.append(node('span','jt-turn',finished?'':s.turn_uid===uid?'你的回合':'轮到 '+gnick(s.turn_uid)));
    const points=node('b','jt-score',s.score[player]??'—');
    if(member||solo)header.append(points,node('span','jt-target','/ '+(solo?s.blind_target:s.blind_targets[uid])));
    points.setAttribute('aria-label','累计 '+points.textContent);root.append(header);
    if(!solo){
      const seats=node('div','jt-seats');root.append(seats);
      for(const who of s.players){
        const seat=node('div','jt-seat'+(s.turn_uid===who?' is-turn':''));
        seat.append(node('b','',gnick(who)+(who===uid?'·我':'')),node('span','','♥'+s.hp[who]),
          node('span','',s.alive.includes(who)?'◉ '+s.score[who]+' · '+s.hand_size[who]+'张':'已出局'));
        seats.append(seat);
      }
    }
    if(solo&&s.is_boss&&!shop)root.append(node('p','jt-warning',s.boss_name+' · '+s.boss_debuff));
    if(shop)market();else table();
    if(member)slots();
    if(finished)root.append(node('p','jt-winner',s.winner!=null?gnick(s.winner)+' 获胜':'本局已结束'));
    function table(){
      const arena=node('section','jt-arena'),last=s.last_play;
      const shown=selected.length?selected:last?.cards||[];
      const title=move.discard?'点未入台的手牌弃掉并补抽':item?item.name+' · '+item.desc:
        selected.length?(pv.preview?.name||'已选')+' · '+selected.length+'/5':
        last?gnick(last.uid)+' · '+last.name+' +'+last.points:member?'出战区 · 最多五张':'观战';
      const label=node('h3','jt-status',title);label.setAttribute('role','status');arena.append(label);
      const stage=node('div','jt-stage');arena.append(stage);root.append(arena);
      for(let i=0;i<5;i++){
        const card=shown[i];
        stage.append(card?poker(card,selected.length&&myTurn()&&!item?()=>send({op:'unselect',cid:card.id}):null,
          !!selected.length,selected.length?'撤回':'' ):node('span','jt-empty-card','✦'));
      }
      if(last&&!selected.length&&last.effects?.length)arena.append(node('small','jt-result',last.effects.join(' · ')));
      if(!hand.length){
        root.append(node('p','jt-private-note',finished?'本局已结束 · 仅保留公开结算牌':
          !member?'观战 · 仅显示公开结算牌':pv.hand?'手牌已用完':'等待发牌'));
        return;
      }
      const own=node('section','jt-own-hand'),cards=node('div','jt-hand');
      own.append(cards);root.append(own);
      for(const card of hand){
        const on=sel.includes(card.id),boss=s.boss;
        const banned=boss&&(boss.kind==='suit_ban'&&boss.suit===card.s||boss.kind==='face_ban'&&'JQK'.includes(card.c));
        const op=item?'use':on?'unselect':move.discard?'discard':'select';
        const verb=item?'使用'+item.name:on?'已入台，撤回':move.discard?'弃掉并补抽':banned?'禁止出战':'选入出战区';
        const c=poker(card,myTurn()?()=>send(item?{op,slot:move.item,cid:card.id}:{op,cid:card.id}):null,on,verb);
        if(c.tagName==='BUTTON')c.disabled=item?(!needsCard||on):move.discard?on:!on&&(!!banned||sel.length>=5);
        if(banned&&!item&&!move.discard)c.className+=' jt-banned';
        cards.append(c);
      }
      const tools=node('aside','jt-tools');root.append(tools);
      if(item){
        const cancel=button('cancel','取消使用',()=>{move.item=null;refresh();});
        cancel.append(node('b','','取消'));tools.append(cancel);
        if(needsCard)tools.append(node('b','jt-aim','点未入台手牌使用'));
        else{
          const use=button('use','确认使用'+item.name,()=>send({op:'use',slot:move.item}),!myTurn());
          use.append(icon('bottle'),node('b','','使用'+item.name));tools.append(use);
        }
        return;
      }
      // Solo has a per-blind limit, but the snapshot has no remaining-discard counter.
      const hint=solo?'每盲限 '+data.discards:'剩 '+left+' 次';
      const discard=button('discard'+(move.discard?' is-armed':''),'弃牌堆，'+hint,()=>{
        if(myTurn()){move.discard=!move.discard;refresh();}
      },!myTurn()||left===0);
      discard.setAttribute('aria-pressed',String(move.discard));
      discard.append(icon('deck'),node('strong','',move.discard?'取消':'弃牌'),node('small','',hint));
      const remain=solo?s.hands_max-s.hands_used:s.plays_left[uid];
      const play=button('settle','出牌结算，剩 '+remain+' 手',()=>send({op:'play'}),!myTurn()||!sel.length||move.discard);
      play.append(icon(anime?'gem':'chip'),node('strong','','出牌'),node('small','','余 '+remain+' 手'));
      tools.append(discard,play);
    }
    function market(){
      const stock=s.shop,market=node('section','jt-market');
      const offers=[];
      for(const [what,list] of [['joker',stock.jokers],['cons',stock.cons]]){
        const shelf=node('div','jt-shelf');market.append(shelf);
        list.forEach((it,idx)=>{
          const def=defs[it.id]||data.items[it.id],key=what+idx;
          const card=button('offer',def.name+'，'+(it.sold?'售罄':it.price+' 金币')+'，'+def.desc,()=>{
            if(active()){move.offer=key;refresh();}
          },!active()||it.sold);
          card.dataset.what=what;card.dataset.price=it.price;card.dataset.sold=String(it.sold);
          card.dataset.id=it.id;card.setAttribute('aria-pressed',String(move.offer===key));
          const price=node('b','jt-price');if(!it.sold)price.append(icon('coin'));
          price.append(node('span','',it.sold?'售罄':it.price));
          card.append(illustration(it.id,anime),node('strong','',def.name),price);
          shelf.append(card);offers.push({key,what,it,def,idx});
        });
      }
      const panel=node('div','jt-order');panel.setAttribute('role','status');
      const pick=offers.find(o=>o.key===move.offer&&!o.it.sold);
      if(pick){
        const {what,it,def,idx}=pick;
        const full=what==='joker'?owned.length>=data.maxJ:items.length>=data.maxC;
        const reason=full?'槽位已满':s.dollars<it.price?'金币不足':'';
        const buy=button('buy','购买'+def.name+'，'+it.price+' 金币',()=>send({op:'buy',what,idx}),!!reason||!active());
        buy.append(icon('bag'),node('strong','',reason||'购买 '+it.price));
        panel.append(node('span','',(def.category||def.rarity)+' · '+def.desc),buy);
      }else panel.append(node('span','',member?'点商品查看能力与价格':'观战 · 过关商店'));
      market.append(panel);
      if(member){
        const tools=node('aside','jt-tools'),cost=stock.reroll_cost;
        const reroll=button('reroll','刷新商店，'+cost+' 金币',()=>send({op:'reroll'}),!active()||s.dollars<cost);
        reroll.append(node('strong','','↻ 刷新'),icon('coin'),node('b','',cost));
        const next=button('next','继续，进入下一盲注',()=>send({op:'next'}),!active());
        next.append(node('strong','','继续 →'));tools.append(reroll,next);market.append(tools);
      }
      root.append(market);
    }
    function slots(){
      const row=node('section','jt-rack');root.append(row);
      function rack(ids,n,cons){
        const group=node('div',cons?'jt-pockets':'jt-jokers');
        group.setAttribute('role','group');group.setAttribute('aria-label',(cons?'消耗品':'小丑牌')+' '+ids.length+'/'+n);
        group.style.setProperty('--n',n);row.append(group);
        for(let slot=0;slot<n;slot++){
          const id=ids[slot],def=defs[id]||data.items[id];
          if(!def){
            const empty=node('span','jt-vacant');empty.setAttribute('aria-label',(cons?'消耗品':'小丑牌')+'空槽 '+(slot+1));
            empty.append(cons?icon('bottle'):node('b','','♧'));group.append(empty);continue;
          }
          const c=button(cons?'item':'joker',def.name+'，'+def.desc,()=>{
            if(!current()||move.busy)return;
            move.discard=false;move.inspect=id;move.slot=slot;refresh();
          });
          c.dataset.joker=id;c.append(illustration(id,anime),node('strong','',def.name));group.append(c);
        }
      }
      rack(owned,solo?data.maxJ:owned.length,false);
      if(solo)rack(items,data.maxC,true);
      const levels=Object.entries(s.hand_level||{}).map(([id,l])=>data.hands[id]+' Lv'+l);
      if(levels.length)root.append(node('small','jt-level',levels.join(' · ')));
      const id=move.inspect,def=defs[id]||data.items[id];
      if(!def)return;
      const inspector=node('section','jt-inspector');
      inspector.setAttribute('role','dialog');inspector.setAttribute('aria-label',def.name);
      const close=button('close','返回牌桌',()=>{if(current()){move.inspect=null;refresh();}});
      close.append(node('strong','','返回牌桌 ×'));
      inspector.append(illustration(id,anime),node('h3','',def.name),node('p','',(def.category||def.rarity)+' · '+def.desc));
      if(def.category&&!shop&&!finished&&items[move.slot]===id){
        const use=button('use','准备使用'+def.name,()=>{
          if(current()){move.item=move.slot;move.inspect=null;refresh();}
        });
        use.append(node('strong','','准备使用'));inspector.append(use);
      }
      inspector.append(close);root.append(inspector);
      inspector.onkeydown=e=>{if(e.key==='Escape')close.onclick();};
      close.focus?.();
    }
    root.onkeydown=e=>{
      if(e.key==='Escape'&&current()&&(move.discard||item||move.offer)){
        move.discard=false;move.item=null;move.offer=null;refresh();
      }
    };
  }
  return {paint,poker,illustration};
})();
Object.assign(GRENDER,{balatro:JokerTableWeb.paint,balatro_solo:JokerTableWeb.paint});
""".replace("__CATALOG__", json.dumps(_CATALOG, ensure_ascii=False))

WEB_CSS = r"""
#gpanel .card:has(.jt-table):not(.full){width:min(960px,calc(100vw - 16px));box-sizing:border-box}
#gmain:has(.jt-table){min-height:0;max-height:calc(92dvh - 150px)}
#gmain:has(.jt-table)~#gpriv{display:none!important}
#gmain:has(.jt-table)~#glog{max-height:58px;font-size:11px}
.jt-table{--felt:#143b35;--well:#0a2c28;--trim:#ba9858;--gold:#f8d991;--pop:#87f2c5;
 position:relative;container-type:inline-size;isolation:isolate;box-sizing:border-box;min-width:0;padding:12px;
 background:radial-gradient(ellipse at 50% 0,#30675777,transparent 75%),var(--felt);
 border:1px solid var(--trim);border-radius:14px;color:#fff8e7;font:600 14px/1.35 system-ui,sans-serif;font-variant-numeric:tabular-nums}
.jt-anime{--felt:#302652;--well:#1d1b43;--trim:#ba93e7;--gold:#ffdf97;--pop:#73ffff;
 background:radial-gradient(ellipse at top,#7653a1,transparent 74%),var(--felt)}
.jt-table *{box-sizing:border-box}
.jt-table h3,.jt-table p{margin:0;color:var(--gold);font:inherit;text-align:center}
#gmain .jt-table button{position:relative;display:flex;align-items:center;justify-content:center;gap:6px;margin:0;
 padding:0;min-width:0;min-height:44px;touch-action:manipulation;cursor:pointer;color:inherit;background:var(--well);
 border:1px solid var(--trim);border-radius:9px;font:inherit;transform:none;box-shadow:0 3px 0 #090f223d;transition:none}
#gmain .jt-table button:disabled{cursor:default;opacity:.65}
#gmain .jt-table button:focus-visible{outline:3px solid var(--pop);outline-offset:1px;z-index:1}
.jt-icon,.jt-icon svg{display:block;width:1.45em;aspect-ratio:1;pointer-events:none}
.jt-head,.jt-seat,.jt-seats,.jt-tools,.jt-order,.jt-price,.jt-rack{display:flex;align-items:center;gap:8px}
.jt-head{padding:0 3px 7px;border-bottom:1px solid var(--trim);font-size:15px}
.jt-head strong,.jt-score{color:var(--gold)}
.jt-score{margin-left:auto;font-size:22px}
.jt-head .jt-money{margin-left:-5px;color:var(--gold)}
.jt-lives{color:#ffb8af}
.jt-turn,.jt-seat b{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.jt-seats{flex-wrap:wrap;margin-top:7px;gap:5px}
.jt-seat{flex:1 1 135px;background:var(--well);padding:5px 8px;gap:6px;border:1px solid transparent;border-radius:7px;font-size:13px}
.jt-seat span{white-space:nowrap}.jt-seat b{margin-right:auto}
.jt-seat.is-turn{border-color:var(--gold);color:var(--gold)}
.jt-arena{padding:7px 5%;background:linear-gradient(90deg,transparent,var(--well),transparent);border-radius:12px;margin-top:7px}
.jt-status,.jt-result,.jt-level{display:block;text-align:center;overflow-wrap:anywhere}
.jt-stage,.jt-hand{display:grid;align-items:stretch;grid-template-columns:repeat(5,minmax(0,1fr));gap:9px;
 max-width:480px;margin:7px auto 1px}
.jt-empty-card,.jt-table .jt-poker{position:relative;display:grid;place-items:center;aspect-ratio:.74;width:100%;min-width:0;
 border:1px dashed #eddbb65c;border-radius:8px;color:#f6dc9e61;font-size:20px}
.jt-anime .jt-empty-card{border-radius:16px 5px;border-color:#e8cbff6b;color:#e6d2ff78}
.jt-table .jt-poker,#gmain .jt-table button.jt-poker{display:block;container-type:inline-size;border:1px solid #e4cc98;
 background:linear-gradient(125deg,#fffdf3,#fff3d9);color:var(--suit);font:700 16px/1 Georgia,serif;border-radius:8px;box-shadow:0 3px 1px #02151488}
.jt-rank,.jt-suit,.jt-pip{position:absolute}
.jt-rank{left:8%;top:6%;font-size:32cqw}.jt-suit{right:8%;top:7%;font-size:28cqw}
.jt-pip{left:50%;top:60%;transform:translate(-50%,-50%);font-size:65cqw}
.jt-card-badges{position:absolute;bottom:1px;left:0;width:100%;text-align:center;border-radius:4px;
 color:#fff9cc;background:#533756;font:700 clamp(9px,14cqw,12px)/1.1 system-ui}
.jt-poker>.jt-icon{display:none}
.jt-anime .jt-poker,#gmain .jt-anime button.jt-poker{border:2px solid #edbaf7;border-radius:15px 5px;
 background:linear-gradient(155deg,#fff 23%,#ffecf9 45%,#c1eeff 95%);box-shadow:0 3px #724295,inset 0 0 0 2px white}
.jt-anime .jt-poker:before{content:'';position:absolute;left:25%;width:50%;aspect-ratio:1;top:60%;
 transform:translateY(-50%) rotate(45deg);background:#fffaf2;box-shadow:0 0 0 2px #9c68be,0 0 0 4px #fdd7f6;border-radius:22%}
.jt-anime .jt-poker>.jt-icon,.jt-anime .jt-poker>.jt-icon svg{display:block;width:100%}
.jt-anime .jt-poker>.jt-icon{position:absolute;left:0;top:60%;transform:translateY(-50%)}
.jt-anime .jt-pip{font-size:48cqw}
.jt-hand{grid-template-columns:repeat(8,minmax(0,1fr));max-width:864px;margin:13px auto}
#gmain .jt-table .jt-hand .jt-poker.is-selected{transform:translateY(-5px);box-shadow:0 0 0 3px var(--pop),0 5px 0 #0f182f}
#gmain .jt-table .jt-banned{text-decoration:line-through;opacity:.52}
.jt-tools{justify-content:center}
#gmain .jt-table .jt-tools button,#gmain .jt-table .jt-order button,#gmain .jt-table .jt-inspector button{
 flex:1;max-width:225px;padding:3px 7px;min-height:49px}
.jt-tools .jt-icon,.jt-tools .jt-icon svg{width:38px}
.jt-tools small{font-size:12px;font-weight:600}
#gmain .jt-table :is(.jt-settle,.jt-next,.jt-buy,.jt-use){background:linear-gradient(#ffe9ae,#ebbf70);color:#452916;border-color:#fff0ba}
#gmain .jt-anime :is(.jt-settle,.jt-next,.jt-buy,.jt-use){background:linear-gradient(120deg,#ffcff8,#9ef9fa);color:#392150;border-color:#f7f0ff;border-radius:19px 5px}
#gmain .jt-table .jt-discard.is-armed{background:#9c3c42;outline:2px solid #ffda98}
.jt-rack{margin:12px auto 0;justify-content:center;max-width:720px}
.jt-jokers,.jt-pockets{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));flex:var(--n);gap:5px}
.jt-jokers{max-width:420px}.jt-pockets{max-width:170px}
.jt-table:not(.jt-solo) .jt-jokers{max-width:315px}
.jt-vacant,#gmain .jt-table :is(.jt-joker,.jt-item){min-height:66px;display:flex;flex-flow:column;justify-content:center;align-items:center;
 gap:3px;border:1px solid #c2bd9d77;border-radius:7px;padding:3px;min-width:0;background:var(--well);font-size:12px}
.jt-vacant{border-style:dashed;color:var(--gold);opacity:.62;font-size:20px}
.jt-rack strong{font-size:11px;line-height:1.2;overflow-wrap:anywhere}
.jt-joker-art{position:relative;display:grid;place-items:center;flex:none;width:45px;aspect-ratio:1;container-type:inline-size;
 border-radius:50%;background:radial-gradient(#1a4b47 52%,#c8a05d 54% 59%,#653d2a 60% 63%,#eac279 64%);
 color:#ffe3a7;box-shadow:0 2px 4px #0004}
.jt-joker-art>.jt-icon,.jt-joker-art>.jt-icon svg{width:87%;margin:auto}
.jt-joker-art[data-kind]{background:#573528;border-radius:6px;box-shadow:inset 0 0 0 2px #b49258}
.jt-mark{font:bold 30cqw/1 Georgia,serif}
.jt-anime .jt-joker-art{background:linear-gradient(135deg,#834695,#392666);border:1px solid #f0b5f9;border-radius:35% 9%}
.jt-anime .jt-joker-art:not([data-kind])>.jt-icon{position:absolute;width:100%;top:1%}
.jt-anime .jt-joker-art[data-family=heart]{background:linear-gradient(140deg,#f45580,#83345e)}
.jt-anime .jt-joker-art[data-family=club]{background:linear-gradient(140deg,#32999b,#1d3859)}
.jt-anime .jt-joker-art[data-family=spade]{background:linear-gradient(140deg,#6281cd,#292659)}
.jt-anime .jt-mark{position:absolute;bottom:5%;background:#311454;color:white;border-radius:6px;padding:2px}
.jt-anime .jt-joker-art[data-art]{background-repeat:no-repeat;background-color:#643763;aspect-ratio:.84;border-radius:8px 3px}
.jt-market{padding:10px 0 0}
.jt-shelf{display:flex;justify-content:center;gap:8px;margin:0 auto 9px}
#gmain .jt-table .jt-offer{flex:1;max-width:164px;flex-flow:column;padding:5px;gap:4px}
.jt-offer .jt-joker-art{width:75px}.jt-offer[data-what=cons] .jt-joker-art{width:44px}
#gmain .jt-table .jt-offer[aria-pressed=true]{outline:3px solid var(--pop)}
#gmain .jt-table .jt-offer[data-sold=true]{opacity:.6;filter:grayscale(.8)}
.jt-price{color:var(--gold);gap:4px}.jt-price .jt-icon,.jt-price svg,.jt-reroll .jt-icon,.jt-reroll .jt-icon svg{width:20px}
.jt-order{justify-content:center;min-height:58px;margin:5px 0 8px;padding:3px 7px;background:var(--well);border-radius:10px;font-size:13px}
#gmain .jt-table .jt-order .jt-buy{flex:0 0 112px}.jt-buy .jt-icon,.jt-buy svg{width:31px}
.jt-table:has(.jt-inspector)>:not(.jt-inspector){display:none}
.jt-inspector{display:flex;flex-direction:column;align-items:center;gap:13px;padding:10px}
.jt-inspector .jt-joker-art{width:min(220px,52vw)}.jt-inspector button{width:100%}
.jt-inspector h3{font-size:20px}.jt-inspector p{max-width:350px}
@media(max-width:560px){
 #gpanel .card:has(.jt-table){padding:9px}
 .jt-table{padding:8px}
}
@container(max-width:680px){
 .jt-hand{grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;max-width:395px;margin:11px auto}
 .jt-head{font-size:13px;gap:6px}.jt-score{font-size:18px}
 .jt-seat{font-size:11px;gap:4px;padding:4px}
 .jt-arena{padding:5px 3px}.jt-stage{gap:6px;max-width:350px}
 .jt-hand .jt-poker{aspect-ratio:.86}
 .jt-status,.jt-tools,.jt-market{font-size:13px}.jt-tools small{font-size:11px}
 .jt-tools .jt-icon,.jt-tools .jt-icon svg{width:32px}
 .jt-tools .jt-reroll .jt-icon,.jt-tools .jt-reroll svg{width:20px}
 .jt-rack,.jt-jokers,.jt-pockets{gap:4px}
 .jt-solo .jt-rack .jt-joker-art{width:min(34px,9cqw)}
 .jt-solo .jt-jokers,.jt-solo .jt-pockets{gap:3px}
 #gmain .jt-solo .jt-rack :is(.jt-joker,.jt-item){padding:2px}
 .jt-solo .jt-rack strong{font-size:11px;text-wrap:balance}
 .jt-offer .jt-joker-art{width:min(66px,19cqw)}
 .jt-offer[data-what=cons] .jt-joker-art{width:36px}
}
"""
