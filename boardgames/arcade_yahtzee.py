"""A yacht-club dice tray and writable scorebook, with rule-owned previews."""
from boardgames.arcade_halloween import _Scaled, art, box, text, hit
from games_pkg.yahtzee import CATS, CAT_CN

ATLAS="arcade-yacht.webp"
NAVY, PAPER, GOLD, INK = "#1c344b", "#fff7e6", "#bb914a", "#243c52"
PIPS={1:((1,1),),2:((0,0),(2,2)),3:((0,0),(1,1),(2,2)),
      4:((0,0),(2,0),(0,2),(2,2)),5:((0,0),(2,0),(1,1),(0,2),(2,2)),
      6:((0,0),(2,0),(0,1),(2,1),(0,2),(2,2))}


def active(st,ui):
    room=ui.get("room") or {};me=ui.get("me")
    return (ui.get("connected",True) is not False and me in st.get("players",[])
            and me not in room.get("spectators",[]) and st.get("turn_uid")==me
            and st.get("winner_uid") is None and st.get("status")=="playing"
            and room.get("status","playing")=="playing")


def die(cv,x,y,size,value,kept=False):
    box(cv,(x,y,x+size,y+size),"#fffdf1",GOLD if kept else "#c5bc9d",3 if kept else 1)
    for px,py in PIPS.get(value,()):
        cx=x+size*(.24+px*.26);cy=y+size*(.24+py*.26);r=max(1.5,size*.067)
        cv.create_oval(cx-r,cy-r,cx+r,cy+r,fill=INK,outline="")


def paint(cv,st,me,nick,submit,repaint,ui,priv,w,h):
    if h<450:
        paint(_Scaled(cv,h/450),st,me,nick,submit,repaint,ui,priv,w,450)
        ui["yacht_hits"]=[(a,b*h/450,c,d*h/450,kind,value) for a,b,c,d,kind,value in ui["yacht_hits"]]
        return
    ui["yacht_hits"]=[]
    context=(ui.get("_room_context"),st.get("round"),st.get("turn_uid"))
    if ui.get("yacht_context")!=context:ui["yacht_keep"]=set();ui["yacht_context"]=context
    keep=ui.setdefault("yacht_keep",set());members=st.get("players") or []
    owner=ui.get("yacht_owner",me if me in members else st.get("turn_uid"))
    if owner not in members:owner=members[0] if members else None
    ui["yacht_owner"]=owner
    enabled=active(st,ui);ended=st.get("winner_uid") is not None or st.get("status")=="ended"
    box(cv,(0,0,w,h),PAPER,PAPER);box(cv,(0,0,w,54),NAVY,NAVY)
    text(cv,14,19,"航海社 / 快艇骰子",14,PAPER,bold=True)
    message=(nick(st.get("winner_uid"))+" 获胜") if ended else "第 "+str(st.get("round",1))+" 动 · "+("轮到你" if enabled else "轮到 "+nick(st.get("turn_uid")))
    text(cv,14,42,message,9,"#d7c598")
    # Player tabs select whose physical scorebook is open; only mine can be written.
    width=(w-24)/max(1,len(members))
    for i,u in enumerate(members):
        x=12+i*width;rect=(x,61,x+width-4,118)
        box(cv,rect,"#e7dfc6" if u==owner else "#f2ead8",GOLD if u==me else "#cfc5ad",2 if u==owner else 1)
        if width>=95:art(cv,ATLAS,i%2,2,2,(x+3,64,x+42,103))
        text(cv,x+width/2,109,nick(u)[:5]+("·我" if u==me else "")+" "+str((st.get("totals") or {}).get(str(u),0)),8,INK,"center",u==st.get("turn_uid"))
        ui["yacht_hits"].append((*rect,"owner",u))
    tray=(12,128,w-96,250);box(cv,tray,"#24485c","#bca677",3)
    box(cv,(18,135,w-102,243),"#294d61","#587482")
    ds=min(76,(w-122)/5-4);start=(12+w-96-5*ds-4*5)/2
    dice=st.get("dice") or [1]*5
    for i,value in enumerate(dice):
        x=start+i*(ds+5);y=154-(8 if i in keep else 0)
        box(cv,(x+2,y+4,x+ds+2,y+ds+4),'#17364a','#17364a')
        die(cv,x,y,ds,value if st.get("rolled") else None,i in keep)
        if i in keep:text(cv,x+ds/2,141,"保留",8,GOLD,"center",True)
        if enabled and st.get("rolled") and st.get("rolls_left",0)>0:
            ui["yacht_hits"].append((x,y,x+ds,y+ds,"keep",i))
    cup=(w-91,130,w-7,249);art(cv,ATLAS,2,2,2,(w-93,135,w-9,229),contain=True)
    can_roll=enabled and (not st.get("rolled") or st.get("rolls_left",0)>0)
    text(cv,w-49,242,"重掷" if st.get("rolled") else "掷骰",10,INK if can_roll else "#8e958f","center",True)
    if can_roll:ui["yacht_hits"].append((*cup,"roll",None))
    text(cv,14,267,"余 "+str(st.get("rolls_left",0))+" 次重掷 · 点骰面保留，点骰盅掷骰",9,INK)
    scores=(st.get("scores") or {}).get(str(owner),{});upper=sum(scores.get(c) or 0 for c in "123456")
    text(cv,14,288,nick(owner)+"的计分纸"+(" · 点落笔格记分" if owner==me else " · 只读"),10,INK,bold=True)
    text(cv,w-14,288,f"上区 {upper}/63",9,INK,"e")
    paper=(12,301,w-12,h-24);box(cv,(15,304,w-9,h-21),'#c8b68d','#b39c70')
    box(cv,paper,'#fffdf2','#c9b98e')
    middle=w*.47;cv.create_line(middle,305,middle,h-28,fill='#cdbd98')
    for column,subset in enumerate((CATS[:6],CATS[6:])):
        left=18 if column==0 else middle+8;right=middle-8 if column==0 else w-20
        text(cv,left,312,'上区 · 点数' if column==0 else '组合区',8,INK,bold=True)
        rh=(h-344)/len(subset)
        for i,cat in enumerate(subset):
            y=324+i*rh;value=scores.get(cat);writable=enabled and owner==me and st.get('rolled') and value is None
            cv.create_line(left,y+rh-1,right,y+rh-1,fill='#dfd5b9')
            if cat in '123456':
                ds2=min(13,rh-3);die(cv,left,y+1,ds2,int(cat))
            else:
                icon={'three':'•••','four':'••••','house':'3+2','small':'1…4','large':'1…5','yahtzee':'5同','chance':'Σ'}[cat]
                text(cv,left,y+rh/2,icon,7,'#7e735b')
            text(cv,left+27,y+rh/2,CAT_CN[cat],8,INK)
            field=(right-39,y+1,right,y+rh-2)
            if writable:box(cv,field,'#eef1dc','#c8bb92')
            preview=(st.get('preview') or {}).get(cat)
            label=str(value) if value is not None else str(preview) if writable and preview is not None else '·'
            text(cv,right-7,y+rh/2,label,10 if value is not None else 9,INK if value is not None else '#78906a','e',value is not None)
            if writable:ui['yacht_hits'].append((left,y,right,y+rh-1,'score',cat))
    text(cv,14,h-9,'13 分类 · 上区 ≥63 奖励35分 · 已记分为墨迹，浅色为试算',8,'#68776d')


