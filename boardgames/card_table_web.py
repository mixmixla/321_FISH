"""Gem City and Love Letter presentation; rules and private delivery stay in Hub."""

WEB_JS = r"""
const CardTableWeb = (() => {
  const inks={o:'#424550',d:'#b6c7d7',r:'#b83d49',e:'#247c5e',s:'#336ab4',g:'#b78025'};
  const labels={o:'黑',d:'白',r:'红',e:'绿',s:'蓝',g:'金'};
  const gemColors=['o','d','r','e','s'];
  const gemNames={o:'黑玛瑙',d:'白钻石',r:'红宝石',e:'祖母绿',s:'蓝宝石',g:'黄金'};
  const tierNames={1:'矿场',2:'工坊',3:'商贸城市'};
  const animeTierNames={1:'到货',2:'工坊',3:'精品'};
  // Each row names the 20 atlas cells in rule art-index order.
  const nightMarketNames={
    1:['玄石裂脉','虎纹黑玛瑙','黑石吊场','偷矿小车',
       '夹缝白钻','晨辉白钻','溪边筛钻','白钻吊篮',
       '岩缝红宝','赤壁矿场','疾走红矿车','热气红晶洞',
       '树根玉脉','翠晶满篮','四方绿矿场','薄荷矿车',
       '蓝晶灯坑','蓝宝淘洗盘','插旗蓝矿场','蓝晶出洞车'],
    2:['黑曜踏轮机','玛瑙小黑猫','黑石珠宝匣','乌珠项链铺',
       '白钻抛光台','白钻镶戒台','白钻玻璃柜','白钻耳饰铺',
       '炉边夹红宝','红晶打磨台','红宝双门柜','丝绒红宝盒',
       '玉兽雕刻台','祖母绿戒台','薄荷翡翠柜','玉坠小窗',
       '蓝宝飞轮锯','蓝晶浮雕坊','蓝宝柜台铃','钴蓝风铃铺'],
    3:['黑曜拍卖台','玛瑙行会楼','黑曜拱廊','玄石阶顶楼',
       '白钻三窗行','晶钻金库','白钻钟楼','白钻门廊宫',
       '红宝灯市','红宝阶顶楼','红晶议价厅','红宝矿业所',
       '翡翠阶梯宫','绿瓦宝石行','翠晶玻璃穹顶','长腿翠宝塔',
       '钴蓝转角行','蓝宝码头楼','深蓝三顶宫','蓝晶叠台塔'],
  };
  const loveNames={1:'护卫',2:'牧师',3:'男爵',4:'侍女',5:'王子',6:'国王',7:'伯爵夫人',8:'公主'};
  const loveEffects={1:'猜中目标持牌即可淘汰',2:'查看一名目标的持牌',3:'与目标比较持牌点数',4:'获得侍女保护',5:'令目标弃牌并重新摸牌',6:'与目标交换持牌',7:'与公主同持时必须弃出',8:'弃出公主即刻出局'};
  const sources=new Map();
  function node(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;}
  function art(file,index,cols,rows,title){
    const e=node('div','ct-art');e.setAttribute('role','img');e.setAttribute('aria-label',title);
    if(!Number.isInteger(index)||index<0||index>=cols*rows){e.classList.add('ct-no-art');e.textContent=title;return e;}
    e.dataset.art=String(index);e.dataset.artFile=file;
    e.style.backgroundImage='url("/game-art/'+file+'")';
    e.style.backgroundSize=(cols*100)+'% '+(rows*100)+'%';
    e.style.backgroundPosition=(cols===1?0:(index%cols)*100/(cols-1))+'% '+(rows===1?0:Math.floor(index/cols)*100/(rows-1))+'%';
    let source=sources.get(file);
    if(!source){
      source={image:new Image(),targets:new Set(),ready:false,failed:false};sources.set(file,source);
      source.image.onload=()=>{source.ready=true;for(const target of source.targets)fit(target,source.image);source.targets.clear();};
      source.image.onerror=()=>{source.failed=true;for(const target of source.targets)target.classList.add('ct-art-missing');source.targets.clear();};
      source.image.src='/game-art/'+file;
    }
    function fit(target,image){target.style.aspectRatio=(image.naturalWidth/cols)+' / '+(image.naturalHeight/rows);}
    if(source.ready)fit(e,source.image);else if(source.failed)e.classList.add('ct-art-missing');else source.targets.add(e);
    return e;
  }
  function cost(tokens,colors){
    const row=node('span','ct-cost');
    for(const [color,count] of Object.entries(tokens||{})){
      if(!(count>0))continue;
      const chip=node('span','ct-cost-chip');chip.style.setProperty('--gem-ink',inks[color]||'#666');
      chip.title=(colors&&colors[color]||labels[color]||color)+' × '+count;
      chip.append(node('i','ct-gem ct-gem-'+color,labels[color]||color),node('b','',String(count)));row.appendChild(chip);
    }
    if(!row.children.length)row.appendChild(node('span','ct-free','0'));
    return row;
  }
  function gemSkin(){return typeof gameAppearance==='function'&&gameAppearance()==='anime'?'anime':'plain';}
  function jewel(color,mode=gemSkin()){
    const e=node('span','ct-cut ct-cut-'+(gemNames[color]?color:'neutral'));
    if(mode==='anime')e.classList.add('ct-sticker-cut');
    e.setAttribute('role','img');e.setAttribute('aria-label',gemNames[color]||'宝石');
    e.appendChild(node('i','ct-cut-stone'));return e;
  }
  function slime(pose){
    const badge=node('span','ct-slime ct-slime-'+pose);
    badge.setAttribute('aria-hidden','true');
    badge.append(node('i','ct-slime-face'),jewel('r','anime'));
    return badge;
  }
  function gemCost(tokens){
    const row=node('span','ct-cost ct-jewel-cost');
    for(const c of gemColors){
      const count=Number((tokens||{})[c])||0;if(count<=0)continue;
      const chip=node('span','ct-price-coin ct-coin-'+c);chip.dataset.gem=c;
      chip.setAttribute('aria-label',gemNames[c]+' '+count);chip.title=gemNames[c]+' × '+count;
      chip.append(node('i','ct-coin-facet'),node('b','',String(count)));row.appendChild(chip);
    }
    if(!row.children.length)row.appendChild(node('span','ct-free','0'));
    return row;
  }
  function cardIdentity(card){
    return JSON.stringify([card.tier,card.art_set,card.art,card.title,card.disc,card.pts,
      gemColors.map(c=>Number((card.cost||{})[c])||0)]);
  }
  function jewelCard(card,tier){
    return card.art_set==='jewel-v2'&&[1,2,3].includes(tier)&&Number.isInteger(card.art)
      &&card.art>=0&&card.art<20&&Math.floor(card.art/4)===gemColors.indexOf(card.disc);
  }
  function cardName(card,tier,mode=gemSkin()){
    if(jewelCard(card,tier)){
      if(mode==='anime')return nightMarketNames[tier][card.art];
      if(card.title)return card.title;
    }
    return (gemColors.includes(card.disc)?gemNames[card.disc]:'宝石')+' · '+(tierNames[tier]||'发展卡');
  }
  function development(card,options){
    options=options||{};const tier=Number(card.tier)||options.tier||1;
    const mode=options.mode||gemSkin(),validArt=jewelCard(card,tier);
    const title=cardName(card,tier,mode);
    const wrap=node('article','ct-development');wrap.dataset.title=title;wrap.dataset.discount=card.disc;
    if(validArt)wrap.dataset.cardId=tier+'-'+card.art;
    const face=node(options.onSelect||options.onBuy||options.onView?'button':'div','ct-face');
    if(options.onSelect){face.type='button';face.onclick=options.onSelect;face.setAttribute('aria-label','选择 '+title);face.setAttribute('aria-pressed',String(!!options.selected));}
    else if(options.onView){face.type='button';face.onclick=options.onView;face.setAttribute('aria-label','欣赏 '+title);}
    else if(options.onBuy){face.type='button';face.disabled=!options.canBuy;face.onclick=options.onBuy;face.setAttribute('aria-label','购买 '+title);}
    const anime=mode==='anime';
    let image;
    if(validArt){
      if(anime)image=art('gemcity-night-market-'+tier+'.webp',card.art,4,5,title);
      else if(tier===2&&(card.art===10||card.art===11)){
        image=art('gemcity-plain-ruby-shop.webp',card.art-10,2,1,title);
        image.dataset.art=String(card.art);
      }else image=art('gemcity-plain-v3-'+tier+'.webp',card.art,4,5,title);
      image.classList.add('ct-illustrated-card');
    }else{
      image=node('div','ct-art ct-neutral ct-neutral-'+card.disc);
    }
    image.setAttribute('role','img');image.setAttribute('aria-label',title);
    const discountColor=gemColors.includes(card.disc)?card.disc:null;
    const emblem=jewel(discountColor,mode);
    emblem.classList.add('ct-card-emblem');
    image.appendChild(emblem);
    const head=node('div','ct-card-head');
    if(Number(card.pts)>0)head.appendChild(node('b','ct-points',String(card.pts)));
    const discount=node('span','ct-discount');discount.title='永久 '+(gemNames[discountColor]||'宝石')+' +1';
    discount.setAttribute('aria-label',discount.title);discount.appendChild(jewel(discountColor,mode));
    head.appendChild(discount);image.appendChild(head);
    const caption=node('div','ct-card-caption');
    caption.append(node('strong','ct-card-name',title),gemCost(card.cost));
    face.append(image,caption);
    wrap.classList.toggle('ct-selected',!!options.selected);wrap.classList.toggle('ct-affordable',!!options.canBuy);
    if(options.onSelect){
      const mark=node('span','ct-card-mark');mark.setAttribute('aria-hidden','true');face.appendChild(mark);
    }
    if(options.onView)face.appendChild(node('span','ct-view-label','点击欣赏'));
    wrap.appendChild(face);
    if(options.onReserve){const reserve=node('button','ct-reserve',options.reserveFull?'保留已满':'保留');reserve.type='button';reserve.disabled=!options.canReserve;reserve.onclick=options.onReserve;reserve.setAttribute('aria-label','保留 '+title);wrap.appendChild(reserve);}
    return wrap;
  }
  function owned(game,s){
    const room=state.gst&&state.gst.room;
    const players=room&&Array.isArray(room.players)?room.players:(s.players||[]);
    return !!(room&&room.game===game&&room.room_id===state.groom&&players.includes(state.uid));
  }
  function canAct(game,s,turn){
    const room=state.gst&&state.gst.room;
    return owned(game,s)&&room.status==='playing'&&state.gst.state===s&&s.winner_uid==null&&s.status!=='ended'&&turn===state.uid;
  }
  function personal(box,s,afford,send,controls){
    if(!owned('gemcity',s))return;
    const pv=state.gpriv||{},myTurn=canAct('gemcity',s,s.turn_uid);
    const section=node('section','ct-personal');section.setAttribute('aria-label','我的保留卡与藏册');
    const album=node('details','ct-album');
    const collection=Array.isArray(pv.collection)?pv.collection:[];
    const count=Array.isArray(pv.collection)?collection.length:(Number(pv.cards)||0);
    const key=state.groom+':'+state.uid+':'+((state.gst.room||{}).round||0);
    album.open=state.ctAlbumOpen===key;
    const summary=node('summary','','我的藏册 · '+count+' 张 · '+(album.open?'收起':'展开浏览'));album.appendChild(summary);
    const grid=node('div','ct-album-grid'),view=node('div','ct-album-view');view.hidden=true;
    const identity=cardIdentity;
    function show(index,focus){
      if(!owned('gemcity',s)||state.gst.state!==s||state.gpriv!==pv||!collection[index])return;
      const card=collection[index];state.ctViewedCard={context:key,index,identity:identity(card)};
      view.innerHTML='';const back=node('button','gbtn ct-album-back','返回卡册');back.type='button';
      back.onclick=()=>{state.ctViewedCard=null;view.hidden=true;grid.hidden=false;if(focus&&focus.focus)focus.focus();};
      view.append(back,node('p','ct-view-note','已购藏品 · '+cardName(card,card.tier)),development(card,{colors:s.colors}));
      grid.hidden=true;view.hidden=false;
    }
    collection.forEach((card,index)=>grid.appendChild(development(card,{colors:s.colors,onView:event=>show(index,event&&event.currentTarget)})));
    if(!collection.length)grid.appendChild(node('p','ct-empty',count?'旧版牌局仅提供已购张数':'购得的发展卡会保存在这里'));
    album.append(grid,view);album.ontoggle=()=>{if(album.isConnected){state.ctAlbumOpen=album.open?key:null;summary.textContent='我的藏册 · '+count+' 张 · '+(album.open?'收起':'展开浏览');}};
    const previous=state.ctViewedCard;
    if(previous&&previous.context===key&&collection[previous.index]&&identity(collection[previous.index])===previous.identity)show(previous.index);
    const reserved=Array.isArray(pv.reserved)?pv.reserved:[];
    const head=node('div','ct-reserve-head');
    head.appendChild(node('h3','ct-section-title','我的保留卡 · '+reserved.length+'/3'));
    if(gemSkin()==='anime')head.appendChild(slime('parcel'));
    section.appendChild(head);
    const row=node('div','ct-reserved-grid');
    for(let index=0;index<3;index++){
      const card=reserved[index];
      if(!card){
        const slot=node('div','ct-reserved-slot');slot.appendChild(node('span','ct-slot-icon','◇'));
        slot.setAttribute('aria-label','空预留位置');row.appendChild(slot);continue;
      }
      row.appendChild(development(card,{colors:s.colors,myTurn,canBuy:myTurn&&afford(card),
        selected:controls&&controls.selected(index,card),onSelect:controls?()=>controls.select(index,card):null,
        onBuy:()=>send({op:'buy_res',idx:index})}));
    }
    section.append(row,album);box.appendChild(section);
  }
  function gemcity(box,s){
    const mode=gemSkin(),anime=mode==='anime';
    const table=node('div','ct-table ct-gemcity ct-gem-'+mode);table.dataset.gemAppearance=mode;box.appendChild(table);
    const me=state.uid,token=state.token,room=state.gst&&state.gst.room;
    const roomId=room&&room.room_id,gameRound=room&&room.round;
    const mine=owned('gemcity',s),myTurn=canAct('gemcity',s,s.turn_uid);
    const context=JSON.stringify([state.groom,me,token,room&&room.round]);
    let move=state.ctGemMove;
    if(!move||move.context!==context){move={context,pick:null,coins:[],busy:false,message:''};state.ctGemMove=move;}
    if(move.busy&&move.snapshot!==s){move.busy=false;move.message='';move.pick=null;move.coins=[];}
    if(!myTurn){move.coins=[];move.busy=false;}
    const current=()=>state.ctGemMove===move&&state.uid===me&&state.token===token
      &&state.groom===roomId&&state.gst&&state.gst.room&&state.gst.room.room_id===roomId
      &&state.gst.room.round===gameRound&&state.gst.state===s;
    const live=()=>current()&&table.isConnected;
    const enabled=()=>live()&&canAct('gemcity',s,s.turn_uid)&&!move.busy;
    const bank=s.bank||{},toks=(s.tokens||{})[me]||{},disc=(s.discount||{})[me]||{};
    const pv=mine?(state.gpriv||{}):{},reserved=Array.isArray(pv.reserved)?pv.reserved:[];
    const afford=card=>gemColors.reduce((gold,c)=>gold+Math.max(0,(Number((card.cost||{})[c])||0)
      -(Number(disc[c])||0)-(Number(toks[c])||0)),0)<=(Number(toks.g)||0);
    const getCard=pick=>pick&&(pick.kind==='reserved'?reserved[pick.idx]:((s.market||{})[pick.tier]||[])[pick.idx]);
    if(move.pick&&(!getCard(move.pick)||cardIdentity(getCard(move.pick))!==move.pick.identity))move.pick=null;
    const top=node('header','ct-table-top');
    const status=s.winner_uid!=null?'胜者 · '+gnick(s.winner_uid):s.status==='ended'?'本局结束':
      (myTurn?'你的回合':'轮到 '+gnick(s.turn_uid));
    const brand=node('div','ct-gem-brand');
    const brandText=node('div','ct-gem-brandcopy');
    brandText.append(node('h2','','璀璨宝石'),node('small','',anime?'史莱姆珠宝夜市':'珠宝商的牌桌'));
    if(!anime)brand.appendChild(jewel('d',mode));
    brand.appendChild(brandText);
    const turn=node('div','ct-gem-turn');
    turn.append(node('strong','ct-turn',status),node('span','ct-table-goal',s.win_pts?'目标 '+s.win_pts+' 声望':'发展卡 · 永久折扣'));
    top.append(brand,turn);
    table.appendChild(top);
    const market=node('section','ct-market');
    market.setAttribute('aria-label','三级发展卡市场');
    table.appendChild(market);
    const cardNodes=[],bankNodes=[];
    function select(kind,tier,idx,card){
      if(!live()||move.busy)return;
      const identity=cardIdentity(card),old=move.pick;
      move.pick=old&&old.kind===kind&&old.tier===tier&&old.idx===idx&&old.identity===identity?null:{kind,tier,idx,identity};
      move.coins=[];move.message='';refresh();
    }
    for(const tier of [3,2,1]){
      const band=node('div','ct-tier'),deck=node('div','ct-tier-deck ct-tier-'+tier);
      const count=(s.deck_left||{})[tier];
      const shortName=anime?animeTierNames[tier]:tier===3?'商贸':tierNames[tier];
      deck.append(node('b','',String(tier)),node('span','ct-tier-level',shortName),
        node('small','ct-deck-count',Number.isInteger(count)?String(count):'—'));
      deck.title=tier+'级牌堆 · 剩余 '+(Number.isInteger(count)?count:'未提供');
      deck.setAttribute('aria-label',deck.title);band.appendChild(deck);
      const row=node('div','ct-market-row');row.dataset.tier=String(tier);
      const cards=(s.market||{})[tier]||[];
      for(let idx=0;idx<4;idx++){
        const card=cards[idx];
        if(!card){row.appendChild(node('div','ct-card-empty','售罄'));continue;}
        const wrap=development(card,{tier,canBuy:myTurn&&afford(card),onSelect:()=>select('market',tier,idx,card)});
        cardNodes.push({wrap,kind:'market',tier,idx,card});row.appendChild(wrap);
      }
      band.appendChild(row);market.appendChild(band);
    }
    const bankSection=node('section','ct-bank'),bankHead=node('div','ct-bank-head');
    bankHead.appendChild(node('h3','ct-section-title',anime?'柜台筹码':'公共筹码'));
    if(anime)bankHead.appendChild(slime('reach'));
    const bankRow=node('div','ct-bank-row');bankSection.append(bankHead,bankRow);table.appendChild(bankSection);
    for(const color of [...gemColors,'g']){
      const button=node(color==='g'?'div':'button','ct-bank-chip');button.dataset.gem=color;
      button.append(jewel(color),node('b','ct-bank-count',String(Number(bank[color])||0)),node('small','ct-bank-name',gemNames[color]));
      if(color==='g')button.title='黄金 · 保留卡获得的万能筹码';
      else{
        button.type='button';button.setAttribute('aria-label','选择 '+gemNames[color]);
        button.onclick=()=>{
          if(!enabled()||(bank[color]||0)<=0)return;
          move.pick=null;move.message='';
          if(move.coins.includes(color))move.coins=move.coins.filter(c=>c!==color);
          else if(move.coins.length<3)move.coins.push(color);
          refresh();
        };
      }
      bankNodes.push({button,color});bankRow.appendChild(button);
    }
    const patronsSection=node('section','ct-patrons-section');patronsSection.appendChild(node('h3','ct-section-title','贵宾'));
    const patronsRow=node('div','ct-patrons');patronsSection.appendChild(patronsRow);table.appendChild(patronsSection);
    (s.nobles||[]).forEach((threshold,index)=>{
      const title=(s.noble_titles||[])[index]||('贵宾 '+(index+1));
      const card=node('article','ct-patron'),image=node('div','ct-art ct-patron-seal');
      const sealColor=gemColors[(Number((s.noble_art||[])[index])||index)%gemColors.length]||'d';
      image.appendChild(jewel(sealColor,mode));
      const points=node('b','ct-patron-points',String(Number.isFinite(s.noble_points)?s.noble_points:3));
      image.append(points,node('strong','ct-card-name',title));
      card.append(image,gemCost(threshold));
      card.title=title+' · 永久折扣门槛';
      card.classList.toggle('ct-patron-ready',mine&&Object.entries(threshold).every(([c,n])=>(disc[c]||0)>=n));
      patronsRow.appendChild(card);
    });
    const controls=node('section','ct-gem-tools');controls.setAttribute('aria-label','本手行动');
    const notice=node('div','ct-gem-notice');notice.setAttribute('role','status');notice.setAttribute('aria-live','polite');
    const actions=node('div','ct-gem-actions');
    const receipt=node('div','ct-receipt');
    if(anime)receipt.appendChild(slime('receipt'));
    receipt.appendChild(notice);
    controls.append(receipt,actions);table.appendChild(controls);
    function actionButton(label,cls,fn){const b=node('button','gbtn '+cls,label);b.type='button';b.onclick=fn;actions.appendChild(b);return b;}
    function send(action){
      if(!enabled())return;
      move.busy=true;move.snapshot=s;move.message='';refresh();
      let request;
      try{request=gameAPI('action',{room_id:roomId,action});}
      catch(error){move.message='这手尚未确认，请刷新牌桌。';refresh();return;}
      if(request&&typeof request.then==='function')request.then(result=>{
        if(!current())return;
        if(result&&result.ok===false){move.busy=false;move.message='这手未成功，请重新选择。';refresh();}
      },()=>{if(current()){move.message='这手尚未确认，请刷新牌桌。';refresh();}});
    }
    const buy=actionButton('购买所选','go ct-confirm-buy',()=>{
      const pick=move.pick,card=getCard(pick);
      if(!pick||!card||cardIdentity(card)!==pick.identity||!afford(card))return;
      send(pick.kind==='reserved'?{op:'buy_res',idx:pick.idx}:{op:'buy',tier:pick.tier,idx:pick.idx});
    });
    const reserve=actionButton('保留所选','ct-confirm-reserve',()=>{
      const pick=move.pick,card=getCard(pick);
      if(!pick||pick.kind!=='market'||!card||cardIdentity(card)!==pick.identity||reserved.length>=3)return;
      send({op:'reserve',tier:pick.tier,idx:pick.idx});
    });
    const take=actionButton('取所选筹码','go ct-confirm-take',()=>{
      const colors=move.coins.slice();if(!colors.length||colors.some(c=>(bank[c]||0)<1))return;
      send({op:'take',colors});
    });
    const double=actionButton('取同色 2 颗','ct-confirm-double',()=>{
      if(move.coins.length!==1||(bank[move.coins[0]]||0)<4)return;
      send({op:'take2',color:move.coins[0]});
    });
    const cancel=actionButton('取消选择','ct-confirm-cancel',()=>{
      if(!live()||move.busy)return;move.pick=null;move.coins=[];move.message='';refresh();
    });
    const sync=actionButton('刷新牌桌','ct-sync',()=>{
      if(!current()||move.syncing)return;
      move.syncing=true;refresh();
      const done=()=>{if(current()){move.syncing=false;refresh();}};
      try{Promise.resolve(gameAPI('sync',{room_id:roomId},true)).then(done,done);}catch(_e){done();}
    });
    const inspector=node('div','ct-card-inspector');inspector.hidden=true;
    inspector.setAttribute('role','dialog');inspector.setAttribute('aria-modal','true');
    inspector.setAttribute('aria-label','发展卡赏卡');
    const inspectBody=node('div','ct-inspect-body'),inspectClose=node('button','gbtn ct-inspect-close','返回牌桌');
    inspectClose.type='button';inspectClose.onclick=()=>{inspector.hidden=true;view.focus&&view.focus();};
    const inspectCard=node('div','ct-inspect-card');inspectBody.append(inspectClose,inspectCard);inspector.appendChild(inspectBody);table.appendChild(inspector);
    const view=actionButton('放大赏卡','ct-view-card',()=>{
      const card=getCard(move.pick);if(!live()||!card)return;
      inspectCard.innerHTML='';inspectCard.appendChild(development(card,{}));inspector.hidden=false;
      inspectClose.focus&&inspectClose.focus();
    });
    function refresh(){
      const can=enabled(),pick=move.pick,card=getCard(pick),coins=move.coins;
      controls.classList.toggle('ct-tools-active',!!card||coins.length>0||!!move.message||move.busy);
      notice.textContent=move.message||(move.busy?'正在提交这一手…':card?
        (pick.kind==='reserved'?'保留卡 · ':'已选 · ')+cardName(card,card.tier||pick.tier)
          +' · '+(Number(card.pts)||0)+' 声望'+(myTurn?(afford(card)?' · 可购买':' · 筹码不足'):' · 等待本人回合'):
        coins.length?'已选 '+coins.map(c=>gemNames[c]).join('、')+' · 确认后取 '+coins.length+' 颗':
        myTurn?(anime?'点选货架上的牌或柜台筹码，再确认。':'点选发展卡或公共筹码，再确认。'):
        mine?'等待本人回合 · 可浏览卡牌和藏册':'观战中 · 仅展示公开牌桌');
      buy.hidden=!card;buy.disabled=!can||!card||!afford(card);
      reserve.hidden=!card||pick.kind!=='market';reserve.disabled=!can||reserved.length>=3;
      reserve.textContent=reserved.length>=3?'保留已满':'保留所选';
      take.hidden=!coins.length;take.disabled=!can;take.textContent='取 '+coins.length+' 颗筹码';
      double.hidden=coins.length!==1;double.disabled=!can||!coins.length||(bank[coins[0]]||0)<4;
      cancel.hidden=!card&&!coins.length;cancel.disabled=move.busy;
      view.hidden=!card;view.disabled=move.busy;
      sync.hidden=!move.busy&&!move.message;sync.disabled=!!move.syncing;
      for(const {button,color} of bankNodes){
        const on=coins.includes(color);button.classList.toggle('ct-coin-selected',on);
        if(color!=='g'){button.disabled=!can||(bank[color]||0)<=0;button.setAttribute('aria-pressed',String(on));}
      }
      for(const {wrap,kind,tier,idx,card:c} of cardNodes){
        const on=!!pick&&pick.kind===kind&&pick.tier===tier&&pick.idx===idx&&pick.identity===cardIdentity(c);
        wrap.classList.toggle('ct-selected',on);wrap.children[0].setAttribute('aria-pressed',String(on));
      }
    }
    const players=node('section','ct-gem-players');players.setAttribute('aria-label','玩家账目');
    for(const uid of s.players||[]){
      const panel=node('article','ct-player'+(uid===me?' ct-player-me':''));
      panel.append(node('strong','ct-player-name',gnick(uid)+(uid===me?' · 你':'')),
        node('b','ct-player-score',String(Number((s.score||{})[uid])||0)+' 声望'));
      for(const [label,values] of [['永久',(s.discount||{})[uid]||{}],['筹码',(s.tokens||{})[uid]||{}]]){
        const wallet=node('div','ct-wallet');wallet.appendChild(node('small','',label));
        for(const color of label==='永久'?gemColors:[...gemColors,'g']){
          const value=Number(values[color])||0;
          const item=node('span','ct-wallet-item');item.title=gemNames[color]+' '+value;
          item.append(jewel(color),node('b','',String(value)));wallet.appendChild(item);
        }
        panel.appendChild(wallet);
      }
      players.appendChild(panel);
    }
    table.appendChild(players);
    personal(table,s,afford,send,{
      select:(idx,card)=>select('reserved',0,idx,card),
      selected:(idx,card)=>!!move.pick&&move.pick.kind==='reserved'&&move.pick.idx===idx&&move.pick.identity===cardIdentity(card)
    });
    const reservedGrid=table.children[table.children.length-1];
    if(mine&&reservedGrid){
      // Keep selection updates local, preserving phone scroll position and focus.
      const findReserved=e=>{
        if(e.className&&e.className.split(' ').includes('ct-reserved-grid')){
          Array.from(e.children).forEach((wrap,idx)=>{if(reserved[idx])cardNodes.push({wrap,kind:'reserved',tier:0,idx,card:reserved[idx]});});
        }else for(const child of e.children||[])findReserved(child);
      };findReserved(reservedGrid);
    }
    table.onkeydown=e=>{if(e.key==='Escape'){
      if(!inspector.hidden){inspector.hidden=true;view.focus&&view.focus();}
      else if(!move.busy){move.pick=null;move.coins=[];refresh();}
    }};
    refresh();
  }
  function role(value,label,interactive){
    const card=node(interactive?'button':'article','ct-role');if(interactive)card.type='button';
    card.dataset.value=String(value);const image=art('lovelove-court.webp?v=anime-court-v1',value-1,4,2,loveNames[value]);
    if(interactive)card.setAttribute('aria-label',label+' · '+value+' '+loveNames[value]);
    image.appendChild(node('b','ct-role-value',String(value)));
    card.append(image,node('strong','ct-card-name',loveNames[value]||('牌 '+value)));
    if(label)card.appendChild(node('span','ct-role-label',label));
    return card;
  }
  function lovelove(box,s){
    box.appendChild(gTitle('lovelove','情书 · 宫廷密语'));
    const table=node('div','ct-table ct-love');box.appendChild(table);
    const live=s.alive||[],me=state.uid,mine=owned('lovelove',s),pv=mine?(state.gpriv||{}):{};
    const myTurn=canAct('lovelove',s,s.cur)&&live.includes(me);
    const line=s.winner_uid!=null?'胜者 · '+gnick(s.winner_uid):(s.status==='ended'?'本局结束':'轮到 '+gnick(s.cur));
    table.appendChild(node('div','ct-turn',line+' · 牌堆剩 '+(s.deck_left||0)));
    table.appendChild(node('p','ct-members','存活：'+live.map(gnick).join('、')+'　出局：'+((s.dead||[]).map(gnick).join('、')||'无')));
    const valid=value=>Number.isInteger(value)&&value>=1&&value<=8;
    const hand=Number(pv.hand),drawn=myTurn?Number(pv.drawn):NaN;
    if(mine&&valid(hand)){
      const section=node('section','ct-love-private');table.appendChild(section);
      section.appendChild(node('h3','ct-section-title',myTurn?'选择要弃出的一张牌':'我的持牌 · 等待回合'));
      const cards=node('div','ct-love-hand');section.appendChild(cards);
      const choices=[{value:hand,label:'持牌'}];if(valid(drawn))choices.push({value:drawn,label:'新摸牌'});
      const forced=choices.length===2&&choices.some(c=>c.value===7)&&choices.some(c=>c.value===8);
      const controls=node('div','ct-love-controls'),note=node('p','ct-choice-note',myTurn?'先点选一张牌，再选择效果目标':'你的持牌仅自己可见');
      const targetLabel=node('section','ct-love-targets'),targets=node('select','ct-love-target');
      const guessLabel=node('section','ct-love-guesses'),guess=node('select','ct-love-guess');
      targetLabel.appendChild(node('h3','ct-section-title','选择效果目标'));
      guessLabel.appendChild(node('h3','ct-section-title','猜对方持牌 · 点选角色'));
      targets.hidden=guess.hidden=true;targets.setAttribute('aria-label','效果目标');guess.setAttribute('aria-label','护卫猜值');
      const targetGrid=node('div','ct-love-player-grid'),guessGrid=node('div','ct-love-guess-grid');
      targetLabel.appendChild(targetGrid);guessLabel.appendChild(guessGrid);
      const submit=node('button','gbtn go ct-love-submit','先选择要弃出的牌');submit.type='button';submit.disabled=true;
      let selected=null,submitted=false;
      function option(select,value,text){const o=node('option','',text);o.value=value;select.appendChild(o);}
      option(guess,'','请选择猜值');for(let value=1;value<=8;value++)option(guess,value,value+' · '+loveNames[value]);
      targetLabel.appendChild(targets);guessLabel.appendChild(guess);targetLabel.hidden=guessLabel.hidden=true;
      function readiness(){
        if(submitted)return {ready:false,label:'正在出牌…'};
        if(!selected)return {ready:false,label:'先选择要弃出的牌'};
        if(!canAct('lovelove',s,s.cur)||state.gpriv!==pv)return {ready:false,label:'等待本人回合'};
        if(forced&&selected.value!==7)return {ready:false,label:'必须弃出伯爵夫人'};
        const action={op:'discard',play:selected.value};
        if([1,2,3,5,6].includes(selected.value)){
          const target=Number(targets.value);
          if(targets.value===''||!Number.isInteger(target)||!live.includes(target)||(target===me&&selected.value!==5))
            return {ready:false,label:'先选目标'};
          action.target=target;
        }
        if(selected.value===1){
          const value=Number(guess.value);
          if(guess.value===''||!valid(value))return {ready:false,label:'再选猜值'};
          action.val=value;
        }
        return {ready:true,label:'弃出 '+loveNames[selected.value]+' · '+selected.value,action};
      }
      function updateReady(){
        const status=readiness();submit.disabled=!status.ready;submit.textContent=status.label;
        for(const pick of targetGrid.children){const on=String(pick.dataset.uid)===targets.value;pick.classList.toggle('ct-picked',on);pick.setAttribute('aria-pressed',String(on));}
        for(const pick of guessGrid.children){const on=String(pick.dataset.value)===guess.value;pick.classList.toggle('ct-picked',on);pick.setAttribute('aria-pressed',String(on));}
      }
      targets.oninput=targets.onchange=updateReady;guess.oninput=guess.onchange=updateReady;
      for(let value=1;value<=8;value++){
        const pick=role(value,'猜 '+value,true);pick.classList.add('ct-love-guess-card');guessGrid.appendChild(pick);
        pick.onclick=()=>{if(submitted||!canAct('lovelove',s,s.cur)||state.gpriv!==pv)return;guess.value=String(value);updateReady();};
      }
      const buttons=[];
      choices.forEach((choice,index)=>{
        const pick=role(choice.value,choice.label,myTurn);buttons.push(pick);cards.appendChild(pick);
        if(myTurn){pick.setAttribute('aria-pressed','false');pick.disabled=forced&&choice.value!==7;
          pick.onclick=()=>{
            if(!canAct('lovelove',s,s.cur)||state.gpriv!==pv||pick.disabled)return;
            selected=choice;buttons.forEach((button,i)=>{button.classList.toggle('ct-picked',i===index);button.setAttribute('aria-pressed',String(i===index));});
            note.textContent=loveEffects[choice.value];guess.value='';
            targets.innerHTML='';option(targets,'','请选择目标');
            targetGrid.innerHTML='';
            live.forEach(uid=>{if(choice.value===5||uid!==me){
              const label=gnick(uid)+(uid===me?'（自己）':'');option(targets,uid,label);
              const pick=node('button','ct-love-player');pick.type='button';pick.dataset.uid=String(uid);
              pick.append(node('span','ct-love-seat',String(live.indexOf(uid)+1)),node('strong','',label),node('small','','暗置手牌'));
              pick.onclick=()=>{if(submitted||!canAct('lovelove',s,s.cur)||state.gpriv!==pv)return;targets.value=String(uid);updateReady();};
              targetGrid.appendChild(pick);
            }});
            targetLabel.hidden=![1,2,3,5,6].includes(choice.value);guessLabel.hidden=choice.value!==1;
            updateReady();
          };
        }
      });
      if(forced)note.textContent='与公主同持时，必须弃出伯爵夫人';
      section.appendChild(note);
      if(myTurn){controls.append(targetLabel,guessLabel,submit);section.appendChild(controls);}
      submit.onclick=()=>{
        const status=readiness();if(!status.ready){updateReady();return;}
        submitted=true;updateReady();
        const request=gameAPI('action',{room_id:state.groom,action:status.action});
        const retry=()=>{if(submit.isConnected){submitted=false;updateReady();}};
        if(request&&typeof request.then==='function')request.then(result=>{if(result&&result.ok===false)retry();},retry);
      };
    }else table.appendChild(node('p','ct-empty',mine?'等待本人私有手牌':'观战中 · 仅展示公开牌'));
    const peek=pv.peek;
    if(mine&&s.status==='playing'&&s.winner_uid==null&&peek&&live.includes(peek.target)&&valid(peek.value)){
      const seen=node('section','ct-love-peek');seen.append(node('h3','ct-section-title','牧师私见 · 仅你可见'),
        role(peek.value,gnick(peek.target)+' · 当时查看',false));table.appendChild(seen);
    }
    const publicSection=node('section','ct-love-public');table.appendChild(publicSection);
    publicSection.appendChild(node('h3','ct-section-title','公开弃牌'));
    const discards=Array.isArray(s.discard)?s.discard:[],row=node('div','ct-love-discards');
    discards.forEach(item=>{const value=Number(item[1]);if(valid(value))row.appendChild(role(value,gnick(item[0]),false));});
    if(!discards.length&&valid(Number(s.table)))row.appendChild(role(Number(s.table),'桌面牌',false));
    if(!row.children.length)row.appendChild(node('p','ct-empty','尚无公开弃牌'));
    publicSection.appendChild(row);
  }
  return {cost,development,personal,owned,canAct,gemcity,lovelove};
})();
"""

