"""Case drawers and a numbered guess tray for the Da Vinci web table."""
WEB_JS = r"""
const DaVinciTable=(()=>{
  function el(tag,cls,text){
    const e=document.createElement(tag);e.className='dv-'+cls;
    if(text!=null)e.textContent=text;
    return e;
  }
  const value=v=>v===-1?'黑':String(v);
  let selected=null;
  function render(box,s){
    const me=state.uid,done=s.winner_uid!=null,mine=me===s.turn&&!done;
    const canGuess=mine&&(s.drawn||!s.draw_left);
    const key=[state.groom,state.gst.room.round,me,s.turn,s.draw_left].join('/');
    if(!canGuess||selected?.key!==key||!s.hands[selected.uid]?.[selected.pos])selected=null;
    const table=el('section','table'),header=el('header','hero'),title=el('div','titles');
    title.append(el('small','stock','余牌 '+s.draw_left),el('h2','name','达芬奇密码'));const clasp=el('div','clasp');clasp.setAttribute('aria-hidden','true');header.append(title,clasp);
    table.append(header);
    const manga=document.body.dataset.gameAppearance==='anime';
    table.classList.toggle('dv-files',manga);
    if(done || !mine){
      const status=done?gnick(s.winner_uid)+' 胜出':'等待 '+gnick(s.turn)+(s.drawn||!s.draw_left?' 猜牌':' 摸牌');
      table.append(el('h3','status',status));
    }
    const action=a=>gameAPI('action',{room_id:state.groom,action:a});
    if(mine&&!canGuess){
      const stock=el('div','drawers');
      for(const visible of [false,true]){
        const pile=el('button','draw');pile.type='button';pile.dataset.open=String(visible);
        pile.setAttribute('aria-label',visible?'摸明牌':'摸暗牌');
        const sample=el('span','stack',visible?'?':'◇');
        sample.setAttribute('aria-hidden','true');
        pile.append(sample,el('b','pull',visible?'摸明牌':'摸暗牌'));
        pile.onclick=()=>action({op:'draw',open:visible});stock.append(pile);
      }
      table.append(stock);
    }
    const ordered=Object.entries(s.hands).sort(([a],[b])=>(+a===me)-(+b===me));
    const privateRow=state.gpriv?.owner_uid===me?state.gpriv.row:null;
    let tray=null;
    for(const [uid,tiles] of ordered){
      const own=+uid===me;
      const rack=el('section','rack'),label=el('h3','tag',own?'我的牌架':gnick(+uid));
      const pieces=el('div','pieces');
      rack.dataset.uid=uid; rack.append(label,pieces);
      tiles.forEach((t,pos)=>{
        const known=t.open?t.v:own&&privateRow?.length===tiles.length?privateRow[pos]?.v:null;
        const target=canGuess&&!own;
        const tile=el(target?'button':'span','tile');
        tile.dataset.pos=pos;tile.classList.toggle('open',t.open);tile.classList.toggle('hidden',known==null);
        const desc=(own?'我的':gnick(+uid))+'第 '+(pos+1)+' 位，'+(t.open?'明牌':'暗牌')+(known!=null?' '+value(known):'');
        tile.setAttribute('aria-label',desc);tile.title=desc;
        const position=String(pos+1).padStart(2,'0');
        tile.append(el('strong','digit',known==null?'◇':value(known)),
                    el('small','position',manga?'#'+position:position));
        if(manga){
          const seal=el('span','seal');
          seal.setAttribute('aria-hidden','true');
          tile.append(seal);
        }
        if(target){
          tile.type='button';tile.setAttribute('aria-pressed',String(selected?.uid===+uid&&selected?.pos===pos));
          tile.onclick=()=>{
            selected={key,uid:+uid,pos};
            table.querySelectorAll('[aria-pressed]').forEach(x=>x.setAttribute('aria-pressed',String(x===tile)));
            showTray();
            tray.querySelector('button').focus({preventScroll:true});
            tray.scrollIntoView({block:'nearest'});
          };
        }
        pieces.append(tile);
      });
      table.append(rack);
    }
    function showTray(){
      if(tray)tray.remove();
      tray=el('section','tray');
      const target=gnick(selected.uid)+' 第 '+(selected.pos+1)+' 位';
      tray.append(el('h3','tag',manga?target:'猜 '+target));
      const chips=el('div','chips');
      for(const n of [...Array(12).keys(),-1]){
        const chip=el('button','chip',value(n));chip.type='button';
        chip.setAttribute('aria-label','猜 '+value(n));chip.onclick=()=>{
          if(!selected)return;
          const {uid,pos}=selected;action({op:'guess',target:uid,pos,val:n});
        };chips.append(chip);
      }
      tray.append(chips);table.querySelector('.dv-rack[data-uid="'+selected.uid+'"]').after(tray);
    }
    if(selected)showTray();
    if(s.last_guess){
      const g=s.last_guess;
      table.append(el('div','finding',gnick(g.uid)+(g.hit?' 猜中':' 猜错')+' · '+gnick(g.target)+' 第 '+(g.pos+1)+' 位'+(g.hit?' 翻开 '+value(g.val):g.penalty?'，刚摸的暗牌已翻开':'')));
    }
    if(s.dead.length)table.append(el('div','finding','出局 · '+s.dead.map(u=>gnick(u)).join('、')));
    box.append(table);
  }
  return {render};
})();
"""
WEB_CSS=r"""
#gmain:has(.dv-table){max-height:calc(90dvh - 90px)}
#gpanel .card:has(.dv-table) #glog{display:none}
.dv-table{--ink:#222d2c;--paper:#eee7d6;--edge:#9e8c6b;--brass:#cfb883;--mark:#694c31;border:1px solid var(--edge);border-radius:9px;overflow:hidden;background:repeating-linear-gradient(0deg,transparent 0 4px,#ad966007 4px 5px),var(--paper);color:var(--ink);font-family:system-ui,sans-serif}
.dv-hero{color:#f8edcf;min-height:88px;padding:14px 20px;display:flex;align-items:center;position:relative;isolation:isolate;background:linear-gradient(112deg,#283b37,#42534a 58%,#263831)}
.dv-hero:after{content:"";position:absolute;z-index:-1;inset:7px;border:1px solid #d6c7a05c;box-shadow:inset 0 0 0 3px #ffffff08}
.dv-clasp{position:absolute;width:80px;height:26px;right:10%;top:48%;border-radius:6px;border:2px solid #b5a17b;box-shadow:0 3px 3px #19211a,inset 0 2px #f5dfac;background:linear-gradient(#b19768,#e8d0a1 46%,#9f8358 50%,#776345 72%,#ac9465)}
.dv-clasp:before,.dv-clasp:after{content:"";position:absolute;width:5px;height:5px;background:#614f36;box-shadow:0 1px #f4dba6;top:8px;border-radius:50%;left:5px}.dv-clasp:after{left:auto;right:5px}
body[data-game-appearance="anime"] .dv-clasp{display:none}
.dv-titles{border-left:3px solid var(--brass);padding-left:12px}.dv-stock{font-weight:600;letter-spacing:.1em;font-size:12px}.dv-name{font:bold 30px/1.15 Georgia,serif;letter-spacing:.04em;margin:3px 0 0}
.dv-status{font:700 14px/1.4 system-ui;margin:12px 16px 8px}
.dv-drawers{display:flex;gap:12px;padding:10px 16px 12px}
#gmain .dv-draw{display:inline-flex;align-items:center;gap:10px;margin:0;padding:6px 10px;border:1px solid #786b51;border-radius:5px;background:linear-gradient(#eadcc0,#d0bd96);color:#322c24;box-shadow:inset 0 1px white,0 3px #a69372;min-height:48px}
.dv-stack{display:grid;place-items:center;width:25px;height:30px;color:#e6d7b9;background:#303734;border:2px double #a38e64;border-radius:3px;box-shadow:2px 2px #e0ceaa,3px 3px #65583c}
.dv-draw[data-open="true"] .dv-stack{background:#f5edd9;color:#333e34}.dv-pull{font-size:13px}
.dv-hero + .dv-rack{margin-top:10px}.dv-rack{margin:0 12px 10px;padding:7px 9px 9px;border:1px solid #ac9c7c;border-bottom:5px solid #89775b;border-radius:5px;background:linear-gradient(#ebe2cc,#e1d5ba);box-shadow:inset 0 1px #fff8}
.dv-tag{display:table;max-width:100%;overflow-wrap:anywhere;margin:0 0 7px;font:700 12px system-ui;color:var(--mark);border-bottom:1px solid var(--edge);padding:0 2px 2px}
.dv-pieces{display:flex;flex-wrap:wrap;gap:6px;align-items:end}
.dv-table .dv-tile,#gmain button.dv-tile{box-sizing:border-box;display:grid;place-items:center;align-content:center;gap:2px;position:relative;min-width:45px;min-height:58px;max-width:72px;flex:1 0 45px;margin:0;padding:4px;color:#fff1cd;background:linear-gradient(120deg,#404946,#1e2928);border:1px solid #222d2b;border-radius:6px;box-shadow:inset 0 0 0 2px #4b5149,inset 0 0 0 3px #928a76,0 3px #151e1b}
.dv-table .dv-tile.open,#gmain button.dv-tile.open{color:#382f22;background:linear-gradient(125deg,#fff9e8,#e0d1ac);border-color:#b29f7e;box-shadow:inset 0 0 0 2px #fff3d7,inset 0 0 0 3px #c5b99a,0 3px #aa9570}
.dv-digit{font:700 26px/1 Georgia,serif}.dv-position{font:600 10px/1.2 monospace;opacity:.82}.dv-tile.hidden .dv-digit{font:26px/1 Georgia,serif;color:#e2c78f;text-shadow:1px 1px #000}
#gmain .dv-tile[aria-pressed="true"]{outline:3px solid #9d522f;outline-offset:1px;transform:translateY(-2px)}
.dv-tray{margin:0 12px 10px;padding:9px 10px;background:#d7c9a8;border:1px solid #ac9979;border-radius:5px}
.dv-chips{display:flex;flex-wrap:wrap;gap:5px}
#gmain .dv-chip{min-width:44px;min-height:44px;margin:0;border-radius:50%;border:1px solid #847154;color:#392d21;font:bold 18px Georgia,serif;background:radial-gradient(circle,#fff4d9 54%,#b9a077 56%,#ebdabb 61%);box-shadow:0 2px #887457}
#gmain .dv-table button:focus-visible{outline:3px solid #ac481d;outline-offset:2px}.dv-finding{padding:5px 14px 10px;font-size:13px;line-height:1.5;color:var(--mark)}
body[data-game-appearance="anime"] .dv-table{--paper:#f7e3b8;--ink:#1f3541;--edge:#41576a;--mark:#563c3d;border:2px solid #304658;background:repeating-linear-gradient(42deg,#e7bb751d 0 2px,transparent 2px 6px),var(--paper)}
body[data-game-appearance="anime"] .dv-hero{min-height:110px;background:linear-gradient(90deg,#1f3443 14%,#1f3443db 39%,transparent 68%),url('/game-art/davinci-bureau.webp') right 40%/auto 195% no-repeat,#1f3443}
@media(max-width:520px){.dv-rack,.dv-tray{margin-inline:7px}.dv-pieces{gap:4px}.dv-table .dv-tile,#gmain button.dv-tile{max-width:54px}.dv-name{font-size:26px}.dv-drawers{padding-inline:9px}.dv-status{margin-left:10px}}

/* A tabbed case folder and sealed evidence slips. */
.dv-files{--navy:#1d3446;--pin:#ac392c;--foil:#f8c477;--folder:#daa25a;--paper:#e3cfaa}
.dv-files .dv-rack{
  position:relative;margin:34px 13px 13px;padding:11px 12px 12px;
  border:2px solid var(--navy);border-radius:0 8px 8px 8px;
  background:linear-gradient(#fae2aa 0 4px,#675442 4px 6px,#ffeaba 6px 9px,#b87644 9px 10px,#e4b56f 10px);
  box-shadow:0 3px #795136,2px 5px #25334235}
.dv-files .dv-rack>.dv-tag{
  position:absolute;bottom:100%;left:-2px;margin:0;max-width:95%;text-overflow:ellipsis;overflow:hidden;white-space:nowrap;
  border:2px solid var(--navy);border-bottom:0;border-radius:7px 14px 0 0;transform:skew(-7deg);transform-origin:left bottom;
  background:#fae2aa;color:var(--navy);padding:3px 17px 3px 12px;font:800 13px/1.4 system-ui}
.dv-files .dv-rack>.dv-tag:before{content:"";display:inline-block;width:14px;height:11px;clip-path:polygon(0 0,44% 0,57% 23%,100% 23%,100% 100%,0 100%);background:var(--pin);margin-right:6px}
.dv-files .dv-rack:after{
  content:"";position:absolute;right:12px;top:-9px;width:9px;height:24px;
  border:2px solid var(--navy);border-top:0;border-radius:0 0 6px 6px;transform:rotate(14deg);box-shadow:1px 1px #fff1b4}
.dv-files .dv-pieces{gap:9px;padding:6px 4px 2px;align-items:center}
#gmain .dv-files .dv-tile{
  -webkit-tap-highlight-color:transparent;position:relative;isolation:isolate;display:grid;align-content:center;justify-content:center;
  flex:1 0 45px;max-width:75px;min-height:74px;padding:3px 0 18px;
  border:2px solid var(--navy);border-radius:3px 3px 7px 7px;
  background:repeating-linear-gradient(122deg,#365473 0 3px,#2c4a67 3px 7px);
  color:#fff2cf;box-shadow:inset 0 0 0 2px #263750,inset 0 0 0 3px #8199a4,2px 3px #604833}
.dv-files .dv-position{
  position:absolute;bottom:1px;left:50%;transform:translateX(-50%);padding:1px 4px;
  background:#162c40;color:#ffda8c;font:600 11px/1.15 monospace;opacity:1;letter-spacing:.04em;
  border-radius:4px 4px 0 0;white-space:nowrap}
.dv-files .dv-digit{font:900 31px/1 system-ui;letter-spacing:-.04em}
.dv-files .dv-tile.hidden .dv-digit{color:transparent;text-shadow:none}
.dv-files .dv-seal{position:absolute;right:-4px;bottom:13px;width:11px;height:12px;border-radius:50%;background:#bb4030;border:1px solid #522929;box-shadow:0 1px 0 #4009}
.dv-files .dv-tile:not(.open,.hidden) .dv-seal{width:12px;height:10px;right:1px;bottom:14px;border-radius:2px;background:#f2c372;border-color:#473729}
.dv-files .dv-tile:not(.open,.hidden) .dv-seal:before{content:"";display:block;position:absolute;left:1px;bottom:8px;width:8px;height:6px;border:2px solid #f2c372;border-bottom:0;border-radius:4px 4px 0 0}
.dv-files .dv-tile:not(.open,.hidden) .dv-seal:after{content:"";display:block;position:absolute;left:4px;top:2px;width:2px;height:4px;background:#493423}
.dv-files .hidden .dv-seal,.dv-files .dv-draw[data-open="false"] .dv-stack:after{
  content:"";top:39%;left:50%;transform:translate(-50%,-50%) rotate(-8deg);position:absolute;
  width:25px;height:25px;display:grid;place-items:center;box-sizing:border-box;border-radius:47% 53% 44% 56%;
  background:#b83331;border:2px solid #652535;box-shadow:inset 0 0 0 2px #ff8860,0 2px #381f29;color:#ffe1a4}
.dv-files .hidden .dv-seal:after,.dv-files .dv-draw[data-open="false"] .dv-stack:after{content:"封";font:900 13px/1 serif}
.dv-files .hidden:before{content:"";position:absolute;inset:0 0 14px;z-index:-1;
  background:linear-gradient(35deg,transparent 49%,#dec595 49% 51%,transparent 51%),
             linear-gradient(-35deg,transparent 49%,#dec595 49% 51%,transparent 51%)}
#gmain .dv-files .dv-tile.open{
  border-color:#564939;background:linear-gradient(135deg,#fffbe4 0 88%,#d2ad74 89%);
  color:#313749;box-shadow:inset 0 0 0 2px #fffbe0,inset 0 0 0 3px #c9a475,2px 3px #876138}
.dv-files .open .dv-seal{top:0;right:0;width:16px;height:14px;border:0;border-radius:0;
  background:var(--pin);clip-path:polygon(0 0,100% 0,100% 100%,67% 77%,70% 38%,39% 65%,36% 32%)}
.dv-files .open .dv-position{background:#e6c68f;color:#4e3b30}
#gmain .dv-files button.dv-tile[aria-pressed="true"]{outline:0;transform:translateY(-2px);z-index:2}
.dv-files .dv-tile[aria-pressed="true"]:after{
  content:"";position:absolute;pointer-events:none;top:39%;left:50%;transform:translate(-50%,-50%);
  width:43px;height:43px;box-sizing:border-box;border:3px solid #ffda74;border-radius:50%;
  box-shadow:0 0 0 2px #202942,inset 0 0 0 1px #1d3147;
  background:linear-gradient(125deg,#c4fbff61 0 21%,transparent 22% 26%,#ddfbff5c 27% 31%,#9cfff217 32%)}
.dv-files .dv-tile[aria-pressed="true"] .dv-position:after{content:"";position:absolute;bottom:3px;left:calc(50% + 15px);width:8px;height:21px;transform:rotate(-39deg);background:linear-gradient(#eed17c 20%,#884c32 20% 85%,#eed17c 85%);border:2px solid var(--navy);border-radius:4px}
.dv-files .dv-drawers{justify-content:center;padding:8px 4px 0;gap:24px}
#gmain .dv-files .dv-draw{background:none;border:0;box-shadow:none;gap:8px;padding:4px 6px;color:var(--navy)}
.dv-files .dv-stack{width:37px;height:46px;position:relative;transform:rotate(-7deg);background:repeating-linear-gradient(130deg,#344b6a 0 4px,#193853 4px 6px);color:transparent;border:2px solid var(--navy);box-shadow:0 2px #f5dab1,0 4px var(--navy),0 6px #f5dab1,0 8px var(--navy)}
.dv-files .dv-draw[data-open="true"] .dv-stack{transform:rotate(7deg);font:900 27px/1 system-ui;color:#223c53;background:linear-gradient(135deg,#fffce5 83%,#cf9b61 84%)}
.dv-files .dv-draw[data-open="false"] .dv-stack:after{top:50%}
.dv-files .dv-tray{position:relative;margin:12px 12px 0;padding:8px 10px 12px;border:2px solid #1f2b3a;border-radius:10px;background:linear-gradient(120deg,#396065,#193846);box-shadow:inset 0 0 0 2px #648482,0 4px #142737}
.dv-files .dv-tray>.dv-tag{font:bold 13px system-ui;letter-spacing:.05em;color:#fff0c3;border:0;margin:0 0 5px}
.dv-files .dv-chips{display:grid;grid-template-columns:repeat(13,minmax(0,1fr));gap:6px}
#gmain .dv-files .dv-chip{
  min-width:0;min-height:44px;padding:0;background:linear-gradient(#fff2c4 0 78%,#ccb184 79%);border:2px solid #172635;
  border-radius:6px;box-shadow:inset 0 2px #fff,0 2px #0d1c27;color:#1f3341;font:900 20px/1 system-ui}
#gmain .dv-files .dv-chip:last-child{background:linear-gradient(#3d5064 78%,#243040 79%);color:#fff1c5;box-shadow:inset 0 2px #718898,0 2px #0d1c27}
#gmain .dv-files .dv-chip:active{transform:translateY(2px)}
#gmain .dv-files .dv-chip:focus-visible{outline-color:#ffbe54}
@media(max-width:760px){
  .dv-files .dv-chips{grid-template-columns:repeat(6,minmax(0,1fr)) 1.25fr;gap:5px}
  #gmain .dv-files .dv-chip:last-child{grid-column:7;grid-row:1/3}
  .dv-files .dv-rack{margin-inline:8px;padding-inline:7px}
  .dv-files .dv-pieces{gap:7px;padding-inline:1px}
  .dv-files .dv-tray{margin-inline:8px;padding-inline:6px}
  #gmain .dv-files .dv-tile{max-width:58px;min-height:68px}
}
"""
