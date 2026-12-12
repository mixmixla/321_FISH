"""Woodcut cattle cards and manga-market table for the web room."""
WEB_JS = r"""
const NimmtTable = (() => {
  const horn = '<svg aria-hidden="true" viewBox="0 0 40 27" fill="currentColor"><path d="M2 1q1 10 12 8 6-4 12 0Q37 11 38 1q5 13-9 16l-3 7q-6 5-12 0l-3-7Q-2 14 2 1Z"/><path d="m12 12 5 1-1 2Zm16 0-5 1 1 2Z" fill="#fff4dc"/></svg>';
  const heads = n => n===55?7:n%11===0?5:n%10===0?3:n%5===0?2:1;
  function node(tag,cls,value) {
    const e=document.createElement(tag); e.className='nm-'+cls;
    if(value!=null)e.textContent=value;
    return e;
  }
  function stamp(n) {
    const e=node('span','stamp'); e.innerHTML=horn; e.append(String(n));
    e.setAttribute('aria-label',n+' 牛头');return e;
  }
  // Horn prints vary by risk even in monochrome.
  const prints={
    1:'M2 6Q5 13 12 10L18 8L24 10Q31 13 34 6Q32 16 25 16L21 22H15L11 16Q4 16 2 6',
    2:'M7 0Q4 12 14 10H22Q32 12 29 0Q40 11 27 16L23 23H13L9 16Q-4 11 7 0',
    3:'M0 4L12 13L18 0L24 13L36 4L32 17L24 19L21 23H15L12 19L4 17Z',
    5:'M0 3L10 10L8 1L15 8L18 0L21 8L28 1L26 10L36 3L32 16L26 14L21 23H15L10 14L4 16Z',
    7:'M0 8L7 11L3 1L12 9L11 0L16 7L18 0L20 7L25 0L24 9L33 1L29 11L36 8L33 17L26 14L21 23H15L10 14L3 17Z'
  };
  function charge(entry) {
    const mark=node('b','charge','+'+entry.penalty);
    mark.setAttribute('aria-label',gnick(entry.uid)+' 出 '+entry.card+'，收第 '+entry.row+' 排，加 '+entry.penalty+' 牛头');
    return mark;
  }
  function card(n, playable, held) {
    const c=node(held?'button':'span','card');
    c.dataset.points=heads(n);
    const ink=stamp(heads(n));
    if(document.body.dataset.gameAppearance==='anime'){
      const svg=ink.querySelector('svg');
      svg.setAttribute('viewBox','0 0 36 24');
      svg.firstChild.setAttribute('d',prints[heads(n)]);
      svg.lastChild.setAttribute('fill','var(--dye)');
    }
    c.append(node('strong','value',n),ink);
    const label=(held?'暗选 ':'牌 ')+n+'，'+heads(n)+' 牛头';
    c.setAttribute('aria-label',label);c.title=label;
    if(held){c.type='button';c.disabled=!playable;
      c.onclick=()=>gameAPI('action',{room_id:state.groom,action:{op:'choose',card:n}});}
    return c;
  }
  function render(box,s) {
    const game=node('section','table'), head=node('header','hero'), title=node('div','title');
    game.classList.toggle('nm-market',document.body.dataset.gameAppearance==='anime');
    const done=s.winner_uid!=null, picked=Boolean(s.chosen?.[state.uid]);
    title.append(node('small','round','第 '+Math.min(10,s.round)+' / 10 轮'),node('h2','name','牛头王'));
    const brand=node('span','brand');brand.innerHTML=horn;brand.setAttribute('aria-hidden','true');
    head.append(title,brand);game.append(head);
    const manga=game.classList.contains('nm-market');
    const revealed=s.revealed||[];
    const seats=node('div','seats');
    for(const uid of s.players){
      const seat=node('div','seat'), back=node('span','back');
      const sealed=Boolean(s.chosen?.[uid]);back.classList.toggle('sealed',sealed);
      back.setAttribute('aria-label',sealed?'已暗选':'未暗选');
      const last=revealed.find(entry=>entry.uid===uid);
      if(manga && !sealed && last){
        back.classList.add('shown');
        back.textContent=last.card;
        back.setAttribute('aria-label','上轮出牌 '+last.card);
      }
      seat.append(back,node('b','nick',gnick(uid)),node('small','count',s.hand_counts[uid]+' 张'),stamp(s.bulls[uid]||0));
      if(manga && last?.penalty)seat.append(charge(last));
      seats.append(seat);
    }
    game.append(seats);
    const field=node('div','field');
    s.table.forEach((row,i)=>{
      const lane=node('div','lane'), plate=node('div','plate');
      plate.append(node('b','index',String(i+1).padStart(2,'0')),stamp(row.reduce((a,n)=>a+heads(n),0)));
      plate.title='第 '+(i+1)+' 排，总牛头';lane.append(plate);
      for(let j=0;j<5;j++)lane.append(j<row.length?card(row[j],false,false):node('span','slot'));
      lane.classList.toggle('full',row.length===5);
      field.append(lane);
      if(manga){
        for(const entry of revealed.filter(e=>e.row===i+1 && e.penalty)){
          const ribbon=node('div','collection');
          ribbon.append(node('span','source',gnick(entry.uid)+' · '+entry.card+' 收第 '+entry.row+' 排'),charge(entry));
          lane.append(ribbon);
        }
      }
    });
    game.append(field);
    if(!manga && revealed.length){
      const line=node('div','reveal');line.append(node('b','label','第 '+(s.round-1)+' 轮揭牌'));
      for(const entry of s.revealed){
        const text=gnick(entry.uid)+' · '+entry.card+' → '+entry.row+' 排';
        const result=node('span','result',text);
        if(entry.penalty)result.append(node('b','penalty',' +'+entry.penalty+' 牛头'));
        line.append(result);
      }
      game.append(line);
    }
    const hand=state.gpriv?.hand;
    if(done)game.append(node('h3','caption',gnick(s.winner_uid)+' 胜出 · '+s.bulls[s.winner_uid]+' 牛头'));
    else if(s.players.includes(state.uid)&&Array.isArray(hand)){
      game.append(node('h3','caption',picked?'已扣牌 · 等待揭晓':'手牌 · 暗选一张'));
      const rack=node('div','hand');
      for(const n of hand)rack.append(card(n,!picked,true));
      game.append(rack);
    }
    box.append(game);
  }
  return {render};
})();
"""
WEB_CSS = r"""
#gmain:has(.nm-table){max-height:calc(90dvh - 90px)}
#gpanel .card:has(.nm-table) :is(#glog,#gpriv){display:none!important}
.nm-table{--ink:#39281e;--oak:#795039;--cream:#f7ebd2;--edge:#9d7652;--accent:#8c3d27;color:var(--ink);border-radius:12px;overflow:hidden;border:1px solid var(--edge);background:var(--cream);font-family:system-ui,sans-serif;box-shadow:0 4px 12px #271d151a}
.nm-hero{position:relative;isolation:isolate;overflow:hidden;min-height:80px;padding:10px 18px;display:flex;align-items:center;background:repeating-linear-gradient(3deg,#532c1c16 0 1px,transparent 2px 5px),linear-gradient(97deg,#4d3021,#96684a 70%,#593b2f);color:#fff3d3}
.nm-hero:after{content:"";position:absolute;z-index:-1;inset:6px;border:1px solid #f2c48b55;border-radius:6px}
.nm-brand{position:absolute;right:8%;top:50%;transform:translateY(-50%);width:76px;height:58px;display:grid;place-items:center;color:#e4c18b;border:3px double #d4a678;border-radius:48%;filter:drop-shadow(0 2px 1px #4b3226)}
.nm-brand svg{width:58%;height:70%}.nm-brand svg path+path{fill:#775035}
body[data-game-appearance="anime"] .nm-brand{display:none}
.nm-title{padding-left:8px;border-left:3px solid #e8b789}.nm-round{font:600 12px system-ui;letter-spacing:.13em}.nm-name{font:bold 30px/1.15 Georgia,serif;margin:2px 0}
.nm-seats,.nm-reveal{display:flex;flex-wrap:wrap;gap:5px 15px;padding:7px 12px;align-items:center}
.nm-seat,.nm-stamp{display:inline-flex;align-items:center;gap:4px}.nm-seat{min-width:0;font-size:13px}.nm-nick{max-width:10em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.nm-stamp{font:bold 12px/1 system-ui;color:var(--accent);white-space:nowrap}.nm-stamp svg{width:17px;height:12px}
.nm-back{box-sizing:border-box;width:15px;height:20px;border:1px dashed var(--edge);border-radius:3px}
.nm-back.sealed{background:repeating-linear-gradient(45deg,#6b3927 0 3px,#c49967 3px 4px);box-shadow:inset 0 0 0 2px #f3d6a8;border:1px solid var(--ink);transform:rotate(-6deg)}
.nm-field{padding:6px 10px 8px;display:grid;gap:4px;background:repeating-linear-gradient(1deg,#321b1010 0 1px,transparent 2px 5px),linear-gradient(95deg,#976648,#af8158 52%,#8d5e41)}
.nm-lane{display:grid;grid-template-columns:38px repeat(5,minmax(0,1fr));align-items:stretch;gap:5px;padding:3px 6px 5px;border:1px solid #58372388;border-radius:6px;background:#47291029;box-shadow:inset 0 2px 4px #40251b33,0 1px 0 #f1c19180}
.nm-plate{align-self:center;text-align:center;color:#fff0d1}.nm-index{display:block;font:600 18px/1.3 Georgia,serif}.nm-plate .nm-stamp{color:#fff0d1}.nm-lane.full .nm-plate{background:#763924;border-radius:4px}
.nm-slot{align-self:stretch;margin:2px 0;border-radius:5px;border:1px dashed #ffdcad66}
.nm-table .nm-card,#gmain button.nm-card{box-sizing:border-box;display:flex;align-items:center;justify-content:center;gap:5px;min-width:0;min-height:40px;margin:0;padding:3px 1px;border:1px solid #9d7957;outline-offset:2px;border-radius:6px;background:linear-gradient(135deg,#fff8e7,#ead8b8);color:#31271e;box-shadow:inset 0 0 0 2px #fff8eb,inset 0 0 0 3px #be9d73,0 2px 1px #4b3526aa;opacity:1}
.nm-value{font:bold 23px/1 Georgia,serif;font-variant-numeric:tabular-nums}.nm-card[data-points="5"],.nm-card[data-points="7"]{--accent:#a32c24}
.nm-caption{font:700 14px/1.4 system-ui;margin:8px 12px 4px}.nm-hand{padding:2px 12px 12px;display:flex;gap:5px;flex-wrap:wrap}
#gmain .nm-hand button{flex:1 0 44px;max-width:66px;min-height:54px;flex-direction:column;cursor:pointer}
#gmain .nm-hand button:enabled:is(:hover,:focus-visible){outline:2px solid var(--accent);transform:translateY(-2px)}#gmain .nm-hand button:disabled{cursor:default}
.nm-reveal{font-size:12px;gap:4px 10px;background:#dcbd8755}.nm-penalty,.nm-label{color:var(--accent)}
body[data-game-appearance="anime"] .nm-table{--ink:#222741;--cream:#ffedbc;--edge:#313351;--accent:#a43436;border:2px solid var(--edge);border-radius:8px}
body[data-game-appearance="anime"] .nm-hero{min-height:98px;background:linear-gradient(90deg,#273148 14%,#273148d9 39%,transparent 69%),url('/game-art/nimmt-stall.webp') right 46%/auto 205% no-repeat,#273148}
@media(max-width:520px){.nm-field{padding:6px}.nm-lane{grid-template-columns:30px repeat(5,minmax(0,1fr));gap:3px;padding-inline:3px}.nm-lane .nm-card{flex-direction:column;gap:0}.nm-hero{min-height:62px}.nm-hand{padding-inline:7px}.nm-name{font-size:26px}.nm-value{font-size:20px}}

/* Slatted pens, painted nameboards and pointed festival tags. */
.nm-market{--night:#252640;--lacquer:#ad332b;--rope:#eab76d;--teal:#20666a}
.nm-market .nm-seats{gap:5px 8px;padding:6px 8px;background:#f7e6ba}
.nm-market .nm-seat{gap:4px;padding-right:6px;font-weight:700}
.nm-market .nm-nick{max-width:7em}
.nm-market .nm-back{display:grid;place-items:center;width:26px;height:31px;border-radius:5px;border:2px solid #907252;background:#ffeec7;font:bold 13px system-ui}
.nm-market .nm-back.shown{border-color:var(--night);box-shadow:1px 1px var(--night)}
.nm-market .nm-back.sealed{
  background:linear-gradient(90deg,transparent 42%,#edbb5d 42% 57%,transparent 57%),
             repeating-linear-gradient(45deg,#143e52 0 3px,#264e67 3px 6px);
  border-color:var(--night);box-shadow:inset 0 0 0 1px #f6cb77,2px 2px var(--night)}
.nm-market .nm-back.sealed:after{content:"封";display:grid;place-items:center;width:16px;height:16px;border:1px solid #f5c077;color:#fff6d6;background:#b02c26;border-radius:50%;font:bold 11px serif}
.nm-market .nm-field{
  background:radial-gradient(#f0d3951c 1px,transparent 1.5px) 0 0/6px 6px,#144c51;
  gap:8px;padding:9px;border-block:3px solid var(--night)}
.nm-market .nm-lane{
  position:relative;isolation:isolate;align-items:center;padding:0 8px 0 0;gap:6px;
  grid-template-columns:51px repeat(5,minmax(0,1fr));border:0;box-shadow:none;
  background:linear-gradient(transparent 24%,#242535 24% 27%,#ffcc7e 27% 31%,#b97040 31% 39%,#242535 39% 43%,transparent 43% 59%,#242535 59% 62%,#ffcc7e 62% 66%,#b97040 66% 74%,#242535 74% 78%,transparent 78%) 0 0/100% 54px no-repeat}
.nm-market .nm-lane:after{content:"";position:absolute;z-index:-1;width:7px;height:46px;top:4px;right:0;border:2px solid var(--night);border-radius:4px;background:linear-gradient(90deg,#ffcf86 45%,#b56941 45%)}
.nm-market .nm-plate{position:relative;display:grid;place-content:center;height:54px;width:100%;border:2px solid var(--night);border-radius:7px 7px 15px 15px;box-shadow:inset 0 0 0 2px #eeaa58,1px 2px var(--night);background:#853825;transform:rotate(-3deg)}
.nm-market .nm-plate:before,.nm-market .nm-plate:after{content:"";position:absolute;top:5px;width:4px;height:4px;border-radius:50%;background:#ffc967;left:5px}
.nm-market .nm-plate:after{left:auto;right:5px}
.nm-market .nm-index{font:bold 19px/1.15 Georgia,serif}
.nm-market .nm-plate .nm-stamp{margin-top:3px;justify-content:center}
.nm-market .full .nm-plate{background:#bd3124;transform:rotate(3deg)}
.nm-market .nm-slot{height:43px;width:76%;align-self:center;justify-self:center;margin:0;border:0;border-radius:0;
  background:linear-gradient(90deg,#182d39 7%,#3e7774 7% 17%,#20565a 17% 83%,#163744 83%);
  clip-path:polygon(0 0,22% 14%,78% 14%,100% 0,100% 87%,76% 100%,24% 100%,0 87%)}
.nm-market .nm-slot:after{content:"";display:block;width:11px;height:11px;margin:17px auto;border:2px solid #a6c4a1;transform:rotate(45deg);box-shadow:inset 0 0 0 2px #164b52;background:#699889}
.nm-market .nm-hand{padding:4px 9px 12px;gap:6px;justify-content:center}
.nm-market .nm-value{font:900 22px/1.05 system-ui;color:var(--night);letter-spacing:-.04em}
.nm-market .nm-lane .nm-card,#gmain .nm-market .nm-hand button.nm-card{
  --dye:#12625d;--paper:#fff4cf;--cut:polygon(0 0,22% 12%,78% 12%,100% 0,94% 86%,50% 100%,6% 86%);
  position:relative;isolation:isolate;display:grid;justify-items:center;align-content:center;gap:3px;
  height:54px;padding:6px 0 5px;border:0;border-radius:0;box-shadow:none;background:none;filter:drop-shadow(1px 2px 0 #172331)}
.nm-market .nm-lane .nm-card{width:min(100%,86px);justify-self:center}
.nm-market .nm-card:before,.nm-market .nm-card:after{content:"";position:absolute;z-index:-1;inset:0;background:var(--night);clip-path:var(--cut)}
.nm-market .nm-card:after{inset:2px;background:linear-gradient(75deg,#e2a652 11%,transparent 11% 89%,#e2a652 89%),linear-gradient(var(--paper) 61%,var(--dye) 61%)}
.nm-market .nm-card .nm-stamp{color:white;gap:2px;line-height:13px;filter:drop-shadow(0 1px #12253388)}
.nm-market .nm-card .nm-stamp svg{width:21px;height:14px}
.nm-market .nm-lane .nm-card[data-points="2"],#gmain .nm-market .nm-hand button.nm-card[data-points="2"]{--dye:#46529c;--paper:#e1e8ff}
.nm-market .nm-lane .nm-card[data-points="3"],#gmain .nm-market .nm-hand button.nm-card[data-points="3"]{--dye:#9c4720;--paper:#ffcf70}
.nm-market .nm-lane .nm-card[data-points="5"],#gmain .nm-market .nm-hand button.nm-card[data-points="5"]{--dye:#ae2634;--paper:#ffa88b}
.nm-market .nm-lane .nm-card[data-points="7"],#gmain .nm-market .nm-hand button.nm-card[data-points="7"]{--dye:#702c71;--paper:#efacd7}
#gmain .nm-market .nm-hand button.nm-card{height:66px;max-width:68px;flex:1 0 48px;padding-top:9px;gap:4px;filter:drop-shadow(1px 2px #846045)}
#gmain .nm-market .nm-hand button.nm-card:focus-visible{outline:3px solid var(--teal);outline-offset:0}
.nm-market .nm-hand .nm-value{font-size:25px}
.nm-market .nm-charge{display:inline-block;flex:none;background:var(--lacquer);color:#fff8dc;border-radius:9px 4px;padding:2px 5px;font:bold 13px/1.15 system-ui;transform:rotate(-4deg)}
.nm-market .nm-collection{grid-column:1/-1;display:flex;align-items:center;justify-self:start;gap:6px;max-width:100%;border-radius:3px 14px 14px 3px;background:#ffdf84;color:var(--night);font:700 12px system-ui;padding:2px 3px 2px 10px;box-shadow:2px 2px var(--night)}
.nm-market .nm-source{overflow-wrap:anywhere}
@media(max-width:520px){
  .nm-market .nm-lane{gap:2px;grid-template-columns:39px repeat(5,minmax(0,1fr))}
  .nm-market .nm-field{padding:6px;gap:6px}
  .nm-market .nm-hand{gap:5px}
  .nm-market .nm-hand .nm-value{font-size:23px}
  #gmain .nm-market .nm-hand button.nm-card{flex-basis:17%;max-width:19%}
  .nm-market .nm-value{font-size:20px}
  .nm-market .nm-seat{gap:3px;padding-right:0}
}
"""
