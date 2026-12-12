"""A numbered puzzle board; the secret and legal interval remain server-owned."""
from boardgames.arcade_halloween import art,box,text,hit

ATLAS='arcade-numbers.webp'
INK,PAPER,PLUM,TEAL,GOLD='#33494b','#f5efdf','#60405d','#356e69','#b99853'


def member(st,ui):
    r=ui.get('room') or {};me=ui.get('me')
    return me is not None and me in r.get('players',[int(u) for u in st.get('scores',{})]) and me not in r.get('spectators',[])


def allowed(st,ui,n):
    if not member(st,ui) or ui.get('connected',True) is False or (ui.get('room') or {}).get('status','playing')!='playing':return False
    if st.get('status')=='await_secret':return ui.get('me')==st.get('owner_uid') and 1<=n<=100
    return st.get('status')=='playing' and st.get('low',1)<=n<=st.get('high',100)


def choose(ui,n):
    st=ui.get('state') or {}
    if allowed(st,ui,n):ui['submit']({'secret' if st.get('status')=='await_secret' else 'guess':n})


def key(ui,delta=None):
    if ui.get('game')!='guess_number':return
    st=ui.get('state') or {};low,high=(1,100) if st.get('status')=='await_secret' else (st.get('low',1),st.get('high',100))
    n=ui.get('number_focus',(low+high)//2)
    if delta is None:choose(ui,n)
    else:
        n=max(low,min(high,n+delta));ui.update(number_focus=n,number_page=(n-1)//25);ui.get('repaint',lambda:None)()
    return 'break'


def paint(cv,st,me,nick,submit,repaint,ui,priv,w,h):
    context=(ui.get('_room_context'),st.get('round'),me)
    if ui.get('number_context')!=context:ui.update(number_context=context,number_page=0,number_focus=50)
    ui['number_hits']=[]
    if isinstance(getattr(cv,'_w',None),str):
        cv._number_ui=ui
        if not getattr(cv,'_number_keys',False):
            for name,delta in (('Left',-1),('Right',1),('Up',-5),('Down',5)):
                cv.bind('<'+name+'>',lambda e,d=delta:key(cv._number_ui,d),add='+')
            cv.bind('<Return>',lambda e:key(cv._number_ui),add='+');cv._number_keys=True
    low,high=st.get('low',1),st.get('high',100);phase=st.get('status');own=member(st,ui) and me==st.get('owner_uid')
    box(cv,(0,0,w,h),PAPER,PAPER);box(cv,(0,0,w,54),PLUM,PLUM)
    text(cv,14,18,'秘数社 / 猜数字',14,PAPER,bold=True)
    label=('选择一个数字锁入密匣' if own else '等待出题者锁入数字') if phase=='await_secret' else ('命中 '+str(st.get('secret'))+' · '+nick(st.get('correct_uid'))+' +1分' if phase=='round_end' else '点数字牌猜测 · 合法区间 '+str(low)+'—'+str(high))
    text(cv,14,42,label,9,'#dfcfa6')
    text(cv,14,76,low,14,TEAL,bold=True);text(cv,w-14,76,high,14,TEAL,'e',True)
    cv.create_line(48,77,w-48,77,fill='#d7cbb0',width=8)
    cv.create_line(48+(w-96)*(low-1)/99,77,48+(w-96)*(high-1)/99,77,fill=TEAL,width=8)
    guess=st.get('last_guess') or {}
    text(cv,w/2,97,(str(guess.get('val'))+' '+{'low':'偏低 ↑','high':'偏高 ↓','hit':'命中 ✓'}.get(guess.get('dir'),'') if guess else '1—100数字牌 · 每页25张'),9,INK,'center')
    left=w*.31
    art(cv,ATLAS,0 if own else 1,2,2,(12,112,left,h-73))
    art(cv,ATLAS,2,2,2,(left/2-15,h-137,left/2+40,h-82),contain=True)
    text(cv,12,h-58,('出题席' if own else '玩家席' if member(st,ui) else '旁观席'),9,PLUM,bold=True)
    scores=st.get('scores') or {};score=scores.get(me,scores.get(str(me),0))
    text(cv,12,h-39,'我的积分 '+str(score),9,INK)
    bx=left+13;bw=w-bx-12;tw=(bw-12)/5;th=(h-177)/5;page=max(0,min(3,ui.get('number_page',0)))
    if phase=='playing' and not any(low<=n<=high for n in range(page*25+1,page*25+26)):
        page=(low-1)//25;ui['number_page']=page
    if phase=='round_end' and st.get('secret') is not None:page=(st['secret']-1)//25
    for i in range(25):
        n=page*25+i+1;x=bx+i%5*(tw+3);y=111+i//5*(th+3);rect=(x,y,x+tw,y+th)
        can=allowed(st,ui,n);live=phase=='await_secret' or low<=n<=high
        box(cv,(x+1,y+2,x+tw+1,y+th+2),'#c8bc9f','#c8bc9f')
        won=phase=='round_end' and n==st.get('secret')
        box(cv,rect,'#eed08d' if won else '#fffcf0' if live else '#dfdfd0',TEAL if won else GOLD if n==ui.get('number_focus') else '#c0ae82',3 if won else 2 if n==ui.get('number_focus') else 1)
        text(cv,x+tw/2,y+th/2,n,14,INK if live else '#a8aa98','center',True)
        if not live:cv.create_line(x+7,y+th/2,x+tw-7,y+th/2,fill='#a8aa98')
        if can:ui['number_hits'].append((*rect,'number',n))
    for p in range(4):
        x=bx+p*bw/4;rect=(x,h-50,x+bw/4-4,h-23)
        box(cv,rect,'#d9c695' if p==page else '#e9dfc6','#c1ab77')
        text(cv,(rect[0]+rect[2])/2,h-36,f'{p*25+1}—{p*25+25}',8,INK,'center',p==page)
        ui['number_hits'].append((*rect,'page',p))
    text(cv,12,h-11,'点牌提交 · 方向键选牌，Enter确认 · 灰牌已排除',8,'#75806e')


def click(ui,x,y):
    for rect in ui.get('number_hits',[]):
        if not hit(rect[:4],x,y):continue
        if rect[4]=='page':ui['number_page']=rect[5];ui.get('repaint',lambda:None)()
        else:choose(ui,rect[5])
        return


WEB_JS=r"""
const NumberTable=(()=>{
 function el(tag,cls,value){const e=document.createElement(tag);e.className=cls||'';if(value!=null)e.textContent=value;return e;}
 function art(i,label){const e=el('span','number-art');e.style.backgroundPosition=(i%2*100)+'% '+(Math.floor(i/2)*100)+'%';e.setAttribute('role','img');e.setAttribute('aria-label',label);return e;}
 function member(s){const r=state.gst&&state.gst.room||{};return (r.players||Object.keys(s.scores||{}).map(Number)).includes(state.uid)&&!(r.spectators||[]).includes(state.uid);}
 function allowed(s,n){const r=state.gst&&state.gst.room||{};return r.status==='playing'&&member(s)&&(s.status==='await_secret'?s.owner_uid===state.uid&&n>=1&&n<=100:s.status==='playing'&&n>=s.low&&n<=s.high);}
 function render(box,s){
  const r=state.gst&&state.gst.room||{},context=JSON.stringify([state.groom,r.round,s.round,state.uid]),own=member(s)&&s.owner_uid===state.uid;if(state.numberContext!==context){state.numberContext=context;state.numberPage=0;}
  const captured={room:state.gst&&state.gst.room,round:state.gst&&state.gst.room&&state.gst.room.round,uid:state.uid,token:state.token,rid:state.groom};const current=()=>state.gst&&state.gst.room===captured.room&&state.gst.state===s&&state.gst.room.round===captured.round&&state.uid===captured.uid&&state.token===captured.token&&state.groom===captured.rid;
  // The server keeps the previous bounds until the next secret is set.
  const setting=s.status==='await_secret',ended=s.status==='round_end';
  const lo=setting?1:s.low,hi=setting?100:s.high;
  const visible=p=>p*25+25>=lo&&p*25+1<=hi;
  let page=state.numberPage||0;
  if(!visible(page))page=Math.floor((lo-1)/25);
  if(ended&&s.secret!=null)page=Math.floor((s.secret-1)/25);
  const root=el('section','number-table'),last=s.last_guess;
  const range=el('div','number-range'),track=el('div','number-track'),fill=el('i');
  range.setAttribute('aria-label','可选范围 '+lo+' 到 '+hi);
  fill.style.left=((lo-1)/99*100)+'%';fill.style.width=((hi-lo)/99*100)+'%';
  track.append(fill);range.append(el('b','',lo),track,el('b','',hi));
  const hint=el('strong','number-hint',setting?(own?'请锁入秘数':'等待出题'):ended?
    s.secret+' ✓ '+gnick(s.correct_uid)+' +1':last?
    last.val+(last.dir==='low'?' 偏低 ↑':' 偏高 ↓'):'猜一个数');
  hint.setAttribute('role','status');
  const meter=el('header','number-meter');
  meter.append(range,hint);
  const role=el('aside','number-role');
  if(gameAppearance()==='anime'){
    const portrait=art(own?0:1,own?'出题者':'解谜者');
    portrait.style.backgroundSize='307.6923% 200%';
    portrait.style.backgroundPosition=(own?'12.963%':'87.037%')+' 0%';
    role.append(portrait);
  }
  role.append(el('span','',member(s)?(own?'出题':'玩家')+' · '+(s.scores?.[state.uid]||0)+' 分':'观战'));
  const board=el('div','number-board'),tabs=el('div','number-tabs');
  board.setAttribute('role','group');board.setAttribute('aria-label',setting?'密封数字':'猜数字');
  for(let p=0;p<4;p++){
    const b=el('button',p===page?'chosen':'',p*25+1+'–'+(p*25+25));
    b.type='button';b.dataset.page=p;b.disabled=!visible(p);
    b.setAttribute('aria-pressed',String(p===page));
    b.onclick=()=>{
      if(!current())return;
      state.numberPage=p;renderGamePanel();
      box.querySelector('.number-tabs .chosen')?.focus();
    };
    tabs.append(b);
  }
  for(let i=0;i<25;i++){
    const n=page*25+i+1,won=ended&&n===s.secret;
    const b=el('button','number-card'+(n<lo||n>hi?' excluded':'')+(won?' hit':''),n);
    b.type='button';b.dataset.value=n;b.disabled=!allowed(s,n);
    b.setAttribute('aria-label',(setting?'密封数字 ':'猜数字 ')+n+(won?' 命中':''));
    b.onclick=()=>{
      if(current()&&state.numberContext===context&&allowed(s,n))
        gameAPI('action',{room_id:state.groom,action:{[setting?'secret':'guess']:n}});
    };
    board.append(b);
  }
  root.append(role,meter,tabs,board);box.append(root);
 }
 return {render};
})();
"""

WEB_CSS=r"""
#gmain:has(.number-table){max-height:calc(90dvh - 115px)}
#gmain:has(.number-table)~#glog{display:none}
.number-table{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;max-width:530px;margin:auto;padding:18px;border:3px ridge #c8b692;border-radius:19px;background:linear-gradient(145deg,#365e5a,#193633);box-shadow:inset 0 0 0 4px #193934;color:#fff6de}
.number-role{grid-area:1/2;text-align:center;font-size:13px}
.number-meter{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.number-range{display:flex;align-items:center;gap:12px;flex:1 1 160px;padding:8px 12px;background:#132b2a;border-radius:9px;box-shadow:inset 0 2px 5px #071917,0 1px #81a199;color:#ffe6a2;font:bold 23px monospace}
.number-track{position:relative;flex:1;height:21px;background:repeating-linear-gradient(90deg,#e9deb390 0 1px,transparent 1px 5%) left bottom/100% 6px no-repeat,linear-gradient(#3c524d,#3c524d) center/100% 4px no-repeat}
.number-track i{position:absolute;top:8px;height:5px;min-width:1px;background:#ffd789;box-shadow:0 0 6px #fdae45}
.number-track i:before,.number-track i:after{content:"";position:absolute;width:5px;height:13px;top:-4px;border-radius:1px;background:#ffe4ad;left:-2px}
.number-track i:after{left:auto;right:-2px}
.number-hint{flex:1 0 105px;text-align:center;font-size:15px;overflow-wrap:anywhere;background:repeating-linear-gradient(#fff6db 0 17px,#e8ddbe 17px 18px);padding:9px 4px;color:#843f24;box-shadow:1px 2px 4px #1116;transform:rotate(-2deg)}
.number-board,.number-tabs{grid-column:1/-1;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:9px}
.number-tabs{grid-template-columns:repeat(4,minmax(0,1fr));gap:5px}
#gmain .number-tabs button{padding:0;min-height:42px;border-radius:6px;border:1px solid #86a6a1;background:#24413f;color:#fcf6df;font:600 14px sans-serif;box-shadow:none}
#gmain .number-tabs button.chosen{background:#fbd28c;color:#253a35;border-color:#ffedbd;box-shadow:inset 0 -3px #bd8e4e}
#gmain .number-card{height:clamp(45px,7.4dvh,74px);padding:0;border-radius:11px;border:1px solid #fffbeb;background:linear-gradient(#fffdf4,#e3dccc);color:#273c39;font:bold 25px Georgia,serif;box-shadow:inset 0 -4px #c6bca6,0 3px 2px #122825}
#gmain .number-table button:disabled{opacity:1;cursor:default;transform:none}
#gmain .number-table button:focus-visible,#gmain .number-table button:enabled:hover{outline:3px solid #ffcf61;outline-offset:2px;opacity:1}
[data-game-appearance=anime] .number-table{grid-template-columns:27% 1fr;max-width:640px;background:radial-gradient(ellipse at 50% 0,#905998,transparent 65%),#292448;box-shadow:inset 0 0 0 4px #442349;border-color:#ffd89c;border-radius:22px 5px}
[data-game-appearance=anime] .number-role{grid-area:1/1/4/2;align-self:stretch;display:flex;flex-direction:column;justify-content:center;gap:12px;color:#ffe1a6;font-weight:bold}
.number-art{display:block;aspect-ratio:.65;border-radius:80px 80px 8px 8px;background:url("/game-art/arcade-numbers.webp");box-shadow:0 0 0 2px #f3cd92,0 0 0 5px #513358,0 0 0 6px #c29d6f}
[data-game-appearance=anime] .number-tabs,[data-game-appearance=anime] .number-board{grid-column:2}
[data-game-appearance=anime] .number-range{background:#28224b;box-shadow:inset 0 0 0 1px #dbab77;border-radius:35px}
[data-game-appearance=anime] .number-track i:before,[data-game-appearance=anime] .number-track i:after{height:10px;width:10px;transform:rotate(45deg);top:-3px;left:-5px}
[data-game-appearance=anime] .number-track i:after{left:auto;right:-5px}
[data-game-appearance=anime] #gmain .number-tabs button:not(.chosen){background:#45305b;border-color:#ba92bf}
[data-game-appearance=anime] #gmain .number-card{position:relative;border:2px solid #ffc984;border-radius:35% 6px;background:radial-gradient(ellipse,#fff2f9 45%,#ffd1e2 69%,#c66e9d 70%);color:#652b60;box-shadow:inset 0 0 0 2px #935783,0 3px #27132d}
[data-game-appearance=anime] .number-card:before,[data-game-appearance=anime] .number-card:after{content:"✦";position:absolute;top:-5px;right:-3px;font:16px serif;color:#fff4bd;text-shadow:0 1px 2px #622656}
[data-game-appearance=anime] .number-card:after{top:auto;bottom:-5px;left:-3px;right:auto}
#gmain .number-table button.excluded,#gmain .number-table .number-tabs button:disabled{background:#151c256b;color:#c2c8ca;box-shadow:none;border:1px solid #90919966;text-decoration:line-through}
.number-card.excluded:before,.number-card.excluded:after{display:none}
#gmain .number-table button.hit{background:#ffdc76;color:#422612;outline:3px solid white}
@media(max-width:630px){
 .number-table,[data-game-appearance=anime] .number-table{grid-template-columns:minmax(0,1fr) 68px;gap:10px;padding:12px}
 [data-game-appearance=anime] .number-role{grid-area:1/2;align-items:center;gap:6px}
 .number-art{width:55px;aspect-ratio:.8}
 .number-role{font-size:12px}
 .number-meter{gap:6px}
 .number-range{padding:6px 10px;font-size:20px}
 .number-hint{padding:6px}
 [data-game-appearance=anime] .number-tabs,[data-game-appearance=anime] .number-board{grid-column:1/-1}
 .number-board{gap:8px}
 #gmain .number-card{height:clamp(44px,6.7dvh,60px);font-size:21px}
 #gmain .number-tabs button{font-size:12px}
}
"""
