"""Betrayal Web presentation: revealed map, ordinary actions and discovery archive."""

WEB_JS = r"""
const ManorWeb = (() => {
  const directions=[['up','北',0,-1,'↑'],['right','东',1,0,'→'],['down','南',0,1,'↓'],['left','西',-1,0,'←']];
  const colors=['#ad464d','#376ab0','#287c60','#a46e20','#8059a5','#277e85'];
  const kindNames={item:'道具',event:'事件',omen:'预兆'};
  function node(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;}
  // Fixed line drawings keep the field guide independent of platform emoji fonts.
  const marks={
    guide:'M12 6Q7 2 2 4v15q5-2 10 2 5-4 10-2V4q-5-2-10 2v15M5 8l4 1m-4 3 4 1m6-4 4-1m-4 5 4-1',
    satchel:'M8 6V4q0-2 2-2h4q2 0 2 2v2M3 10v9q0 2 2 2h14q2 0 2-2v-9M2 6h20v6l-8 2m-4 0-8-2V6m8 6h4v5h-4z',
    pin:'M12 22S4.5 14 4.5 9A7.5 7.5 0 0 1 19.5 9Q19.5 14 12 22ZM9 9a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
    map:'M2 5l7-3 6 3 7-3v17l-7 3-6-3-7 3ZM9 2v17m6 3V5',
    inspect:'M3 10a7 7 0 1 1 14 0 7 7 0 1 1-14 0M6 10a4 4 0 0 1 4-4m5 9 6 6',
    focus:'M3 8V3h5m8 0h5v5m0 8v5h-5m-8 0H3v-5M7 7h10v10H7z',
    exit:'M10 3H4v18h6m-2-9h14m-6-6 6 6-6 6',
    back:'M10 5l-7 7 7 7M3 12h12c4 0 6 2 6 6',
    archive:'M2 4h20v5H2zM4 9v12h16V9m-11 4h6',
    party:'M4 8a4 4 0 1 0 8 0 4 4 0 1 0-8 0M1 20c0-9 14-9 14 0m1-16a4 4 0 1 1 0 8m2 2q5 1 5 6',
    log:'M4 3h16v18H4zM8 8h8m-8 4h8m-8 4h5',
    omen:'M1 12Q12-3 23 12 12 27 1 12ZM8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0M12 2v2m0 16v2',
    tiles:'M2 7l10-5 10 5-10 5Zm0 5 10 5 10-5M2 17l10 5 10-5',
    power:'M4 13V8a2 2 0 0 1 4 0v3-6a2 2 0 0 1 4 0v6-7a2 2 0 0 1 4 0v7-5a2 2 0 0 1 4 0v8l-4 7H8l-5-6a2 2 0 0 1 2-3l5 3 3-2',
    speed:'M12 4l9 8-9 8m-9-8h17m-16-5h4M4 17h4',
    heart:'M12 21C-6 8 5-2 12 7 19-2 30 8 12 21Z',
    lore:'M5 5q0-2 3-2h11v18H8c-4 0-4-5 0-5h11M5 5v13m4-11h6m-6 4h4'
  };
  function mark(key){
    const art=node('span','mn-glyph');art.setAttribute('aria-hidden','true');
    art.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"><path d="'+marks[key]+'"/></svg>';
    return art;
  }
  function point(key){if(typeof key!=='string'||!/^[-]?\d+,[-]?\d+$/.test(key))return null;const p=key.split(',').map(Number);return p.every(Number.isSafeInteger)?p:null;}
  const manga=()=>document.body?.dataset.gameAppearance==='anime';
  function sheet(image,file,cell,cols=5,rows=5){
    image.dataset.sheet=file;image.dataset.cell=String(cell);
    image.style.backgroundImage='url("/game-art/'+file+'")';
    image.style.backgroundSize=(cols*100)+'% '+(rows*100)+'%';
    image.style.backgroundPosition=(cols===1?0:cell%cols*100/(cols-1))+'% '+(rows===1?0:Math.floor(cell/cols)*100/(rows-1))+'%';
    return image;
  }
  function objectArt(family,cell,label){
    const art=node('span','mn-object');art.setAttribute('role','img');art.setAttribute('aria-label',label);
    return sheet(art,'betrayal-'+family+'.webp',cell);
  }
  function sprite(kind,name){
    const image=node('div','mn-art');const atlas=(typeof MANOR_ATLASES==='object'&&MANOR_ATLASES[kind])||{};
    const index=(atlas.names||[]).indexOf(name);
    image.setAttribute('role','img');image.setAttribute('aria-label',name);
    if(index<0||!atlas.file||!atlas.cols||!atlas.rows){image.classList.add('mn-art-fallback');image.textContent=name;return image;}
    image.dataset.artKind=kind;image.dataset.artIndex=String(index);
    if(!manga()&&kind==='room')return sheet(image,atlas.file,index,atlas.cols,atlas.rows);
    if(manga()){
      if(kind==='room'||(kind==='event'&&index<4))return sheet(image,'betrayal-comic-rooms.webp',kind==='room'?index:21+index);
      return sheet(image,'betrayal-comic-objects.webp',index+{event:-4,item:4,omen:10}[kind]);
    }
    return sheet(image,'betrayal-estate-objects.webp',index+{event:0,item:8,omen:14}[kind]);
  }
  function paint(box,s){
    const root=node('section','mn-shell');box.appendChild(root);
    const anime=manga(),mast=node('div','mn-mast');
    const dock=node('div','mn-dock');
    const me=state.uid,room=state.gst&&state.gst.room,rooms=s.rooms||{},positions=s.pos||{},seats=s.seats||{};
    const players=s.players||[],alive=s.alive||players.filter(uid=>!(s.dead||[]).includes(uid));
    const mine=players.includes(me)&&room&&(room.players||[]).includes(me);
    const active=()=>mine&&state.gst&&state.gst.room===room&&state.gst.state===s&&state.uid===me&&room.game==='betrayal'&&room.room_id===state.groom&&room.status==='playing'&&players.includes(me)&&alive.includes(me)&&s.turn_uid===me;
    const context=state.groom+':'+(room&&room.round||0)+':'+me;
    if(!state.manorView||state.manorView.context!==context)state.manorView={context,mode:'local',follow:true,selected:null,count:0};
    const view=state.manorView,discoveries=Array.isArray(s.discoveries)?s.discoveries:[];
    const previousCount=view.count;
    const seat=uid=>seats[uid]==null?uid:seats[uid];
    const who=uid=>seat(uid)+'号 '+gnick(uid);
    const name=key=>(s.room_names||{})[key]||(discoveries.find(d=>d.pos===key)||{}).room||rooms[key]||'未知';
    const actorPos=positions[mine?me:s.turn_uid]||'0,0';
    if(discoveries.length>view.count){
      const latest=discoveries[discoveries.length-1];
      if(!view.selected||view.follow||latest.uid===me)view.selected=latest.pos;
      if((latest.uid===me&&latest.pos===view.opening)||(latest.uid!==me&&view.follow))view.notice=latest.pos;
      view.opening=null;view.count=discoveries.length;
    }
    if(!view.selected||rooms[view.selected]==null)view.selected=rooms[actorPos]!=null?actorPos:Object.keys(rooms)[0];
    const focus=point(view.follow?actorPos:view.focus)||point(actorPos)||[0,0];
    const myPoint=point(positions[me]);let busy=false;
    const inventory=(s.items||{})[me]||state.gpriv?.items||[];
    if(view.lastTurn!==s.turn_uid){view.lastTurn=s.turn_uid;view.spent=null;view.itemUse=null;}
    if(view.itemUse&&inventory.filter(item=>item===view.itemUse.name).length<view.itemUse.count){
      view.spent=view.itemUse.name;view.itemUse=null;
    }
    const actionButtons=[];
    function action(label,value,allowed,cls){
      const button=node('button','gbtn mn-action '+(cls||''),label);button.type='button';button.disabled=!allowed;
      button.onclick=event=>{if(event)event.stopPropagation();if(!allowed||!active()||busy)return;
        if(value.move&&(!(s.steps_left>0)||!myPoint))return;
        if(value.move){
          const [, ,dx,dy]=directions.find(d=>d[0]===value.move);
          const target=(myPoint[0]+dx)+','+(myPoint[1]+dy);
          view.follow=true;view.detail=false;view.notice=null;view.opening=rooms[target]==null?target:null;
        }
        if(value.use)view.itemUse={name:value.use,count:inventory.filter(item=>item===value.use).length};
        busy=true;actionButtons.forEach(b=>b.disabled=true);
        const request=gameAPI('action',{room_id:state.groom,action:value});
        const reset=()=>{busy=false;for(const b of actionButtons)if(b.isConnected)b.disabled=b._mnDisabled;};
        if(request&&typeof request.then==='function')request.then(reset,reset);else reset();
      };
      button._mnDisabled=!allowed;actionButtons.push(button);return button;
    }
    const tools=node('div','mn-tools');mast.appendChild(tools);
    function reveal(element){
      if(!element.isConnected)return;
      if(typeof box.getBoundingClientRect==='function'){
        const host=box.getBoundingClientRect(),rect=element.getBoundingClientRect();
        box.scrollTop=Math.max(0,box.scrollTop+rect.top-host.top-4);
      }else element.scrollIntoView({block:'nearest'});
    }
    // Reveal newly opened handbook pages, without moving a reader on a remote repaint.
    function guidePanel(panel,key){
      panel.open=!!view[key];
      panel.ontoggle=()=>{
        if(!panel.isConnected)return;
        const opening=panel.open&&!view[key];
        view[key]=panel.open;
        if(opening)requestAnimationFrame(()=>{
          if(!panel.isConnected||!panel.open||!box.getBoundingClientRect)return;
          const host=box.getBoundingClientRect(),guide=dock.getBoundingClientRect();
          const page=key==='kitOpen'||guide.height<=host.height-12?guide:panel.getBoundingClientRect();
          const shift=Math.min(page.top-host.top-4,page.bottom-host.bottom+8);
          if(shift>0)box.scrollTop+=shift;
        });
      };
    }
    function icon(element,glyph,label,caption=label){
      element.title=label;element.setAttribute('aria-label',label);
      element.append(mark(glyph),node('span','mn-caption',caption));
      return element;
    }
    function pawn(uid){
      const n=Math.max(0,players.indexOf(uid));
      const face=anime?objectArt('comic-objects',18+n,who(uid)):node('i','mn-wood-pawn');
      face.setAttribute('aria-hidden','true');return face;
    }
    function beats(count){
      const pip=node('span','mn-beats');pip.setAttribute('role','img');pip.setAttribute('aria-label','剩余 '+count+' 步');
      for(let i=0;i<Math.min(6,count);i++)pip.appendChild(node('i'));
      if(count>6||!count)pip.appendChild(node('b','',count));
      return pip;
    }
    const turn=node('span','mn-turn');turn.setAttribute('aria-label','当前回合 · '+who(s.turn_uid));
    const remaining=beats(s.steps_left||0);
    remaining.appendChild(node('small','',s.steps_left>0&&s.steps_left<=6?s.steps_left+' 步':'步'));
    turn.append(pawn(s.turn_uid),node('b','',gnick(s.turn_uid)),remaining);
    turn.style.setProperty('--mn-player',colors[Math.max(0,players.indexOf(s.turn_uid))%colors.length]);
    turn.title='当前回合 · '+who(s.turn_uid);tools.appendChild(turn);
    if(room&&room.status==='ended'){
      const line=Array.from(state.glog||[]).reverse().find(x=>typeof x==='string'&&x.startsWith('🏁 本局结束'));
      if(line){const result=node('strong','mn-outcome',line.replace(/^🏁 本局结束[：:]\s*/,''));result.setAttribute('role','status');root.appendChild(result);}
    }
    const counter=(glyph,value,label)=>{
      const el=node('span','mn-counter');el.setAttribute('role','img');el.title=label+' '+value;el.setAttribute('aria-label',el.title);
      el.append(mark(glyph),node('span','',label),node('b','',value));return el;
    };
    const supplies=node('div','mn-supplies');
    supplies.append(counter('omen',s.omens||0,'预兆'),counter('tiles',s.tiles_left??'—','剩余房块'));
    if(s.haunt){
      root.classList.add('mn-haunted');
      const warning=node('strong','mn-haunt','☾ '+s.haunt.scenario+' · 叛徒 '+who(s.haunt.traitor));
      warning.setAttribute('role','status');mast.appendChild(warning);
    }
    const end=action('',{end:true},active(),'mn-end');
    end.title='传递钥匙 · 结束回合';end.setAttribute('aria-label',end.title);
    end.append(objectArt(anime?'comic-objects':'estate-objects',anime?24:23,'回合钥匙'),node('b','',active()?'结束回合':'待交接'));
    end.dataset.end='true';tools.appendChild(end);
    if(mine){
      const extra=node('details','mn-extra');guidePanel(extra,'actionsOpen');
      extra.appendChild(icon(node('summary'),'satchel','行囊与属性 · '+inventory.length+' 件道具','行囊'));

      const tray=node('div','mn-item-tray'),stats=(s.stats||{})[me]||{};
      for(const [key,glyph,caption] of [['might','power','力量'],['speed','speed','速度'],['sanity','heart','理智'],['knowledge','lore','知识']]){
        tray.appendChild(counter(glyph,stats[key]??'—',caption));
      }
      const slots=node('div','mn-slots');slots.setAttribute('aria-label','持有道具');
      inventory.forEach(item=>{
        const b=action('',{use:item},active()&&item!=='消防斧','mn-item-card');
        b.dataset.use=item;b.setAttribute('aria-label',item==='消防斧'?'消防斧 · 被动武器':'使用 '+item);
        b.append(sprite('item',item),node('b','',item));slots.appendChild(b);
      });
      if(view.spent){
        const spent=node('span','mn-spent');spent.setAttribute('role','img');spent.setAttribute('aria-label','已用 '+view.spent);
        spent.append(sprite('item',view.spent),node('b','','✓'));slots.appendChild(spent);
      }
      if(slots.children.length)mast.appendChild(slots);
      extra.appendChild(tray);dock.appendChild(extra);
    }
    const navigation=node('div','mn-navigation');dock.appendChild(navigation);
    // These controls name the next action. The map announces the current view.
    function viewButton(label,handler){
      const symbols={'当前位置':'pin','查看全图':'map','局部视野':'focus','定位出口':'exit','返回地图':'back'};
      const title=label==='局部视野'?'切回局部视野':label;
      const b=icon(node('button','gbtn mn-view-button'),symbols[label],title,label);
      b.type='button';b.onclick=handler;return b;
    }
    navigation.appendChild(viewButton('当前位置',()=>{view.follow=true;view.detail=false;view.selected=actorPos;view.notice=null;renderGamePanel();}));
    navigation.appendChild(viewButton(view.mode==='local'?'查看全图':'局部视野',()=>{view.mode=view.mode==='local'?'all':'local';view.scroll=null;renderGamePanel();}));
    if(s.haunt&&rooms[s.haunt.exit]!=null)navigation.appendChild(viewButton('定位出口',()=>{view.mode='local';view.follow=false;view.focus=s.haunt.exit;view.selected=s.haunt.exit;view.scroll=null;renderGamePanel();}));
    const spread=node('div','mn-spread'),map=node('section','mn-map');
    root.appendChild(spread);spread.appendChild(map);
    map.appendChild(supplies);

    const viewport=node('div','mn-map-viewport');viewport.tabIndex=0;
    viewport.setAttribute('role','region');
    viewport.setAttribute('aria-label','已揭示的山屋地图 · '+(view.mode==='local'?'局部视野':'全图'));
    map.appendChild(viewport);
    const stage=node('div','mn-stage');viewport.appendChild(stage);
    const known=Object.keys(rooms).map(key=>({key,p:point(key)})).filter(entry=>entry.p);
    const mobile=typeof innerWidth==='number'&&innerWidth<=560,tile=mobile?140:156;
    let x0=focus[0]-1,x1=focus[0]+1,y0=focus[1]-1,y1=focus[1]+1;
    if(view.mode==='all'&&known.length){x0=Math.min(...known.map(e=>e.p[0]))-1;x1=Math.max(...known.map(e=>e.p[0]))+1;y0=Math.min(...known.map(e=>e.p[1]))-1;y1=Math.max(...known.map(e=>e.p[1]))+1;}
    stage.style.width=(x1-x0+1)*tile+'px';stage.style.height=(y1-y0+1)*tile+'px';stage.style.setProperty('--mn-tile',tile+'px');
    viewport.style.height=(mobile?315:365)+'px';
    const occupants={};for(const uid of players){const key=positions[uid];if(key)(occupants[key]||(occupants[key]=[])).push(uid);}
    function select(key){view.detail=true;view.notice=key;view.selected=key;view.pendingReveal=key;view.focus=key;view.follow=false;view.scroll=null;renderGamePanel();}
    known.forEach(({key,p})=>{
      if(p[0]<x0||p[0]>x1||p[1]<y0||p[1]>y1)return;
      const roomName=name(key),tileNode=node('article','mn-tile');tileNode.dataset.pos=key;
      if(discoveries.slice(previousCount).some(d=>d.pos===key))tileNode.classList.add('mn-new');
      tileNode.style.left=(p[0]-x0)*tile+'px';tileNode.style.top=(p[1]-y0)*tile+'px';
      tileNode.classList.toggle('mn-current',key===actorPos);tileNode.classList.toggle('mn-selected',key===view.selected);
      const adjacent=myPoint&&directions.find(([, ,dx,dy])=>p[0]===myPoint[0]+dx&&p[1]===myPoint[1]+dy);
      const walk=active()&&s.steps_left>0&&adjacent;
      const inspect=walk?action('',{move:adjacent[0]},true,'mn-room-inspect'):node('button','mn-room-inspect');
      inspect.type='button';inspect.setAttribute('aria-label',(walk?'走入 ':'查看 ')+roomName+' '+key);
      if(!walk)inspect.onclick=()=>select(key);
      const plate=node('strong','mn-room-name',roomName);
      if(walk)plate.appendChild(node('span','mn-enter','走入'));
      inspect.append(sprite('room',roomName),plate);tileNode.appendChild(inspect);
      const markers=node('div','mn-occupants');(occupants[key]||[]).forEach(uid=>{
        const canFight=s.phase==='haunt'&&mine&&uid!==me&&alive.includes(uid)&&positions[me]===key;
        const text=String(seat(uid));
        const marker=canFight?action('',{attack:uid},active()&&!s.attack_used,'mn-seat mn-fight'):node('span','mn-seat');
        marker.append(pawn(uid),node('b','mn-seat-id',text));
        if(canFight){marker.dataset.attack=String(uid);marker.setAttribute('aria-label','攻击 '+who(uid));}
        marker.dataset.uid=String(uid);
        if(uid===s.turn_uid){
          const steps=beats(s.steps_left||0);steps.classList.add('mn-steps');steps.title='剩余 '+(s.steps_left||0)+' 步';
          marker.appendChild(steps);
        }
        if(uid===me)marker.classList.add('mn-mine');
        if(s.haunt?.traitor===uid)marker.classList.add('mn-possessed');
        marker.style.setProperty('--mn-player',colors[Math.max(0,players.indexOf(uid))%colors.length]);marker.title=who(uid)+(alive.includes(uid)?'':'（阵亡）');
        if(!canFight)marker.setAttribute('aria-label',marker.title+(uid===s.turn_uid?' · 剩 '+(s.steps_left||0)+' 步':''));
        marker.classList.toggle('mn-dead',!alive.includes(uid));markers.appendChild(marker);
      });tileNode.appendChild(markers);
      if(s.haunt&&key===s.haunt.exit&&mine&&me!==s.haunt.traitor){
        const together=alive.filter(uid=>uid!==s.haunt.traitor).every(uid=>positions[uid]===key);
        const exit=action(together?'撤离':'待集合',{escape:true},active()&&together,'mn-exit-seal');
        exit.appendChild(mark('exit'));
        exit.dataset.escape='true';exit.setAttribute('aria-label',together?'全员从出口撤离':'等待幸存者齐集出口');
        tileNode.appendChild(exit);
      }
      if(key===positions[me])for(const [dir,label,dx,dy,arrow] of directions){
        const neighbor=(p[0]+dx)+','+(p[1]+dy),revealed=rooms[neighbor]!=null;
        const allowed=active()&&s.steps_left>0&&(revealed||s.tiles_left==null||s.tiles_left>0);
        const door=action('',{move:dir},allowed,'mn-door mn-door-'+dir);door.dataset.door=dir;door.dataset.move=dir;
        door.appendChild(node('i','mn-latch'));
        const description='向'+label+(revealed?'移动至 '+name(neighbor):'开门');door.title=description;door.setAttribute('aria-label',description);tileNode.appendChild(door);
      }
      stage.appendChild(tileNode);
    });
    const restore=()=>{
      if(!viewport.isConnected)return;
      const scrollKey=view.mode+':'+focus.join(',')+':'+Object.keys(rooms).sort().join('|');
      if(view.scroll&&view.scroll.key===scrollKey){viewport.scrollLeft=view.scroll.left;viewport.scrollTop=view.scroll.top;}
      else {
        const visible=known.filter(e=>e.p[0]>=x0&&e.p[0]<=x1&&e.p[1]>=y0&&e.p[1]<=y1);
        let centerX=(focus[0]-x0+.5)*tile,centerY=(focus[1]-y0+.5)*tile;
        if(visible.length){
          const minX=Math.min(...visible.map(e=>e.p[0])),maxX=Math.max(...visible.map(e=>e.p[0]));
          const minY=Math.min(...visible.map(e=>e.p[1])),maxY=Math.max(...visible.map(e=>e.p[1]));
          if((maxX-minX+1)*tile<=viewport.clientWidth&&(maxY-minY+1)*tile<=viewport.clientHeight){centerX=((minX+maxX+1)/2-x0)*tile;centerY=((minY+maxY+1)/2-y0)*tile;}
        }
        viewport.scrollLeft=Math.max(0,centerX-viewport.clientWidth/2);viewport.scrollTop=Math.max(0,centerY-viewport.clientHeight/2);
      }
      viewport.onscroll=()=>{if(viewport.isConnected)view.scroll={key:scrollKey,left:viewport.scrollLeft,top:viewport.scrollTop};};
    };requestAnimationFrame(restore);
    const selected=view.selected,record=discoveries.find(d=>d.pos===selected);
    // Leave another player's selected room and open card in place on remote moves.
    const receipt=discoveries.find(d=>d.pos===view.notice);
    if(receipt&&!view.detail){
      const preview=node('button','mn-receipt');preview.type='button';
      preview.setAttribute('aria-label','查看 '+receipt.room+' 的发现详情');
      for(const card of receipt.cards||[]){
        const token=node('span','mn-receipt-card');
        token.append(sprite(card.kind,card.name),node('b','',card.name));preview.appendChild(token);
      }
      const source=node('span','mn-source'),inspect=node('span','mn-inspect');
      const opened=String(discoveries.indexOf(receipt)+1).padStart(2,'0');
      source.append(node('small','','发现 '+opened),node('b','',receipt.room));
      inspect.append(mark('inspect'),node('b','','查看'));
      preview.append(source,inspect);
      preview.title='查看 '+receipt.room+' 的发现详情';
      if(previousCount<discoveries.length)preview.classList.add('mn-dealt');
      preview.onclick=()=>select(receipt.pos);spread.appendChild(preview);
    }
    const findings=node('section','mn-findings');findings.tabIndex=-1;findings.setAttribute('aria-label',name(selected)+' · 发现详情');findings.hidden=!view.detail;findings.dataset.reviewPos=selected||'';spread.appendChild(findings);
    const findingHead=node('div','mn-finding-head');findingHead.append(node('h3','mn-section-title',name(selected)),viewButton('返回地图',()=>{view.detail=false;view.pendingReveal=null;view.readingTop=0;renderGamePanel();box.scrollTop=0;box.querySelector?.('.mn-map-viewport')?.focus({preventScroll:true});}));findings.appendChild(findingHead);
    if(record){
      findings.appendChild(node('p','mn-discovered-by',who(record.uid)+' 发现 · 第 '+(discoveries.indexOf(record)+1)+' 次开门'));
      const cards=node('div','mn-discovery-cards');
      (record.cards||[]).forEach(card=>{
        const article=node('article','mn-card');article.dataset.cardName=card.name;article.dataset.cardKind=card.kind;
        article.append(sprite(card.kind,card.name),node('small','mn-card-kind',kindNames[card.kind]||card.kind),node('strong','mn-card-name',card.name),node('p','mn-card-text',card.text||''));cards.appendChild(article);
      });
      if(!cards.children.length)cards.appendChild(node('p','mn-empty','本次没有新的牌'));findings.appendChild(cards);
    }else findings.appendChild(node('p','mn-empty','这里尚无开门抽牌记录'));
    const history=node('details','mn-history');guidePanel(history,'historyOpen');history.appendChild(icon(node('summary'),'archive','发现档案 · '+discoveries.length+' 次','档案'));
    const entries=node('div','mn-history-list');discoveries.slice().reverse().forEach((discovery,reverseIndex)=>{
      const button=node('button','gbtn mn-history-entry');button.append(sprite('room',discovery.room),node('span','',discovery.room+' · '+who(discovery.uid)));button.type='button';button.dataset.discoveryPos=discovery.pos;button.onclick=()=>select(discovery.pos);entries.appendChild(button);
    });
    if(!discoveries.length)entries.appendChild(node('p','mn-empty','首次开门后的房间和卡牌会保存在这里'));history.appendChild(entries);dock.appendChild(history);
    const roster=node('details','mn-roster');guidePanel(roster,'rosterOpen');roster.appendChild(icon(node('summary'),'party','玩家与属性 · '+players.length+' 人','玩家'));
    players.forEach(uid=>{const stats=(s.stats||{})[uid]||{},key=positions[uid],line=node('div','mn-player-line');
      line.append(node('strong','',who(uid)+(uid===me?'（你）':'')+(alive.includes(uid)?'':' · 阵亡')),node('div','',name(key)),node('div','mn-stat-values','力量 '+(stats.might??'—')+' · 速度 '+(stats.speed??'—')+' · 理智 '+(stats.sanity??'—')+' · 知识 '+(stats.knowledge??'—')));
      const items=(s.items||{})[uid]||[];if(items.length)line.appendChild(node('div','',items.join('、')));roster.appendChild(line);
    });dock.appendChild(roster);
    const journal=node('details','mn-journal');guidePanel(journal,'logOpen');
    journal.appendChild(icon(node('summary'),'log','回合日志','日志'));
    dock.appendChild(journal);
    const kit=node('details','mn-kit');guidePanel(kit,'kitOpen');
    const cover=icon(node('summary'),'guide','调查手册 · 地图、属性与记录','手册');kit.append(cover,dock);
    mast.appendChild(kit);
    root.appendChild(mast);
    // The shared room panel replaces its children on both public and private frames.
    // Keep the reader's actual position across those paints while inspecting a room.
    const readingTop=view.readingTop;
    box.onscroll=()=>{if(root.isConnected&&!view.follow)view.readingTop=box.scrollTop;};
    if(!view.follow&&!view.pendingReveal&&Number.isFinite(readingTop)){
      requestAnimationFrame(()=>{if(root.isConnected)box.scrollTop=readingTop;});
    }
    if(view.pendingReveal===selected)requestAnimationFrame(()=>{if(findings.isConnected&&view.pendingReveal===selected){reveal(findings);findings.focus?.({preventScroll:true});view.readingTop=box.scrollTop;view.pendingReveal=null;}});
  }
  if(typeof matchMedia==='function'){
    matchMedia('(max-width:560px)').addEventListener('change',()=>{
      if(state.gst?.room?.game==='betrayal'&&document.querySelector('#gmain .mn-shell'))renderGamePanel();
    });
  }
  return {paint};
})();
"""