def click(ui,x,y):
    st=ui.get("state") or {}
    for rect in ui.get("yacht_hits",[]):
        if not hit(rect[:4],x,y):continue
        kind,value=rect[4:]
        if kind=="owner":ui["yacht_owner"]=value;ui["repaint"]();return
        if not active(st,ui):return
        if kind=="keep" and st.get("rolled") and st.get("rolls_left",0)>0:
            keep=ui.setdefault("yacht_keep",set());keep.symmetric_difference_update({value});ui["repaint"]()
        elif kind=="roll":
            if not st.get("rolled"):ui["submit"]({"op":"roll"})
            elif st.get("rolls_left",0)>0:ui["submit"]({"op":"reroll","keep":sorted(ui.get("yacht_keep") or ())})
        elif kind=="score" and st.get("rolled") and ui.get("yacht_owner")==ui.get("me") and (st.get("scores") or {}).get(str(ui.get("me")),{}).get(value) is None:
            ui["submit"]({"op":"score","cat":value})
        return


WEB_JS=r"""
const YachtTable=(()=>{
 const cats=['1','2','3','4','5','6','three','four','house','small','large','yahtzee','chance'];
 const names={'1':'1点','2':'2点','3':'3点','4':'4点','5':'5点','6':'6点',three:'三条',four:'四条',house:'葫芦',small:'小顺',large:'大顺',yahtzee:'快艇',chance:'任意'};
 const pips={1:[[1,1]],2:[[0,0],[2,2]],3:[[0,0],[1,1],[2,2]],4:[[0,0],[2,0],[0,2],[2,2]],5:[[0,0],[2,0],[1,1],[0,2],[2,2]],6:[[0,0],[2,0],[0,1],[2,1],[0,2],[2,2]]};
 function el(tag,cls,label){const e=document.createElement(tag);e.className=cls||'';if(label!=null)e.textContent=label;return e;}
 function art(i,label){const e=el('span','yacht-art');e.style.backgroundPosition=(i%2*100)+'% '+(Math.floor(i/2)*100)+'%';e.setAttribute('role','img');e.setAttribute('aria-label',label);return e;}
 const combinations={three:'至少三同 · 总和',four:'至少四同 · 总和',house:'三同＋一对 · 25',small:'四连号 · 30',large:'五连号 · 40',yahtzee:'五同点 · 50',chance:'五骰总和'};
 // Each group is a pattern, not a simulated throw. Brackets separate the two ranks in a house.
 const patterns={three:[[3,3,3]],four:[[4,4,4,4]],house:[[3,3,3],[2,2]],
  small:[[1,2,3,4]],large:[[1,2,3,4,5]],yahtzee:[[5,5,5,5,5]],chance:[[2,6,1,3,5]]};
 function face(value){
  const square=el('i','yacht-face');square.setAttribute('aria-hidden','true');
  for(const [x,y] of pips[value]||[]){
   const dot=el('i','yacht-pip');
   dot.style.left=(22+28*x)+'%';dot.style.top=(22+28*y)+'%';square.append(dot);
  }
  return square;
 }
 function pattern(cat){
  const icon=el('span','yacht-pattern pattern-'+cat);
  for(const group of patterns[cat]||[[Number(cat)]]){
   const run=el('span','yacht-group');
   group.forEach((v,i)=>{const die=face(v);die.style.setProperty('--i',i);run.append(die);});
   icon.append(run);
  }
  return icon;
 }
 let disclosureRoom='',openHelp=false,openLog=false;
 let pending=null,selectionTurn='',lastFrame='',held=new Set();
 function render(box,s){
  const room=state.gst.room, uid=state.uid, token=state.token, rid=room.room_id;
  const roomRound=room.round;
  const turn=JSON.stringify([rid,roomRound,s.round,s.turn_uid,uid,token]);
  const frame=JSON.stringify([turn,s.rolled,s.rolls_left]);
  const justRolled=selectionTurn===turn && !!pending && lastFrame===pending && frame!==pending && s.rolled;
  if(selectionTurn!==turn){selectionTurn=turn;held=new Set();}
  lastFrame=frame;
  if(pending && pending!==frame)pending=null;
  const members=s.players||[], anime=gameAppearance()==='anime', rolled=!!s.rolled;
  if(!members.includes(state.yachtOwner))state.yachtOwner=members.includes(uid)?uid:s.turn_uid;
  const owner=state.yachtOwner, scores=s.scores[String(owner)]||{};
  const root=el('section','yacht-table'+(anime?' yacht-lab':''));
  const current=()=>root.isConnected && state.groom===rid && state.uid===uid && state.token===token &&
    state.gst?.room===room && room.round===roomRound && state.gst.state===s;
  const active=members.includes(uid) && !(room.spectators||[]).includes(uid) && uid===s.turn_uid &&
    s.status==='playing' && room.status==='playing' && s.winner_uid==null && state.groom===rid;
  const canAct=()=>current() && active && pending!==frame && !document.querySelector('#gmain').inert &&
    (!state.es || state.es.readyState===EventSource.OPEN);
  async function submit(action){
   if(!canAct())return;
   pending=frame;
   root.querySelectorAll('.yacht-die,.yacht-cup,.yacht-cell').forEach(b=>b.disabled=true);
   try{
    const reply=await gameAPI('action',{room_id:rid,action});
    if(reply.ok)return; // A fresh authoritative frame releases the controls.
   }catch(error){showStatus('动作未确认，请核对牌桌后重试');}
   if(pending===frame){
    pending=null;
    if(state.groom===rid && state.uid===uid && state.token===token)renderGamePanel();
   }
  }
  const enabled=active && pending!==frame;
  const ended=s.winner_uid!=null;
  const key=JSON.stringify([rid,roomRound,uid]);
  if(disclosureRoom!==key){disclosureRoom=key;openHelp=false;openLog=false;}
  root.classList.toggle('yacht-finished',ended);
  root.setAttribute('aria-label','快艇骰子 · '+(ended?gnick(s.winner_uid)+' 获胜':'第 '+s.round+' 动，轮到 '+gnick(s.turn_uid)));
  // Allow the two informational disclosures on a finished board.
  // The host disables every button after render. Native summaries remain accessible.
  if(ended)box.inert=false;
  const seats=el('div','yacht-seats');
  members.forEach((u,i)=>{
   const currentTurn=!ended && u===s.turn_uid, won=ended && u===s.winner_uid;
   const seat=el('button','yacht-seat'+(currentTurn?' acting':'')+(won?' winner':''));
   seat.type='button';seat.setAttribute('aria-pressed',String(u===owner));
   const label=gnick(u)+(u===uid?'（你）':'')+'，总分 '+(s.totals[u]??0)+(won?'，获胜':currentTurn?'，行动中':'');
   seat.title=label;seat.setAttribute('aria-label',label+'，查看计分棋盘');
   const marker=el('i','yacht-pawn',won?'♛':'');marker.style.setProperty('--seat-tone',i%2?'#af603d':'#38766b');
   seat.append(marker,el('strong','',gnick(u)),el('b','',s.totals[u]??0));
   seat.onclick=()=>{if(current()){state.yachtOwner=u;renderGamePanel();}};
   seats.append(seat);
  });
  const nav=el('div','yacht-nav');nav.append(seats);
  function disclosure(cls,glyph,label,open,remember){
   const details=el('details',cls),summary=el('summary','',glyph);
   details.open=open;summary.setAttribute('aria-label',label);summary.title=label;
   details.append(summary);details.ontoggle=()=>{if(current())remember(details.open);};
   nav.append(details);return details;
  }
  const history=disclosure('yacht-history','≡','对局记录',openLog,v=>openLog=v);
  history.firstChild.setAttribute('aria-controls','glog');
  const help=disclosure('yacht-help','?','骰子与计分图例',openHelp,v=>openHelp=v);
  const legend=el('div','yacht-legend');
  legend.append(el('strong','','骰子与计分图例'),el('p','','点骰盅掷骰。亮珠是剩余次数；点骰子扣入上沿的托位，再点放回。点姓名查看该玩家的棋盘。'),
   el('p','','点凸起的分筹记分，可记 0。压印并带勾的是实得分，凹槽短线表示未填。'));
  for(const c of cats.slice(6)){
   const row=el('div','yacht-key');row.append(pattern(c),el('span','',names[c]+' · '+combinations[c]));legend.append(row);
  }
  legend.append(el('p','','单颗骰面：相同点数相加。上区六格填满且合计至少 63 分，奖励 35 分。'));
  help.append(legend);root.append(nav);
  const tray=el('div','yacht-tray'),dice=el('div','yacht-dice');
  s.dice.forEach((v,i)=>{
   const d=el('button','yacht-die');
   d.type='button';d.dataset.index=i;d.dataset.value=rolled?v:0;
   function update(){
    const locked=rolled && held.has(i);
    d.classList.toggle('held',locked);d.setAttribute('aria-pressed',String(locked));
    d.setAttribute('aria-label','第 '+(i+1)+' 枚骰子'+(rolled?' '+v+'点':' 未掷')+(locked?' 已保留':''));
   }
   d.append(face(rolled?v:0));d.title='点骰保留，再点解除';update();
   d.disabled=!enabled||!rolled||!s.rolls_left;
   if(justRolled && !held.has(i))d.classList.add('yacht-tumbled');
   d.onclick=()=>{
    if(!canAct() || !rolled || !s.rolls_left)return;
    if(held.has(i))held.delete(i);else held.add(i);
    update();
   };
   const slot=el('span','yacht-slot');slot.append(d);dice.append(slot);
  });
  const cup=el('button','yacht-cup');cup.type='button';cup.dataset.op=rolled?'reroll':'roll';
  const left=ended?0:rolled?s.rolls_left:3;
  const cupLabel=(ended?'已结算':rolled?'重掷未保留的骰子':'首掷五枚骰子')+'，剩余 '+left+' 次';
  cup.title=cupLabel;cup.setAttribute('aria-label',cupLabel);
  cup.append(art(2,'骰盅'),el('i','yacht-arrow','↻'));
  const meter=el('span','yacht-meter');
  for(let i=0;i<3;i++)meter.append(el('i',i<left?'lit':''));
  cup.append(meter);cup.disabled=!enabled || (rolled && !s.rolls_left);
  cup.onclick=()=>{
   if(!rolled)submit({op:'roll'});
   else if(s.rolls_left>0)submit({op:'reroll',keep:[...held].sort((a,b)=>a-b)});
  };
  if(ended){
   const podium=el('div','yacht-podium');podium.setAttribute('role','status');
   podium.setAttribute('aria-label',gnick(s.winner_uid)+' 获胜，总分 '+s.totals[s.winner_uid]);
   podium.append(art(3,'奖杯'),el('strong','',gnick(s.winner_uid)),el('b','',s.totals[s.winner_uid]));
   tray.append(podium);
  }else tray.append(dice,cup);
  root.append(tray);
  const board=el('div','yacht-board');
  board.setAttribute('role','group');board.setAttribute('aria-label',gnick(owner)+'的计分棋盘');
  const writable=enabled && rolled && uid===owner;
  for(const cat of [...cats.slice(0,6),'three','four','house','yahtzee','small','large','chance']){
   const value=scores[cat],can=writable && value==null && s.preview?.[cat]!=null;
   const b=el('button','yacht-cell '+(patterns[cat]?'combo':'single')+(value!=null?' inked':can?' candidate':' empty'));
   b.type='button';b.dataset.cat=cat;b.disabled=!can;
   const rule=combinations[cat]||'所有相同点数相加';
   const result=value!=null?'已记 '+value+' 分':can?'试算 '+s.preview[cat]+' 分，点击记分':'未填';
   b.title=names[cat]+'：'+rule+'；'+result;b.setAttribute('aria-label',b.title);
   b.append(pattern(cat),el('b','yacht-score',value!=null?value:can?s.preview[cat]:'—'));
   b.onclick=()=>{if(can)submit({op:'score',cat});};
   board.append(b);
  }
  const upper=cats.slice(0,6).reduce((n,c)=>n+(scores[c]||0),0);
  legend.append(el('p','',gnick(owner)+'上区合计 '+upper+' / 63'));
  root.append(board);box.append(root);
 }
 return {render};
})();
"""

