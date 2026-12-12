"""Standalone lobby renderer for 阿瓦隆."""
from boardgames.registry import GamePackage, register

register(GamePackage(name="avalon", label="阿瓦隆", rules="games_pkg.avalon:AvalonGame",
                     web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS"))

WEB_JS = r"""
(()=>{
 const views=new WeakMap();
 function el(parent,kind,tag='div',label){
   const node=document.createElement(tag);
   node.className='av-'+kind;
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
   if(room.game!=='avalon'||s.game!==room.game||room.room_id!==id)return;
   const ended=room.status==='ended'||phase==='done';
   const seated=!ended&&room.status==='playing'&&s.players.includes(uid)&&
     room.players.includes(uid)&&!room.spectators?.includes(uid);
   const mine=seated&&pv&&Number.isInteger(pv.role)&&names[pv.role]===pv.name&&pv.origin==null;
   let view=views.get(box);
   if(!view||view.id!==id||view.uid!==uid||view.round!==round||view.token!==token){
     view={id,uid,round,token,open:false};views.set(box,view);
   }
   if(!mine||view.phase!==phase)view.open=false;
   view.phase=phase;
   if(phase==='final'&&!ended)view.finalSeats=s.players.slice();
   const root=el(box,'table','section');
   root.dataset.phase=phase;
   if(anime)root.classList.add('av-anime');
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
   if(!ended)el(head,'phase','strong',phases[phase]||'结算');
   const counter=el(head,'count','span');
   if(!ended){
     const back=btn(head,'chat','回聊天',()=>{if(live()){hideGamePanel();closeSide()}});
     back.title='回到聊天，保留房间席位。可从大厅再次进入';
     svg(back,'0 0 24 24',chat);
   }
   const stage=el(root,'stage');
   const seats=el(root,'seats');
   seats.style.setProperty('--cols',s.players.length<=4?s.players.length:5);
   root.classList.toggle('av-many',s.players.length>6);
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
       tile.classList.add('av-self');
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
     role.innerHTML=roleIcon('avalon',pv);
     role.append(document.createTextNode(pv.name));
     el(info,'rule','span',rules[pv.role]);
     return info;
   }
   const nominate=phase==='nominate',voting=phase==='teamvote',quest=phase==='quest',final=phase==='final';
   const lead=mine&&nominate&&uid===s.leader;
   const vote=mine&&voting&&!s.voted.includes(uid);
   const member=s.team.includes(uid);
   const run=mine&&quest&&member&&!s.quest_done.includes(uid);
   const guess=mine&&final&&pv.role===2&&pv.guess_required===true&&view.open;
   const choosing=lead||guess;
   const selected=new Set();
   const passes=s.results.filter(v=>v===true).length;
   const fails=s.results.filter(v=>v===false).length;
   const tally='成功 '+passes+' · 失败 '+fails;
   if(ended){
     head.setAttribute('role','status');
     head.dataset.outcome=s.winner==null?'stop':s.winner?'good':'evil';
     if(s.winner!=null){
       svg(counter,'0 0 48 42','<path d="M8 34L3 8L15 18L24 3L33 18L45 8L40 34Z" fill="#ffcf66" stroke="#fff2bd" stroke-width="2"/><path d="M8 39H40" stroke="#ffdf89" stroke-width="4"/><path d="M24 16L29 23L24 30L19 23Z" fill="currentColor"/>');
     }
     el(counter,'winner','strong',s.winner==null?'对局中止':s.winner?'好人阵营获胜':'坏人阵营获胜');
     // Public outcomes only. A departure can end the game without a guess.
     if(passes===3&&s.winner!=null){
       const sameSeats=view.finalSeats?.length===s.players.length&&s.players.every(u=>view.finalSeats.includes(u));
       const miss=sameSeats?'指认失败 · 梅林未被识破':'梅林未被识破';
       el(head,'verdict','b',s.winner?miss:'指认成功 · 刺客识破梅林');
     }else if(s.winner===false&&s.rejections===5)el(head,'verdict','b','连续五次否决');
     else if(s.winner===false&&fails===3)el(head,'verdict','b','三次任务失败');
   }else counter.textContent=final?tally:'任务 '+s.quest+' / 5';
   landscape(stage,anime);
   const path=el(stage,'route');
   for(let i=0;i<5;i++){
     const result=s.results[i],done=typeof result==='boolean';
     const medal=el(path,'medal');
     const current=!done&&i===s.quest-1&&!ended;
     medal.dataset.result=done?(result?'pass':'fail'):current?'current':'future';
     medal.setAttribute('aria-label','任务 '+(i+1)+(done?(result?' 成功':' 失败'):current?' 进行中':' 未开始'));
     if(done)svg(medal,'0 0 40 40',result?yes:no);
     else el(medal,'roman','span',['Ⅰ','Ⅱ','Ⅲ','Ⅳ','Ⅴ'][i]);
   }
   const ribbon=el(root,'ribbon');
   root.insertBefore(ribbon,seats);
   if(ended)el(ribbon,'tally','b',tally);
   else if(!final&&s.results.length){
     const last=s.results.length,ok=s.results[last-1];
     const report=el(ribbon,'report','b','第 '+last+' 次'+(ok?'成功':'失败'));
     report.dataset.result=ok?'pass':'fail';
   }
   if(!ended&&!final)el(ribbon,'leader','span','队长 · '+gnick(s.leader));
   if(nominate&&s.rejections)el(ribbon,'reject','span','连拒 '+s.rejections+'/5');
   s.players.forEach((u,i)=>{
     const [tile,picture]=seat(u,i,choosing&&(!guess||u!==uid)?()=>{
       if(selected.has(u))selected.delete(u);
       else{
         if(guess)selected.clear();
         if(selected.size<(guess?1:s.need_size))selected.add(u);
       }
       update();
     }:null);
     svg(picture,'0 0 104 94',crest(anime,i));
     if(!ended&&!final&&u===s.leader){
       const crown=el(tile,'crown','span');
       crown.setAttribute('aria-label','队长');
       svg(crown,'0 0 52 36','<path d="M8 31L2 7L16 16L26 2L36 16L50 7L44 31Z" fill="#ffcf55" stroke="#703a23" stroke-width="3"/><path d="M10 26H42M26 12V20" stroke="#fff7ad" stroke-width="4"/>');
     }
     if((voting||quest)&&s.team.includes(u)){
       el(tile,'in','span','入队');
       tile.classList.add('av-joined');
     }
     if(voting&&s.voted.includes(u)||quest&&s.quest_done.includes(u))stamped(tile);
   });
   const status=el(prompt,'status','span');
   const commit=choosing&&btn(prompt,'commit',lead?'确定组队':'确认指认',()=>{
     if(lead&&selected.size===s.need_size)send({team:[...selected]});
     else if(guess&&selected.size===1)send({op:'guess',target:[...selected][0]});
   });
   function update(){
     if(!choosing)return;
     for(const t of seats.querySelectorAll('button')){
       t.setAttribute('aria-pressed',String(selected.has(+t.dataset.uid)));
     }
     commit.disabled=selected.size!==(guess?1:s.need_size);
     status.textContent=lead?'提名 '+selected.size+' / '+s.need_size:selected.size?'指认 '+gnick([...selected][0]):'谁是梅林？';
   }
   update();
   function choice(label,field,value){
     const b=btn(prompt,'choice',label,()=>send({[field]:value}));
     b.dataset.choice=value?'yes':'no';
     svg(b,'0 0 40 40',value?yes:no);
   }
   if(!choosing){
     if(ended)prompt.remove();
     else if(nominate)status.textContent='等待提名 '+s.need_size+' 人';
     else if(voting){
       status.textContent=(vote?'':seated?'已封票 · ':'观战 · ')+s.voted.length+' / '+s.players.length+' 票';
       if(vote){choice('通过','approve',true);choice('否决','approve',false)}
     }else if(quest){
       status.textContent=run?(view.open?'暗中出牌':'请打开私牌执行任务'):
         (member&&seated?'已封牌 · ':'')+s.quest_done.length+' / '+s.team.length+' 已交牌';
       if(run&&view.open){
         choice('成功','success',true);
         if(pv.role===2||pv.role===3)choice('失败','success',false);
       }
     }else if(final)status.textContent='请查看私牌，等待指认';
   }
   const info=privateCard();
   if(info&&Array.isArray(pv.evil)&&[1,2,3].includes(pv.role)){
     el(info,'clue','span',(pv.role===1?'所见叛军':'叛军')+' · '+pv.evil.map(gnick).join('、'));
   }
 }
 const names=['亚瑟忠臣','梅林','刺客','莫德雷德'];
 const rules=['好人阵营，只能提交成功。','知晓叛军，注意隐藏身份。','叛军，三次任务成功后指认梅林。','叛军，执行任务时可以提交失败。'];
 const phases={nominate:'队长提名',teamvote:'入队表决',quest:'执行任务',final:'刺客指认',done:'任务终局'};
 const yes='<path d="M6 20L16 30L34 10" stroke="currentColor" stroke-width="6" fill="none" stroke-linecap="round"/>';
 const no='<path d="M8 8L32 32M32 8L8 32" stroke="currentColor" stroke-width="6" fill="none" stroke-linecap="round"/>';
 function crest(anime,i){
   const c=(anime?['#9a62da','#c55897','#538ddd','#269d9d','#ce716c']:['#4f73a1','#9b4246','#3e776b','#83558b','#b1733e'])[i%5];
   const signs=['M50 18L58 36L77 37L62 49L67 68L50 57L33 68L38 49L23 37L42 36Z',
     'M50 17L69 43L50 69L31 43ZM50 32L43 43L50 54L57 43Z',
     'M50 17L60 32L54 46Q70 21 76 37L71 49L64 41L57 49H64V55H54L58 61L50 70L42 61L46 55H36V49H43L36 41L29 49L24 37Q30 21 46 46L40 32Z',
     'M60 20A24 24 0 1 0 74 50A21 21 0 0 1 60 20M63 24L67 31L75 33L67 36L63 44L60 36L52 33L60 31Z',
     'M45 22H55V39L68 30L74 40L60 47L73 56L65 63L55 55V66H45V55L35 63L27 56L40 47L26 40L32 30L45 39Z'];
   const wings='<path d="M40 65Q6 68 1 21L25 35L8 34L27 45L9 45Q20 67 40 65M64 65Q98 68 103 21L79 35L96 34L77 45L95 45Q84 67 64 65" fill="#dafaff" stroke="#b791ef" stroke-width="2"/>';
   if(anime)return wings+
     '<path d="M31 45L20 89L36 81L44 93L51 66L61 93L69 82L83 89L72 45" fill="'+c+'" stroke="#ffdb98" stroke-width="2"/>'+
     '<path d="M52 3L87 35L78 64L52 83L26 64L17 35Z" fill="'+c+'" stroke="#ffe6a9" stroke-width="4"/>'+
     '<path d="M52 6L22 36L52 26L82 36ZM27 61L52 79V66Z" fill="#fffbff" opacity=".47"/>'+
     '<path d="M52 7V78L75 62L82 35Z" fill="#483494" opacity=".28"/>'+
     '<path d="'+signs[i%5]+'" transform="translate(7 5) scale(.9)" fill-rule="evenodd" fill="#fff8e4"/>'+
     '<path d="M79 10L82 19L90 22L82 25L79 35L76 25L67 22L76 19Z" fill="#fff2b4"/>';
   return '<g transform="translate(2 0)">'+
    '<path d="M50 3L86 15L82 55Q76 77 50 90Q24 77 18 55L14 15Z" fill="'+c+'" stroke="#f8d285" stroke-width="4"/>'+
    '<path d="M50 8L81 19L77 54Q70 73 50 83Z" fill="#230e43" opacity=".33"/>'+
    '<path d="M50 10L79 20L75 54Q69 72 50 82Q31 72 25 54L21 20Z" fill="none" stroke="#fff1b9" stroke-width="1.5"/>'+
    '<path d="'+signs[i%5]+'" fill-rule="evenodd" fill="#ffdf98"/></g>';
 }
 function landscape(stage,anime){
   const roof=anime?'#8b4cb3':'#264965',wall=anime?'#fff0ff':'#f1deb1',shade=anime?'#daa9ec':'#a78665';
   let d='<circle cx="468" cy="72" r="55" fill="#ffedb5" opacity=".44"/><circle cx="468" cy="72" r="44" fill="#fff4c9"/>';
   for(let j=0;j<14;j++){
     const x=j*54,y=18+(j*31)%61;
     d+='<path d="M'+x+' '+y+'q12 -11 25 -5q14 -20 42 0l25 5Z" fill="white" opacity=".52"/>';
   }
   d+='<path d="M0 67L91 30L162 82L235 27L344 97L460 71L580 24L640 55V171H0Z" fill="'+roof+'" opacity=".31"/>'+
    '<path d="M0 76Q136 69 273 134L640 80V180H0Z" fill="'+roof+'" opacity=".51"/>';
   for(const [x,y,w] of [[239,65,25],[359,64,26],[299,31,40],[267,55,33],[336,52,28],[221,93,30],[383,88,33]]){
     d+='<g transform="translate('+x+' '+y+')"><path d="M0 0h'+w+'v90H0Z" fill="'+wall+'"/>'+
      '<path d="M'+w/2+' 0h'+w/2+'v90H'+w/2+'Z" fill="'+shade+'"/>'+
      '<path d="M-5 0L'+w/2+' -26L'+(w+5)+' 0Z" fill="'+roof+'"/>'+
      '<path d="M'+w/2+' -26v-6l21 3Z" fill="#cb365d"/>'+
      '<path d="M6 9h5v11H6ZM16 9h5v11H16ZM6 30h5v11H6Z" fill="'+roof+'"/></g>';
   }
   d+='<path d="M264 140V107H373V140" fill="'+wall+'"/><path d="M303 143V123Q320 94 337 123V143" fill="'+roof+'"/>'+
     '<path d="M0 100Q151 151 238 125L404 126Q501 156 640 99V201H0Z" fill="'+(anime?'#48459e':'#17465b')+'"/>';
   if(anime)for(let i=0;i<23;i++){
     const x=i*33%640,y=8+i*i*13%117;
     d+='<path d="M'+x+' '+y+'l3 8 6 2-6 2-3 8-3-8-6-2 6-2Z" fill="#fffac4"/>';
   }
   svg(stage,'0 0 640 200',d);
 }
 GRENDER.avalon=paint;
})();
"""

WEB_CSS = r"""
#gmain:has(.av-table){max-height:calc(90dvh - 96px);min-height:0}
#gmain:has(.av-table)~#glog{display:none}
@media(max-width:540px){#gpanel .card:has(.av-table){padding-inline:8px}}
.av-table{container-type:inline-size;position:relative;isolation:isolate;font:600 14px/1.45 system-ui,sans-serif;
  border-radius:16px;overflow:hidden;color:var(--cream);background:var(--felt);max-width:748px;margin:auto}
.av-table *{box-sizing:border-box}
#gmain .av-table button{display:flex;align-items:center;justify-content:center;gap:6px;border:0;box-shadow:none;
  font:inherit;line-height:1.2;background:none;color:inherit;border-radius:10px;cursor:pointer;min-height:44px;
  padding:5px 10px;touch-action:manipulation;transform:none;transition:none;margin:0;-webkit-tap-highlight-color:transparent}
#gmain .av-table button:disabled{opacity:.55;cursor:default}
#gmain .av-table button:focus-visible{outline:3px solid #66f6ff;outline-offset:-3px}
.av-table svg{display:block;pointer-events:none}
.av-head,.av-prompt,.av-dock{display:flex;align-items:center;padding:4px 12px;gap:10px}
.av-head{background:#0c10294f;font-size:13px;min-height:46px}
.av-phase{font-size:clamp(16px,3.2cqw,20px);letter-spacing:.05em;color:var(--gold)}
.av-count{font-variant-numeric:tabular-nums}
.av-head[data-outcome]{flex-direction:column;gap:2px;padding:8px;background:linear-gradient(90deg,#10112644,var(--victory,var(--felt)),#10112644);border-bottom:2px solid var(--gold)}
.av-head[data-outcome=good]{--victory:#08615e}
.av-head[data-outcome=evil]{--victory:#8e2445}
.av-head[data-outcome] .av-count{display:flex;align-items:center;gap:9px;color:var(--gold);font-size:clamp(22px,5cqw,30px);letter-spacing:.05em}
.av-head[data-outcome] svg{width:1.35em;color:var(--victory)}
.av-verdict{font-size:clamp(15px,3cqw,19px);letter-spacing:.04em}
.av-tally{font-variant-numeric:tabular-nums;word-spacing:4px}
#gmain .av-table .av-chat{font-size:12px;margin-left:auto;flex-flow:row-reverse;padding:0 2px}
.av-chat svg,.av-private>svg{width:19px}
.av-seats{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));gap:10px;padding:10px 14px}
.av-table .av-seats .av-seat,#gmain .av-table button.av-seat{position:relative;display:flex;align-items:center;
  flex-direction:column;justify-content:center;min-width:0;padding:6px 3px;gap:4px;
  border-radius:12px;box-shadow:inset 0 0 0 1px #ffedc840,0 3px 0 #04061969;background:var(--mat)}
.av-number{position:absolute;left:7px;top:5px;font-size:11px;font-variant-numeric:tabular-nums;color:var(--gold)}
.av-name{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-inline:3px;line-height:21px}
.av-me{font-size:10px;background:var(--gold);color:#431f20;border-radius:4px;margin-left:3px;padding:1px 3px}
.av-picture{width:min(90%,94px);display:flex;justify-content:center}
.av-picture svg{width:100%}
.av-seal{width:33px;position:absolute;top:3px;right:3px;filter:drop-shadow(0 2px 2px #0b062799);transform:rotate(13deg)}
.av-prompt{justify-content:center;min-height:52px;text-align:center;flex-wrap:wrap}
.av-prompt:empty{display:none}
#gmain .av-table button.av-commit{background:var(--gold);color:#39203e;padding-inline:20px;box-shadow:inset 0 -3px #a76c44}
#gmain .av-table .av-seats button.av-seat{box-shadow:inset 0 0 0 2px var(--gold),0 3px 0 #04061969}
#gmain .av-table .av-seats button.av-seat[aria-pressed=true]{background:var(--picked);box-shadow:inset 0 0 0 3px #fffbd1,0 0 9px var(--gold)}
.av-dock{border-top:1px solid #ffedc845;background:#0d0e2270;justify-content:center}
#gmain .av-table .av-private{font-size:13px;color:var(--gold);flex-flow:row-reverse;white-space:nowrap}
.av-info{border-left:1px solid #fbf3de52;padding:4px 10px;text-align:left;font-size:13px;flex:1;overflow-wrap:anywhere}
.av-role{display:inline-flex;vertical-align:middle;align-items:center;gap:4px;color:var(--gold);margin-right:6px}
.av-role svg{width:20px;height:20px}
.av-clue{color:var(--gold);display:block}
@container(max-width:530px){
 .av-head,.av-dock,.av-prompt{gap:6px;padding-inline:8px}
 .av-seats{grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;padding:8px}
 .av-seats:has(>:nth-child(4):last-child){grid-template-columns:repeat(2,minmax(0,1fr))}
 .av-seats:has(>:nth-child(5):last-child){grid-template-columns:repeat(6,minmax(0,1fr))}
 .av-seats:has(>:nth-child(5):last-child)>.av-seat{grid-column:span 2}
 .av-seats:has(>:nth-child(5):last-child)>.av-seat:nth-child(4){grid-column:2/span 2}
 .av-picture{width:65px}
 .av-many .av-picture{width:48px}
 .av-name{font-size:13px}
 .av-number{font-size:10px;left:5px}
 .av-info{font-size:12px;padding:2px 6px}
 #gmain .av-table .av-private{padding:4px}
 .av-prompt{font-size:13px}
}
.av-table{--cream:#fff4df;--gold:#ffdc8d;--felt:#17394b;--mat:linear-gradient(140deg,#305569,#102c3e);--picked:#76462b}
.av-anime{--cream:#fbf3ff;--gold:#ffe79d;--felt:#353063;--mat:linear-gradient(145deg,#745eb0,#452f76);--picked:#973f79}
.av-stage{position:relative;background:linear-gradient(#4b91ad,#f2d294 45%,#c2e6e5)}
.av-anime .av-stage{background:linear-gradient(#8270dd,#f59dd1 40%,#ffdfc1)}
.av-stage>svg{width:100%}
.av-route{position:absolute;bottom:4%;left:8%;right:8%;display:flex;align-items:center;justify-content:space-between}
.av-route:before{content:'';position:absolute;height:5px;inset-inline:5%;background:linear-gradient(#bc7942,#ffeaad);box-shadow:0 2px #24102f8c}
.av-medal{z-index:1;display:grid;place-items:center;width:13%;max-width:58px;aspect-ratio:1;
 border-radius:50%;border:3px solid #bd915e;background:#193147;box-shadow:inset 0 0 0 2px #321e38,0 4px 2px #1d112d8f;
 color:#fff0bb;font:bold clamp(14px,4cqw,24px)/1 Georgia,serif}
.av-medal[data-result=current]{color:#753933;background:#ffe297;border-color:#fff4c5;box-shadow:0 0 0 3px #c07b3a,0 0 19px #ffcf6e}
.av-medal svg{width:75%}
.av-table [data-result=pass]{background:#0e7269;color:#fffae0}
.av-table [data-result=fail]{background:#a43348;color:#fff6dd}
.av-anime .av-medal{border-radius:35% 12%;border-color:#ffddb6}
.av-ribbon{display:flex;align-items:center;justify-content:center;gap:12px;font-size:13px;min-height:36px;background:#080c282f}
.av-ribbon:empty{display:none}
.av-report,.av-reject{border-radius:20px;padding:3px 7px;white-space:nowrap}
.av-leader{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;color:var(--gold)}
.av-picture{filter:drop-shadow(0 3px 2px #03062794)}
.av-crown{position:absolute;top:0;left:50%;width:34px;transform:translate(-50%,-15%) rotate(-8deg)}
.av-in{position:absolute;top:45%;right:0;font-size:11px;color:#4e250f;background:#ffdf80;padding:1px 4px;border-radius:4px 0 0 4px}
.av-table .av-seats .av-joined{background:linear-gradient(135deg,#208678,#115963);box-shadow:inset 0 0 0 2px var(--gold)}
.av-anime .av-seats .av-joined{background:linear-gradient(135deg,#a54980,#6d386b)}
.av-anime .av-seats .av-seat,#gmain .av-anime .av-seats .av-seat{border-radius:22px 6px}
.av-table .av-seat[aria-pressed=true]:after{content:'✓';position:absolute;right:4px;top:4px;color:#3c2514;background:#ffe5a0;
 border-radius:50%;width:23px;height:23px;display:grid;place-items:center}
.av-status{overflow-wrap:anywhere}
.av-prompt{min-height:65px}
#gmain .av-table .av-choice{padding:7px 14px;flex-direction:row-reverse;border:2px solid #ffd494;background:#146f67;
 color:#ffffec;box-shadow:inset 0 -3px #0c14294d,0 2px #0d1535}
#gmain .av-table .av-choice[data-choice=no]{background:#9a314b}
.av-choice svg{width:23px}
#gmain .av-table[data-phase=teamvote] .av-choice{border-radius:24px}
#gmain .av-table[data-phase=quest] .av-choice{min-height:58px;border-radius:5px;flex-direction:column-reverse;gap:2px}
@container(max-width:530px){
 .av-ribbon{gap:6px;font-size:12px}
 .av-medal{border-width:2px}
 .av-crown{width:26px}
 .av-seal{width:26px}
 #gmain .av-table .av-choice{padding-inline:10px}
 .av-prompt{min-height:58px}
}
@container(max-width:530px){
 .av-many .av-seats{grid-template-columns:repeat(4,minmax(0,1fr))}
 .av-many .av-seats:has(>:nth-child(10):last-child)>.av-seat:nth-child(9){grid-column:2}
 .av-many .av-seal{width:21px;top:0;right:0}
 .av-many .av-crown{width:20px}
 .av-many .av-in{font-size:10px}
}
"""
