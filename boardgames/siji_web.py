"""Private-hand web table for 四季物语."""
from boardgames.registry import GamePackage, register

register(GamePackage(name="siji", label="四季物语", rules="games_pkg.siji:SijiGame",
                     web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS"))

WEB_JS = r"""
(()=>{
 const sessions=new WeakMap();
 function put(p,cls,text,tag='div'){
   const e=document.createElement(tag);
   e.className='siji-'+cls;
   if(text!=null)e.textContent=text;
   p.appendChild(e);
   return e;
 }
 function label(e,t){
   e.title=t;e.setAttribute('aria-label',t);
 }
 function control(p,cls,t,fn){
   const e=put(p,cls,null,'button');
   e.type='button';label(e,t);
   e.onclick=()=>{if(e.isConnected&&!e.disabled)fn()};
   return e;
 }
 // Only local vector artwork is interpolated here. Names are added with textContent.
 function svg(p,view,art){
   p.insertAdjacentHTML('beforeend','<svg viewBox="'+view+'" aria-hidden="true" focusable="false">'+art+'</svg>');
 }
 function paint(box,s){
   const room=state.gst.room,id=state.groom,uid=state.uid,token=state.token,round=room.round;
   const pv=state.gpriv,anime=gameAppearance()==='anime';
   if(room.room_id!==id||room.game!=='siji'||s.game!==room.game)return;
   const root=put(box,'table',null,'section');
   if(anime)root.classList.add('siji-anime');
   const ended=room.status==='ended'||s.winner_uid!=null;
   const seated=room.players.includes(uid)&&s.players.includes(uid)&&!room.spectators?.includes(uid);
   let local=sessions.get(box);
   if(!local||local.id!==id||local.round!==round||local.uid!==uid||local.token!==token){
     local={id,round,uid,token};sessions.set(box,local);
   }
   // Public frames precede the matching private hand. Do not allow an old index.
   if(local.frame!==s){
     local.frame=s;
     local.awaiting=pv!=null&&pv===local.private;
   }
   if(local.private!==pv)local.awaiting=false;
   local.private=pv;
   const own=!ended&&seated&&!local.awaiting&&room.status==='playing'&&Array.isArray(pv?.hand)&&
     pv.hand.length===s.hand_count[uid]&&pv.hand.every(c=>c&&Number.isInteger(c.id)&&effects[c.kind]&&Number.isInteger(c.cost));
   const active=own&&uid===s.turn_uid;
   const live=()=>root.isConnected&&state.groom===id&&state.uid===uid&&state.token===token&&
     state.gst?.room===room&&room.round===round&&state.gst.state===s&&state.gpriv===pv;
   function submit(action){
     if(!active||!live()||local.pending||room.status!=='playing'||s.turn_uid!==uid||
        !room.players.includes(uid)||room.spectators?.includes(uid))return;
     const key={};local.pending=key;
     const es=state.es;
     function finish(error){
       clearTimeout(timer);es?.removeEventListener('message',receive);
       if(local.pending!==key)return;
       local.pending=null;
       if(error&&live())showStatus(error);
     }
     function receive(event){
       const f=JSON.parse(event.data);
       if(f.t==='game_state'&&f.room_id===id)finish();
       if(f.t==='error'&&f.code==='game')finish(f.text);
     }
     const timer=setTimeout(()=>finish('未收到回执'),8000);
     es?.addEventListener('message',receive);
     gameAPI('action',{room_id:id,action}).then(r=>{
       if(!r?.ok)finish(r?.error||'提交失败');
     },()=>finish('连接中断'));
   }
   const head=put(root,'head');
   const turn=ended?(s.winner_uid!=null?gnick(s.winner_uid)+' 获胜':'终局'):
     s.turn_uid===uid?'轮到你':gnick(s.turn_uid)+' 行动';
   put(head,'turn',turn,'strong').setAttribute('role','status');
   if(!seated)put(head,'watch','观战');
   put(head,'round','第 '+s.season+' / '+s.seasons+' 季');
   put(head,'left','余 '+s.turns_left+' 动');
   const hall=put(root,'hall');
   const wheel=put(hall,'wheel');
   wheel.setAttribute('aria-label','当前第 '+s.season+' 季');
   clock(wheel,s.season,anime);
   const roster=put(hall,'roster');
   if(!s.players.includes(local.owner))local.owner=seated?uid:s.players[0];
   const owner=local.owner;
   s.players.forEach(u=>{
     const row=control(roster,'player','查看 '+gnick(u)+' 的引擎',()=>{
       if(live()){local.owner=u;renderGamePanel()}
     });
     row.dataset.player=u;row.setAttribute('aria-pressed',String(u===owner));
     if(u===s.turn_uid&&!ended)row.classList.add('siji-active');
     put(row,'name',gnick(u)+(u===uid?' · 我':''),'span');
     resource(row,'crystal',s.crystal[u]);
     resource(row,'apple',s.gold[u]);
     resource(row,'vt',s.vp[u]);
     resource(row,'stack',s.hand_count[u]);
   });
   const strip=put(root,'strip');
   const engine=s.engine[owner]||[];
   put(strip,'caption',(owner===uid?'我的':gnick(owner)+'的')+'引擎 · '+engine.length+'/6');
   if(own){
     const convert=control(strip,'exchange','用 3 金币换 1 胜利点',()=>submit({op:'convert'}));
     resource(convert,'apple',3);
     svg(convert,'0 0 32 24','<path d="M2 12H28M19 3L28 12L19 21" fill="none" stroke="currentColor" stroke-width="4"/>');
     resource(convert,'vt',1);
     convert.disabled=!active||s.gold[uid]<3;
   }
   const bank=put(root,'bank');
   for(let i=0;i<6;i++){
     const c=engine[i];
     if(!c){
       const slot=put(bank,'socket');
       svg(slot,'0 0 60 58','<path d="M30 5L54 29L30 53L6 29Z M30 15L44 29L30 43L16 29Z" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="30" cy="29" r="4" fill="currentColor"/>');
       continue;
     }
     const can=active&&owner===uid&&!c.played;
     const item=control(bank,'unit',c.name+' · '+(c.played?'本季已激活':'激活可获得 '+c.out+effects[c.kind]),
       ()=>submit({op:'activate',idx:i}));
     item.disabled=!can;item.dataset.sjeng=i;item.dataset.id=c.id;
     picture(item,c,anime);
     put(item,'unitname',c.name);
     if(c.played){item.classList.add('siji-spent');put(item,'tick','✓','span')}
     else resource(item,c.kind,'+'+c.out);
   }
   if(!own)return;
   const cards=put(root,'cards');
   const total=s.engine[uid].length;
   pv.hand.forEach((c,i)=>{
     const short=s.crystal[uid]<c.cost;
     const why=total>=6?'引擎已满':short?'水晶不足':'打出';
     const tile=control(cards,'card',why+' '+c.name+'，消耗 '+c.cost+' 水晶，激活产出 '+c.out+effects[c.kind],
       ()=>{local.owner=uid;submit({op:'play',idx:i})});
     tile.dataset.sjhand=i;tile.dataset.id=c.id;tile.dataset.kind=c.kind;
     tile.disabled=!active||short||total>=6;
     if(short||total>=6)tile.classList.add('siji-locked');
     const illustration=put(tile,'picture');
     picture(illustration,c,anime);
     const cost=put(tile,'cost');
     resource(cost,'crystal',c.cost);
     const foot=put(tile,'foot');
     put(foot,'label',c.name);
     resource(foot,c.kind,'+'+c.out);
   });
 }
 const effects={crystal:'水晶',apple:'金币',vt:'胜利点',stack:'手牌'};
 const star='M20 2L25 13L38 15L28 24L31 38L20 31L9 38L12 24L2 15L15 13Z';
 const symbols={
   crystal:'<path d="M4 14L12 5H28L36 14L20 37Z" fill="#28c1eb" stroke="#e3ffff" stroke-width="2"/><path d="M4 14H36L20 37Z" fill="#1379b6"/><path d="M12 14L20 6L28 14L20 37Z" fill="#83f4ff"/>',
   apple:'<circle cx="20" cy="20" r="17" fill="#ed9a20" stroke="#fff1a2" stroke-width="3"/><circle cx="20" cy="20" r="11" fill="#ffda5b" stroke="#b96214" stroke-width="2"/><path d="M20 12L25 20L20 28L15 20Z" fill="#c47519"/>',
   vt:'<path d="'+star+'" fill="#f7bf43" stroke="#86350c" stroke-width="2"/><path d="'+star+'" transform="translate(7 7) scale(.65)" fill="#fff1ab"/>',
   stack:'<path d="M5 8L24 3L31 31L12 36Z" fill="#8fb7ac" stroke="#fffbdb" stroke-width="2"/><rect x="14" y="9" width="21" height="28" rx="3" fill="#375a5c" stroke="#fff6d2" stroke-width="2"/><path d="M24 14L30 23L24 31L18 23Z" fill="#ffedab"/>'
 };
 function resource(p,k,n){
   const icon=put(p,'res',null,'span');
   icon.dataset.kind=k;label(icon,n+' '+effects[k]);
   svg(icon,'0 0 40 40',symbols[k]);icon.append(document.createTextNode(n));
 }
 function clock(p,season,anime){
   let art='<circle cx="80" cy="80" r="76" fill="'+(anime?'#372155':'#5e321c')+'" stroke="#ffc66a" stroke-width="4"/>';
   const colors=anime?['#248b98','#a44793','#7757b4']:['#39815d','#bb662b','#347994'];
   const glyphs=[
     '<path d="M0 19V0C-7 -15 -19 -11 -19 -11Q-17 7 0 6Q3 -14 19 -18Q21 3 0 4" fill="#ccf38c" stroke="#fffdd5" stroke-width="2"/>',
     '<circle r="12" fill="#ffcc54" stroke="#fff6b2" stroke-width="3"/>'+Array.from({length:8},(_,i)=>'<path transform="rotate('+i*45+')" d="M0 -16V-22" stroke="#fff6ab" stroke-width="4"/>').join(''),
     Array.from({length:6},(_,i)=>'<path transform="rotate('+i*60+')" d="M0 0V-22M-6 -16L0 -9L6 -16" fill="none" stroke="#def8ff" stroke-width="3"/>').join('')
   ];
   for(let i=0;i<3;i++){
     const a=i*120,on=i+1===season;
     art+='<g transform="translate(80 80) rotate('+a+')"><path d="M0 0L-60 -35A69 69 0 0 1 60 -35Z" stroke="'+(on?'#fff2ab':'#996536')+'" stroke-width="'+(on?5:2)+'" fill="'+colors[i]+'"/><g transform="translate(0 -44) rotate(-'+a+')">'+glyphs[i]+'</g></g>';
   }
   art+='<path transform="rotate('+((season-1)*120)+' 80 80)" d="M80 6L90 22L80 28L70 22Z" fill="#fff3a3" stroke="#693721" stroke-width="2"/>';
   art+='<circle cx="80" cy="80" r="22" fill="#372534" stroke="#ffcf7d" stroke-width="4"/><text x="80" y="89" text-anchor="middle" font-size="24" fill="#ffe5a4">'+season+'</text>';
   if(anime)art+='<path d="M12 26L16 38L29 43L16 48L12 60L8 48L0 43L8 38ZM144 92L149 107L160 112L149 117L144 132L139 117L128 112L139 107Z" fill="#fff5ac"/>';
   svg(p,'0 0 160 160',art);
 }
 function picture(p,c,anime){
   const sky=anime?'#433574':c.kind==='apple'?'#ffcd77':c.kind==='vt'?'#f7afa0':'#97dcee';
   let a='<rect width="128" height="98" fill="'+sky+'"/>';
   if(anime){
     a+='<path fill="#8256aa" d="M0 61Q32 28 64 59T128 41V100H0Z"/><path fill="#bd74bd" d="M0 77Q40 41 67 73T128 57V100H0Z"/>';
     for(let i=0;i<15;i++)a+='<path d="M'+(i*43%121)+' '+(i*i*17%73)+'l1 3 3 1-3 1-1 4-1-4-3-1 3-1Z" fill="#fff1b5"/>';
     a+='<path d="M14 74L65 98L116 74L95 64H32Z" fill="#362655" stroke="#fac5ff" stroke-width="2"/><path d="M30 76L65 97L50 76M91 74L65 97L77 75" fill="#9965db"/><ellipse cx="65" cy="72" rx="51" ry="12" fill="#70e7c6"/>';
   }else{
     a+='<circle cx="98" cy="25" r="15" fill="#fff1b2"/><path d="M0 48L26 24L50 42L93 16L128 50V90H0Z" fill="#46576d" opacity=".4"/><path d="M0 76Q34 24 88 64L128 36V100H0Z" fill="#49715c"/><path d="M0 67Q49 89 128 58V100H0Z" fill="#88ac68"/><ellipse cx="65" cy="74" rx="47" ry="10" fill="#203a3a" opacity=".38"/>';
   }
   const stroke=anime?'#361750':'#5e3626';
   const gem=(x,y,k)=>'<g transform="translate('+x+' '+y+') scale('+k+')"><path d="M-15 -4L-13 -39L0 -56L13 -39L15 -4L0 3Z" fill="#1a9bc8" stroke="'+stroke+'" stroke-width="3"/><path d="M0 -55L-6 -36L0 1L10 -36Z" fill="#79ecf8"/><path d="M0 -54L-12 -39L-6 -36Z" fill="white"/></g>';
   const coin=(x,y,k)=>'<g transform="translate('+x+' '+y+') scale('+k+')">'+symbols.apple+'</g>';
   const building='<path d="M36 73V42L64 18L92 42V73Z" fill="#fff0bc" stroke="'+stroke+'" stroke-width="3"/><path d="M30 45L64 13L98 45L93 50L64 26L35 50Z" fill="#d15d3f" stroke="'+stroke+'" stroke-width="3"/>';
   const motif=[
     gem(39,71,.7)+gem(86,69,.85)+gem(62,74,1.08),
     '<rect x="30" y="28" width="69" height="46" rx="8" fill="#a6582e" stroke="'+stroke+'" stroke-width="4"/><path d="M31 47H98M43 29V73M86 29V73" stroke="#ffda73" stroke-width="6"/>'+coin(50,37,.75)+coin(81,56,.55),
     '<path d="M41 70L46 24L65 12L84 24L89 70Z" fill="#fff0b7" stroke="'+stroke+'" stroke-width="4"/><path d="M77 24L85 66H73Z" fill="#d39053"/><path d="'+star+'" fill="#ed9022" transform="translate(47 26) scale(.88)"/><path d="M34 70H95" stroke="'+stroke+'" stroke-width="9"/>',
     '<path d="M23 72V42L61 12L104 38V72Z" fill="#cdfbff" stroke="'+stroke+'" stroke-width="3"/><path d="M23 42L104 38M61 13V71M37 34V71M86 28V71" stroke="#4792a6" stroke-width="3"/>'+gem(47,68,.53)+gem(74,68,.73),
     '<path d="M13 72L27 35L49 15L74 21L99 34L116 72Z" fill="#75606b" stroke="'+stroke+'" stroke-width="3"/><path d="M40 73V39H86V73Z" fill="#291e33"/><path d="M40 74V38H86V74M32 36H95" fill="none" stroke="#e6a55b" stroke-width="7"/>'+coin(38,55,.6)+coin(56,46,.83)+coin(77,57,.54),
     '<path d="M37 74L45 26H83L91 74Z" fill="#f9de9d" stroke="'+stroke+'" stroke-width="3"/><path d="M37 12L51 23L64 6L77 23L91 12L85 35H43Z" fill="#ffcd46" stroke="'+stroke+'" stroke-width="3"/><path d="M59 41H69V55H59ZM46 72H83" stroke="#8b433d" stroke-width="5"/>',
     '<path d="M29 52H98L87 75H40Z" fill="#b05d39" stroke="'+stroke+'" stroke-width="3"/>'+gem(64,52,.78)+'<path d="M66 53Q80 23 99 39Q91 53 66 53M59 53Q50 29 27 34Q32 51 59 53" fill="#89c753" stroke="#255f4b" stroke-width="3"/>',
     building+'<path d="M51 72V51H78V72" fill="#583144"/>'+coin(50,28,.68)+coin(76,56,.55),
     '<path d="M51 66V29H77V66M43 27H85M39 68H89" stroke="'+stroke+'" stroke-width="8" fill="#ffda8e"/><path d="'+star+'" transform="translate(45 2)" fill="#ffdc60" stroke="'+stroke+'" stroke-width="2"/>'
   ];
   a+=motif[c.id]||'';
   if(anime){
     const cx=c.id%2?22:106;
     const eyes=['M-5 -2V4M5 -2V4','M-8 1Q-5 5 -2 1M2 1Q5 5 8 1','M-7 3L-3 0L-7 -2M5 -2V4','M-7 1H-3M3 1H7'][c.id%4];
     a+='<g transform="translate('+cx+' 57)"><path d="M-14 1Q-16 -25 -6 -12L0 -10L9 -18L12 -5Q21 16 1 16Q-15 16 -14 1Z" fill="'+(['#ffc9e1','#a9faff','#ffe9ac'][c.id%3])+'" stroke="#552756" stroke-width="2"/><path d="'+eyes+'" stroke="#3b1f4c" stroke-width="3" stroke-linecap="round"/><path d="M-11 6H-7M7 6H11" stroke="#ef7da2" stroke-width="3"/></g>';
   }
   svg(p,'0 0 128 98',a);
 }
 GRENDER.siji=paint;
})();
"""

WEB_CSS = r"""
#gmain:has(.siji-table){max-height:calc(90dvh - 96px);min-height:0}
#gmain:has(.siji-table)~:is(#glog,#gpriv){display:none!important}
@media(max-width:540px){#gpanel .card:has(.siji-table){padding-inline:8px}}
.siji-table{container-type:inline-size;position:relative;isolation:isolate;max-width:750px;margin:auto;
  border-radius:16px;color:var(--cream);background:var(--felt);font:600 14px/1.35 system-ui,sans-serif;overflow:hidden}
.siji-table *{box-sizing:border-box}
.siji-table svg{display:block;pointer-events:none}
#gmain .siji-table button{background:none;color:inherit;box-shadow:none;border:none;border-radius:0;
  transform:none;transition:none;touch-action:manipulation;-webkit-tap-highlight-color:transparent;
  font:inherit;cursor:pointer;opacity:1;padding:0;margin:0;min-width:0;min-height:0}
#gmain .siji-table button:disabled{cursor:default}
#gmain .siji-table button:focus-visible{outline:3px solid #4ef8ff;outline-offset:-3px;z-index:5}
.siji-head{display:flex;align-items:center;gap:8px;background:#10102155;padding:6px 12px;min-height:38px}
.siji-turn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--gold);font-size:15px}
.siji-watch{font-size:12px}
.siji-table{--felt:#234b40;--cream:#fff4d7;--gold:#ffda8c;--bar:#132e2a;--frame:#f4d196;--paper:#fff1c9;--ink:#40251b;
 background:repeating-linear-gradient(12deg,#ffffff06 0 1px,transparent 1px 6px),var(--felt)}
.siji-anime{--felt:#44285e;--cream:#fff1ff;--gold:#ffe798;--bar:#291c4a;--frame:#f3a4db;--paper:#ffe4f7;--ink:#4b255c;
 background:radial-gradient(ellipse at 84% 25%,#674798,transparent 68%),var(--felt)}
.siji-round{margin-left:auto}
.siji-round,.siji-left{white-space:nowrap;font-size:13px}
.siji-hall,.siji-strip,.siji-res,#gmain .siji-table button.siji-exchange{display:flex;align-items:center}
.siji-hall{padding:8px 14px;gap:4%;background:radial-gradient(circle at 12% 50%,#ffdd9230,transparent 42%)}
.siji-wheel{width:min(24%,132px);filter:drop-shadow(0 4px 2px #11091280)}
.siji-roster{flex:1;min-width:0;display:grid;gap:5px}
#gmain .siji-table button.siji-player{display:grid;align-items:center;grid-template-columns:minmax(0,1fr) repeat(4,minmax(35px,14%));min-height:44px;
 text-align:left;padding:5px 8px;border-radius:8px;background:#091c224f}
#gmain .siji-table button.siji-player[aria-pressed=true]{box-shadow:inset 0 0 0 2px var(--frame);background:var(--bar)}
.siji-name,.siji-caption{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.siji-active .siji-name:before{content:'▶';color:var(--gold);font-size:10px;margin-right:3px}
.siji-res{justify-content:center;gap:1px;line-height:1.2;font-weight:800}
.siji-res svg{width:21px;height:21px}
.siji-strip{gap:10px;padding:4px 12px;background:#110c1b40;min-height:38px}
.siji-caption{font-size:13px}
#gmain .siji-table button.siji-exchange{margin-left:auto;gap:6px;flex:none;min-height:44px;background:linear-gradient(#27655a,#143531);padding:0 13px;
 border-radius:24px;box-shadow:inset 0 0 0 2px var(--gold),0 2px #100f26}
#gmain .siji-anime button.siji-exchange{background:linear-gradient(#964890,#5d347a);border-radius:7px 20px}
#gmain .siji-table button.siji-exchange:disabled{opacity:.6;box-shadow:none;background:var(--bar)}
.siji-exchange>svg{width:23px}
.siji-bank,.siji-cards{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px;padding:10px}
.siji-bank{background:var(--bar);padding-block:7px}
.siji-socket,#gmain .siji-table button.siji-unit{display:flex;position:relative;flex-direction:column;align-items:center;justify-content:center;
 background:#080e215c;border-radius:9px;min-height:80px;color:#ffffff36;box-shadow:inset 0 0 0 1px #ffffff30;overflow:hidden}
.siji-socket svg{width:45%}
#gmain .siji-table button.siji-unit{color:var(--cream);box-shadow:inset 0 0 0 1px #fff2d775;padding-block:3px}
#gmain .siji-table button.siji-unit:enabled{box-shadow:inset 0 0 0 2px #a4f99d,0 0 7px #84e89e66}
.siji-unit>svg{width:85%;max-width:68px;border-radius:7px}
.siji-unitname{font-size:12px;line-height:1.45}
.siji-unit .siji-res,.siji-tick{font-size:12px;min-height:17px}
.siji-unit .siji-res svg{width:16px;height:16px}
.siji-spent>svg{filter:grayscale(.88);opacity:.55}
.siji-tick{color:var(--gold)}
.siji-cards{padding-block:14px 18px}
#gmain .siji-table button.siji-card{display:block;position:relative;background:var(--paper);color:var(--ink);overflow:hidden;border:3px solid var(--frame);
  border-radius:9px;box-shadow:0 3px #845232,0 5px 6px #110e2499}
#gmain .siji-anime button.siji-card{border-radius:20px 6px;box-shadow:0 3px #a55992,0 5px 6px #110e24ad}
.siji-cost{position:absolute;top:1px;left:1px;background:#18213bed;color:white;border-radius:6px;padding:2px 5px;font-size:13px}
.siji-anime .siji-cost{border-radius:18px 4px;background:#602573}
.siji-locked .siji-cost{color:#fff3da;background:#932d3e}
.siji-locked .siji-picture{filter:saturate(.5) brightness(.76)}
.siji-foot{display:flex;align-items:center;justify-content:space-evenly;min-height:34px;font-size:13px;gap:2px}
.siji-foot .siji-res,.siji-label{white-space:nowrap}
.siji-foot .siji-res svg,.siji-cost .siji-res svg{width:17px;height:17px}
@media(hover:hover){#gmain .siji-table button:is(.siji-unit,.siji-card):enabled:hover{transform:translateY(-3px);outline:2px solid var(--gold)}}
@container(max-width:630px){
 .siji-cards{grid-template-columns:repeat(3,minmax(0,1fr));gap:9px 7px;padding:9px 8px 14px}
 .siji-hall{padding:7px;gap:5px}
 .siji-wheel{width:26%}
 .siji-head,.siji-strip{padding-inline:9px}
 #gmain .siji-table button.siji-player{font-size:12px;padding:4px 5px}
 .siji-player svg{width:17px}
 .siji-bank{padding-inline:6px;gap:4px}
 .siji-unitname{font-size:10px}
 .siji-foot{font-size:12px;min-height:28px}
 .siji-picture svg{max-height:100px;width:100%}
}
@container(max-width:340px){
 .siji-wheel{width:20%}
 .siji-foot{flex-direction:column;padding:2px;gap:0}
 .siji-bank{grid-template-columns:repeat(3,minmax(0,1fr))}
}
"""