WEB_CSS = r"""
#gmain:has(.mn-shell){max-height:calc(90vh - 140px)}
.mn-shell{width:100%;min-width:0;box-sizing:border-box;font-size:12px;color:var(--txt)}
.mn-tools{position:sticky;top:0;z-index:6;padding:5px 0;background:var(--card,#fffaf0);border-bottom:1px solid var(--line)}
.mn-turn{font-size:13px;font-weight:700;line-height:1.5}.mn-status,.mn-haunt{font-size:11px;line-height:1.5}.mn-haunt{color:#a84545}
.mn-moves{display:flex;flex-wrap:wrap;gap:5px;margin-top:4px}.mn-shell button.mn-action{font-size:12px;min-height:32px;padding:4px 9px}.mn-moves .mn-end{margin-left:auto}
.mn-extra{margin-top:4px}.mn-extra summary,.mn-history summary,.mn-roster summary{cursor:pointer;font-size:12px;font-weight:700;line-height:1.6}.mn-extra-buttons{display:flex;flex-wrap:wrap;gap:5px;padding:5px 0}
.mn-navigation{display:flex;gap:6px;flex-wrap:wrap;margin:7px 0 3px}.mn-shell button.mn-view-button{font-size:11px;padding:4px 9px;min-height:30px}.mn-map-hint{font-size:10px;line-height:1.4;margin:4px 0;color:var(--dim)}
.mn-map-viewport{width:100%;max-width:100%;min-width:0;box-sizing:border-box;overflow:auto;border:1px solid #55525d;border-radius:8px;background:#23232d;overscroll-behavior:contain;scrollbar-color:#827c7f #292832}
.mn-stage{position:relative;margin:0 auto;background-color:#242630;background-image:linear-gradient(#c9c2a410 1px,transparent 1px),linear-gradient(90deg,#c9c2a410 1px,transparent 1px);background-size:var(--mn-tile) var(--mn-tile)}
.mn-tile{position:absolute;width:var(--mn-tile);height:var(--mn-tile);box-sizing:border-box}.mn-shell button.mn-room-inspect{display:block;position:relative;width:100%;height:100%;padding:0;border:1px solid #938571;border-radius:0;background:#cfc3a3;color:#312f2b;box-shadow:none;overflow:hidden;cursor:pointer}
.mn-current .mn-room-inspect{outline:2px solid #3baf98;outline-offset:-3px}.mn-selected .mn-room-name{background:#fff3c9;color:#44351e}
.mn-art{background-repeat:no-repeat;background-color:#b9ab91;background-position:center;width:100%;aspect-ratio:1}.mn-art-fallback{display:flex;justify-content:center;align-items:center;color:#322f29;font-size:15px;font-weight:700}
.mn-room-name{position:absolute;top:15px;left:4px;right:4px;background:#fff7e6ed;color:#342f28;border-radius:3px;padding:2px 3px;font-size:12px;line-height:1.25;white-space:normal;overflow-wrap:anywhere;text-align:center}
.mn-occupants{position:absolute;left:5px;right:5px;bottom:11px;display:flex;flex-wrap:wrap;gap:3px;pointer-events:none;z-index:2}.mn-seat{background:var(--mn-player,#536879);color:#fff;border:1px solid #fff7e6;border-radius:4px;padding:2px 4px;line-height:1.1;font-size:10px;box-shadow:0 1px 3px #0007}.mn-dead{background:#5b5761;text-decoration:line-through}
.mn-shell button.mn-door,.mn-shell button.mn-door:disabled{position:absolute;z-index:4;border:1px solid #e5c47e;background:#b27e37;color:#fff6dd;box-shadow:0 1px 4px #0008;border-radius:4px;padding:0;text-align:center;font-size:14px;line-height:1;min-height:0}
.mn-shell button.mn-door:disabled{background:#55505b;color:#d1c9c0;border-color:#89818b;cursor:default}
.mn-door-up,.mn-door-down{width:28px;height:20px;left:calc(50% - 14px)}.mn-door-up{top:-10px}.mn-door-down{bottom:-10px}.mn-door-left,.mn-door-right{width:20px;height:28px;top:calc(50% - 14px)}.mn-door-left{left:-10px}.mn-door-right{right:-10px}
.mn-shell button.mn-room-inspect:focus-visible,.mn-shell button.mn-door:focus-visible{outline:3px solid #ffc761;outline-offset:-3px}
.mn-section-title{font-size:14px;margin:9px 0 3px}.mn-discovered-by,.mn-empty{font-size:11px;line-height:1.5;margin:4px 0;color:var(--dim)}
.mn-finding-head{display:flex;align-items:center;justify-content:space-between;gap:7px;margin-top:5px}.mn-finding-head .mn-section-title{margin:0}
.mn-discovery-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:6px 0}.mn-card{min-width:0;background:#fff8e8;color:#302e2b;border:1px solid #bbaa86;border-radius:7px;overflow:hidden}.mn-card .mn-art{aspect-ratio:4/3}
.mn-card-kind{display:inline-block;margin:5px 6px 2px;padding:1px 5px;border-radius:3px;background:#e7dec9;color:#4b3c29;font-size:10px}.mn-card-name{display:block;margin:2px 6px;font-size:13px;line-height:1.3}.mn-card-text{margin:5px 6px 8px;font-size:12px;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere}
.mn-history,.mn-roster{border:1px solid var(--line);border-radius:7px;padding:6px 8px;margin:8px 0}.mn-history-list{display:flex;flex-direction:column;gap:5px;max-height:260px;overflow:auto;margin-top:6px}.mn-shell button.mn-history-entry{text-align:left;font-size:12px;line-height:1.5;padding:5px 8px;flex-shrink:0}
.mn-player-line{padding:7px 0;border-top:1px solid var(--line);font-size:12px;line-height:1.5}.mn-stat-values{font-size:11px;color:var(--dim)}
@media(max-width:560px){.mn-discovery-cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.mn-room-name{font-size:11px}.mn-tools{padding-top:3px}.mn-shell button.mn-action{font-size:11px;padding:4px 7px}.mn-moves{gap:4px}.mn-haunt{font-size:10px}}

.mn-shell .mn-turn{display:flex;align-items:center;justify-content:space-between;background:#26223b;color:#faf3ff;padding:5px 8px;border-left:4px solid #d9b15a;border-radius:5px}
.mn-turn .mn-end{margin-left:auto}.mn-extra{margin:5px 0;background:#f3eef8;border:1px solid #aca5bc;border-radius:7px;padding:5px 8px;color:#343040}.mn-extra summary{cursor:pointer}
.mn-item-tray{display:flex;gap:7px;flex-wrap:wrap;padding:5px 0}.mn-shell button.mn-item-card{width:100px;padding:0 0 4px;overflow:hidden;border:1px solid #ae9dba;background:#fff8ed;color:#35283d;border-radius:6px}.mn-item-card .mn-art{aspect-ratio:4/3}.mn-item-card b,.mn-item-card small{display:block}.mn-item-card small{font-size:10px}
.mn-shell button.mn-fight{pointer-events:auto;min-height:22px;min-width:29px;margin:0;padding:1px 3px;font-size:10px;line-height:1.1;color:#fff;background:var(--mn-player);border:2px solid #f3ba76;cursor:pointer}
.mn-shell button.mn-exit-seal{position:absolute;right:3px;bottom:3px;z-index:3;min-height:22px;padding:2px 4px;border:1px solid #eec369;background:#47316d;color:#fff5ce;font-size:10px}.mn-shell button.mn-exit-seal:disabled{opacity:.65}
.mn-history-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(85px,1fr));gap:5px}.mn-shell button.mn-history-entry{display:flex;flex-direction:column;align-items:stretch;gap:3px;padding:3px;max-width:120px}.mn-history-entry .mn-art{aspect-ratio:1}.mn-history-entry span{font-size:10px}.mn-art{background-color:#403248}
 .mn-outcome{display:block;margin:4px 0;padding:6px 9px;color:#fff5cc;background:#47365c;border-left:4px solid #dcb75a;border-radius:5px;font-size:12px}.mn-meter{display:flex;flex-wrap:wrap;gap:3px;padding:2px 0}.mn-attribute{font-size:10px;font-weight:700;color:#fff;padding:2px 5px;border-radius:4px}.mn-might{background:#a73d50}.mn-speed{background:#27675f}.mn-sanity{background:#6b5091}.mn-knowledge{background:#425f88}
"""

