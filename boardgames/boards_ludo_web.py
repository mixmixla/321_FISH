"""Two local SVG flight boards. The same server snapshot drives both."""
WEB_JS = r"""
const BoardsLudo=(()=>{
 const colors=['#bb3545','#245db2','#138166','#b67910'],NS='http://www.w3.org/2000/svg';
 const node=(tag,cls,value)=>{const e=document.createElement(tag);e.className=cls;if(value!=null)e.textContent=value;return e};
 const svg=(tag,attrs={})=>{const e=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));return e};
 const add=(parent,tag,attrs,value)=>{const e=svg(tag,attrs);if(value!=null)e.textContent=value;parent.appendChild(e);return e};
 // Ten equal stages per quadrant. The inset gate is a finish marker, never a 41st step.
 const quadrant=[[282,282],[309,215],[339,151],[375,92],[433,58],[500,50],[567,58],[625,92],[661,151],[691,215]];
 function ring(i,w=1000,h=1000){
   i=(i%40+40)%40;
   let [x,y]=quadrant[i%10];
   for(let k=0;k<Math.floor(i/10);k++)[x,y]=[1000-y,x];
   return [x*w/1000,y*h/1000];
 }
 const corner=(pi,x,y)=>[pi===1||pi===2?1000-x:x,pi>=2?1000-y:y];
 const parking=(pi,idx)=>corner(pi,78+114*(idx%2),110+110*Math.floor(idx/2));
 const gate=pi=>corner(pi,361,361);
 const can=s=>{const r=(state.gst||{}).room||{};return s.turn_uid===state.uid&&s.winner_uid==null&&!(s.common||{}).ended&&(s.players||[]).includes(state.uid)&&(r.players||s.players||[]).includes(state.uid)&&!(r.spectators||[]).includes(state.uid)&&(!r.status||r.status==='playing')};
 const moves=s=>{if(!can(s)||s.dice==null)return [];const start=(s.starts||{})[state.uid]||0;return ((s.positions||{})[state.uid]||[]).flatMap((v,i)=>(v===-1&&s.dice===6)||(Number.isInteger(v)&&v>=0&&((v-start+40)%40)+s.dice<=40)?[i]:[])};
 function paint(box,s){
  const uid=state.uid,token=state.token,room=(state.gst||{}).room,roomId=state.groom,round=(room||{}).round,players=s.players||[],positions=s.positions||{},legal=moves(s);
  const current=()=>state.uid===uid&&state.token===token&&state.groom===roomId&&(state.gst||{}).room===room&&room.room_id===roomId&&room.round===round&&(state.gst||{}).state===s&&can(s)&&root.isConnected&&box.isConnected;
  const send=a=>{if(current()&&!(a.op==='roll'&&s.dice!=null)&&!(a.op==='move'&&!moves(s).includes(a.idx)))gameAPI('action',{room_id:roomId,action:a})};
  const anime=gameAppearance()==='anime',seat=players.indexOf(uid);
  const root=node('section','ld-root'+(anime?' ld-comic':''));
  box.appendChild(root);root.tabIndex=0;
  root.setAttribute('aria-label','飞行棋，R 掷骰，1 到 4 选机');
  const stage=node('div','ld-stage'),board=svg('svg',{viewBox:'0 0 1000 1000',role:'group','aria-label':'四机场与40步顺时针航线'});
  root.appendChild(stage);stage.appendChild(board);
  if(anime){
    add(board,'image',{href:'/game-art/ludo-cloud-airports.webp',width:1000,height:1000,preserveAspectRatio:'none'});
    for(let k=0;k<12;k++){
      const [x,y]=ring(2+10*(k%4)+Math.floor(k/4)*3);
      add(board,'path',{d:'M0 -23L6 -6L20 0L6 6L0 23L-6 6L-20 0L-6 -6Z',
        transform:'translate('+(500+(x-500)*.76)+' '+(500+(y-500)*.76)+')',fill:'#fffad1'});
    }
  }else{
    for(let i=0;i<20;i++)add(board,'path',{d:'M0 '+50*i+'h1000M'+50*i+' 0v1000',stroke:'#bad3ce','stroke-width':1.5});
    for(const r of [185,265,350])add(board,'circle',{cx:500,cy:500,r,fill:'none',stroke:'#8fb6b3','stroke-width':2,'stroke-dasharray':'8 9'});
    add(board,'path',{d:'M500 173L542 455L827 500L542 545L500 827L458 545L173 500L458 455Z',fill:'#bbd8d2',stroke:'#8fb6b3','stroke-width':3});
  }
  const line=(parent,points,color,width,dash)=>{
    const e=add(parent,'polyline',{points:points.map(p=>p.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':width,
      'stroke-linecap':'round','stroke-linejoin':'round','pointer-events':'none'});
    if(dash)e.setAttribute('stroke-dasharray',dash);
  };
  const route=Array.from({length:41},(_,i)=>ring(i));
  line(board,route,anime?'#2b305a':'#628887',anime?54:49);
  line(board,route,anime?'#ffcf64':'#f9f3da',40);
  for(let i=0;i<40;i++){
    const [x,y]=ring(i),[nx,ny]=ring(i+1),port=i%10===0,col=colors[Math.floor(i/10)];
    const g=add(board,'g',{'data-stall':i,transform:'translate('+x+' '+y+')'});
    add(g,'title',{},'航线第'+(i+1)+'站');
    const r=port?34:22;
    if(anime&&!port)add(g,'path',{d:'M0 -28L28 0L0 28L-28 0Z',fill:i%5?'#fffde9':col,stroke:'#29234a','stroke-width':5});
    else add(g,'circle',{r,fill:i%5?'#fffef5':col,stroke:anime?'#29234a':col,'stroke-width':5});
    if(i%5===0)add(g,'path',{d:'M-6 -12L7 0L-6 12',transform:'rotate('+(Math.atan2(ny-y,nx-x)*180/Math.PI)+')',
      stroke:'#fff',fill:'none','stroke-width':7,'stroke-linecap':'round'});
  }
  const paths=add(board,'g',{'pointer-events':'none'});
  players.forEach((u,pi)=>{
    const [x,y]=corner(pi,135,165),col=colors[pi],active=u===s.turn_uid||u===s.winner_uid;
    const dock=add(board,'g',{transform:'translate('+x+' '+y+')'});
    if(!anime)add(dock,'rect',{x:-122,y:-113,width:244,height:226,rx:22,fill:'#fff9e6',stroke:col,'stroke-width':5});
    for(let idx=0;idx<4;idx++){
      const [px,py]=parking(pi,idx);
      add(board,'circle',{cx:px,cy:py,r:47,fill:anime?'#fff2d9bc':'#f4eed6',stroke:col,'stroke-width':3,'stroke-dasharray':'7 6'});
    }
    const name=add(dock,'g',{transform:'translate(0 '+(pi<2?-135:135)+')'});
    add(name,'rect',{x:-107,y:-22,width:214,height:44,rx:anime?2:20,fill:col,stroke:active?'#ffcc37':'#fffceb','stroke-width':active?8:3});
    add(name,'text',{y:12,'text-anchor':'middle',fill:'white','font-size':34,'font-weight':800},u===uid?'你':Array.from(gnick(u)).slice(0,5).join(''));
    const [gx,gy]=gate(pi),finish=add(board,'g',{transform:'translate('+gx+' '+gy+')'});
    const count=positions[u].filter(v=>v==='FIN').length;
    add(finish,'circle',{r:43,fill:count?col:'#fffcf2',stroke:col,'stroke-width':6});
    add(finish,'path',{d:'M-19 23V-22H19V4H-19M-7 -22v26M7 -22v26M-19 -9H19',stroke:count?'white':col,'stroke-width':4,fill:'none'});
    add(finish,'path',{d:'M-19 -22h12v13h-12ZM7 -22h12v13H7ZM-7 -9H7V4H-7Z',fill:count?'white':col});
    if(count){
      add(finish,'circle',{cx:28,cy:25,r:23,fill:'#ffed99',stroke:col,'stroke-width':3});
      add(finish,'text',{x:28,y:37,'text-anchor':'middle','font-size':34,'font-weight':900,fill:'#28334a'},count);
    }
  });
  function aircraft(g,pi,idx){
    const d=anime?'M0 -47L11 -16L28 -5L33 -20L42 19L17 13L14 28L23 40L0 34L-23 40L-14 28L-17 13L-42 19L-33 -20L-28 -5L-11 -16Z'
      :'M0 -45Q9 -44 9 -16L41 5V15L9 6L7 25L18 35V40L0 36L-18 40V35L-7 25L-9 6L-41 15V5L-9 -16Q-9 -44 0 -45Z';
    add(g,'path',{d,transform:'translate(2 5)',fill:'#203343',stroke:'#203343','stroke-width':5,opacity:.5});
    add(g,'path',{d,fill:colors[pi],stroke:anime?'#2e2246':'#fff','stroke-linejoin':'round','stroke-width':4});
    if(anime)add(g,'path',{d:'M-33 -5L-28 23M33 -5L28 23M-19 3L0 -13L19 3',fill:'none',stroke:'#ffdf5b','stroke-width':6});
    add(g,'path',{d:'M-5 -19Q0 -33 5 -19L6 -10H-6Z',fill:'#25435b',stroke:'#e1ffff','stroke-width':2});
    add(g,'circle',{cy:9,r:16,fill:'#fffce4',stroke:colors[pi],'stroke-width':2});
    add(g,'text',{y:20,'text-anchor':'middle','font-size':30,'font-weight':900,fill:'#222c3b'},idx+1);
  }
  const tray=node('div','ld-tray'),byIndex=new Map(),groups=new Map(),planes=[];
  const progress=(v,pi)=>(v-s.starts[players[pi]]+40)%40;
  function preview(i){
    if(!legal.includes(i))return;
    paths.replaceChildren();
    const v=positions[uid][i],fin=v!==-1&&progress(v,seat)+s.dice===40;
    const points=v===-1?[parking(seat,i),ring(s.starts[uid])]:Array.from({length:s.dice+1},(_,j)=>ring(v+j));
    if(fin)points.push(gate(seat));
    line(paths,points,'#51363b',15);
    line(paths,points,'#ffe439',9,'12 11');
    const [cx,cy]=points.at(-1);
    add(paths,'circle',{cx,cy,r:47,fill:'none',stroke:'#623f24','stroke-width':11});
    add(paths,'circle',{cx,cy,r:47,fill:'none',stroke:'#ffe345','stroke-width':7});
    for(const [idx,g] of byIndex)g.classList.toggle('ld-preview',idx===i);
  }
  function wire(e,idx){
    e.onfocus=e.onpointerenter=()=>preview(idx);
    e.onclick=()=>{if(e.isConnected)send({op:'move',idx})};
  }
  players.forEach((u,pi)=>positions[u].forEach((v,idx)=>{
    const enabled=u===uid&&legal.includes(idx);
    const label=gnick(u)+' '+(idx+1)+'号飞机，'+(v===-1?'机棚':v==='FIN'?'已到达':'已飞'+progress(v,pi)+'步');
    if(u===uid){
      const b=node('button','ld-choice');b.disabled=!enabled;b.dataset.idx=idx;
      b.setAttribute('aria-label',label);b.title=label;
      const icon=svg('svg',{viewBox:'-55 -55 110 110','aria-hidden':true});
      aircraft(icon,pi,idx);
      const meter=node('span','ld-meter',v===-1?'':v==='FIN'?'✓':progress(v,pi)+'/40');
      if(v===-1)meter.classList.add('ld-parked');
      b.append(icon,meter);tray.appendChild(b);
      if(enabled)wire(b,idx);
    }
    if(v==='FIN')return;
    const token={u,pi,idx,v,label,enabled};
    if(v===-1)planes.push({...token,at:parking(pi,idx)});
    else{
      if(!groups.has(v))groups.set(v,[]);
      groups.get(v).push(token);
    }
  }));
  for(const [v,stack] of groups){
    const [x,y]=ring(v),cols=Math.ceil(Math.sqrt(stack.length)),rows=Math.ceil(stack.length/cols);
    stack.forEach((p,j)=>planes.push({...p,at:[x+(j%cols-(cols-1)/2)*44,y+(Math.floor(j/cols)-(rows-1)/2)*44],stack:stack.length>1}));
  }
  // Draw playable pieces above adjacent aircraft. The four physical controls keep stacked IDs accessible.
  planes.sort((a,b)=>Number(a.enabled)-Number(b.enabled)).forEach(({u,pi,idx,v,enabled,label,at:[x,y],stack})=>{
    const g=add(board,'g',{transform:'translate('+x+' '+y+') scale('+(v===-1 ? 1 : stack ? .57 : .81)+')',
      class:'ld-plane'+(enabled?' ld-legal':''),'data-uid':u,'data-plane':idx,role:'button',
      tabindex:enabled?0:-1,'aria-disabled':String(!enabled),'aria-label':label});
    g.disabled=!enabled;
    add(g,'circle',{r:49,fill:enabled?'#ffdf56':'transparent',stroke:enabled?'#533644':'none','stroke-width':4});
    aircraft(g,pi,idx);
    if(enabled){
      byIndex.set(idx,g);
      wire(g,idx);
      g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();if(!e.repeat)g.onclick()}};
    }
  });
  const lm=s.last_move;
  if(legal.length)preview(legal[0]);
  else if(lm){
    const pi=players.indexOf(lm.uid);
    if(pi>=0){
      const points=lm.takeoff?[parking(pi,lm.idx),ring(lm.stall)]:Array.from({length:lm.steps+1},(_,i)=>ring(lm.from_stall+i));
      if(lm.fin)points.push(gate(pi));
      line(paths,points,colors[pi],10,'11 10');
    }
  }
  const hub=node('div','ld-hub');
  stage.appendChild(hub);
  const currentSeat=players.indexOf(s.winner_uid??s.turn_uid);
  if(currentSeat>=0){
    hub.style.setProperty('--ld-owner',colors[currentSeat]);
    if(anime){
      const avatar=node('span','ld-avatar');
      avatar.style.backgroundImage="url('/game-art/ludo-aviators.webp')";
      avatar.style.backgroundPosition=(currentSeat%2*100)+'% '+(Math.floor(currentSeat/2)*100)+'%';
      hub.appendChild(avatar);
    }
  }
  const die=node('button','ld-die');die.dataset.roll='true';die.disabled=!can(s)||s.dice!=null;die.setAttribute('aria-label','掷骰');
  const face=svg('svg',{viewBox:'0 0 64 64',class:'ld-pips','aria-hidden':true});face.appendChild(svg('rect',{x:2,y:2,width:60,height:60,rx:10,fill:anime?'#37264c':'#fffdf2',stroke:anime?'#ffdf68':'#345775','stroke-width':3}));const value=s.dice==null?s.last_roll:s.dice;
  const pips={1:[[32,32]],2:[[18,18],[46,46]],3:[[18,18],[32,32],[46,46]],4:[[18,18],[46,18],[18,46],[46,46]],5:[[18,18],[46,18],[32,32],[18,46],[46,46]],6:[[18,16],[46,16],[18,32],[46,32],[18,48],[46,48]]};
  if(value)(pips[value]||[]).forEach(([cx,cy])=>face.appendChild(svg('circle',{cx,cy,r:5,fill:anime?'#ffec9d':'#25465b'})));else{const t=svg('text',{x:32,y:44,'text-anchor':'middle','font-size':34,fill:anime?'#ffec9d':'#345775'});t.textContent='?';face.appendChild(t)}
  die.appendChild(face);die.onclick=()=>{if(die.isConnected)send({op:'roll'})};hub.appendChild(die);
  if(value)die.setAttribute('aria-label',(die.disabled?'骰子':'掷骰，上次')+value+'点');
  let status=seat<0?'观战':'等待中';
  if(s.winner_uid!=null)status='全部到达';
  else if(can(s)){
    const parked=positions[uid].every(v=>v===-1||v==='FIN');
    status=legal.length?(parked?'选机起飞':'选飞机'):(parked?'掷 6 起飞':'掷骰');
  }
  stage.appendChild(node('div','ld-turn',status));
  if(seat>=0){
    const skip=node('button','ld-skip');
    const arrow=add(skip,'svg',{viewBox:'0 0 32 32',width:25,height:25,'aria-hidden':true});
    add(arrow,'path',{d:'M6 8V15Q6 21 12 21H25M18 13L26 21L18 29',stroke:'currentColor','stroke-width':3,fill:'none','stroke-linejoin':'round'});
    skip.title='结束回合';skip.setAttribute('aria-label','结束回合');skip.disabled=!can(s);
    skip.onclick=()=>{if(skip.isConnected)send({op:'skip'})};tray.appendChild(skip);root.appendChild(tray);
  }
  const help=node('details','ld-help');
  help.append(node('summary','','飞行规则'),node('div','','掷出 6 可起飞或前进，走完再掷。落在对手同格会撞回一架。绕行正好 40 步进入方格旗，四架到达获胜。R 掷骰，1–4 选机，↪ 结束回合。'));
  root.appendChild(help);
  root.onkeydown=e=>{if(e.repeat||e.ctrlKey||e.metaKey||e.altKey)return;if(e.key.toLowerCase()==='r'){e.preventDefault();send({op:'roll'})}else if(/^[1-4]$/.test(e.key)){e.preventDefault();send({op:'move',idx:Number(e.key)-1})}};
 }
 return {paint,ring,moves};
})();
Object.assign(GRENDER,{ludo:BoardsLudo.paint});
"""
WEB_CSS = r"""
#gmain:has(.ld-root){max-height:calc(90dvh - 106px)}
#gmain:has(.ld-root)~#glog,#gmain[inert] .ld-root+.gsec{display:none!important}
.ld-root{width:min(100%,620px,max(300px,calc(89dvh - 244px)));margin:auto;color:#21475b;container-type:inline-size}
.ld-stage{position:relative;line-height:0;background:#dbebe4;border-radius:12px;overflow:hidden;box-shadow:inset 0 0 0 2px #719996,0 3px 0 #466666}
.ld-stage>svg{width:100%;display:block;aspect-ratio:1;touch-action:manipulation}
.ld-stage text{font-family:system-ui,sans-serif;pointer-events:none}
.ld-plane.ld-legal{cursor:pointer}
.ld-plane:focus-visible,.ld-plane.ld-preview{outline:none;filter:drop-shadow(0 0 7px #fff) drop-shadow(0 0 8px #dc7a1f)}
.ld-hub,.ld-turn{position:absolute;left:50%;top:49%;transform:translate(-50%,-50%);display:flex;align-items:center;justify-content:center}
.ld-turn{top:61%;font:bold clamp(11px,3.2cqw,16px)/1.2 system-ui;color:#193e49}
#gmain .ld-root button.ld-die{padding:0;display:grid;place-items:center;width:clamp(44px,15cqw,80px);aspect-ratio:1;background:none;border:none;box-shadow:0 4px 0 #385467;cursor:pointer;border-radius:19%;opacity:1;transform:none}
#gmain .ld-root button.ld-die:enabled{box-shadow:0 4px 0 #385467,0 0 0 4px #ffce48,0 0 0 6px var(--ld-owner)}
#gmain .ld-root button.ld-die:disabled{cursor:default}
.ld-pips{width:100%;height:100%}
.ld-tray{display:grid;grid-template-columns:repeat(4,minmax(0,1fr)) 44px;gap:6px;padding:9px 0 4px}
#gmain .ld-root .ld-tray button{display:flex;align-items:center;justify-content:center;gap:2px;height:48px;min-width:0;cursor:pointer;padding:0;border:1px solid #789794;border-radius:9px;background:#f5f8ef;color:#264855;box-shadow:0 2px 0 #64827b;opacity:1;transform:none;touch-action:manipulation}
#gmain .ld-root .ld-tray button:disabled{cursor:default;background:#dde7e5}
#gmain .ld-root .ld-tray .ld-choice:enabled{background:#ffec9d;border:2px solid #995816}
#gmain .ld-root .ld-tray .ld-skip{font-size:23px}
.ld-choice svg{width:min(58%,44px);height:44px;flex:none}
.ld-meter{font:bold 12px/1.15 system-ui}
.ld-parked{width:15px;height:11px;border:2px solid currentColor;border-top:0;position:relative;margin-top:5px}
.ld-parked:before{content:"";position:absolute;width:10px;height:10px;border:solid currentColor;border-width:2px 0 0 2px;transform:rotate(45deg);top:-5px;left:0}
.ld-help{font:12px/1.5 system-ui;color:var(--txt)}
.ld-help summary{width:fit-content;margin:4px auto 0;cursor:pointer}
.ld-root:focus-visible,.ld-root button:focus-visible{outline:3px solid #1352ad;outline-offset:-2px}
.ld-comic .ld-stage{border-radius:7px;background:#9ce2f5;box-shadow:0 0 0 2px #352549,0 3px 0 #352549}
.ld-comic .ld-avatar{width:17cqw;aspect-ratio:1;border:3px solid var(--ld-owner);background-size:200% 200%;border-radius:50%;box-shadow:0 0 0 2px #fff5cd}
.ld-comic .ld-hub{gap:2cqw}
.ld-comic .ld-turn{background:#32264a;color:#fff0ac;padding:2px 8px;transform:translate(-50%,-50%) skew(-9deg)}
#gmain .ld-comic .ld-tray button{background:#fff7db;border:2px solid #352749;border-radius:12px 3px;box-shadow:0 3px 0 #352749}
#gmain .ld-comic .ld-tray button:disabled{background:#e6e4f0}
#gmain .ld-comic .ld-tray .ld-choice:enabled{background:repeating-conic-gradient(from 0deg at 32% 50%,#fff19e 0 12deg,#ffcc61 12deg 24deg);border:2px solid #352749}
@container (max-width:390px){
 .ld-meter{font-size:10px}
 .ld-choice svg{width:min(53%,34px)}
 .ld-tray{gap:4px}
}
"""
