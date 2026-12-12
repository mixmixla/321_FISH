"""Private-hand web table for 拉密."""
from boardgames.registry import GamePackage, register

register(GamePackage(name="rummikub", label="拉密", rules="games_pkg.rummikub:RummikubGame",
                     web_js=__name__ + ":WEB_JS", web_css=__name__ + ":WEB_CSS"))

WEB_JS = r"""
(()=>{
 const sessions=new WeakMap();
 function put(p,cls,text,tag='div'){
   const e=document.createElement(tag);
   e.className='rmk24-'+cls;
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
   if(room.room_id!==id||room.game!=='rummikub'||s.game!==room.game)return;
   const root=put(box,'table',null,'section');
   if(anime)root.classList.add('rmk24-anime');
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
     pv.hand.length===s.rack_size[uid]&&pv.hand.every(t=>t&&Number.isInteger(t.id)&&marks[t.c]&&Number.isInteger(t.n))&&Array.isArray(pv.staged);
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
   // A staged meld is private until the server moves it to table.
   box.parentElement?.querySelector('#glog')?.replaceChildren();
   const bag=put(head,'bag');
   label(bag,'牌袋剩余 '+s.bag+' 张');
   svg(bag,'0 0 44 42',anime?
     '<path d="M8 12L4 1L18 7H27L40 1L36 13Q42 36 31 39H13Q0 38 8 12Z" fill="#f9b4d9" stroke="#fff4c0" stroke-width="2"/><path d="M8 13H36M14 23V28M30 23V28" stroke="#372453" stroke-width="3"/><path d="M22 25L26 28L22 31L18 28Z" fill="#904b82"/>':
     '<path d="M10 2H34L29 11Q53 38 29 39H14Q-7 38 15 11Z" fill="#bc7341" stroke="#ffd68b" stroke-width="2"/><path d="M12 12H33M26 12L35 22" stroke="#ffe9b3" stroke-width="3"/><rect x="15" y="19" width="12" height="15" rx="2" fill="#fff0c3"/>');
   put(bag,'remaining',s.bag,'b');
   const seats=put(root,'seats');
   for(const u of s.players){
     const player=put(seats,'player');
     if(s.turn_uid===u&&!ended)player.classList.add('rmk24-active');
     put(player,'name',gnick(u)+(uid===u?' · 我':''),'span');
     const count=put(player,'count',s.rack_size[u],'b');
     label(count,'手牌 '+s.rack_size[u]+' 张');
     if(s.initial_ok[u])put(player,'passed','✓','span').title='已完成首任';
   }
   const mat=put(root,'mat');
   // Keep a draft during local repaints, never across a changed rack or turn.
   const signature=(active||local.awaiting&&seated&&uid===s.turn_uid&&!ended&&Array.isArray(pv?.hand))?pv.hand.map(t=>t.id).join(','):null;
   if(!signature||signature!==local.signature)local.chosen=new Map();
   local.signature=signature;
   const chosen=local.chosen;
   const groups=[];
   if(!s.table.length){
     const guide=put(mat,'empty');
     guide.setAttribute('aria-label','桌面暂无牌组');
     svg(guide,'0 0 240 72',placeholders(anime));
   }
   for(const [i,row] of s.table.entries()){
     const group=active&&s.initial_ok[uid]?control(mat,'row','接续第 '+(i+1)+' 组',()=>{
       if(legal([...row,...chosen.values()])&&chosen.size)submit({op:'extend',row:i,tiles:[...chosen.keys()]});
     }):put(mat,'row');
     group.dataset.row=i;
     put(group,'index',i+1,'span');
     const pieces=put(group,'pieces',null,'span');
     for(const t of ordered(row))tile(pieces,t);
     groups.push(group);
   }
   if(!own)return;
   const initial=s.initial_ok[uid];
   if(pv.staged.length){
     const staging=put(root,'staging');
     put(staging,'pending','暂存 '+pv.staged_pts+'/30','span');
     for(const row of pv.staged){
       const staged=put(staging,'pieces');
       for(const t of ordered(row))tile(staged,t);
     }
   }
   const rack=put(root,'rack');
   const dock=put(root,'dock');
   const sort=control(dock,'sort','按数字或花色整理手牌',()=>{
     local.byNumber=!local.byNumber;arrange();
   });
   const message=put(dock,'message');
   message.setAttribute('role','status');
   let rollback=false,clear,meld,end;
   if(active){
     clear=control(dock,'clear','清空选择',()=>{chosen.clear();refresh()});
     svg(clear,'0 0 36 36','<path d="M8 9L28 28M28 9L8 28" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="4"/>');
     meld=control(dock,'meld','把所选牌组成新组',()=>{
       if(legal([...chosen.values()]))submit({op:'meld',tiles:[...chosen.keys()]});
     });
     svg(meld,'0 0 54 44','<path d="M27 22V3M18 12L27 3L36 12" fill="none" stroke="currentColor" stroke-width="4"/>'+
       [3,20,37].map((x,i)=>'<rect x="'+x+'" y="23" width="14" height="19" rx="3" fill="currentColor"/><circle cx="'+(x+7)+'" cy="33" r="3" fill="'+['#b83640','#2062bf','#dc9628'][i]+'"/>').join(''));
     end=control(dock,'done','结束回合，未上桌时自动摸一张',()=>{
       if(chosen.size)return;
       if(pv.staged.length&&!rollback){
         rollback=true;
         message.textContent='收回暂存？';
         label(end,'确认收回暂存并结束回合');
         clear.disabled=false;
         return;
       }
       submit({op:'done'});
     });
     svg(end,'0 0 46 42','<path d="M4 21H31M19 8L32 21L19 34M40 5V37" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>');
   }
   function refresh(){
     rollback=false;
     for(const item of rack.children)item.setAttribute('aria-pressed',String(chosen.has(+item.dataset.id)));
     const selected=[...chosen.values()];
     const pts=selected.reduce((a,t)=>a+t.n,0);
     if(!active){
       message.textContent=initial?'已上桌':'首任 '+pv.staged_pts+'/30';
       return;
     }
     const valid=legal(selected);
     let any=false;
     for(const [i,row] of s.table.entries()){
       if(!initial)break;
       const good=chosen.size>0&&!!legal([...row,...selected]);
       groups[i].disabled=!good;
       if(good)any=true;
     }
     clear.disabled=!chosen.size;
     end.disabled=!!chosen.size;
     label(end,'结束回合，未上桌时自动摸一张');
     meld.disabled=!valid;
     message.textContent=valid?valid+' · '+(initial?pts+' 点':(pts+pv.staged_pts)+'/30'):
       any?'点亮组接续':chosen.size?'已选 '+chosen.size+' 张':initial?'已上桌':'首任 '+pv.staged_pts+'/30';
   }
   function arrange(){
     rack.replaceChildren();sort.replaceChildren();
     svg(sort,'0 0 46 40','<path d="M7 7H26M7 19H21M7 31H16M34 5V34L26 26M34 34L42 26" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>');
     sort.setAttribute('aria-pressed',String(!!local.byNumber));
     const sorted=[...pv.hand].sort((a,b)=>local.byNumber?a.n-b.n||a.id-b.id:a.id-b.id);
     for(const t of sorted){
       const b=tile(rack,t,()=>{
         if(!active||!live())return;
         if(chosen.has(t.id))chosen.delete(t.id);else chosen.set(t.id,t);
         refresh();
       });
       b.disabled=!active;
     }
     refresh();
   }
   arrange();
 }
 const marks={红:'●',黄:'▲',蓝:'◆',黑:'■'};
 const colors={红:'red',黄:'gold',蓝:'blue',黑:'ink'};
 function tile(parent,t,fn){
   const title=t.c+' '+t.n+'，牌号 '+t.id;
   const el=fn?control(parent,'tile',title,fn):put(parent,'tile',null,'span');
   label(el,title);
   el.dataset.id=t.id;el.dataset.color=colors[t.c];
   put(el,'value',t.n,'b');
   put(el,'mark',marks[t.c],'span');
   put(el,'serial','#'+t.id,'small');
   return el;
 }
 function ordered(row){return [...row].sort((a,b)=>a.n-b.n||a.id-b.id)}
 function legal(row){
   if(row.length<3)return '';
   const nums=new Set(row.map(t=>t.n)),colors=new Set(row.map(t=>t.c));
   if(nums.size===1&&colors.size===row.length&&row.length<=4)return '群';
   if(colors.size===1&&nums.size===row.length&&Math.max(...nums)-Math.min(...nums)===row.length-1)return '顺';
   return '';
 }
 function placeholders(anime){
   let d='';
   for(let i=0;i<3;i++){
     const x=65+i*39;
     d+='<rect x="'+x+'" y="9" width="32" height="53" rx="5" fill="none" stroke="currentColor" stroke-dasharray="4 3" stroke-width="2"/>';
     d+='<path d="M'+(x+16)+' 26v18m-9 -9h18" stroke="currentColor" stroke-width="2"/>';
   }
   if(anime)d+='<path d="M2 15L36 24L44 16L59 48L36 54L14 38L30 39L8 26L26 31ZM238 15L204 24L196 16L181 48L204 54L226 38L210 39L232 26L214 31Z" fill="currentColor"/>';
   return d;
 }
 GRENDER.rummikub=paint;
})();
"""