WEB_CSS=r"""
#gmain:has(.yacht-table){min-height:0;max-height:calc(92dvh - 90px)}
#gpanel:has(.yacht-table):not(:has(.yacht-history[open])) #glog{display:none}
#gmain:has(.yacht-finished)>.gsec:first-child{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.yacht-table{--ink:#243835;--ivory:#fff3d8;--edge:#98713f;--wood:url('/game-art/yahtzee-wood.webp');--felt:#23564e;
 position:relative;isolation:isolate;box-sizing:border-box;padding:13px 17px 17px;color:var(--ivory);border:2px solid #78573a;border-radius:16px;
 background:linear-gradient(100deg,#382419db,#61452bb5 42%,#36251ad9),var(--wood) center/520px 85px;
 box-shadow:inset 0 0 0 1px #e3bd7a77,inset 0 -4px 5px #281c15;font:14px/1.2 system-ui,sans-serif}
.yacht-table *{box-sizing:border-box}.yacht-table button,.yacht-table summary{touch-action:manipulation}
#gmain .yacht-table button{color:inherit;font:inherit}
#gmain .yacht-table button:disabled{opacity:1;cursor:default}
#gmain .yacht-table :is(button,summary):focus-visible{outline:3px solid #f4a832;outline-offset:2px;z-index:4}
.yacht-nav{display:flex;align-items:center;gap:6px;margin-bottom:10px;position:relative;z-index:5}
.yacht-seats{display:flex;align-items:center;gap:5px;flex:1;min-width:0;overflow:auto;padding:4px}
#gmain .yacht-seat{position:relative;display:flex;align-items:center;gap:7px;flex:none;max-width:170px;padding:4px 9px 4px 5px;
 border:1px solid #a98b60;border-radius:24px;background:linear-gradient(#765438,#4d3426);box-shadow:0 2px 2px #1e160f}
#gmain .yacht-seat[aria-pressed=true]{background:linear-gradient(#fff1cd,#d5be8a);color:#372e24}
.yacht-seat strong{max-width:6em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px}
.yacht-seat b{font:bold 17px Georgia,serif;font-variant-numeric:tabular-nums}
.yacht-pawn{position:relative;display:block;width:19px;height:21px;color:white;font-style:normal}
.yacht-pawn:before,.yacht-pawn:after{content:'';position:absolute;left:50%;translate:-50%;background:radial-gradient(at 30% 18%,#fff8,transparent 55%),var(--seat-tone)}
.yacht-pawn:before{top:0;width:10px;height:10px;border-radius:50%;box-shadow:0 1px #28301e}
.yacht-pawn:after{bottom:0;width:17px;height:13px;clip-path:polygon(36% 0,65% 0,82% 69%,100% 84%,96% 100%,3% 100%,0 84%,20% 69%)}
.acting .yacht-pawn{filter:drop-shadow(0 0 2px #ffd170)}.yacht-seat.acting:after{content:'';position:absolute;bottom:-5px;left:50%;border:4px solid transparent;border-bottom:0;border-top-color:#ffdc86}
.winner .yacht-pawn{font:bold 22px/1 Georgia,serif;color:#905900}.winner .yacht-pawn:before,.winner .yacht-pawn:after{display:none}
.yacht-nav summary{display:grid;place-items:center;width:35px;height:35px;cursor:pointer;color:#f4dfb7;list-style:none;
 border:1px solid #b09467;border-radius:50%;background:#493729;box-shadow:inset 0 0 0 3px #695039;font:700 19px/1 Georgia,serif}
.yacht-nav summary::-webkit-details-marker{display:none}
.yacht-legend{position:absolute;top:100%;right:0;width:min(340px,100%);padding:11px 15px;z-index:10;border:2px solid #93754b;background:#fff9e9;color:#293932;
 box-shadow:0 7px 22px #171b1599;border-radius:6px;font-size:13px;max-height:45dvh;overflow:auto}
.yacht-legend p{margin:6px 0}.yacht-key{display:flex;gap:12px;align-items:center;padding:3px 0}.yacht-key>.yacht-pattern{width:95px;flex:none;--face:13px}
.yacht-art{display:block;aspect-ratio:1;background:url('/game-art/arcade-yacht.webp') 0 100%/200% 200%}
.yacht-tray{position:relative;display:flex;align-items:center;gap:12px;padding:15px 15px 13px;min-height:130px;border-radius:28px;
 border:4px ridge #a48052;background:radial-gradient(ellipse at 42% 10%,#69948455,transparent 70%),
 repeating-linear-gradient(35deg,#f8efdd0c 0 1px,transparent 1px 3px),var(--felt);
 box-shadow:inset 0 4px 11px #102920b3,0 2px 2px #231a13}
.yacht-dice{display:flex;align-items:center;justify-content:space-around;gap:6px;min-width:0;flex:1;padding:4px 0}
.yacht-slot{position:relative;flex:1;min-width:0;max-width:78px;display:grid;align-items:end;aspect-ratio:.8}
.yacht-slot:before{content:'';position:absolute;top:0;left:8%;right:8%;height:28%;border-radius:7px;
 border:1px solid #a6b69555;background:#1a3d3577;box-shadow:inset 0 2px 3px #182d2777}
#gmain .yacht-die{position:relative;width:100%;aspect-ratio:1;padding:0;border:0;background:transparent;box-shadow:none}
.yacht-face{position:relative;display:inline-block;aspect-ratio:1;width:var(--face,20px);flex:none;vertical-align:middle;
 border:1px solid #9e8c69;border-radius:23%;background:linear-gradient(140deg,#fffef4,#f3e6c7 80%,#dccba8);box-shadow:inset 1px 1px 1px white,0 2px #b49c71}
.yacht-pip{position:absolute;width:15%;height:15%;border-radius:50%;background:#293932;transform:translate(-50%,-50%)}
.yacht-die>.yacht-face{display:block;width:100%;box-shadow:inset 1px 2px 2px white,0 4px #b59b72,1px 7px 5px #10261c88}
.yacht-die.held{transform:translateY(-32%)}
.yacht-die.held:after{content:'';position:absolute;left:32%;right:32%;top:-4px;height:10px;border:1px solid #6a4c24;border-radius:3px 3px 5px 5px;
 background:linear-gradient(90deg,#ae8242,#ffdf8f 45%,#a87d3e);box-shadow:0 2px 2px #211c1455}
.yacht-die[data-value="0"] .yacht-face:before{content:'';position:absolute;inset:25%;border:1px dashed #ada28a;border-radius:50%}
#gmain .yacht-cup{position:relative;flex:none;width:68px;padding:0 0 14px;border:0;background:transparent;box-shadow:none}
.yacht-cup .yacht-art{width:100%;border-radius:50%;border:2px solid #c2a474;box-shadow:0 3px 4px #182e26}
.yacht-arrow{position:absolute;bottom:11px;right:0;display:grid;place-items:center;border-radius:50%;width:24px;height:24px;background:#f3dfb2;color:#2e4438;font:700 20px/1 sans-serif}
.yacht-meter{position:absolute;bottom:0;left:0;width:100%;display:flex;justify-content:center;gap:4px}.yacht-meter i{width:8px;height:8px;border-radius:50%;border:1px solid #baa782;background:#273b32}.yacht-meter i.lit{background:#ffd88b;box-shadow:inset 1px 1px #fff2c3}
.yacht-board{position:relative;margin-top:13px;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:9px 8px;padding:13px;
 border:1px solid #9c814f;border-radius:12px;background:radial-gradient(ellipse at 35% 30%,#354e49,#203b36);
 box-shadow:inset 0 2px 7px #0e201bcc,0 1px #ccb289}
#gmain .yacht-cell{position:relative;isolation:isolate;display:flex;align-items:center;justify-content:center;gap:5px;padding:8px 4px;
 border:1px solid #927549;border-radius:9px;color:#283930;background:linear-gradient(145deg,#fff8df,#e7d9b7);box-shadow:0 3px #af9367,1px 5px 4px #071c17aa}
#gmain .yacht-cell.single{flex-direction:column;justify-self:center;width:100%;max-width:77px;min-height:72px;border-radius:38% 38% 27% 27%;
 background:radial-gradient(ellipse at 40% 25%,#f6e6b8,#d3b782);border:3px double #978054}
#gmain .yacht-cell.combo{grid-column:span 2;min-height:79px;flex-direction:column}

.yacht-pattern{display:inline-flex;align-items:center;justify-content:center;gap:4px;--face:24px}.yacht-group{display:inline-flex;align-items:center;justify-content:center;gap:2px;position:relative}
.single .yacht-pattern{--face:27px}
.pattern-house .yacht-group,.pattern-three .yacht-group,.pattern-four .yacht-group,.pattern-yahtzee .yacht-group{padding-bottom:3px;border-bottom:1px solid #ab8555}
.pattern-house{--face:19px;gap:5px}
.pattern-small .yacht-face,.pattern-large .yacht-face{transform:translateY(calc(4px - var(--i) * 2px))}
.pattern-chance .yacht-face{transform:rotate(calc(-16deg + var(--i) * 8deg))}
.pattern-chance:before{content:'Σ';font:italic 700 19px/1 Georgia,serif;color:#6d5231}
.yacht-score{display:grid;position:relative;place-items:center;min-width:30px;height:22px;border:1px solid #a99c7d;border-radius:12px;color:#7d705a;
 background:#ded1b2;box-shadow:inset 0 1px 3px #87795d66;font:bold 16px/1 Georgia,serif}
.candidate .yacht-score{background:linear-gradient(#fff4c6,#edce85);border:1px solid #aa834c;color:#3c412a;box-shadow:0 2px #977445,0 3px 3px #64563866;transform:translateY(-1px)}
.inked .yacht-score{padding:0 4px;color:#264c43;background:transparent;border:2px solid #577467;border-radius:3px;transform:rotate(-5deg);box-shadow:none}
.inked .yacht-score:after{content:'✓';position:absolute;bottom:-4px;right:-7px;background:#f2e4c5;border:1px solid #577467;border-radius:50%;font:800 9px/1 sans-serif}
.yacht-podium{display:flex;align-items:center;justify-content:center;gap:11px;width:100%;font:700 22px Georgia,serif}.yacht-podium .yacht-art{width:66px;border-radius:50%;border:2px solid #d5af6e}
.yacht-podium>b{color:#ffe19a;font-size:35px}
.yacht-lab{--ink:#122d36;background:radial-gradient(#899a88 1px,transparent 1.2px) 0 0/6px 6px,#dedbc4;
 border:3px solid #202f31;border-radius:2px;padding:10px 12px 14px;box-shadow:inset 0 0 0 3px #faf0cf}
#gmain .yacht-lab .yacht-seat{border:2px solid #203236;border-radius:2px 11px 3px 2px;box-shadow:2px 2px #243639;background:#cadbd0;color:#253a3b}
#gmain .yacht-lab .yacht-seat[aria-pressed=true]{background:#ffcf59}.yacht-lab .acting:after{border-top-color:#a23722}
.yacht-lab summary{border:2px solid #1c3030;border-radius:3px;background:#f8e8bf;color:#23393a;box-shadow:2px 2px #263532}
.yacht-lab .yacht-tray{border:3px solid #172d32;border-radius:2px;box-shadow:3px 4px #273c3c;
 background:linear-gradient(98deg,#1e5253e8 0%,#377675e6 51%,#17363988 75%,transparent 95%),url('/game-art/yahtzee-lab.webp') 73% 48%/cover}
.yacht-lab .yacht-slot:before{background:repeating-linear-gradient(120deg,#203a3c 0 3px,#dac489 3px 6px);border:2px solid #1c3233;border-radius:1px}
.yacht-lab .yacht-face{background:#fffae4;border:1.5px solid #202e31;border-radius:14%;box-shadow:1px 2px #283a3c}
.yacht-lab .yacht-die .yacht-face{border:2px solid #182a2d;box-shadow:3px 5px #1d3238}
.yacht-lab .yacht-pip{background:#203338}.yacht-lab .yacht-die[data-value="1"] .yacht-pip{background:#ca4c33;width:22%;height:22%}
.yacht-lab .held:after{border:2px solid #1a3034;background:#ffc356;transform:skew(-10deg);border-radius:0}
.yacht-lab .yacht-arrow{background:#ffd05e;border:2px solid #203039;color:#243435}
.yacht-lab .yacht-board{border:0;background:transparent;box-shadow:none;padding:0;gap:10px;margin-top:13px}
#gmain .yacht-lab .yacht-cell{border:2px solid #23373a;box-shadow:3px 3px #24363a;border-radius:2px;
 background:linear-gradient(122deg,#f6eacb 0 14%,transparent 14% 87%,#ead5a5 87%),#fff9e0}
#gmain .yacht-lab .yacht-cell.single{border:2px solid #23373a;border-radius:3px 12px 2px 3px;background:linear-gradient(140deg,#7da69b 15%,#c0d5be 16% 95%,#699384 96%)}
.yacht-lab .combo:before{content:'';position:absolute;inset:3px auto 3px 2px;width:6px;background:radial-gradient(#786b5655 .8px,transparent 1px) 0 0/3px 3px;z-index:-1}
.yacht-lab .candidate .yacht-score{border:2px solid #243338;border-radius:2px 7px 2px 2px;box-shadow:2px 2px #26383b;color:#342c26;background:#ffd559;transform:skew(-6deg)}
.yacht-lab .inked .yacht-score{color:#8c332b;border-color:#8c332b}.yacht-lab .inked .yacht-score:after{color:#8c332b;border-color:#8c332b}
@media(prefers-reduced-motion:no-preference){
 .yacht-die{transition:transform .16s ease-out}.yacht-tumbled .yacht-face{animation:yacht-toss .32s ease-out}
 @keyframes yacht-toss{from{transform:translateY(-9px) rotate(-16deg)}70%{transform:rotate(5deg)}}
}
@media(max-width:550px){
 #gpanel:has(.yacht-table)>.card{padding-inline:6px;width:97vw}
 .yacht-table{padding:8px;border-radius:10px}.yacht-lab{border-radius:2px}
 .yacht-nav{gap:4px;margin-bottom:6px}.yacht-nav summary{width:32px;height:32px}
 .yacht-tray{min-height:112px;border-width:3px;padding:13px 6px;gap:6px}
 .yacht-dice{gap:5px}.yacht-slot{aspect-ratio:.74}.yacht-slot:before{border-radius:4px}
 #gmain .yacht-cup{width:46px}.yacht-arrow{width:19px;height:19px;font-size:16px}
 .yacht-board{margin-top:10px;padding:8px 6px 10px;gap:8px 5px}
 #gmain .yacht-cell.single{min-height:65px}.yacht-score{min-width:23px;height:18px;font-size:14px}
 #gmain .yacht-cell.combo{min-height:65px;padding:6px 4px;gap:4px}
 .yacht-pattern{--face:clamp(13px,3.9vw,19px)}.pattern-house{--face:clamp(11px,3.2vw,16px);gap:3px}
 .yacht-group{gap:1px}.single .yacht-pattern{--face:24px}.yacht-lab .yacht-board{gap:8px 5px}
 .yacht-lab .yacht-tray{min-height:112px}.yacht-lab .yacht-cell.combo:before{width:3px}
}

/* Set patterns are clustered, runs climb a stair, and the open category fans out. */
#gmain .yacht-cell.combo{grid-column:span 3;flex-direction:row;justify-content:space-evenly}
#gmain .yacht-cell[data-cat=chance]{grid-column:1/-1;min-height:49px;justify-content:center;gap:24px}
.yacht-board .combo .yacht-pattern{--face:clamp(17px,4.7vw,27px);min-height:40px}
.yacht-board .pattern-three .yacht-group,.yacht-board .pattern-house .yacht-group:first-child,
.yacht-board .pattern-four .yacht-group,.yacht-board .pattern-yahtzee .yacht-group{
 display:grid;grid-template-columns:repeat(2,var(--face));grid-auto-rows:var(--face);gap:1px;padding:0;border:0}
.yacht-board .pattern-three .yacht-face:first-child,.yacht-board .pattern-house .yacht-group:first-child .yacht-face:first-child{
 grid-column:span 2;justify-self:center}
.yacht-board .pattern-house{gap:5px}
.yacht-board .pattern-house .yacht-group:last-child{display:grid;gap:1px;border:0;padding:0}
.yacht-board .pattern-house .yacht-group:last-child .yacht-face{background:#cddfce}
.yacht-board .pattern-yahtzee .yacht-group{grid-template-columns:repeat(3,var(--face))}
.yacht-board .pattern-yahtzee .yacht-face:nth-child(-n+2){transform:translateX(52%)}
.yacht-board .pattern-yahtzee .yacht-face:nth-child(3){grid-column:1}
.yacht-board .pattern-small .yacht-face,.yacht-board .pattern-large .yacht-face{transform:translateY(calc(8px - var(--i) * 4px))}
.yacht-board .pattern-small .yacht-group,.yacht-board .pattern-large .yacht-group{gap:1px}
.yacht-board .combo .yacht-score{flex:none;min-width:29px;height:27px;font-size:18px}
.yacht-board .combo .yacht-score:after{font-size:11px}
.yacht-board .combo.empty .yacht-score{height:14px;color:#73664a}
.yacht-cell[data-cat=chance]:after{content:'';position:absolute;right:5px;top:5px;bottom:5px;width:38px;z-index:-1;
 background:repeating-radial-gradient(circle at right,#ac8a5144 0 1px,transparent 1px 5px);border-radius:5px;pointer-events:none}
.yacht-lab .yacht-cell[data-cat=chance]:after{background:repeating-conic-gradient(from 8deg at 100% 50%,#24363966 0deg 3deg,transparent 4deg 17deg);width:24%;inset:2px 2px 2px auto}
.yacht-board .pattern-chance:before{font-size:23px}.yacht-board .pattern-chance .yacht-group{gap:3px}
.yacht-lab .yacht-board .pattern-house .yacht-group:last-child .yacht-face{background:#ffc975}
.yacht-lab .pattern-small,.yacht-lab .pattern-large{filter:drop-shadow(-2px 2px 0 #dfbd74)}
.yacht-lab .yacht-board .combo.candidate .yacht-score{transform:rotate(-4deg)}
.yacht-table .acting .yacht-pawn:before{outline:2px solid #ffdc7a}
.yacht-table .yacht-seat.acting:after{bottom:0;left:4px;width:19px;height:2px;border:0;background:#ffd879}
@media(max-width:350px){
 .yacht-board .combo .yacht-pattern{--face:14px}.yacht-board .combo .yacht-score{min-width:20px}
}
"""