WEB_CSS += r"""
.mn-shell{--paper:#eae4cf;--ink:#302f28;--edge:#9a8a65;--accent:#805134;--field:#293830;--serif:"Noto Serif CJK SC","Songti SC",serif;box-sizing:border-box;position:relative;padding:8px;background:var(--paper);color:var(--ink);border:1px solid var(--edge)}
#gpanel:has(.mn-shell) #glog{display:none}
#gpanel:has(.mn-kit[open] .mn-journal[open]) #glog{display:block}
.mn-mast{display:flex;align-items:center;flex-wrap:wrap;gap:6px;padding:2px 2px 7px;border-bottom:3px double var(--edge)}
.mn-edition{writing-mode:vertical-rl;font:700 8px/1 var(--serif);letter-spacing:.04em;color:var(--accent)}
.mn-mast h2{font:800 clamp(17px,3.5vw,25px)/1.2 var(--serif);letter-spacing:.08em;margin:0 auto 0 0}
.mn-shell .mn-tools,.mn-shell .mn-navigation{display:flex;position:static;align-items:center;gap:4px;flex-wrap:nowrap;margin:0;padding:0;border:0;background:transparent}
.mn-shell .mn-turn{display:flex;align-items:center;gap:4px;margin:0;padding:0;background:none;color:var(--ink);font-size:11px;border:0}
.mn-turn:before{content:"";width:9px;height:9px;border-radius:50%;background:var(--mn-player)}
.mn-counter{display:inline-flex;align-items:center;gap:3px;padding:3px;color:var(--ink);font:600 13px/1.2 Georgia,serif}.mn-counter .mn-glyph{font-size:16px;color:var(--accent)}
.mn-glyph,.mn-glyph svg{display:block;flex:none;width:1em;height:1em}.mn-glyph{font-size:20px}
.mn-caption{font:600 11px/1.3 var(--serif);white-space:nowrap}
.mn-shell .mn-end,.mn-shell button.mn-view-button,.mn-dock summary{display:inline-grid;place-items:center;cursor:pointer;min-width:36px;min-height:36px;padding:0;border:1px solid var(--edge);border-radius:50%;background:#f9f5e9;color:var(--ink);box-shadow:inset 0 0 0 2px var(--paper)}
.mn-shell button:focus-visible,.mn-shell summary:focus-visible{outline:3px solid #d48523;outline-offset:-3px}
.mn-shell .mn-end:disabled{opacity:.55}.mn-haunt{flex:1 0 100%;color:#851f28;font-weight:700}
.mn-spread{position:relative;margin:6px 0 0}.mn-map{min-width:0}.mn-shell .mn-map-viewport{box-sizing:border-box;background:var(--field);border:2px solid #756d56;border-radius:2px}
.mn-shell .mn-stage{background-color:var(--field);background-image:linear-gradient(#b5bb9d1d 1px,transparent 1px),linear-gradient(90deg,#b5bb9d1d 1px,transparent 1px),radial-gradient(#cbbf9e25 1px,transparent 1px);background-size:var(--mn-tile) var(--mn-tile),var(--mn-tile) var(--mn-tile),12px 12px}
.mn-shell .mn-room-name{left:50%;right:auto;top:7px;transform:translateX(-50%);padding:1px 9px;border:1px solid #655944;border-radius:2px;background:#fff6dc;color:#33291e;font:700 12px/1.5 var(--serif);white-space:nowrap}
.mn-shell .mn-occupants{bottom:16px;left:10px;right:10px;gap:4px}
.mn-shell .mn-seat{position:relative;box-sizing:border-box;display:inline-grid;place-items:center;min-width:24px;height:27px;padding:0 4px;border:2px solid #fff2d2;border-radius:50% 50% 35% 35%;background:linear-gradient(120deg,#fff2,transparent 55%,#0003),var(--mn-player);box-shadow:0 3px 0 #28241c,1px 4px 5px #0009;font:700 14px/1 Georgia,serif}
.mn-mine:before{content:"";position:absolute;top:-6px;border:3px solid transparent;border-top-color:#ffe291}
.mn-steps{position:absolute;right:-11px;top:-9px;z-index:1;min-width:16px;text-align:center;padding:1px 2px;border:1px solid #725619;border-radius:7px;background:#f9dd92;color:#2c281e;font:800 11px/1.3 sans-serif}
.mn-shell button.mn-door:after{content:"";position:absolute;left:50%;top:50%;width:44px;height:44px;transform:translate(-50%,-50%)}
.mn-shell .mn-receipt{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;margin:0;border:0;border-bottom:1px dashed var(--edge);background:transparent;padding:9px 6px;color:var(--ink);cursor:pointer}
.mn-receipt-card{display:block;width:92px;padding:3px 3px 1px;background:#fffaf0;border:1px solid #968970;box-shadow:1px 2px 3px #26241b40;transform:rotate(-2deg)}
.mn-receipt-card:nth-child(even){transform:rotate(2deg)}.mn-receipt-card .mn-art{aspect-ratio:4/3}.mn-receipt-card b{display:block;font:700 12px/1.65 var(--serif)}
.mn-findings{padding:8px;background:#f6f1e4}.mn-findings[hidden]{display:none}
.mn-shell .mn-discovery-cards{grid-template-columns:repeat(auto-fit,minmax(min(120px,100%),1fr));max-width:470px;margin:6px auto}.mn-shell .mn-card{border-radius:2px}
.mn-shell .mn-section-title,.mn-card-name{font-family:var(--serif)}.mn-shell .mn-empty,.mn-shell .mn-discovered-by,.mn-shell .mn-stat-values{color:#585043}
.mn-dock{display:flex;flex-wrap:wrap;align-items:start;gap:6px;margin-top:6px}
.mn-dock details{margin:0;padding:0;background:none;color:var(--ink);border:0;border-radius:0}
.mn-dock details[open]:not(.mn-journal){flex-basis:100%}.mn-dock summary{list-style:none}.mn-dock summary::-webkit-details-marker{display:none}
.mn-dock details[open] summary{background:#d4c7a8}.mn-item-tray{align-items:center}.mn-shell button.mn-item-card{width:64px}
.mn-shell .mn-receipt:hover .mn-receipt-card{border-color:#5b492a}
body[data-game-appearance=anime] .mn-shell{--paper:#fbf5e4;--ink:#201921;--edge:#342b36;--accent:#942b40;--field:#302d37;border:2px solid var(--edge)}
body[data-game-appearance=anime] .mn-mast{border-bottom:0;background:linear-gradient(105deg,#201a25 26%,transparent 26.2%);padding:4px 5px}
body[data-game-appearance=anime] .mn-edition{color:#f0bfb4}
body[data-game-appearance=anime] .mn-mast h2{font-style:italic;letter-spacing:0;color:#fff4dc;text-shadow:2px 2px #9a3343}
body[data-game-appearance=anime] .mn-map-viewport{border:3px solid #221e29;box-shadow:2px 2px #221e29}
body[data-game-appearance=anime] .mn-stage{background-image:radial-gradient(#141219 1px,transparent 1.5px);background-size:5px 5px}
body[data-game-appearance=anime] .mn-room-name{background:white;border-radius:40%/20%;box-shadow:1px 2px #211e27}
body[data-game-appearance=anime] .mn-receipt{border:2px solid #26222c;background:repeating-conic-gradient(from 0deg at 50% 50%,#f9f4e6 0 8deg,#47414b 8.2deg 8.5deg,#f9f4e6 8.7deg 13deg);padding:8px}
body[data-game-appearance=anime] .mn-receipt-card{border:2px solid #242028;box-shadow:3px 3px #242028}
body[data-game-appearance=anime] .mn-findings{border:2px solid #221c27}
body[data-game-appearance=anime] .mn-haunt{background:#81283b;color:white;padding:3px}
.mn-haunted .mn-map-viewport{outline:2px solid #a33845;outline-offset:-2px}
@media(min-width:561px){body[data-game-appearance=anime] .mn-spread:has(.mn-receipt){display:grid;grid-template-columns:minmax(0,1fr) 134px;gap:6px}body[data-game-appearance=anime] .mn-receipt{flex-direction:column}}
@media(max-width:560px){.mn-shell{padding:5px}.mn-mast{gap:3px}.mn-counter{font-size:11px}.mn-shell .mn-navigation,.mn-shell .mn-tools{gap:2px}.mn-shell .mn-turn{font-size:10px}.mn-shell .mn-end,.mn-shell button.mn-view-button{min-width:29px;min-height:32px}.mn-glyph{font-size:18px}.mn-receipt-card{width:82px}}
@media(prefers-reduced-motion:no-preference){.mn-new .mn-room-inspect{animation:mn-settle .2s ease-out}@keyframes mn-settle{from{opacity:.75;transform:scale(.98)}to{opacity:1;transform:scale(1)}}body[data-game-appearance=anime] .mn-new .mn-room-name{animation:mn-ink .2s ease-out}@keyframes mn-ink{from{transform:translateX(-50%) scale(1.15) rotate(-4deg)}to{transform:translateX(-50%)}}}

.mn-shell .mn-receipt-card b,.mn-shell button.mn-receipt .mn-receipt-card{color:#30271f}
.mn-shell button.mn-receipt{border-radius:2px;background-color:#dfd6bd;color:#30271f}
.mn-shell button.mn-door{color:transparent;font-size:0}
.mn-shell button.mn-door:before{content:"";position:absolute;top:50%;left:50%;width:7px;height:7px;border:solid #fff6db;border-width:2px 2px 0 0;transform:translate(-50%,-50%) rotate(var(--mn-arrow))}
.mn-door-up{--mn-arrow:-45deg}.mn-door-right{--mn-arrow:45deg}.mn-door-down{--mn-arrow:135deg}.mn-door-left{--mn-arrow:-135deg}
body[data-game-appearance=anime] .mn-mast{background:transparent}
body[data-game-appearance=anime] .mn-edition{background:#211c25;padding:3px 1px}
body[data-game-appearance=anime] .mn-mast h2{padding:4px 8px 5px 3px;background:#211c25;clip-path:polygon(0 0,100% 0,94% 100%,0 100%)}

@media(max-width:560px){
  .mn-mast h2{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  .mn-shell .mn-edition{writing-mode:horizontal-tb;margin-right:auto;font:700 12px/1.5 var(--serif);white-space:nowrap}
  body[data-game-appearance=anime] .mn-edition{padding:4px 7px;color:#fff6dc;transform:skew(-6deg);box-shadow:2px 2px #983143}
}
"""