WEB_CSS = r"""
#gmain:has(.rmk24-table){max-height:calc(90dvh - 96px);min-height:0}
#gmain:has(.rmk24-table)~:is(#glog,#gpriv){display:none!important}
@media(max-width:540px){#gpanel .card:has(.rmk24-table){padding-inline:8px}}
.rmk24-table{container-type:inline-size;position:relative;isolation:isolate;max-width:750px;margin:auto;
  border-radius:16px;color:var(--cream);background:var(--felt);font:600 14px/1.35 system-ui,sans-serif;overflow:hidden}
.rmk24-table *{box-sizing:border-box}
.rmk24-table svg{display:block;pointer-events:none}
#gmain .rmk24-table button{background:none;color:inherit;box-shadow:none;border:none;border-radius:0;
  transform:none;transition:none;touch-action:manipulation;-webkit-tap-highlight-color:transparent;
  font:inherit;cursor:pointer;opacity:1;padding:0;margin:0;min-width:0;min-height:0}
#gmain .rmk24-table button:disabled{cursor:default}
#gmain .rmk24-table button:focus-visible{outline:3px solid #4ef8ff;outline-offset:-3px;z-index:5}
.rmk24-head{display:flex;align-items:center;gap:8px;background:#10102155;padding:6px 12px;min-height:38px}
.rmk24-turn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--gold);font-size:15px}
.rmk24-watch{font-size:12px}
.rmk24-table{--cream:#fff2ce;--gold:#ffdf93;--felt:#185042;--tray:#7b4328;--rim:#e4a657;--hot:#0c6c57;
 background:repeating-linear-gradient(26deg,#ffffff05 0 1px,transparent 1px 3px),radial-gradient(#29705c,#103d34)}
.rmk24-anime{--cream:#fff4ff;--gold:#ffec98;--felt:#281d55;--tray:#43356d;--rim:#cd9afe;--hot:#9e4382;
 background:radial-gradient(ellipse at 65% 25%,#6d55a4,#2a245c 65%)}
.rmk24-bag,.rmk24-player,.rmk24-seats,.rmk24-dock,.rmk24-staging,.rmk24-pieces,.rmk24-mat{display:flex;align-items:center}
.rmk24-bag{margin-left:auto;gap:4px;min-width:59px}
.rmk24-bag svg{width:36px}
.rmk24-seats{flex-wrap:wrap;gap:5px;padding:7px 10px;background:#03091d26}
.rmk24-player{gap:4px;flex:auto;min-width:93px;max-width:48%;justify-content:center;font-size:13px}
.rmk24-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rmk24-active .rmk24-name:before{content:'▶';color:var(--gold);font-size:10px;margin-right:3px}
.rmk24-count{background:#fff0ce;color:#4a3022;min-width:23px;text-align:center;padding:2px;border-radius:3px;
  box-shadow:-2px 2px #cd8a55;margin-inline:4px}
.rmk24-passed{color:#cfffb2}
.rmk24-mat{gap:7px;flex-wrap:wrap;justify-content:center;min-height:118px;padding:12px 7px;max-height:220px;overflow:auto}
.rmk24-empty{width:min(76%,285px);color:#f6eac374}
.rmk24-anime .rmk24-empty{color:#f5d4ff96}
.rmk24-row,#gmain .rmk24-table button.rmk24-row{display:flex;align-items:center;gap:6px;max-width:100%;border-radius:8px;
 padding:5px 8px;background:#10132f54;min-height:50px}
.rmk24-index{font-size:12px;color:var(--gold)}
.rmk24-pieces{gap:3px;flex-wrap:wrap}
.rmk24-staging{padding:7px 10px;background:#120c1d6b;border-top:1px dashed var(--gold);gap:10px;color:var(--gold);flex-wrap:wrap}
.rmk24-pending{font-size:13px}
.rmk24-rack{position:relative;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:15px 5px;
 padding:16px 12px 12px;border-block:4px solid var(--rim);
 background:repeating-linear-gradient(2deg,#efb36416 0 1px,transparent 1px 5px),linear-gradient(100deg,#633722,#9f603a,#62351e);
 box-shadow:inset 0 6px 12px #3a1b18aa}
.rmk24-anime .rmk24-rack{background:repeating-linear-gradient(115deg,#ab90e417 0 5px,transparent 5px 13px),linear-gradient(115deg,#3c3068,#69498b,#37295f);
 box-shadow:inset 0 0 18px #cf83da}
.rmk24-table [data-color=red]{--tone:#b0212a;--candy:#fb9aa4}
.rmk24-table [data-color=blue]{--tone:#1356a0;--candy:#8aceff}
.rmk24-table [data-color=gold]{--tone:#9c5800;--candy:#ffd651}
.rmk24-table [data-color=ink]{--tone:#23232c;--candy:#c4b8de}
.rmk24-table .rmk24-tile,#gmain .rmk24-table button.rmk24-tile{display:flex;align-items:center;justify-content:center;position:relative;
 background:linear-gradient(135deg,#fffef5,#f8e9ca);color:var(--tone);
 border-radius:6px;box-shadow:inset 0 0 0 2px #fff8de,0 3px 0 #bb995f,1px 5px 4px #21131a88;
 font:900 21px/1 Arial,sans-serif;min-width:29px;height:40px;padding:0 2px 10px}
#gmain .rmk24-table button.rmk24-tile{height:clamp(58px,11cqw,78px);font-size:clamp(23px,5.7cqw,35px);padding-bottom:13px}
.rmk24-serial,.rmk24-mark{position:absolute;bottom:3px;font:700 10px/1 system-ui,sans-serif}
.rmk24-serial{right:4px;color:#584e46}
.rmk24-mark{left:4px;font-size:12px}
.rmk24-pieces .rmk24-tile{min-width:33px;height:43px}
.rmk24-table .rmk24-pieces .rmk24-serial{font-size:8px;right:3px;bottom:4px;letter-spacing:-.3px}
.rmk24-table .rmk24-pieces .rmk24-mark{font-size:8px;left:3px;bottom:4px}
.rmk24-anime .rmk24-tile,#gmain .rmk24-anime button.rmk24-tile{border-radius:18% 18% 30% 30%;background:linear-gradient(155deg,#fff 20%,var(--candy));
 box-shadow:inset 0 0 0 2px var(--candy),inset 0 0 0 3px #fffdff,0 3px var(--candy),0 5px 6px #170a38}
.rmk24-anime .rmk24-value{text-shadow:0 2px #fffbfd}
.rmk24-anime .rmk24-rack .rmk24-tile:before{content:'';position:absolute;top:-9px;left:1px;right:1px;height:16px;
 background:var(--candy);clip-path:polygon(0 70%,8% 0,39% 66%,61% 66%,92% 0,100% 70%,93% 96%,78% 68%,21% 68%,7% 96%)}
.rmk24-anime .rmk24-serial{color:#3b2856;right:5px;bottom:5px}
.rmk24-anime .rmk24-rack .rmk24-mark{bottom:5px;left:5px}
#gmain .rmk24-table button.rmk24-tile[aria-pressed=true]{transform:translateY(-7px);outline:3px solid #ffe274;box-shadow:0 2px #fff9d6,0 5px #b76b2e,0 8px 6px #341a26ad}
#gmain .rmk24-table button.rmk24-tile[aria-pressed=true]:after{content:'✓';position:absolute;right:-1px;top:-3px;background:#075b4c;color:white;
 border-radius:50%;font:900 12px/16px system-ui;width:16px;height:16px}
#gmain .rmk24-table button.rmk24-row:enabled{box-shadow:0 0 0 2px var(--gold);background:var(--hot)}
#gmain .rmk24-table button.rmk24-row:enabled:after{content:'+';font-size:22px;color:var(--gold)}
.rmk24-dock{gap:8px;min-height:60px;padding:8px 12px;background:#10111f60}
.rmk24-message{flex:1;text-align:center;font-size:13px;color:var(--gold)}
#gmain .rmk24-table .rmk24-dock button{display:grid;place-items:center;width:48px;min-height:46px;flex:none;color:var(--cream);border-radius:12px;
 background:var(--hot);box-shadow:inset 0 0 0 1px #ffeab8aa,0 3px #15112666}
#gmain .rmk24-table .rmk24-dock button:is(.rmk24-sort,.rmk24-clear){background:#06072238;width:44px}
#gmain .rmk24-table .rmk24-dock button.rmk24-meld{width:58px;color:#472f21;background:var(--gold)}
#gmain .rmk24-anime .rmk24-dock button{border-radius:20px 7px}
#gmain .rmk24-table .rmk24-dock button:disabled{opacity:.44}
.rmk24-dock svg{width:70%}
@media(hover:hover){#gmain .rmk24-table button.rmk24-tile:enabled:hover{outline:2px solid #44ffe1}}
@container(min-width:660px){.rmk24-rack{grid-template-columns:repeat(14,minmax(0,1fr));gap:17px 5px}
 #gmain .rmk24-table button.rmk24-tile{font-size:26px;height:64px}}
@container(max-width:520px){
 .rmk24-rack{padding-inline:5px;gap:17px 4px}
 .rmk24-mat{min-height:103px;max-height:212px}
 .rmk24-dock{padding-inline:6px;gap:5px}
 .rmk24-message{font-size:12px}
 .rmk24-serial{font-size:9px;right:3px}
 .rmk24-mark{font-size:10px;left:3px}
}
@container(max-width:330px){.rmk24-rack{grid-template-columns:repeat(6,minmax(0,1fr))}.rmk24-message{font-size:11px}}
"""
