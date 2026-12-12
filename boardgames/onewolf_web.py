"""Standalone lobby renderer for 一夜狼人."""
from boardgames.registry import GamePackage, register

register(GamePackage(name="onewolf", label="一夜狼人", rules="games_pkg.onewolf:OneNightWolfGame",
                     web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS"))

WEB_JS = r"""
(()=>{
 const views=new WeakMap();
 function el(parent,kind,tag='div',label){
   const node=document.createElement(tag);
   node.className='ow-'+kind;
   if(label!=null)node.textContent=label;
   parent.appendChild(node);
   return node;
 }
 function btn(parent,kind,label,fn){
   const b=el(parent,kind,'button',label);
   b.type='button';
   b.onclick=()=>{if(b.isConnected)fn()};
   return b;
 }
 // This helper accepts only the local artwork below. Player text uses textContent.
 function svg(parent,view,source){
   parent.insertAdjacentHTML('beforeend','<svg viewBox="'+view+'" aria-hidden="true" focusable="false">'+source+'</svg>');
 }
 const seal='<path d="M7 25L3 40L11 36L16 41L20 27L26 41L31 36L39 40L34 25" fill="#922e39"/><circle cx="21" cy="17" r="16" fill="#ba4643" stroke="#ffce77" stroke-width="2"/><path d="M16 16V12a5 5 0 0 1 10 0v4M13 15H29V25H13Z" stroke="#fff0bd" stroke-width="2.7" fill="none"/>';
 const lock='<path d="M7 11V7a5 5 0 0 1 10 0v4M4 10h16v11H4ZM12 14v4" fill="none" stroke="currentColor" stroke-width="2"/>';
 const chat='<path d="M3 4h18v13H10l-6 4 1-4H3ZM7 9h10M7 13h6" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>';
 function stamped(parent){
   const mark=el(parent,'seal','span');
   mark.setAttribute('aria-label','已提交');
   svg(mark,'0 0 42 42',seal);
 }
 function paint(box,s){
   const room=state.gst.room,id=state.groom,uid=state.uid,token=state.token,round=room.round;
   const pv=state.gpriv,phase=s.phase,anime=gameAppearance()==='anime';
   // Engine events may contain secret choices. Render only structured public fields.
   box.parentElement?.querySelector('#glog')?.replaceChildren();
   if(room.game!=='onewolf'||s.game!==room.game||room.room_id!==id)return;
   const ended=room.status==='ended'||phase==='result';
   const seated=!ended&&room.status==='playing'&&s.players.includes(uid)&&
     room.players.includes(uid)&&!room.spectators?.includes(uid);
   const mine=seated&&pv&&Number.isInteger(pv.role)&&names[pv.role]===pv.name&&names.includes(pv.origin);
   let view=views.get(box);
   if(!view||view.id!==id||view.uid!==uid||view.round!==round||view.token!==token){
     view={id,uid,round,token,open:false};views.set(box,view);
   }
   if(!mine||view.phase!==phase)view.open=false;
   view.phase=phase;
   const root=el(box,'table','section');
   root.dataset.phase=phase;
   if(anime)root.classList.add('ow-anime');
   const live=()=>root.isConnected&&state.groom===id&&state.uid===uid&&state.token===token&&
     state.gst?.room===room&&room.round===round&&state.gst.state===s&&state.gpriv===pv;
   function send(action){
     if(!mine||!live()||room.status!=='playing'||view.busy||!room.players.includes(uid)||
        room.spectators?.includes(uid))return;
     const pending={};view.busy=pending;
     const es=state.es;
     function done(error){
       clearTimeout(timer);
       es?.removeEventListener('message',receive);
       if(view.busy!==pending)return;
       view.busy=null;
       if(error&&live())showStatus(error);
     }
     function receive(ev){
       const f=JSON.parse(ev.data);
       if(f.t==='game_state'&&f.room_id===id)done();
       else if(f.t==='error'&&f.code==='game')done(f.text);
     }
     const timer=setTimeout(()=>done('未收到回执'),8000);
     es?.addEventListener('message',receive);
     gameAPI('action',{room_id:id,action}).then(r=>{
       if(!r?.ok)done(r?.error||'提交失败');
     },()=>done('连接中断'));
   }
   function redraw(){
     if(live())renderGamePanel();
   }
   const head=el(root,'head');
   el(head,'phase','strong',phases[phase]||'结算');
   const counter=el(head,'count','span');
   if(!ended){
     const back=btn(head,'chat','回聊天',()=>{if(live()){hideGamePanel();closeSide()}});
     back.title='回到聊天，保留房间席位。可从大厅再次进入';
     svg(back,'0 0 24 24',chat);
   }
   const stage=el(root,'stage');
   const seats=el(root,'seats');
   seats.style.setProperty('--cols',s.players.length<=4?s.players.length:5);
   root.classList.toggle('ow-many',s.players.length>6);
   const prompt=el(root,'prompt');
   prompt.setAttribute('role','status');
   function seat(u,i,action){
     const tile=action?btn(seats,'seat',null,action):el(seats,'seat');
     tile.dataset.uid=u;
     const name=gnick(u);
     tile.title=(i+1)+'号 · '+name;
     if(action)tile.setAttribute('aria-pressed','false');
     el(tile,'number','span',(i+1).toString().padStart(2,'0'));
     const picture=el(tile,'picture');
     const caption=el(tile,'name','span',name);
     if(u===uid){
       tile.classList.add('ow-self');
       el(caption,'me','small','我');
     }
     return [tile,picture];
   }
   function privateCard(){
     if(!mine)return;
     const dock=el(root,'dock');
     const open=btn(dock,'private',view.open?'收起私牌':'查看我的身份',()=>{
       if(live()){view.open=!view.open;redraw()}
     });
     open.setAttribute('aria-expanded',String(view.open));
     svg(open,'0 0 24 24',lock);
     if(!view.open)return;
     const info=el(dock,'info');
     const role=el(info,'role','strong');
     role.innerHTML=roleIcon('onewolf',pv);
     role.append(document.createTextNode(pv.name));
     el(info,'rule','span',rules[pv.role]);
     return info;
   }
   const night=phase==='night',vote=phase==='vote',result=phase==='result';
   const peek=night&&mine&&view.open&&pv.can_act===true&&pv.role===2&&!pv.acted;
   const swap=night&&mine&&view.open&&pv.can_act===true&&pv.role===3&&!pv.acted;
   const cast=vote&&mine&&!s.voted.includes(uid);
   counter.textContent=result?(s.winner?'好人获胜':'狼人获胜'):vote?s.voted.length+' / '+s.players.length+' 已投':s.players.length+' 人';
   let target=null,pair=[];
   const chosen=el(prompt,'status','span');
   const enabled=peek||swap||cast;
   const submit=enabled&&btn(prompt,'commit',null,()=>{
     if(target!=null){
       if(cast)send({op:'vote',target});
       if(peek)send({op:'peek',look_one:target});
       if(swap)send({op:'swap',rob:target});
     }else if(peek&&pair.length===2)send({op:'peek',look_center:pair});
   });
   if(submit){
     const label=peek?'查看':swap?'交换':'投票';
     submit.title=label;
     submit.setAttribute('aria-label',label);
     svg(submit,'0 0 64 48',peek?inspectCard:swap?exchange:ballot);
   }
   function update(){
     seats.querySelectorAll('button').forEach(t=>t.setAttribute('aria-pressed',String(+t.dataset.uid===target)));
     stage.querySelectorAll('button').forEach(t=>t.setAttribute('aria-pressed',String(pair.includes(+t.dataset.card))));
     if(submit)submit.disabled=target==null&&pair.length!==2;
     if(target!=null)chosen.textContent=gnick(target);
     else if(peek)chosen.textContent=pair.length?'中央牌 '+pair.map(i=>i+1).join('、')+' / 选两张':'选一名玩家或两张中央牌';
     else if(swap)chosen.textContent='选一人交换身份';
     else if(cast)chosen.textContent='讨论后选一人';
     else if(result)chosen.textContent=s.dead.length?'出局 · '+s.dead.map(gnick).join('、'):'无人被处决';
     else if(!seated)chosen.textContent='观战';
     else if(vote)chosen.textContent='已封票 · 等待揭晓';
     else if(!mine)chosen.textContent='正在发牌';
     else chosen.textContent=!view.open?'夜幕降临 · 请查阅私牌':pv.acted?'行动已完成':'静候天亮';
   }
   scene(stage,anime,night);
   const spread=el(stage,'spread');
   if(night){
     for(let i=0;i<3;i++){
       const card=peek?btn(spread,'back',null,()=>{
         target=null;
         if(pair.includes(i))pair=pair.filter(v=>v!==i);
         else if(pair.length<2)pair.push(i);
         update();
       }):el(spread,'back');
       card.dataset.card=i;
       card.setAttribute('aria-label','中央牌 '+(i+1));
       svg(card,'0 0 56 76',back(anime));
       el(card,'index','span',i+1);
     }
   }else{
     svg(spread,'0 0 150 92',result?
       '<path d="M75 5V79M16 26L75 15L134 26M20 27L4 62H37L20 27M130 27L113 62H146L130 27M43 84H107" stroke="#593750" stroke-width="6" fill="none"/><circle cx="75" cy="16" r="10" fill="#ffda70" stroke="#593750" stroke-width="4"/>':
       '<path d="M30 52L42 34H107L120 52V88H30Z" fill="#6f3d35" stroke="#f3cc79" stroke-width="3"/><path d="M30 52H120M47 43H102" stroke="#ffdb8f" stroke-width="4"/><path d="M52 4L102 10L97 42H48Z" fill="#fff2cf" stroke="#5b3d3a" stroke-width="3"/><path d="M63 20L72 30L86 15" stroke="#ae4441" stroke-width="6" fill="none"/><circle cx="75" cy="67" r="12" fill="#cb483c" stroke="#ffc870" stroke-width="3"/>');
   }
   const palette=anime?['#8cece9','#ff97be','#ffc478','#aaa2ff','#ff9696']:['#91b8ba','#e5ac6e','#c2d3ac','#d98d78','#b8a3cf'];
   s.players.forEach((u,i)=>{
     const [tile,picture]=seat(u,i,enabled&&u!==uid?()=>{
       target=u===target?null:u;pair=[];update();
     }:null);
     if(result){
       const name=s.reveal?.[u]||'未知';
       const role=names.indexOf(name);
       if(anime&&role>=0)svg(picture,'0 0 80 64',badge(role));
       else picture.innerHTML=roleIcon('onewolf',{role});
       el(picture,'reveal','b',name);
       if(s.dead.includes(u))el(tile,'out','span','出局');
     }else{
       svg(picture,'0 0 100 84',mask(anime,palette[i%palette.length]));
       if(vote&&s.voted.includes(u))stamped(tile);
     }
   });
   const info=privateCard();
   if(info){
     const tell=t=>el(info,'clue','span',t);
     if(pv.origin!==pv.name)tell('初始 · '+pv.origin);
     if(pv.origin==='狼人'&&pv.teammates)tell('原狼队友 · '+(pv.teammates.map(gnick).join('、')||'无'));
     if(pv.seer_view)tell('查验 · '+gnick(pv.seer_view.uid)+' 是'+pv.seer_view.name);
     const c=pv.seer_center;
     if(c)tell('中央牌 · '+(c.a+1)+' '+c.role_a+' / '+(c.b+1)+' '+c.role_b);
     if(pv.robbed_role)tell('换到 · '+pv.robbed_role);
   }
   update();
 }
 const names=['村民','狼人','预言家','强盗','失眠者'];
 const rules=['讨论后找出狼人。','狼人存活即可获胜。','查看一人或两张中央牌。','轮到你时与一人换牌。','天亮查看自己的最终身份。'];
 const phases={night:'夜晚',vote:'白天投票',result:'身份揭晓'};
 function mask(anime,color){
   return anime?
    '<path d="M17 42Q7 22 13 4Q30 6 39 20Q50 15 61 20Q70 6 87 4Q93 22 83 42Q95 66 50 81Q5 66 17 42Z" fill="#fff5e6" stroke="'+color+'" stroke-width="4"/>'+
    '<path d="M18 12L33 23L20 31ZM82 12L67 23L80 31ZM50 19L58 31L50 41L42 31Z" fill="'+color+'"/>'+
    '<path d="M21 39Q32 40 41 51Q26 56 21 39M79 39Q68 40 59 51Q74 56 79 39M44 61Q50 56 56 61L50 66Z" fill="#44234f"/>'+
    '<path d="M23 57L33 56M27 63L36 60M77 57L67 56M73 63L64 60" stroke="#f46992" stroke-width="3"/>':
    '<path d="M8 4L36 19L50 14L64 19L92 4L85 37L93 56L76 55L50 81L24 55L7 56L15 37Z" fill="'+color+'" stroke="#ffe7b2" stroke-width="3"/>'+
    '<path d="M10 7L32 32L16 36ZM90 7L68 32L84 36ZM14 43L37 48L50 76L23 52L12 53ZM86 43L63 48L50 76L77 52L88 53Z" fill="#fff1cd"/>'+
    '<path d="M20 36L43 44L38 48L27 45ZM80 36L57 44L62 48L73 45ZM42 60H58L50 69Z" fill="#152a37"/><path d="M50 17L57 27L50 39L43 27Z" fill="#344052"/>';
 }
 const inspectCard='<g stroke="#332140" stroke-width="3">'+
   '<rect x="9" y="5" width="28" height="37" rx="4" fill="#fff9df" transform="rotate(-9 23 23)"/>'+
   '<circle cx="35" cy="20" r="14" fill="#a2efe9"/><path d="M45 31L56 42" stroke-linecap="round" stroke-width="7"/></g>'+
   '<path d="M25 20Q35 7 45 20Q35 33 25 20" fill="#332140"/><circle cx="35" cy="20" r="3.5" fill="#fff9df"/>';
 const exchange='<g stroke="#332140" stroke-width="3" stroke-linejoin="round">'+
   '<rect x="4" y="12" width="20" height="28" rx="3" fill="#fff9df"/><rect x="40" y="8" width="20" height="28" rx="3" fill="#84e3df"/>'+
   '<path d="M14 21L18 26L14 31L10 26Z" fill="#bf4772"/><circle cx="50" cy="22" r="4" fill="#474178"/>'+
   '<path d="M11 6H34L29 2M34 6L29 11M53 42H30L35 37M30 42L35 46" fill="none" stroke-linecap="round" stroke-width="4"/></g>';
 const ballot='<g stroke="#332140" stroke-width="3" stroke-linejoin="round">'+
   '<path d="M7 29L14 17H50L57 29V44H7Z" fill="#49acb2"/><path d="M7 29H57M15 24H49"/>'+
   '<path d="M22 24L19 8L42 3L46 24Z" fill="#fff9df"/><path d="M26 14L32 18L39 9" fill="none" stroke-width="4"/></g>'+
   '<path d="M24 36H40" stroke="#fff9df" stroke-width="4"/>';
 function badge(role){
   const gems=['#148074','#b52853','#6240ae','#433d7d','#2362a4'];
   const marks=[
     '<path d="M23 29L40 14L57 29H53V44H44V33H36V44H27V29Z"/>',
     '<path d="M21 12L34 20H46L59 12L55 34L40 47L25 34Z"/><path d="M26 25L37 29V34L29 31ZM54 25L43 29V34L51 31ZM36 37H44L40 42Z" fill="#671535"/>',
     '<path d="M20 29Q40 5 60 29Q40 53 20 29"/><circle cx="40" cy="29" r="10" fill="#6d45bc"/><path d="M40 20L43 27L49 29L43 31L40 38L37 31L31 29L37 27Z"/>',
     '<path d="M21 22Q40 27 59 22Q58 47 40 36Q22 47 21 22"/><path d="M26 27L37 30Q31 37 26 27M54 27L43 30Q49 37 54 27" fill="#331e60"/>',
     '<path d="M44 12A17 17 0 1 0 56 36A16 16 0 0 1 44 12M49 15L52 21L58 23L52 25L49 32L46 25L40 23L46 21Z"/>'
   ];
   return '<path d="M24 23L2 12Q4 31 14 32L8 34Q13 43 25 42L18 61L34 55L40 62L46 55L62 61L55 42Q67 43 72 34L66 32Q76 31 78 12L56 23" fill="#ffeef7" stroke="#fca9cc" stroke-width="3"/>'+
     '<path d="M40 2L64 13V33Q63 48 40 57Q17 48 16 33V13Z" fill="'+gems[role]+'" stroke="#ffdd86" stroke-width="4"/><g fill="#fff8de">'+marks[role]+'</g>';
 }
 function back(anime){
   if(anime)return '<path d="M11 2H45L54 11V65L45 74H11L2 65V11Z" fill="#33205d" stroke="#97f3ff" stroke-width="3"/>'+
     '<path d="M7 22V12L14 6H42L49 12V22M8 46V57L13 62H18M48 46V57L43 62H38" fill="none" stroke="#f5a0dc" stroke-width="2"/>'+
     '<path d="M7 13L22 22H34L49 13L45 31Q54 46 28 54Q2 46 11 31Z" fill="#fff5e7" stroke="#fa9bcb" stroke-width="2"/>'+
     '<path d="M12 21L18 25L13 29ZM44 21L38 25L43 29ZM25 44H31L28 47Z" fill="#f063ac"/>'+
     '<path d="M11 34L23 37Q18 43 11 34M45 34L33 37Q38 43 45 34" fill="#4d207a"/>'+
     '<path d="M28 9L31 17L38 19L31 22L28 31L25 22L18 19L25 17Z" fill="#78f8ff" stroke="#6056c0" stroke-width="1.5"/>';
   return '<rect x="2" y="2" width="52" height="72" rx="6" fill="#233643" stroke="#ffdf9d" stroke-width="3"/>'+
    '<path d="M28 7L49 33L28 59L7 33Z" fill="#b27643" stroke="#f9dc99" stroke-width="1.5"/>'+
    '<path d="M28 19A15 15 0 1 0 41 39A14 14 0 0 1 28 19M36 23L38 29L44 31L38 33L36 39L34 33L28 31L34 29Z" fill="#fff1bf"/>';
 }
 function scene(stage,anime,night){
   const hill=anime?'#632d78':'#183a42',front=anime?'#381f56':'#102631';
   let d='<circle cx="100" cy="57" r="47" fill="#ffe8ad" opacity=".18"/><circle cx="100" cy="57" r="36" fill="#fff0bd"/>';
   if(anime&&night)d+='<circle cx="117" cy="42" r="33" fill="#724393"/>';
   for(let i=0;i<32;i++){
     const x=(i*153)%641,y=5+(i*i*11+i*17)%74;
     d+='<path d="M'+x+' '+y+'l2 4 4 2-4 1-2 5-2-5-4-1 4-2Z" fill="#fff5ce" opacity=".65"/>';
   }
   d+='<path d="M0 73L68 90L165 38L231 89L287 59L410 85L538 27L640 67V188H0Z" fill="'+hill+'" opacity=".5"/>'+
     '<path d="M0 118Q163 76 320 126Q473 74 640 67V190H0Z" fill="'+hill+'"/>';
   for(const [x,y,k] of [[76,91,.8],[143,71,1],[493,64,1.1],[540,84,.75]]){
     d+='<g transform="translate('+x+' '+y+') scale('+k+')"><path d="M0 58V24L28 0L58 24V58Z" fill="'+front+'"/><path d="M-6 25L28 -5L63 25" stroke="#d99a76" stroke-width="6" fill="none"/><path d="M10 30H21V43H10ZM34 26H43V53H34ZM24 12H32V20H24Z" fill="#ffd677"/></g>';
   }
   for(let i=0;i<18;i++){
     const x=i<9?i*26:640-(i-9)*26;
     d+='<path transform="translate('+x+' 182) scale('+(i%9===0?1.6:.35+(i%4)*.16)+')" d="M0 -110L-24 -65H-13L-31 -37H-20L-39 0H39L20 -37H31L13 -65H24Z" fill="'+front+'"/>';
   }
   svg(stage,'0 0 640 182',d);
 }
 GRENDER.onewolf=paint;
})();
"""

WEB_CSS = r"""
#gmain:has(.ow-table){max-height:calc(90dvh - 96px);min-height:0}
#gmain:has(.ow-table)~#glog{display:none}
@media(max-width:540px){#gpanel .card:has(.ow-table){padding-inline:8px}}
.ow-table{container-type:inline-size;position:relative;isolation:isolate;font:600 14px/1.45 system-ui,sans-serif;
  border-radius:16px;overflow:hidden;color:var(--cream);background:var(--felt);max-width:748px;margin:auto}
.ow-table *{box-sizing:border-box}
#gmain .ow-table button{display:flex;align-items:center;justify-content:center;gap:6px;border:0;box-shadow:none;
  font:inherit;line-height:1.2;background:none;color:inherit;border-radius:10px;cursor:pointer;min-height:44px;
  padding:5px 10px;touch-action:manipulation;transform:none;transition:none;margin:0;-webkit-tap-highlight-color:transparent}
#gmain .ow-table button:disabled{opacity:.55;cursor:default}
#gmain .ow-table button:focus-visible{outline:3px solid #66f6ff;outline-offset:-3px}
.ow-table svg{display:block;pointer-events:none}
.ow-head,.ow-prompt,.ow-dock{display:flex;align-items:center;padding:4px 12px;gap:10px}
.ow-head{background:#0c10294f;font-size:13px;min-height:46px}
.ow-phase{font-size:clamp(16px,3.2cqw,20px);letter-spacing:.05em;color:var(--gold)}
.ow-count{font-variant-numeric:tabular-nums}
#gmain .ow-table .ow-chat{font-size:12px;margin-left:auto;flex-flow:row-reverse;padding:0 2px}
.ow-chat svg,.ow-private>svg{width:19px}
.ow-seats{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));gap:10px;padding:10px 14px}
.ow-table .ow-seats .ow-seat,#gmain .ow-table button.ow-seat{position:relative;display:flex;align-items:center;
  flex-direction:column;justify-content:center;min-width:0;padding:6px 3px;gap:4px;
  border-radius:12px;box-shadow:inset 0 0 0 1px #ffedc840,0 3px 0 #04061969;background:var(--mat)}
.ow-number{position:absolute;left:7px;top:5px;font-size:11px;font-variant-numeric:tabular-nums;color:var(--gold)}
.ow-name{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-inline:3px;line-height:21px}
.ow-me{font-size:10px;background:var(--gold);color:#431f20;border-radius:4px;margin-left:3px;padding:1px 3px}
.ow-picture{width:min(90%,94px);display:flex;justify-content:center}
.ow-picture svg{width:100%}
.ow-seal{width:33px;position:absolute;top:3px;right:3px;filter:drop-shadow(0 2px 2px #0b062799);transform:rotate(13deg)}
.ow-prompt{justify-content:center;min-height:52px;text-align:center;flex-wrap:wrap}
.ow-prompt:empty{display:none}
#gmain .ow-table button.ow-commit{background:var(--gold);color:#39203e;padding:3px 12px 5px;box-shadow:inset 0 -3px #a76c44}
.ow-commit svg{width:54px;height:41px}
#gmain .ow-table .ow-seats button.ow-seat{box-shadow:inset 0 0 0 2px var(--gold),0 3px 0 #04061969}
#gmain .ow-table .ow-seats button.ow-seat[aria-pressed=true]{background:var(--picked);box-shadow:inset 0 0 0 3px #fffbd1,0 0 9px var(--gold)}
.ow-dock{border-top:1px solid #ffedc845;background:#0d0e2270;justify-content:center}
#gmain .ow-table .ow-private{font-size:13px;color:var(--gold);flex-flow:row-reverse;white-space:nowrap}
.ow-info{border-left:1px solid #fbf3de52;padding:4px 10px;text-align:left;font-size:13px;flex:1;overflow-wrap:anywhere}
.ow-role{display:inline-flex;vertical-align:middle;align-items:center;gap:4px;color:var(--gold);margin-right:6px}
.ow-role svg{width:20px;height:20px}
.ow-clue{color:var(--gold);display:block}
@container(max-width:530px){
 .ow-head,.ow-dock,.ow-prompt{gap:6px;padding-inline:8px}
 .ow-seats{grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;padding:8px}
 .ow-seats:has(>:nth-child(4):last-child){grid-template-columns:repeat(2,minmax(0,1fr))}
 .ow-seats:has(>:nth-child(5):last-child){grid-template-columns:repeat(6,minmax(0,1fr))}
 .ow-seats:has(>:nth-child(5):last-child)>.ow-seat{grid-column:span 2}
 .ow-seats:has(>:nth-child(5):last-child)>.ow-seat:nth-child(4){grid-column:2/span 2}
 .ow-picture{width:65px}
 .ow-many .ow-picture{width:48px}
 .ow-name{font-size:13px}
 .ow-number{font-size:10px;left:5px}
 .ow-info{font-size:12px;padding:2px 6px}
 #gmain .ow-table .ow-private{padding:4px}
 .ow-prompt{font-size:13px}
}
.ow-table{--cream:#fff2da;--gold:#ffdc91;--felt:#193a42;--mat:linear-gradient(150deg,#38555b,#172c36);--picked:#825239}
.ow-anime{--cream:#fff2ff;--gold:#ffda91;--felt:#381e57;--mat:linear-gradient(155deg,#784d9b,#452966);--picked:#963e74}
.ow-stage{background:linear-gradient(#1c3652,#5c8c9c 52%,#efaa70);position:relative}
.ow-anime .ow-stage{background:linear-gradient(#593981,#a55aa4 56%,#ffb8af)}
.ow-table:not([data-phase=night]) .ow-stage{background:linear-gradient(#66baca,#ffe4aa 60%,#efac6c)}
.ow-anime:not([data-phase=night]) .ow-stage{background:linear-gradient(#897adc,#ffc5df 60%,#ffa77e)}
.ow-stage>svg{width:100%}
.ow-spread{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:1.5%;padding-top:3%}
.ow-spread>svg{width:26%;filter:drop-shadow(0 4px 0 #4a173943)}
.ow-spread .ow-back,#gmain .ow-table button.ow-back{position:relative;display:block;width:14%;padding:0;filter:drop-shadow(0 5px 4px #0f102799)}
.ow-back:first-child{transform:rotate(-9deg)!important}
.ow-back:last-child{transform:rotate(9deg)!important}
.ow-index{position:absolute;bottom:6%;width:100%;left:0;text-align:center;color:#ffecad;font-size:clamp(11px,2.6cqw,18px)}
.ow-spread button.ow-back[aria-pressed=true]{bottom:8%;outline:3px solid #fff2bf;box-shadow:0 0 16px #ffb658!important}
.ow-prompt{overflow-wrap:anywhere}
.ow-status{max-width:100%;overflow-wrap:anywhere}
.ow-picture{filter:drop-shadow(0 4px 2px #0a142763)}
.ow-table[data-phase=result] .ow-picture{flex-direction:column;align-items:center;gap:4px;color:var(--gold)}
.ow-table[data-phase=result] .ow-picture svg{width:42px;height:42px}
.ow-anime[data-phase=result] .ow-picture svg{width:65px;height:52px}
.ow-out{position:absolute;top:5px;right:4px;background:#993d3d;color:#fff4d4;transform:rotate(10deg);border:1px solid #ffdb91;padding:2px;border-radius:6px;font-size:11px}
.ow-anime .ow-seats .ow-seat,#gmain .ow-anime .ow-seats .ow-seat{border-radius:18px 6px}
@container(max-width:530px){
 .ow-stage>svg{min-height:109px}
 .ow-spread{padding-top:1%}
 .ow-spread .ow-back,#gmain .ow-table button.ow-back{width:15%}
}
"""