WEB_CSS += r"""
.mn-shell{--wood:#60472e;--field:#273b34;padding:8px;border:5px ridge #806b4a;border-radius:7px;background:repeating-linear-gradient(2deg,#493626 0 4px,#503d2b 5px 7px,#4c3929 8px 13px)}
.mn-shell .mn-spread{margin:0}.mn-map{position:relative}.mn-shell .mn-map-viewport{border:2px solid #a89570;box-shadow:inset 0 2px 9px #0007}
.mn-supplies{display:flex;justify-content:space-between;align-items:center;gap:2px;min-height:22px;background:#f1e9d5}
.mn-supplies .mn-counter{font:700 11px/1.15 var(--serif);padding:1px 6px;gap:4px}
.mn-supplies .mn-glyph{font-size:15px}
.mn-supplies b{font:700 14px/1.15 Georgia,serif;font-variant-numeric:tabular-nums}
.mn-supplies:before{content:"";order:1;flex:1;border-top:1px dashed var(--edge);opacity:.62}
.mn-supplies .mn-counter:last-child{order:2}
.mn-shell .mn-mast{position:relative;display:flex;gap:10px;margin:5px 0 0;padding:5px 9px;align-items:center;background:#ede4ce;border:1px solid #a18a65;border-radius:4px;color:#2d281f}
.mn-shell .mn-tools{display:flex;align-items:center;gap:12px;flex-wrap:wrap;flex:1}
.mn-shell .mn-turn{display:grid;grid-template-columns:32px auto;grid-template-rows:auto auto;align-items:center;gap:2px 6px}
.mn-turn:before{display:none}.mn-turn>b{font:700 12px/1.2 var(--serif)}
.mn-object{display:block;background-repeat:no-repeat;background-color:#e7d8af;width:100%;aspect-ratio:1}
.mn-turn>.mn-object,.mn-turn>.mn-wood-pawn{grid-row:span 2;width:32px}
.mn-wood-pawn{display:block;width:26px;height:30px;background:linear-gradient(90deg,#18140f60,transparent 30%,#fff6 37%,transparent 54%,#231b1866),var(--mn-player);clip-path:polygon(44% 0,62% 1%,72% 9%,74% 20%,69% 29%,59% 35%,67% 52%,78% 64%,88% 70%,88% 79%,97% 86%,97% 96%,5% 96%,5% 86%,14% 79%,14% 70%,24% 64%,36% 49%,43% 35%,34% 28%,30% 19%,32% 9%);filter:drop-shadow(1px 2px 1px black)}
.mn-beats{display:inline-flex;align-items:center;justify-content:center;gap:2px;background:#ffedb3;color:#30220f;border:1px solid #a78d57;border-radius:3px;padding:3px;width:fit-content;min-height:7px}.mn-beats i{width:5px;height:5px;border-radius:50%;background:#4e3422}
.mn-shell .mn-seat{min-width:28px;width:30px;height:33px;padding:0;background:transparent;border:0;box-shadow:none;border-radius:0;display:grid;place-items:center;filter:drop-shadow(1px 2px 1px #201711bd)}
.mn-shell .mn-seat-id{position:absolute;left:0;bottom:-1px;background:var(--mn-player);border:1px solid #fff3d4;border-radius:50%;padding:0;min-width:13px;font:700 10px/13px sans-serif;color:white}
.mn-shell .mn-seat .mn-object{width:32px;border:1px solid #201d20;border-bottom:4px solid var(--mn-player);border-radius:50% 50% 25% 25%}
.mn-seat.mn-fight:enabled:after{content:"⚔";position:absolute;right:-4px;bottom:0;color:#fff6db;background:#853a32;font-size:11px}
.mn-seat.mn-possessed:before{content:"☾";position:absolute;left:0;top:-9px;color:#ffcf71;text-shadow:0 0 3px #ab2234;z-index:2}
.mn-shell .mn-occupants{left:7px;right:7px;bottom:13px;gap:3px}
.mn-shell .mn-steps{top:-7px;right:-4px;min-width:0;padding:2px}.mn-steps i{width:3px;height:3px}
.mn-shell .mn-seat.mn-dead{filter:grayscale(1);opacity:.67}
.mn-shell .mn-end{display:flex;flex-direction:column;gap:0;align-items:center;width:53px;height:auto;min-height:43px;padding:2px;border:1px solid #ad8743;border-radius:4px;background:#453726;box-shadow:1px 2px 2px #291b0c55}
.mn-end .mn-object{width:39px;height:30px}.mn-shell .mn-end b,.mn-shell .mn-item-card b{font:700 10px/1.25 var(--serif);color:#fff2c5}
.mn-shell .mn-end:disabled,.mn-shell .mn-item-card:disabled{filter:grayscale(.9);opacity:.62}
.mn-slots{display:flex;flex-wrap:wrap;gap:3px;max-width:100%}.mn-shell .mn-slots button.mn-item-card{display:flex;align-items:center;flex-direction:column;width:55px;border-radius:3px;padding:2px;background:#384b41;border:1px solid #b5a67c}.mn-slots .mn-item-card .mn-art{width:35px;aspect-ratio:1}
.mn-shell .mn-haunt{display:flex;align-items:center;justify-content:space-between;gap:5px;order:-1;background:#502e2b;color:#fff0d3;padding:3px 6px}.mn-haunt .mn-object{width:48px;aspect-ratio:1}
.mn-shell.mn-haunted{--field:#472b32}.mn-shell.mn-haunted .mn-stage{background-color:var(--field)}
.mn-dock{align-items:center}.mn-shell .mn-dock details[open]:not(.mn-journal){background:var(--paper);padding:4px}
.mn-shell .mn-receipt-card .mn-art,.mn-shell .mn-card .mn-art{aspect-ratio:1}
.mn-shell .mn-receipt-card{width:81px}
.mn-shell .mn-room-inspect.mn-action{font-size:inherit;min-height:0;padding:0}
.mn-shell .mn-room-inspect .mn-art{height:100%}
.mn-shell button.mn-door{border:2px solid #efc96d;background:linear-gradient(90deg,#765028,#b8914a 42%,#7a512d 48%,#926333);box-shadow:0 0 0 1px #54351f,0 2px 3px #201710;color:#fff7d0}
.mn-shell button.mn-door:disabled{filter:grayscale(.85);opacity:.78}
.mn-latch{position:absolute;left:1px;top:2px;width:2px;height:4px;background:#fff0b2}
body[data-game-appearance=anime] .mn-shell{border:3px solid #211d26;border-radius:0;background:#f7eacd}
body[data-game-appearance=anime] .mn-shell .mn-mast{background:#f9f0d8;border:2px solid #26212b;border-radius:0}
body[data-game-appearance=anime] .mn-shell .mn-turn>.mn-object{border:1px solid #271e26;border-bottom:3px solid var(--mn-player);width:34px}
body[data-game-appearance=anime] .mn-shell .mn-room-name{font:bold 12px/1.4 var(--serif);background:#fff8da;top:5px}
body[data-game-appearance=anime] .mn-shell .mn-receipt{background-color:#f9edce}
body[data-game-appearance=anime] .mn-shell .mn-haunt{background:#812637;color:white}
body[data-game-appearance=anime] .mn-shell button.mn-door:enabled{border-color:#131923;background:#ffcf59;box-shadow:1px 2px #211a23}
body[data-game-appearance=anime] .mn-shell button.mn-door:enabled:before{border-color:#362623}
@media(prefers-reduced-motion:no-preference){.mn-dealt .mn-receipt-card{animation:mn-deal .35s ease-out both}.mn-dealt .mn-receipt-card:nth-child(2){animation-delay:.08s}@keyframes mn-deal{from{transform:perspective(180px) rotateY(85deg) translateY(-8px)}to{transform:perspective(180px) rotateY(0)}}}
@media(max-width:560px){.mn-shell{padding:4px}.mn-shell .mn-mast{padding:3px 6px;margin-top:4px}.mn-shell .mn-receipt-card{width:68px}.mn-shell button.mn-receipt{padding:5px}}

.mn-shell .mn-mast{--mn-row:66.6667%;isolation:isolate;min-height:84px;box-sizing:border-box;align-content:center;justify-content:flex-start;gap:4px 8px;background:#251f1b;color:#fff1d0;padding:5px 9px}
.mn-shell .mn-mast:before{content:"";position:absolute;inset:0;z-index:-1;background-image:url('/game-art/betrayal-night-scenes.webp');background-repeat:no-repeat;background-size:auto 400%;background-position:right var(--mn-row);pointer-events:none}
.mn-shell.mn-haunted .mn-mast{--mn-row:100%}
body[data-game-appearance=anime] .mn-shell .mn-mast{--mn-row:0%;background:#182027}
body[data-game-appearance=anime] .mn-shell.mn-haunted .mn-mast{--mn-row:33.3333%}
body[data-game-appearance=anime] .mn-shell.mn-haunted{--field:#471f31}
.mn-shell .mn-tools{flex:0 1 auto;min-width:0;gap:7px}.mn-shell .mn-turn{color:#fff6e8;background:#1a191bc9;border:1px solid #a99873;border-radius:3px;padding:3px}
.mn-shell .mn-turn .mn-wood-pawn{filter:drop-shadow(1px 1px 1px #ffe4af)}
.mn-shell .mn-end:not(:disabled){background:#594323;border:2px solid #eaca71;box-shadow:0 2px 1px #251c13}
.mn-shell .mn-end:disabled{opacity:.82}.mn-shell .mn-end b{color:#fff3cf}
.mn-shell .mn-haunt,body[data-game-appearance=anime] .mn-shell .mn-haunt{flex:0 0 100%;background:transparent;color:#ffe8ce;padding:0;text-shadow:0 1px 2px black;width:auto;font:700 11px/1.45 var(--serif)}
.mn-shell .mn-kit{margin:0;padding:0}.mn-kit>summary{cursor:pointer;list-style:none;display:grid;place-items:center;position:relative;width:30px;height:37px;color:#f7dc8b;border:1px solid #998052;border-left:4px double #d5b577;border-radius:1px 4px 3px 1px;background:linear-gradient(100deg,#3b362b,#5d5138);box-shadow:2px 1px #d9cab1,3px 2px #6d5636}
.mn-kit>summary::-webkit-details-marker{display:none}.mn-kit>summary .mn-glyph{font-size:15px;border:1px solid #b99a58;padding:2px}
.mn-kit[open]{flex:1 0 100%}.mn-kit[open] .mn-dock{padding:5px;border:1px solid #ad9c78;background:var(--paper);color:var(--ink)}
.mn-shell .mn-seat .mn-object{width:36px;border:2px solid #f6deb7;border-bottom:4px solid var(--mn-player);box-shadow:0 1px 2px black}
.mn-shell .mn-seat{width:33px;height:38px}.mn-shell .mn-current .mn-seat.mn-mine{filter:drop-shadow(0 0 2px #ffe6a2)}
.mn-shell .mn-receipt-card b{font:700 11px/1.65 var(--serif);white-space:nowrap;letter-spacing:0}.mn-shell .mn-receipt-card{min-width:72px}
@media(min-width:561px){.mn-shell .mn-mast{min-height:94px}}
@media(max-width:560px){.mn-shell .mn-mast{min-height:78px;gap:4px;padding:4px}.mn-shell .mn-tools{gap:4px}.mn-shell .mn-slots button.mn-item-card{width:42px}.mn-shell .mn-end{width:50px}}

.mn-shell button.mn-end b,.mn-shell button.mn-item-card b{display:block;box-sizing:border-box;min-width:100%;color:#fff4d3;background:#392e22;font:700 10px/1.5 var(--serif);white-space:nowrap}
.mn-shell button.mn-end,.mn-shell button.mn-item-card{padding:2px;box-sizing:border-box}
.mn-spent{display:inline-block;position:relative;width:33px;align-self:center;border:1px dashed #dacc9f}.mn-spent .mn-art{filter:grayscale(1);opacity:.65}.mn-spent b{position:absolute;right:1px;bottom:1px;background:#292a23;color:#fff2bd;border-radius:50%;font:700 12px/16px sans-serif;width:16px;text-align:center}

/* The ink edition keeps a paper gutter between the map, dealt panels and chapter strip. */
body[data-game-appearance=anime] .mn-shell{--paper:#f7f7f4;--ink:#141414;--edge:#292929;--accent:#161616;--field:#292929;background:#fff;border-color:#161616}
body[data-game-appearance=anime] .mn-shell .mn-map-viewport{border-color:#161616;background:#292929}
body[data-game-appearance=anime] .mn-shell .mn-stage{background-color:#292929;background-image:radial-gradient(#585858 .65px,transparent .9px);background-size:5px 5px}
body[data-game-appearance=anime] .mn-shell.mn-haunted .mn-map-viewport{outline-color:#782d36}
body[data-game-appearance=anime] .mn-shell.mn-haunted .mn-stage{background-color:#221d1e;background-image:repeating-linear-gradient(163deg,transparent 0 10px,#42383a55 11px,transparent 12px 23px)}
body[data-game-appearance=anime] .mn-shell .mn-room-inspect{border:2px solid #181818}
body[data-game-appearance=anime] .mn-shell .mn-current .mn-room-inspect{outline:2px dashed #fafafa;outline-offset:-4px}
body[data-game-appearance=anime] .mn-shell .mn-room-name{background:#fff;color:#151515;border:1px solid #111;border-radius:1px;padding:0 7px;box-shadow:2px 2px #1a1a1a}
body[data-game-appearance=anime] .mn-shell button.mn-door:enabled{background:#111;color:#fff;border:2px solid #fff;box-shadow:0 0 0 1px #101010,2px 2px 0 #111}
body[data-game-appearance=anime] .mn-shell button.mn-door:enabled:before{border-color:#fff}
body[data-game-appearance=anime] .mn-shell button.mn-door:disabled{background:#494949;border:1px dashed #c8c8c8;box-shadow:none;filter:none}
body[data-game-appearance=anime] .mn-shell .mn-latch{background:white}
body[data-game-appearance=anime] .mn-shell .mn-beats,body[data-game-appearance=anime] .mn-shell .mn-supplies{background:#fff;color:#111;border-color:#333}
body[data-game-appearance=anime] .mn-shell .mn-beats i{background:#111}
body[data-game-appearance=anime] .mn-shell .mn-receipt{border-color:#151515;background:white;background-image:repeating-linear-gradient(118deg,#dadada 0 1px,transparent 1px 7px);box-shadow:inset 0 0 0 5px white}
body[data-game-appearance=anime] .mn-shell .mn-receipt-card,body[data-game-appearance=anime] .mn-shell .mn-card,body[data-game-appearance=anime] .mn-shell .mn-findings{background:#fff;color:#111;border-color:#191919}
body[data-game-appearance=anime] .mn-shell .mn-receipt-card b{color:#111}
body[data-game-appearance=anime] .mn-shell .mn-mast{background:#111;border-color:#111}
body[data-game-appearance=anime] .mn-shell .mn-mast:before{background-image:url('/game-art/betrayal-ink-chapters.webp');background-size:auto 200%;background-position:right top}
body[data-game-appearance=anime] .mn-shell.mn-haunted .mn-mast:before{background-position:right bottom}
body[data-game-appearance=anime] .mn-shell .mn-turn,body[data-game-appearance=anime] .mn-shell .mn-turn>.mn-object{background-color:#161616;border-color:#aaa;color:#fff}
body[data-game-appearance=anime] .mn-shell .mn-seat .mn-object{border-color:white;border-bottom-color:var(--mn-player)}
body[data-game-appearance=anime] .mn-shell .mn-end,body[data-game-appearance=anime] .mn-shell .mn-slots button.mn-item-card,body[data-game-appearance=anime] .mn-kit>summary{background:#262626;color:#fff;border-color:#ddd;box-shadow:1px 2px #111}
body[data-game-appearance=anime] .mn-kit>summary .mn-glyph{border-color:#aaa}
body[data-game-appearance=anime] .mn-shell button.mn-end b,body[data-game-appearance=anime] .mn-shell button.mn-item-card b{color:#fff;background:#151515}
body[data-game-appearance=anime] .mn-shell .mn-end:not(:disabled){border:2px solid white}
body[data-game-appearance=anime] .mn-shell .mn-findings .mn-card-kind{background:#202020;color:white}
@media(prefers-reduced-motion:no-preference){body[data-game-appearance=anime] .mn-dealt .mn-receipt-card{animation-name:mn-ink-panel}@keyframes mn-ink-panel{from{clip-path:inset(0 100% 0 0);transform:translateX(-6px)}to{clip-path:inset(0);transform:translateX(0)}}}

/* Keep the door, the room it enters, and the turn handoff legible at table scale. */
.mn-receipt .mn-source,.mn-receipt .mn-inspect{display:grid;justify-items:center;align-content:center;gap:4px;width:60px;min-width:0;font:700 12px/1.3 var(--serif)}
.mn-receipt .mn-source{order:-1}
.mn-receipt .mn-source small{letter-spacing:.08em;font-size:10px;border-bottom:1px solid currentColor;padding-bottom:2px}
.mn-receipt .mn-inspect .mn-glyph{font-size:23px}
.mn-receipt:hover .mn-inspect b{text-decoration:underline;text-underline-offset:3px}
body[data-game-appearance=anime] .mn-receipt :is(.mn-source,.mn-inspect){background:white;color:#131313;border:1px solid #111;box-shadow:2px 2px #111;padding:4px 2px}
@media(min-width:561px){
 body[data-game-appearance=anime] .mn-receipt :is(.mn-source,.mn-inspect){width:86px;margin-block:6px}
 body[data-game-appearance=anime] .mn-receipt .mn-inspect{display:flex;align-items:center;justify-content:center}
}
@media(max-width:365px){.mn-receipt .mn-source{display:none}.mn-receipt .mn-inspect{width:39px}}
.mn-shell .mn-turn{min-width:0;max-width:min(40vw,200px);grid-template-columns:32px minmax(0,1fr)}
.mn-shell .mn-turn>b{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.mn-shell .mn-turn .mn-beats small{margin-left:2px;font:700 10px/1 var(--serif)}
.mn-shell .mn-tile .mn-room-inspect .mn-room-name{top:12px;display:inline-flex;align-items:center;gap:4px}
.mn-shell .mn-enter{padding:0 3px;font:700 11px/1.4 var(--serif);border:1px solid #f7da92;background:#453726;color:#fff3cf}
.mn-shell .mn-kit>summary{box-sizing:border-box;width:40px;height:50px;align-content:center;gap:3px}
.mn-shell .mn-kit>summary .mn-glyph{font-size:20px;border:0;padding:0}
.mn-shell .mn-kit[open],.mn-shell .mn-kit[open]::details-content{display:contents}
.mn-shell .mn-kit[open] .mn-dock{flex:1 0 100%;align-items:flex-start;gap:3px;padding:4px}
.mn-shell .mn-mast:has(.mn-kit[open]):before{height:94px;bottom:auto}
.mn-shell .mn-finding-head button.mn-view-button{display:flex;align-items:center;gap:4px;border-radius:4px;padding:5px 9px;min-height:40px}
body[data-game-appearance=anime] .mn-shell .mn-finding-head button.mn-view-button{border-radius:0;background:#fff;border:2px solid #111;box-shadow:2px 2px #111}
.mn-shell .mn-dock :is(summary,button.mn-view-button){box-sizing:border-box}
.mn-shell .mn-dock summary,.mn-shell .mn-dock button.mn-view-button{display:inline-grid;align-content:center;justify-items:center;gap:3px;min-width:36px;min-height:46px;border-radius:3px;padding:2px}
.mn-shell .mn-dock .mn-glyph{font-size:19px}
.mn-shell .mn-navigation{gap:3px;flex-wrap:wrap}
.mn-shell .mn-item-tray{gap:4px}
.mn-shell .mn-tile button.mn-exit-seal{display:flex;align-items:center;justify-content:center;gap:2px;min-width:44px;min-height:28px;padding:2px 3px;font:700 11px/1 var(--serif);background:#1d4a3a;color:#fff4d7;border:2px solid #f8ce7b;border-radius:3px;box-shadow:1px 2px #1a241e}
.mn-shell .mn-tile button.mn-exit-seal:disabled{background:#37342e;color:#fff2d9;border:1px dashed currentColor;opacity:.9}
.mn-exit-seal .mn-glyph{font-size:14px}.mn-exit-seal:disabled .mn-glyph{display:none}
body[data-game-appearance=anime] .mn-shell .mn-tile button.mn-exit-seal{background:#842334;color:#fff;border-color:white;border-radius:0;box-shadow:1px 2px #151515}
body[data-game-appearance=anime] .mn-shell .mn-tile button.mn-exit-seal:disabled{background:#282828}
.mn-shell .mn-dock :is(summary,button.mn-view-button):active,.mn-shell .mn-kit>summary:active{transform:translateY(1px)}
@media(hover:hover){.mn-shell :is(summary,button.mn-view-button,button.mn-end:enabled,button.mn-door:enabled):hover{outline:2px solid #ce862a;outline-offset:1px}}
.mn-shell .mn-outcome{margin:0 0 5px;background:#33281e;border-color:#edbf73;color:#fff1cf;font:700 14px/1.45 var(--serif);overflow-wrap:anywhere}
/* A settled table is read-only. Keep the board and the discovery cards, without commands. */
#gmain[inert] .mn-shell :is(.mn-mast,.mn-inspect,.mn-door,.mn-exit-seal,.mn-finding-head button){display:none}
body[data-game-appearance=anime] .mn-shell .mn-outcome{color:#fff;border-left:5px solid #ad3143;border-radius:0;background:#181818}
body[data-game-appearance=anime] .mn-shell .mn-enter{background:#fff;color:#111;border-color:#111;box-shadow:1px 2px #111}
body[data-game-appearance=anime] .mn-shell .mn-dock :is(summary,button.mn-view-button){background:#fff;color:#141414;border-color:#222;border-radius:0;box-shadow:1px 2px #141414}
body[data-game-appearance=anime] .mn-shell .mn-dock details[open]>summary{background:#222;color:#fff}
@media(max-width:560px){
 .mn-shell .mn-turn{max-width:108px}
 .mn-shell .mn-mast:has(.mn-kit[open]):before{height:78px}
 .mn-shell .mn-dock .mn-caption{font-size:10px}
 .mn-shell .mn-dock summary,.mn-shell .mn-dock button.mn-view-button{min-width:34px}
 .mn-shell .mn-counter{font-size:11px}
}
"""