WEB_CSS = r"""
#gmain:has(.ct-table){max-height:calc(90vh - 150px)}
.ct-table{color:var(--txt);font-size:12px;min-width:0}
.ct-section-title{font-size:12px;margin:9px 0 5px;line-height:1.45}
.ct-turn{font-weight:700;line-height:1.5}.ct-empty,.ct-members,.ct-choice-note{font-size:12px;line-height:1.5;margin:5px 0}
.ct-market-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-bottom:7px}
.ct-development{border:1px solid #b9afa1;background:#fffaf0;border-radius:8px;overflow:hidden;min-width:0;color:#253b39}
.ct-face{display:block;width:100%;padding:0;border:0;border-radius:0;text-align:left;font:inherit;cursor:default}
.ct-table .ct-face,.ct-table button.ct-face,.ct-table button.ct-face:disabled{background:#fffaf0;color:#253b39;opacity:1}
button.ct-face:enabled{cursor:pointer}.ct-affordable{border:2px solid #207965}
.ct-art{position:relative;aspect-ratio:1.15;background-color:#e7dfce;background-repeat:no-repeat;overflow:hidden}
.ct-no-art{display:flex;align-items:center;justify-content:center;padding:10px;box-sizing:border-box;font-weight:700;font-size:12px;color:#5b574d}
.ct-art-missing{background-image:none!important}.ct-card-head{position:absolute;inset:3px 3px auto;display:flex;align-items:flex-start;justify-content:space-between;gap:3px}
.ct-points,.ct-discount{display:inline-flex;align-items:center;gap:2px;background:#fff8e9;color:#263937;padding:2px 4px;border-radius:4px;font-size:11px;box-shadow:0 1px 3px #0003}
.ct-points{font-weight:800}.ct-card-name{display:block;padding:4px 5px 2px;line-height:1.25;font-size:11px;overflow-wrap:anywhere}
.ct-price{display:flex;gap:3px;align-items:flex-start;padding:2px 4px 4px;min-height:30px}.ct-price small{font-size:9px;color:#536359;white-space:nowrap}
.ct-cost{display:inline-flex;gap:2px 4px;flex-wrap:wrap;align-items:center;line-height:1.4}.ct-cost-chip{display:inline-flex;gap:1px;align-items:center;font-size:10px;color:#263937}
.ct-gem{font:normal 8px/13px sans-serif;display:inline-block;text-align:center;width:13px;height:13px;border-radius:50%;background:var(--gem-ink,#666);color:#fff;border:1px solid #0002;box-sizing:border-box}
.ct-gem-d{color:#233b4f}.ct-free{font-size:11px}.ct-buy-label{display:block;text-align:center;font-size:10px;font-weight:700;padding:3px;background:#ede7d9;color:#554836}
.ct-affordable .ct-buy-label{background:#207965;color:#fff}.ct-table button.ct-reserve{display:block;width:100%;min-height:28px;border:0;border-top:1px solid #c9c0ae;background:#f4ead6;color:#31443f;font-size:11px;font-weight:700;cursor:pointer}
.ct-table button.ct-reserve:disabled{background:#f4ead6;color:#817769;cursor:default}.ct-face:focus-visible,.ct-reserve:focus-visible,.ct-role:focus-visible{outline:3px solid #d88e20;outline-offset:-3px}
.ct-personal{margin:6px 0}.ct-album{border:1px solid var(--line,#c9c0ae);border-radius:8px;padding:7px 9px;background:var(--card)}
.ct-album summary{cursor:pointer;font-weight:700;font-size:12px}.ct-album-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:8px;max-height:min(55vh,500px);overflow:auto;overscroll-behavior:contain}
.ct-album-grid .ct-card-name{font-size:13px}.ct-reserved-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px}
.ct-album-grid[hidden],.ct-album-view[hidden]{display:none}.ct-album-view{max-width:420px;margin:9px auto}.ct-album-view .ct-card-name{font-size:16px;padding:7px 9px}.ct-album-view .ct-price{padding:7px 9px}.ct-album-view .ct-cost-chip{font-size:13px}.ct-album-view .ct-gem{width:17px;height:17px;font-size:10px;line-height:17px}.ct-album-view .ct-points,.ct-album-view .ct-discount{font-size:14px}.ct-view-label{display:block;font-size:11px;text-align:center;padding:4px;color:#155b50;background:#e1efe8}.ct-view-note{font-size:12px;line-height:1.4}
.ct-patrons{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:5px}.ct-patron{background:#fff8e9;color:#263937;border:1px solid #b7a27b;border-radius:7px;overflow:hidden}
.ct-patron .ct-card-name{font-size:10px;padding:3px}.ct-patron .ct-cost{padding:3px;gap:2px}.ct-patron-status{display:block;padding:2px 3px;font-size:9px;color:#5b574d}
.ct-gem-tools{position:sticky;top:0;z-index:3;background:var(--card,#fffaf0);padding:4px 0 5px;border-bottom:1px solid var(--line,#c9c0ae)}
.ct-table button.ct-bank-chip{color:var(--txt);font:inherit}.ct-table button.ct-bank-chip:disabled{color:var(--dim)}
.ct-wallet{font-size:11px;line-height:1.7}.ct-legacy{margin-top:8px}.ct-legacy summary{font-size:12px;cursor:pointer}
.ct-love-hand{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;max-width:400px;margin:7px auto}
.ct-table .ct-role,.ct-table button.ct-role,.ct-table button.ct-role:disabled{padding:0;background:#fff9ed;color:#2e3943;border:1px solid #b7a27b;border-radius:9px;overflow:hidden;text-align:center;font:inherit;min-width:0}
button.ct-role{cursor:pointer}button.ct-role:disabled{opacity:1;cursor:default}.ct-role .ct-art{aspect-ratio:4/5}.ct-role-value{position:absolute;top:5px;left:5px;background:#fff7df;color:#473523;border-radius:50%;width:24px;height:24px;font:bold 17px/24px serif;box-shadow:0 1px 4px #0005}
.ct-role .ct-card-name{font-size:14px;padding-top:6px}.ct-role-label{display:block;font-size:11px;padding:2px 5px 6px}.ct-table .ct-role.ct-picked{border:3px solid #167565;box-shadow:0 0 0 2px #16756533}
.ct-picked .ct-role-label{background:#167565;color:#fff}.ct-love-controls{display:flex;flex-wrap:wrap;gap:7px;align-items:center;margin:8px 0}
.ct-love-controls label{display:flex;gap:4px;align-items:center;font-size:12px}.ct-love-controls label[hidden]{display:none}
.ct-love-controls select{max-width:100%;min-height:34px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--txt)}
.ct-love-submit{min-height:38px}.ct-love-discards{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:6px}.ct-love-discards .ct-card-name{font-size:10px}.ct-love-discards .ct-role-label{font-size:9px;overflow-wrap:anywhere}
.ct-love-discards .ct-role-value{width:18px;height:18px;font-size:13px;line-height:18px;top:3px;left:3px}
@media(max-width:560px){.ct-album-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.ct-market-row{gap:4px}.ct-card-name{font-size:10px;padding-inline:3px}.ct-price{padding-inline:3px;gap:2px;min-height:32px}.ct-price small{font-size:8px}.ct-cost-chip{font-size:9px}.ct-card-head{inset:3px 2px auto}.ct-points,.ct-discount{font-size:9px;padding:2px}.ct-love-discards{grid-template-columns:repeat(4,minmax(0,1fr))}.ct-love-controls{align-items:stretch}.ct-love-submit{width:100%}}

/* Court controls use visible players and role cards; native buttons retain keyboard/touch actions. */
.ct-love{--court-ink:#533845;--court-rose:#aa506b;background:#fbf4ee;color:var(--court-ink);border:1px solid #d8b9bb;border-radius:12px;padding:12px;box-sizing:border-box}
.ct-love .ct-turn{color:#7a3852}.ct-love .ct-members{color:#765966}.ct-love .ct-section-title{color:#744252}
.ct-love-hand{max-width:480px;gap:12px}.ct-love-private>.ct-choice-note{padding:8px 10px;border-left:3px solid #aa506b;background:#f3e2e4;color:#653c4c;border-radius:4px}
.ct-love .ct-role.ct-picked{border-color:#a44166;box-shadow:0 0 0 2px #a4416633}.ct-love .ct-picked .ct-role-label{background:#a44166}
.ct-love-controls{display:block}.ct-love-targets,.ct-love-guesses{margin:9px 0}.ct-love-controls section[hidden]{display:none}
.ct-love-player-grid{display:flex;flex-wrap:wrap;gap:7px}.ct-love button.ct-love-player{min-height:48px;display:grid;grid-template-columns:30px 1fr;gap:1px 7px;align-items:center;padding:6px 11px;border:1px solid #cfb4b9;border-radius:9px;background:#fffaf5;color:#533845;font:inherit;text-align:left;cursor:pointer}
.ct-love-seat{grid-row:span 2;display:grid;place-items:center;background:#ead8dc;border:1px solid #c496a5;border-radius:50%;width:27px;height:27px;font-weight:700}.ct-love-player small{font-size:10px;color:#856974}
.ct-love button.ct-love-player.ct-picked{border:2px solid #a44166;background:#f5e2e9}.ct-love-player:focus-visible{outline:3px solid #ad6634;outline-offset:2px}
.ct-love-guess-grid{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:6px;max-width:700px}.ct-love-guess-grid .ct-card-name{font-size:11px;padding:4px 1px}.ct-love-guess-grid .ct-role-label{display:none}.ct-love-guess-grid .ct-role-value{width:19px;height:19px;font-size:13px;line-height:19px;top:3px;left:3px}
.ct-love .ct-love-submit{margin-top:6px;background:#91415e;color:#fff;border-color:#91415e;min-height:42px}.ct-love .ct-love-submit:disabled{background:#eadce0;color:#846b76;border-color:#d7c0c7;opacity:1}
.ct-love-peek{max-width:160px;padding:6px 10px 10px;background:#efe6f7;border:1px solid #c5acd9;border-radius:9px;margin:10px 0}.ct-love-peek .ct-section-title{color:#68477c}
@media(max-width:560px){.ct-love{padding:9px}.ct-love-guess-grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:7px}.ct-love-player-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.ct-love button.ct-love-player{padding:6px;min-width:0}.ct-love-hand{gap:9px}.ct-love .ct-role .ct-card-name{font-size:13px}.ct-love-guess-grid .ct-card-name{font-size:11px!important}}

/* Gem City shares controls across both editions. Each surface has its own materials and card treatment. */
#gpanel.fish-deck-room .card:has(.ct-gemcity){
  width:min(950px,calc(100vw - 12px));box-sizing:border-box;padding:9px;
  max-height:96dvh;background:#f7f7ee;border-color:#a2ac9a;
}
#gpanel.fish-deck-room .card:has(.ct-gem-anime){background:#fff2da;border-color:#735a74}
#gpanel.fish-deck-room .card.full:has(.ct-gemcity){width:98vw}
.ct-gemcity{
  display:grid;grid-template-columns:minmax(0,1fr) minmax(235px,33%);align-items:start;
  grid-template-areas:"top top" "market bank" "market reserve" "market patrons" "actions actions" "players players";
  grid-template-rows:auto auto auto 1fr auto auto;
  gap:10px;padding:11px;color:var(--ct-ink);border-radius:10px;isolation:isolate;
}
.ct-table-top{grid-area:top;min-width:0}
.ct-gem-brand{display:flex;align-items:center;min-width:0}
.ct-gem-brandcopy h2{margin:0;line-height:1.1}
.ct-gem-brandcopy small{display:block;margin-top:5px}
.ct-gem-turn{min-width:0}
.ct-gem-turn .ct-turn{display:block;overflow-wrap:anywhere}
.ct-table-goal{color:var(--ct-muted);font-size:11px;white-space:nowrap}
.ct-gemcity .ct-section-title{margin:0;color:inherit;font-size:13px;line-height:1.4}
.ct-market{grid-area:market;display:grid;gap:8px;min-width:0}
.ct-tier{display:grid;grid-template-columns:46px minmax(0,1fr);align-items:stretch;gap:8px;min-width:0}
.ct-tier-deck{
  display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;
  gap:4px;min-width:0;box-sizing:border-box;
}
.ct-tier-deck b{font:700 26px/1 Georgia,serif}
.ct-tier-level{font-size:10px;font-weight:700}
.ct-deck-count{font-size:11px;font-variant-numeric:tabular-nums}
.ct-gemcity .ct-market-row{gap:8px;margin:0;min-width:0}
.ct-gemcity .ct-development{position:relative;box-sizing:border-box;border:1px solid var(--ct-card-edge);border-radius:var(--ct-card-radius);background:var(--ct-card)}
.ct-gemcity .ct-face,.ct-gemcity button.ct-face,.ct-gemcity button.ct-face:disabled{
  background:var(--ct-card);color:var(--ct-ink);opacity:1;position:relative;touch-action:manipulation;
  -webkit-tap-highlight-color:transparent;
}
.ct-gemcity .ct-face:focus-visible{outline:2px solid var(--ct-accent);outline-offset:-2px;z-index:2}
.ct-gemcity .ct-development.ct-selected{outline:3px solid var(--ct-accent);outline-offset:1px;z-index:1}
.ct-card-mark{display:none;position:absolute;right:2px;top:46%;min-width:19px;min-height:19px;place-items:center;
  background:var(--ct-card);color:var(--ct-accent);border:1px solid currentColor;border-radius:5px;
  font:800 11px/1 system-ui,sans-serif;pointer-events:none;z-index:1}
.ct-affordable .ct-card-mark,.ct-selected .ct-card-mark{display:grid}
.ct-affordable .ct-card-mark:before{content:'◇'}
.ct-selected .ct-card-mark{color:#fff;background:var(--ct-accent)}
.ct-selected .ct-card-mark:before{content:'✓'}
.ct-gemcity .ct-development .ct-art{aspect-ratio:3/4;background-color:var(--ct-card);isolation:isolate}
.ct-gemcity .ct-card-head{inset:4px 4px auto;z-index:1;pointer-events:none}
.ct-gemcity .ct-development .ct-points{
  font:700 clamp(18px,2.3vw,31px)/1 Georgia,serif;border:0;background:var(--ct-card);color:var(--ct-ink);
  border-radius:3px;padding:0 3px 2px;box-shadow:none;
}
.ct-gemcity .ct-discount{margin-left:auto;background:var(--ct-card);padding:2px;box-shadow:none;border-radius:4px}
.ct-gemcity .ct-discount .ct-cut{width:21px;height:21px}
.ct-card-emblem{display:none!important}
.ct-gemcity .ct-neutral>.ct-card-emblem,.ct-gemcity .ct-art-missing>.ct-card-emblem{
  display:block!important;position:absolute;width:55%;height:auto;aspect-ratio:1;left:22.5%;top:23%;
}
.ct-card-caption{display:flex;flex-direction:column;align-items:center;gap:3px;padding:4px 1px 5px}
.ct-gemcity .ct-development .ct-card-name{
  align-self:stretch;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:center;
  font-size:11px;line-height:1.3;padding:0 2px;
}
.ct-gemcity .ct-development .ct-jewel-cost{align-self:flex-start;justify-content:flex-start;gap:2px;padding:0 3px;min-height:18px;pointer-events:none}
.ct-price-coin,.ct-gemcity .ct-free{
  display:inline-grid;place-items:center;position:relative;width:18px;height:18px;box-sizing:border-box;flex:0 0 auto;
  border:1px solid #160f1666;border-radius:50%;color:#fff;background:#323437;
}
.ct-price-coin b{z-index:1;font:800 12px/1 system-ui,sans-serif}
.ct-coin-o{background:#28292d}.ct-coin-d{background:#f1f6f4;border-color:#78878a;color:#1d282e}
.ct-coin-r{background:#ae2b3e}.ct-coin-e{background:#176745}.ct-coin-s{background:#245c9e}
.ct-coin-facet{position:absolute;inset:1px;clip-path:var(--cut-shape);background:#fff2}
.ct-coin-d .ct-coin-facet{background:#566d711e}
.ct-gemcity .ct-free{font-size:10px;background:transparent;color:var(--ct-muted)}
.ct-card-empty{
  min-height:88px;display:grid;place-items:center;box-sizing:border-box;border:1px dashed currentColor;
  border-radius:5px;color:var(--ct-empty-ink);opacity:.7;font-size:11px;
}
.ct-bank{grid-area:bank;min-width:0}
.ct-bank-head,.ct-reserve-head{display:flex;align-items:center;justify-content:space-between;min-width:0;gap:4px;margin-bottom:6px}
.ct-bank-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px}
.ct-gemcity .ct-bank-chip,.ct-gemcity button.ct-bank-chip{
  display:grid;grid-template-columns:minmax(0,1fr);justify-items:center;align-content:center;gap:3px;
  position:relative;min-width:0;min-height:59px;padding:3px 1px;box-sizing:border-box;
  font:inherit;color:var(--ct-ink);background:var(--ct-well);border:1px solid var(--ct-line);border-radius:var(--ct-well-radius);
  touch-action:manipulation;-webkit-tap-highlight-color:transparent;
}
.ct-gemcity button.ct-bank-chip:enabled{cursor:pointer}
.ct-gemcity button.ct-bank-chip:disabled{color:var(--ct-ink);opacity:1;cursor:default}
.ct-gemcity .ct-bank-chip .ct-cut{
  width:27px;height:27px;border:1px solid var(--ct-line);border-radius:50%;padding:3px;
  background:var(--ct-coin-paper);box-shadow:0 2px 0 var(--ct-line),0 3px 2px #160f162c;box-sizing:border-box;
}
.ct-bank-count{
  position:absolute;top:6px;left:calc(50% + 7px);min-width:15px;padding:0 2px;box-sizing:border-box;
  color:var(--ct-ink);background:var(--ct-card);border:1px solid var(--ct-line);border-radius:10px;
  text-align:center;font:800 11px/14px system-ui,sans-serif;
}
.ct-bank-name{font-size:10px;line-height:1.2;white-space:nowrap}
.ct-gemcity button.ct-bank-chip.ct-coin-selected{outline:2px solid var(--ct-accent);outline-offset:-2px;background:var(--ct-chosen)}
.ct-coin-selected:after{
  content:'✓';position:absolute;top:3px;left:3px;width:14px;height:14px;text-align:center;
  background:var(--ct-accent);color:#fff;border-radius:50%;font:800 10px/14px system-ui,sans-serif;
}
.ct-gemcity button.ct-bank-chip:focus-visible,.ct-gemcity .ct-gem-actions button:focus-visible,.ct-album summary:focus-visible{
  outline:2px solid var(--ct-accent);outline-offset:2px;
}
.ct-patrons-section{grid-area:patrons;min-width:0}
.ct-gemcity .ct-patrons{gap:4px;margin-top:6px}
.ct-gemcity .ct-patron{
  position:relative;background:var(--ct-card);color:var(--ct-ink);border:1px solid var(--ct-card-edge);border-radius:4px;
}
.ct-gemcity .ct-patron-ready{outline:2px solid var(--ct-accent)}
.ct-gemcity .ct-patron-seal{
  display:grid;place-items:center;aspect-ratio:1.52;min-height:24px;background:var(--ct-seal);color:var(--ct-ink);
}
.ct-patron-seal .ct-cut{width:20px;height:20px}
.ct-gemcity .ct-patron .ct-card-name{display:none}
.ct-patron-points{position:absolute;left:3px;top:2px;font:700 15px/1 Georgia,serif}
.ct-gemcity .ct-patron>.ct-jewel-cost{display:flex;justify-content:center;gap:1px;min-height:16px;padding:3px 1px}
.ct-gemcity .ct-patron .ct-price-coin{width:13px;height:13px}
.ct-gemcity .ct-patron .ct-price-coin b{font-size:9px}

.ct-gemcity .ct-gem-tools{
  grid-area:actions;position:relative;inset:auto;z-index:4;align-self:start;padding:8px 10px;
  color:var(--ct-ink);background:var(--ct-receipt);border:1px solid var(--ct-line);border-radius:6px;
}
.ct-gemcity .ct-tools-active{position:sticky;bottom:2px;border-color:var(--ct-accent);box-shadow:0 4px 11px #241e2a37}
.ct-receipt{display:flex;align-items:center;gap:7px;min-height:20px}
.ct-gem-notice{font-weight:650;line-height:1.5}
.ct-gem-actions{display:flex;flex-wrap:wrap;gap:5px}
.ct-tools-active .ct-gem-actions{margin-top:5px}
.ct-gemcity .ct-gem-actions .gbtn{
  min-height:36px;padding:4px 9px;border:1px solid var(--ct-line);border-radius:5px;
  background:var(--ct-card);color:var(--ct-ink);font-size:12px;font-weight:700;
}
.ct-gemcity .ct-gem-actions .go:enabled{background:var(--ct-accent);border-color:var(--ct-accent);color:#fff}
.ct-gemcity .ct-gem-actions .gbtn:disabled{opacity:.55;cursor:default}
.ct-gem-actions [hidden]{display:none}
.ct-gemcity .ct-personal{grid-area:reserve;margin:0;min-width:0}
.ct-gemcity .ct-reserved-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:5px}
.ct-reserved-slot{
  aspect-ratio:3/4;display:grid;place-items:center;box-sizing:border-box;
  background:var(--ct-well);border:1px dashed var(--ct-line);border-radius:4px;color:var(--ct-muted);
}
.ct-slot-icon{font:600 18px/1 Georgia,serif}
.ct-gemcity .ct-album{margin-top:6px;padding:6px;color:var(--ct-ink);border-color:var(--ct-line);background:var(--ct-card);border-radius:5px}
.ct-gemcity .ct-album-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
.ct-gemcity .ct-album-grid .ct-view-label{display:none}
.ct-gemcity .ct-view-note,.ct-gemcity .ct-empty{color:var(--ct-muted)}
.ct-gem-players{grid-area:players;display:flex;flex-wrap:wrap;gap:6px}
.ct-player{
  flex:1 1 174px;min-width:0;padding:6px 7px;border:1px solid var(--ct-line);
  border-radius:5px;background:var(--ct-well);box-sizing:border-box;
}
.ct-player-me{background:var(--ct-card)}
.ct-player-name,.ct-player-score{font-size:11px;line-height:1.2;overflow-wrap:anywhere}
.ct-player-score{float:right;color:var(--ct-muted);margin-left:4px}
.ct-gemcity .ct-wallet{display:flex;align-items:center;gap:3px;margin-top:4px;line-height:1.25}
.ct-wallet>small{color:var(--ct-muted);font-size:10px;flex:0 0 auto}
.ct-wallet-item{display:inline-flex;align-items:center;gap:1px}
.ct-wallet-item .ct-cut{width:15px;height:15px}.ct-wallet-item b{font-size:10px;font-weight:650}
.ct-card-inspector{
  position:fixed;inset:0;z-index:101;display:grid;place-items:center;padding:16px;background:#201828dc;box-sizing:border-box;
}
.ct-card-inspector[hidden]{display:none}
.ct-inspect-body{display:grid;gap:8px;width:min(76vw,295px,52dvh);max-height:88dvh;overflow:auto}
.ct-inspect-close{justify-self:center}
.ct-gemcity .ct-inspect-card .ct-card-name{font-size:16px}
.ct-gemcity .ct-inspect-card .ct-price-coin{width:27px;height:27px}
.ct-gemcity .ct-inspect-card .ct-price-coin b{font-size:16px}
.ct-gemcity .ct-inspect-card .ct-discount .ct-cut{width:36px;height:36px}

/* Printed edition: linen field, cut-paper cards, quiet typography. */
.ct-gem-plain{
  --ct-ink:#222f2b;--ct-muted:#54635c;--ct-accent:#266253;--ct-line:#b6bbaa;--ct-card-edge:#c8c4af;
  --ct-card:#faf6e9;--ct-well:#efeee4;--ct-coin-paper:#e3e4d5;--ct-chosen:#d2e4d7;
  --ct-seal:#eeecdf;--ct-receipt:#f9f6ed;--ct-card-radius:4px;--ct-well-radius:5px;--ct-empty-ink:#e2e4d2;
  background:#e3e5d8;border:1px solid #bfc4b2;
}
.ct-gem-plain .ct-table-top{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 4px 12px;border-bottom:1px solid var(--ct-line)}
.ct-gem-plain .ct-gem-brand{gap:8px}
.ct-gem-plain .ct-gem-brand>.ct-cut{width:33px;height:33px}
.ct-gem-plain .ct-gem-brand h2{font:700 25px/1.15 'Songti SC','Noto Serif CJK SC',SimSun,Georgia,serif;letter-spacing:.11em}
.ct-gem-plain .ct-gem-brand small{color:var(--ct-muted);letter-spacing:.12em}
.ct-gem-plain .ct-gem-turn{text-align:right}
.ct-gem-plain .ct-market{
  padding:8px;border-radius:6px;border:1px solid #335247;background:
  repeating-linear-gradient(135deg,#e0dfc00a 0 1px,transparent 1px 4px),#426056;
}
.ct-gem-plain .ct-tier+.ct-tier{border-top:1px solid #ebead12e;padding-top:7px}
.ct-gem-plain .ct-tier-deck{color:#f2efe0;background:#304d43;border:1px solid #aebba28e;border-radius:4px;box-shadow:2px 2px 0 #233f35}
.ct-gem-plain .ct-tier-level,.ct-gem-plain .ct-deck-count{color:#ede9d6}
.ct-gem-plain .ct-development{box-shadow:0 2px 4px #20342b4a}
.ct-gem-plain .ct-face{padding:3px;box-sizing:border-box}
.ct-gem-plain .ct-development .ct-art{border-radius:2px}
.ct-gem-plain .ct-neutral{background:radial-gradient(ellipse at center,#fff9e8,#e5dfce)}
.ct-gem-plain .ct-card-caption{padding-bottom:1px}
.ct-gem-plain .ct-card-name{font-family:'Songti SC','Noto Serif CJK SC',SimSun,serif}
.ct-gem-plain .ct-market .ct-development.ct-selected{outline-color:#e6c76a}
.ct-gem-plain .ct-bank,.ct-gem-plain .ct-personal,.ct-gem-plain .ct-patrons-section{
  background:#f4f2e8;border:1px solid var(--ct-line);border-radius:5px;padding:8px;
}
.ct-gem-plain .ct-reserved-slot{background:repeating-linear-gradient(45deg,#707e6510 0 1px,transparent 1px 5px),#ebeadf}

/* Night market: manga ink, striped awning, stock shelves and ticket paper. */
.ct-gem-anime{
  --ct-ink:#39273f;--ct-muted:#654e64;--ct-accent:#a2333b;--ct-line:#735a74;--ct-card-edge:#60455e;
  --ct-card:#fff2dc;--ct-well:#d9e8ce;--ct-coin-paper:#fcf0d2;--ct-chosen:#f8d9b2;
  --ct-seal:#e9dcb9;--ct-receipt:#fff0cf;--ct-card-radius:5px;--ct-well-radius:7px;--ct-empty-ink:#55435a;
  background:#f9ead1;border:2px solid var(--ct-ink);border-radius:11px;row-gap:9px;
}
.ct-gem-anime .ct-table-top{overflow:hidden;border:2px solid var(--ct-ink);border-radius:9px 9px 5px 5px}
.ct-gem-anime .ct-gem-brand{
  min-height:clamp(106px,19vw,133px);padding-left:clamp(12px,4vw,43px);
  background:#f6e2b5 url('/game-art/gemcity-night-market-cover.webp') center 48%/cover no-repeat;
}
.ct-gem-anime .ct-gem-brand h2{font-size:clamp(22px,4.2vw,39px);font-weight:950;letter-spacing:.04em}
.ct-gem-anime .ct-gem-brand small{color:#812e3b;font-size:clamp(9px,1.5vw,13px);font-weight:800;letter-spacing:.05em}
.ct-gem-anime .ct-gem-turn{
  display:flex;align-items:center;justify-content:space-between;gap:5px;padding:4px 9px;
  border-top:2px solid var(--ct-ink);background:#ead7eb;
}
.ct-gem-anime .ct-turn{font-weight:850}
.ct-gem-anime .ct-market{
  gap:0;border:2px solid var(--ct-ink);border-radius:7px;overflow:hidden;background:#a9d1b3;
  box-shadow:0 3px 0 #654e64;
}
.ct-gem-anime .ct-tier{
  padding:8px 7px 13px;border-bottom:2px solid var(--ct-ink);
  background:linear-gradient(0deg,#6c9f8a 0 6px,#39273f 6px 7px,#c1dec1 7px 9px,transparent 9px),
    repeating-linear-gradient(98deg,#648d7822 0 1px,transparent 1px 42px),#a9d1b3;
}
.ct-gem-anime .ct-tier:last-child{border-bottom:0}
.ct-gem-anime .ct-tier-deck{
  align-self:center;min-height:60px;padding:5px 0;background:#efdeb1;border:1px solid var(--ct-ink);border-radius:3px;
  box-shadow:2px 2px 0 #39273f99;transform:rotate(-2deg);
}
.ct-gem-anime .ct-tier-level{color:#82363d}
.ct-gem-anime .ct-tier-deck b{font-family:system-ui,sans-serif;font-weight:900}
.ct-gem-anime .ct-deck-count{border-top:1px dotted var(--ct-line);min-width:70%;padding-top:2px}
.ct-gem-anime .ct-development{box-shadow:1px 2px 0 #39273f85}
.ct-gem-anime .ct-development .ct-art{background-color:#fff0d6}
.ct-gem-anime .ct-development .ct-art-missing,.ct-gem-anime .ct-neutral{background-color:#f6e6c0}
.ct-gem-anime .ct-development .ct-points{
  background:#fff2d9;border:1px solid var(--ct-ink);font:900 clamp(15px,2vw,24px)/1 system-ui,sans-serif;
}
.ct-gem-anime .ct-discount{background:#fff5dc;border:1px solid #4e315c9c}
.ct-gem-anime .ct-card-caption{background:var(--ct-ticket,#fff4dd);border-top:1px solid #ac8b72;border-radius:0 0 4px 4px}
.ct-gem-anime [data-discount="o"]{--ct-ticket:#efe3dc}
.ct-gem-anime [data-discount="d"]{--ct-ticket:#fff9eb}
.ct-gem-anime [data-discount="r"]{--ct-ticket:#fae0d7}
.ct-gem-anime [data-discount="e"]{--ct-ticket:#e8ebd5}
.ct-gem-anime [data-discount="s"]{--ct-ticket:#e7e9ed}
.ct-gem-anime .ct-card-name{font-weight:800}
.ct-gem-anime .ct-bank,.ct-gem-anime .ct-personal,.ct-gem-anime .ct-patrons-section{
  color:var(--ct-ink);padding:7px;border:2px solid var(--ct-ink);border-radius:7px;
}
.ct-gem-anime .ct-bank{background:#add2b5;box-shadow:0 3px 0 #587e6e}
.ct-gem-anime .ct-bank-chip{box-shadow:inset 0 1px 2px #446a5638,0 1px 0 #fff5}
.ct-gem-anime .ct-personal{background:#f0d9b3}
.ct-gem-anime .ct-patrons-section{background:#e9d9e7}
.ct-gem-anime .ct-section-title{letter-spacing:.04em;font-weight:900}
.ct-gem-anime .ct-reserved-slot{
  aspect-ratio:.91;position:relative;background:#f9e9c8;
  background-image:linear-gradient(25deg,transparent 49%,#a8786966 50%,transparent 51%),
    linear-gradient(-25deg,transparent 49%,#a8786966 50%,transparent 51%);
  border:1px solid #a88176;border-radius:3px;
}
.ct-gem-anime .ct-slot-icon{z-index:1;background:#c96262;color:#fff3d5;border-radius:50%;width:17px;height:17px;text-align:center;font:700 14px/17px Georgia,serif}
.ct-gem-anime .ct-album{border-style:dashed}
.ct-gem-anime .ct-sticker-cut{filter:drop-shadow(0 1px 0 #39273f9e)}
.ct-gem-anime .ct-player{background:#e9d9e7}
.ct-gem-anime .ct-player-me{background:#fdf0d5}
.ct-gem-anime .ct-gem-tools{border:2px solid var(--ct-ink);border-radius:5px;box-shadow:0 2px 0 #6e4f55}
.ct-gem-anime .ct-tools-active{border-color:var(--ct-accent);box-shadow:0 4px 0 #6e4f55,0 5px 14px #39273f35}
.ct-gem-anime .ct-tools-active .ct-receipt{border-bottom:1px dashed var(--ct-line);padding-bottom:3px}
.ct-gem-anime .ct-gem-actions .gbtn{box-shadow:0 1px 0 #6e4f55}
.ct-slime{width:28px;height:25px;flex:0 0 auto;position:relative;display:inline-block}
.ct-slime-face{
  position:absolute;bottom:2px;left:0;width:19px;height:13px;box-sizing:border-box;
  border:1.5px solid #39273f;border-radius:58% 48% 42% 38%;background:#a8d6a7;transform:rotate(-8deg);
}
.ct-slime-face:after{
  content:'';width:2px;height:3px;left:5px;top:4px;position:absolute;border-radius:50%;background:#39273f;
  box-shadow:6px -1px #39273f,3px 3px #b54e61;
}
.ct-slime .ct-cut{position:absolute;width:12px;height:12px;top:2px;right:0;transform:rotate(17deg)}
.ct-slime-parcel:after{
  content:'';position:absolute;right:1px;bottom:0;width:11px;height:8px;
  border:1px solid #39273f;border-radius:2px;background:linear-gradient(90deg,#f1d097 35%,#b65455 35% 52%,#f1d097 52%);
}
.ct-tools-active .ct-slime-receipt .ct-cut{top:8px;right:5px;transform:rotate(34deg)}

/* A high-contrast gem family shared across ordinary card art, bonus, bank, and wallet. */
.ct-cut,.ct-price-coin{--cut:#d3c7aa;--cut-hi:#fff9d4;--cut-mid:#ac9760;--cut-shadow:#796941;
  --cut-shape:polygon(50% 2%,97% 49%,50% 98%,3% 49%)}
.ct-cut-o,.ct-coin-o{--cut:#3d4141;--cut-hi:#9eaba5;--cut-mid:#252b2f;--cut-shadow:#161c20;
  --cut-shape:polygon(25% 6%,79% 6%,96% 24%,96% 76%,78% 94%,25% 94%,6% 75%,6% 25%)}
.ct-cut-d,.ct-coin-d{--cut:#ebf3ee;--cut-hi:#fff;--cut-mid:#c1d0cc;--cut-shadow:#6b8886;
  --cut-shape:polygon(50% 1%,98% 41%,50% 99%,2% 41%)}
.ct-cut-r,.ct-coin-r{--cut:#e96364;--cut-hi:#ffd3af;--cut-mid:#b72e42;--cut-shadow:#6d1634;
  --cut-shape:polygon(27% 5%,74% 5%,96% 29%,96% 71%,75% 95%,26% 95%,4% 70%,4% 29%)}
.ct-cut-e,.ct-coin-e{--cut:#46ac74;--cut-hi:#d8f2ab;--cut-mid:#217551;--cut-shadow:#11412f;
  --cut-shape:polygon(19% 3%,81% 3%,96% 19%,96% 81%,81% 97%,19% 97%,4% 81%,4% 19%)}
.ct-cut-s,.ct-coin-s{--cut:#548ce3;--cut-hi:#b9eaff;--cut-mid:#2d61b3;--cut-shadow:#263572;
  --cut-shape:polygon(50% 3%,81% 13%,97% 39%,92% 70%,69% 92%,34% 93%,9% 72%,3% 41%,20% 13%)}
.ct-cut-g{--cut:#e9b849;--cut-hi:#fff1b2;--cut-mid:#c2862e;--cut-shadow:#674416;
  --cut-shape:polygon(50% 1%,63% 34%,98% 37%,71% 61%,80% 97%,50% 76%,20% 97%,29% 61%,2% 37%,37% 34%)}
.ct-cut{display:inline-block;width:28px;height:28px;flex:0 0 auto;vertical-align:middle;
  filter:drop-shadow(0 1px 1px #1727249f)}
.ct-cut-stone{display:block;width:100%;height:100%;position:relative;clip-path:var(--cut-shape);background:
  conic-gradient(from 30deg at 48% 41%,var(--cut-hi) 0 25deg,var(--cut) 25deg 76deg,var(--cut-mid) 76deg 119deg,
    var(--cut-shadow) 119deg 156deg,var(--cut-mid) 156deg 213deg,var(--cut) 213deg 251deg,var(--cut-hi) 251deg 298deg,var(--cut) 298deg)}
.ct-cut-stone:after{content:'';position:absolute;inset:22% 22% 27%;clip-path:var(--cut-shape);background:linear-gradient(125deg,var(--cut-hi),var(--cut) 55%,var(--cut-mid));opacity:.94}


#gpanel.fish-deck-room .card:has(.ct-gem-plain){width:min(840px,calc(100vw - 12px))}
@media(max-width:760px){
  #gpanel.fish-deck-room .card:has(.ct-gemcity){padding:7px}
  .ct-gemcity{
    grid-template-columns:minmax(0,1fr);
    grid-template-areas:"top" "bank" "market" "actions" "reserve" "patrons" "players";
    grid-template-rows:auto;
    padding:6px;gap:8px;border-radius:7px;
  }
  .ct-gem-plain .ct-table-top{padding:4px 2px 7px}
  .ct-gem-plain .ct-gem-brand h2{font-size:20px}
  .ct-gem-plain .ct-gem-brand small{font-size:10px}
  .ct-gem-plain .ct-gem-brand>.ct-cut{width:26px;height:26px}
  .ct-gem-anime .ct-gem-brand{padding-left:10px}
  .ct-gem-anime .ct-gem-brand h2{font-size:clamp(17px,5.2vw,28px)}
  .ct-bank-head,.ct-reserve-head{margin-bottom:4px}
  .ct-bank-row{grid-template-columns:repeat(6,minmax(0,1fr));gap:3px}
  .ct-gemcity .ct-bank-chip,.ct-gemcity button.ct-bank-chip{min-height:47px;gap:3px}
  .ct-gemcity .ct-bank-chip .ct-cut{width:23px;height:23px;padding:2px}
  .ct-bank-count{top:4px;left:calc(50% + 3px);min-width:13px;font-size:10px;line-height:12px}
  .ct-bank-name{font-size:9px}
  .ct-gem-plain .ct-bank,.ct-gem-plain .ct-personal,.ct-gem-plain .ct-patrons-section,
  .ct-gem-anime .ct-bank,.ct-gem-anime .ct-personal,.ct-gem-anime .ct-patrons-section{padding:5px}
  .ct-gem-plain .ct-market{padding:4px}
  .ct-gemcity .ct-tier{grid-template-columns:28px minmax(0,1fr);gap:4px}
  .ct-gem-anime .ct-tier{padding:5px 4px 12px}
  .ct-gemcity .ct-market-row{gap:4px}
  .ct-tier-deck b{font-size:18px}.ct-tier-level{font-size:9px}.ct-deck-count{font-size:10px}
  .ct-gemcity .ct-development .ct-points{font-size:16px;padding:0 2px 1px}
  .ct-gemcity .ct-card-head{inset:2px 2px auto}
  .ct-gemcity .ct-discount{padding:1px}
  .ct-gemcity .ct-discount .ct-cut{width:15px;height:15px}
  .ct-gemcity .ct-development .ct-card-name{font-size:9px}
  .ct-gemcity .ct-market .ct-card-caption{padding:3px 0;gap:2px}
  .ct-gemcity .ct-market .ct-jewel-cost{gap:1px;padding-inline:2px;min-height:13px}
  .ct-gemcity .ct-market .ct-price-coin,.ct-gemcity .ct-market .ct-free{width:12px;height:12px}
  .ct-gemcity .ct-market .ct-price-coin b{font-size:10px}
  .ct-gemcity .ct-card-empty{min-height:62px}
  .ct-card-mark{min-width:14px;min-height:14px;font-size:9px}
  .ct-gemcity .ct-reserved-grid{grid-template-columns:repeat(3,minmax(0,92px));gap:6px}
  .ct-gemcity .ct-gem-tools{padding:5px 6px}
  .ct-gemcity .ct-gem-actions .gbtn{min-height:44px;font-size:11px;padding-inline:7px}
  .ct-gem-notice{font-size:11px}
  .ct-player{flex-basis:142px}
  .ct-wallet-item .ct-cut{width:13px;height:13px}
  .ct-gemcity .ct-patron-seal{max-height:43px}
}
@media(max-width:365px){
  .ct-gemcity .ct-tier{grid-template-columns:24px minmax(0,1fr)}
  .ct-gemcity .ct-market-row{gap:3px}
  .ct-bank-name{font-size:8px}
}
"""
