"""Investigator cards, manuscript, d100 and private notebook for COC."""

WEB_JS = r"""
(() => {
  function node(tag,cls,text){
    const e=document.createElement(tag);e.className="ink-"+cls;
    if(text!=null)e.textContent=text;
    return e;
  }
  function button(cls,text,label,fn){
    const e=node("button",cls,text);
    e.type="button";e.disabled=!fn;e.setAttribute("aria-label",label);
    if(fn)e.onclick=fn;
    return e;
  }
  function drawing(cls,body){
    const e=node("span",cls);e.setAttribute("aria-hidden","true");
    e.innerHTML='<svg viewBox="0 0 100 84" stroke="#392d34" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'+body+'</svg>';
    return e;
  }
  // Drawings contain fixed geometry. Names, skills and story text always use textContent.
  const props={
    det:'<path d="M54 47L61 40L90 69L82 77Z" fill="#b06443"/><circle cx="41" cy="33" r="28" fill="#e0b65f"/><circle cx="41" cy="33" r="21" fill="#94d4cc"/><path d="M27 36Q27 22 41 20" stroke="white" fill="none" stroke-width="5"/>',
    doc:'<rect x="34" y="10" width="32" height="30" rx="7" fill="#995749"/><rect x="9" y="24" width="82" height="52" rx="10" fill="#b76443"/><path d="M10 39Q49 58 90 39" fill="none"/><circle cx="50" cy="49" r="20" fill="#fff0cc"/><path fill="#af382f" stroke="none" d="M45 35H55V44H64V54H55V63H45V54H36V44H45Z"/>',
    rep:'<rect x="14" y="15" width="19" height="16" rx="4" fill="#d7aa63"/><path d="M7 26H34L40 13H66L73 26H94V73H7Z" fill="#52737a"/><path d="M7 38H94V66H7Z" fill="#37334b"/><circle cx="54" cy="49" r="24" fill="#dec78e"/><circle cx="54" cy="49" r="17" fill="#366d75"/><path d="M44 50Q44 41 55 39" stroke="#fff6c3" stroke-width="5" fill="none"/><circle cx="82" cy="32" r="3" fill="#ed9758"/>',
    nat:'<path fill="#efa657" d="M50 43Q-6 -21 12 34Q14 48 30 49Q10 67 29 76Q43 81 50 54Q58 81 73 76Q90 65 71 49Q86 48 89 34Q107 -21 50 43Z"/><path d="M50 44L15 22M50 44L86 22M31 50L50 44L70 50M42 16L50 30L59 16" fill="none"/><path stroke-width="6" d="M50 31V59"/><circle cx="30" cy="35" r="7" fill="#539886"/><circle cx="71" cy="35" r="7" fill="#539886"/>',
    occ:'<path d="M26 76L34 55H66L74 76Z" fill="#c18056"/><circle cx="50" cy="34" r="29" fill="#978cc5"/><path fill="#ffe091" d="M49 13Q39 38 69 40Q45 61 33 36Q30 17 49 13Z"/><path fill="#fff7e0" stroke="none" d="M61 14L64 22L72 25L64 28L61 36L58 28L50 25L58 22Z"/>',
    arc:'<path d="M29 23Q2 15 19 48L31 54M71 23Q98 15 81 48L69 54" stroke-width="6" fill="none"/><path fill="#d28b56" d="M30 6H70L64 21Q92 43 62 68L67 77H33L38 68Q8 43 36 21Z"/><path d="M32 14H68M25 36H75M26 52H74M36 68H63" fill="none"/><path d="M25 37L37 51L50 37L63 51L75 37" fill="none" stroke="#ffe6a1" stroke-width="5"/>'
  };
  function exhibit(id,magic){
    const obj=props[id]||props.det;
    if(!magic)return drawing("figure",obj);
    const colors={det:"#81b0eb",doc:"#ff909f",rep:"#f7bc76",nat:"#6ccebb",occ:"#b59bfa",arc:"#ec9178"};
    const color=colors[id]||"#f7bc76";
    return drawing("figure",'<path fill="'+color+'" d="M27 34Q15 -3 39 19Q56 11 71 28Q87 15 81 45Q94 54 85 73Q67 83 37 73Q14 64 27 34Z"/>'+
      '<path fill="#fff6ec" d="M29 40Q44 24 70 41Q79 65 58 70Q28 73 29 40Z"/>'+
      '<path fill="'+color+'" d="M17 36Q19 15 30 13Q40 -4 61 9Q74 9 80 24Q57 43 17 36Z"/>'+
      '<path d="M17 36Q51 45 80 24" fill="none" stroke-width="7" stroke="#563971"/>'+
      '<path d="M42 45V51M60 44V50" stroke-width="5"/><path d="M49 55L53 55" fill="none"/>'+
      '<path d="M49 7L52 15L60 18L52 21L49 29L46 21L38 18L46 15Z" fill="#fff58b"/>'+
      '<g transform="translate(0 34) scale(.6)">'+obj+'</g><path fill="#fff8ac" stroke="none" d="M86 7L89 15L97 18L89 21L86 29L83 21L75 18L83 15Z"/>');
  }
  // Percentile dice show tens and units from the public roll. 00 and 0 mean 100.
  function dice(magic,roll){
    const ready=roll==null;
    if(magic){
      const gem=drawing("prism",
        '<g fill="#fffbdb" stroke="#794296" stroke-width="1.8">'+
        '<path d="M36 39Q14 34 4 14Q-3 35 16 42L7 41Q12 56 34 54L22 59Q38 68 43 54Z"/>'+
        '<path d="M64 39Q86 34 96 14Q103 35 84 42L93 41Q88 56 66 54L78 59Q62 68 57 54Z"/></g>'+
        '<path fill="#ec76b7" stroke="#663a96" d="M36 47L14 73L29 69L30 80L50 61L70 80L71 69L86 73L64 47Z"/>'+
        '<path fill="#f6c35c" stroke="#744197" d="M50 6L81 29L72 55L50 74L28 55L19 29Z"/>'+
        '<path fill="#6140ae" stroke="#fff1bf" d="M50 12L76 30L68 53L50 68L32 53L24 30Z"/>'+
        '<path fill="#94edff" stroke="none" d="M50 14L74 30H26ZM26 32L34 52L37 32ZM74 32L66 52L63 32Z"/>'+
        '<path fill="#d690ff" stroke="none" d="M50 66L34 52H66ZM38 29L50 14L62 29Z"/>'+
        '<path fill="#fff599" stroke="#fffcdf" stroke-width="1" d="M50 1L54 10L62 13L54 16L50 25L46 16L38 13L46 10Z"/>');
      gem.append(node("b",ready?"star":"value",ready?"✦":roll));
      return gem;
    }
    const pair=node("span","dice");
    const tens=ready?"%":String(Math.floor(roll%100/10))+"0",units=ready?"◆":roll%10;
    for(const [i,n] of [tens,units].entries()){
      const [rim,lit,front,shade]=i?["#56261f","#eea474","#af3929","#742c25"]:
        ["#735336","#fffdf0","#fff0c4","#b18250"];
      const die=drawing("solid",
        '<g stroke="'+rim+'" stroke-width="2">'+
        '<path fill="'+shade+'" d="M7 30L33 5L64 3L93 25L89 59L55 82L19 69Z"/>'+
        '<path fill="'+lit+'" d="M7 30L33 5L64 3L93 25L70 20L32 24Z"/>'+
        '<path fill="'+front+'" d="M7 30L32 24L19 69ZM33 5L55 13L64 3L70 20L32 24Z"/>'+
        '<path fill="'+front+'" d="M32 24L70 20L83 53L53 67L21 58Z"/>'+
        '<path fill="none" d="M19 69L53 67L55 82M83 53L89 59M70 20L93 25L83 53M55 13L32 24"/></g>'+
        '<path stroke="white" opacity=".7" stroke-width="3" d="M15 27L34 9L46 8" fill="none"/>');
      die.append(node("b","facet",n));pair.append(die);
    }
    return pair;
  }
  function skillToken(magic){
    return magic?drawing("starlet",
      '<path fill="#ffd676" stroke="#8952af" stroke-width="4" d="M50 2L64 27L94 32L73 54L78 80L50 68L22 80L27 54L6 32L36 27Z"/>'+
      '<path fill="#fff0bc" stroke="none" d="M50 3L50 46L8 33L36 27Z"/>'+
      '<path fill="#f088ae" stroke="none" d="M50 46L77 78L50 67L23 78Z"/>'):
      drawing("tick",'<path fill="none" stroke="#785835" stroke-width="6" d="M14 13H79V77H14Z"/>'+
        '<path fill="none" class="ink-check" stroke="#a83e29" stroke-width="13" d="M19 37L46 63L97 5"/>');
  }

  let notebook;
  GRENDER.coc=function(box,s){
    const room=state.gst.room,rid=room.room_id,me=state.uid,token=state.token;
    const member=s.players.includes(me)&&room.players.includes(me)&&!room.spectators?.includes(me);
    const playing=room.status==="playing",live=member&&playing,kp=live&&s.kp_uid===me;
    const pv=live?state.gpriv:null,magic=gameAppearance()==="anime";
    const picked=s.picked||{},setup=s.phase==="setup";
    const card=!setup&&pv?.card?.id===picked[me]?pv?.card:null;
    if(!notebook||notebook.rid!==rid||notebook.me!==me||notebook.token!==token||
       notebook.round!==room.round||notebook.phase!==s.phase||notebook.live!==live){
      notebook={rid,me,token,live,round:room.round,phase:s.phase,scene:"",skill:""};
    }
    const d=notebook;
    if(!kp){d.scene="";d.finish=false;}
    const root=node("section","table"+(magic?" ink-starlit":""));
    box.append(root);
    const fresh=()=>root.isConnected&&state.uid===me&&state.token===token&&state.groom===rid&&
      state.gst?.room===room&&state.gst.state===s&&notebook===d;
    const busy=!!d.pending;
    function send(action){
      if(!fresh()||!live||d.pending)return;
      d.pending=action.op;d.edit=null;d.finish=false;
      renderGamePanel();
      function done(reply){
        if(notebook!==d||state.groom!==rid||state.uid!==me||state.token!==token)return;
        d.pending=false;
        if(reply?.ok&&action.op==="set_scene"&&d.scene.trim()===action.scene)d.scene="";
        renderGamePanel();
      }
      gameAPI("action",{room_id:rid,action}).then(done,()=>done(null));
    }
    const head=node("header","head");
    head.append(node("b","title",setup?"调查员名册":playing?"调查手记":"调查结束"),
      node("span","kp","KP · "+gnick(s.kp_uid)+(kp?"（我）":"")));
    if(!member)head.append(node("b","view","观战"));
    root.append(head);
    if(setup){
      const used=Object.values(picked),deck=pv?.deck||[];
      const grid=node("div","grid");
      for(const c of deck){
        const owner=s.players.find(u=>picked[u]===c.id);
        const available=live&&!picked[me]&&owner==null&&!busy;
        const label=c.name+"，"+c.desc+(owner==null?"":"，"+gnick(owner)+" 已选");
        const b=button("portrait",null,label,available?()=>send({op:"choose_card",card_id:c.id}):null);
        b.dataset.card=c.id;
        const top=node("span","cover");
        top.append(exhibit(c.id,magic));
        if(owner!=null){
          b.classList.add("ink-taken");
          top.append(node("b","stamp",owner===me?"我已选":gnick(owner)));
        }
        b.append(top,node("b","job",c.name),node("span","desc",c.desc));
        grid.append(b);
      }
      if(deck.length)root.append(grid);
      else{
        // Observers receive no deck and no investigator sheet.
        const seats=node("div","observers");
        for(const u of s.players)seats.append(node("span","entry",gnick(u)+(picked[u]?" · 已选":" · 待选")));
        root.append(seats);
      }
      const foot=node("footer","bar");
      foot.append(node("strong","count","已选 "+used.length+"/"+s.players.length));
      if(kp)foot.append(button("begin","开始调查","开始调查",!busy&&s.players.every(u=>picked[u])?
        ()=>send({op:"begin"}):null));
      else if(live)foot.append(node("span","hint",picked[me]?"等待 KP 开始":"点选一张调查员卡"));
      root.append(foot);return;
    }
    root.classList.add(magic?"ink-astral":"ink-folder");
    const manuscript=node("div","scene",s.scene||"等待 KP 描述场景");
    if(s.scene||playing)root.append(manuscript);
    function field(key,label){
      const e=node(key==="skill"?"input":"textarea",key);
      e.value=d[key];e.placeholder=label;e.setAttribute("aria-label",label);
      e.autocomplete="off";e.disabled=busy;
      if(key==="scene")e.rows=2;
      e.onfocus=()=>{d.edit=key;};
      e.onblur=()=>{if(e.isConnected&&d.edit===key)d.edit=null;};
      e.oninput=()=>{d[key]=e.value;d.caret=e.selectionStart;};
      return e;
    }
    if(card){
      const sheet=node("section","sheet");
      const id=node("div","identity");
      id.append(exhibit(card.id,magic),node("strong","job",card.name));
      const attrs=node("div","attrs");
      for(const [k,v] of Object.entries(card.attrs)){
        const cell=node("span","attr",k);cell.append(node("b","stat",v));attrs.append(cell);
      }
      id.append(attrs);sheet.append(id);
      const skills=node("div","skills"),bar=node("div","rollbar"),input=field("skill","输入技能名");
      const roll=button("roll",null,"掷 d100 检定",busy?null:()=>{
        const skill=input.value.trim();
        if(skill)send({op:"check",skill});
      });
      const toss=node("span","toss",d.pending==="check"?"投掷中":"掷骰");
      toss.append(node("small","scale","d100"));
      roll.append(dice(magic),toss);
      if(d.pending==="check")bar.setAttribute("aria-busy","true");
      function highlight(){
        const v=input.value.trim();
        roll.disabled=busy||!v;
        bar.classList.toggle("ink-primed",!!v);
        roll.setAttribute("aria-label",v?"为"+v+"掷 d100 检定":"掷 d100 检定");
        for(const b of skills.children)b.setAttribute("aria-pressed",b.dataset.skill===v);
      }
      for(const [k,v] of Object.entries(card.sig)){
        const b=button("pick",null,k+" "+v,busy?null:()=>{
          if(!fresh())return;
          input.value=d.skill=k;highlight();
          roll.focus({preventScroll:true});
        });
        b.dataset.skill=k;
        b.append(skillToken(magic),node("span","label",k),node("b","percent",v));
        skills.append(b);
      }
      highlight();input.addEventListener("input",highlight);
      input.onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing)roll.click();};
      bar.append(input,node("span","arrow","➜"),roll);sheet.append(skills,bar);root.append(sheet);
    }
    // Show the latest public check directly beneath the local dice tray.
    const last=s.last_check;
    if(last){
      const outcome=node("div","outcome");
      outcome.setAttribute("role","status");
      const face=dice(magic,last.roll),result=node("span","result");
      face.setAttribute("aria-hidden","true");
      result.append(node("b","who",gnick(last.uid)+" · "+last.skill));
      if(!magic)result.append(node("strong","value",last.roll));
      else result.append(node("small","scale","d100"));
      outcome.setAttribute("aria-label",gnick(last.uid)+" "+last.skill+"，d100 掷出 "+last.roll+"，"+last.level);
      outcome.append(face,result,node("b","level",last.level));
      root.append(outcome);
    }
    if(kp){
      const control=node("section","control");
      const text=field("scene","输入新场景文案");
      const update=button("update","更新场景","更新场景",busy?null:()=>{
        const scene=text.value.trim();if(scene)send({op:"set_scene",scene});
      });
      const validate=()=>{update.disabled=busy||!text.value.trim();};
      validate();text.addEventListener("input",validate);
      control.append(text,update);root.append(control);
    }
    const journal=node("div","journal");
    journal.setAttribute("aria-label","剧情与检定记录");journal.tabIndex=0;
    for(const line of s.logs||[])journal.append(node("div","line",line));
    const archive=node("details","archive");
    archive.append(node("summary","binding","剧情与检定 · "+(s.logs||[]).length+" 条"),journal);
    archive.open=!!d.reading||!playing;
    archive.ontoggle=()=>{
      d.reading=archive.open;
      if(archive.open)journal.scrollTop=journal.scrollHeight;
    };
    root.append(archive);
    if(archive.open)journal.scrollTop=journal.scrollHeight;
    if(kp){
      const bar=node("footer","bar");
      function toggle(){
        if(!fresh())return;
        d.finish=!d.finish;renderGamePanel();
        box.querySelector(".ink-end")?.focus({preventScroll:true});
      }
      bar.append(button("end",d.finish?"继续调查":"结束调查",d.finish?"继续调查":"结束调查",busy?null:toggle));
      if(d.finish)bar.append(button("finish","确认结束","确认结束调查",()=>send({op:"end"})));
      root.append(bar);
    }
    // Public updates must not discard an in-progress scene or skill entry.
    if(d.edit&&!busy){
      const input=root.querySelector(".ink-"+d.edit);
      if(input){input.focus({preventScroll:true});input.setSelectionRange(d.caret??input.value.length,d.caret??input.value.length);}
    }
  };
})();
"""

WEB_CSS = r"""
#gmain:has(.ink-table){max-height:calc(90dvh - 165px)}
/* This game's private card is rendered once in the interactive notebook. */
#gmain:has(.ink-table)~#gpriv{display:none!important}
#gmain:has(.ink-table)~#glog{max-height:56px}
.ink-table{--deep:#173f40;--sea:#336360;--paper:#fff2cd;--edge:#c9a46a;--muted:#e8d4a6;--ink:#352a23;--seal:#943831;--shade:#41291fa6;--sky:#dbaf68;container-type:inline-size;background:repeating-linear-gradient(45deg,#ffffff06 0 4px,transparent 4px 9px),var(--sea);color:var(--paper);border-radius:13px;overflow:hidden;border:2px solid var(--deep);font:14px/1.4 "Microsoft YaHei UI",sans-serif}
.ink-table.ink-starlit{--deep:#352f68;--sea:#69559d;--paper:#fff4fd;--edge:#cb9ede;--muted:#edd7ff;--ink:#332451;--seal:#933a69;--shade:#302051aa;--sky:#99d7ed;background:radial-gradient(#fcd9ff44 1px,transparent 1.5px) 0 0 / 15px 15px,var(--sea)}
.ink-table *{box-sizing:border-box}
.ink-head,.ink-bar,.ink-outcome,.ink-identity,.ink-control,.ink-rollbar{display:flex;align-items:center;gap:9px;padding:8px 12px}
.ink-head,.ink-bar{justify-content:space-between;background:var(--deep);font-weight:bold}
.ink-title{font-size:16px;flex:none;letter-spacing:.08em}
.ink-kp,.ink-stamp,.ink-entry{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ink-view{flex:none}
.ink-grid,.ink-observers{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));padding:13px;gap:14px 10px}
.ink-entry{padding:9px 4px;text-align:center;background:var(--deep);border-radius:5px}
.ink-figure{display:block;position:relative;width:90px;flex:none}
.ink-table svg{width:100%;display:block}
#gmain .ink-table button{display:flex;align-items:center;justify-content:center;gap:6px;padding:7px 12px;border:1px solid var(--edge);box-shadow:0 3px var(--shade);border-radius:7px;font:inherit;font-weight:bold;background:var(--paper);color:var(--ink);margin:0;min-height:43px;opacity:1;transform:none;cursor:pointer;touch-action:manipulation}
#gmain .ink-table button:disabled{cursor:default;opacity:.6}
#gmain .ink-table button:focus-visible,#gmain .ink-table :is(input,textarea):focus-visible{outline:3px solid #f9be51;outline-offset:1px}
#gmain .ink-table .ink-portrait{flex-direction:column;justify-content:flex-start;position:relative;padding:4px 4px 9px;gap:3px;min-width:0;border:2px solid var(--edge);border-radius:5px}
#gmain .ink-table .ink-portrait:enabled:hover{border-color:#fff4bd;box-shadow:0 0 0 2px #ffca54}
#gmain .ink-table .ink-taken{opacity:1}
.ink-cover{width:100%;display:grid;place-items:center;position:relative;background:repeating-radial-gradient(circle at center,#eed598 0 7px,#dbb777 8px 9px,#f2d998 10px 19px);border-radius:4px}
.ink-starlit .ink-cover{background:radial-gradient(circle at 50% 70%,#fff7ee 5%,#72c9dd 60%,#9797ed 99%);border-radius:36% 36% 9px 9px / 25px 25px 9px 9px}
#gmain .ink-starlit .ink-portrait{border-radius:32% 32% 14px 14px / 26px 26px 14px 14px}
.ink-job{font-size:15px;flex:none}
.ink-desc{padding-inline:5px;font-size:13px;font-weight:normal;text-align:left}
.ink-stamp{position:absolute;max-width:94%;padding:3px 8px;border:3px double var(--paper);background:var(--seal);color:white;transform:rotate(-9deg);bottom:10%;border-radius:4px}
.ink-scene,.ink-journal,.ink-sheet{margin:9px;background:var(--paper);color:var(--ink);border-radius:6px;box-shadow:0 3px var(--shade)}
.ink-scene,.ink-journal{white-space:pre-wrap;overflow-wrap:anywhere;padding:9px 12px;overflow:auto;overscroll-behavior:contain;max-height:122px}
.ink-scene{border-left:6px solid var(--seal);background:repeating-linear-gradient(transparent 0 23px,#72574425 23px 24px),var(--paper);line-height:24px;padding-block:2px}
.ink-binding{padding:11px 13px;cursor:pointer;font-weight:700}
.ink-archive[open] .ink-binding{padding-bottom:0}
.ink-journal{max-height:110px;font-size:13px;line-height:1.6;background:var(--deep);color:var(--paper)}
.ink-line+.ink-line{border-top:1px dotted #ffffff47}
.ink-identity{background:var(--muted);border-radius:6px 6px 0 0;padding:4px 9px}
.ink-identity .ink-figure{width:60px}
.ink-attrs{margin-left:auto;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px;max-width:400px;flex:1}
.ink-attr{font:12px/1.2 monospace;text-align:center;border-left:1px solid var(--edge)}
.ink-stat{margin-left:4px;font-size:14px}
.ink-control{padding:2px 9px;align-items:stretch}
#gmain .ink-table :is(input,textarea){width:100%;min-width:0;padding:6px 9px;margin:0;font:inherit;border:1px solid var(--edge);border-radius:6px;background:#fffdf7;color:var(--ink);min-height:45px;resize:vertical}
#gmain .ink-table :is(.ink-update,.ink-roll,.ink-begin,.ink-finish){flex:none;background:var(--seal);color:white;border:2px solid var(--edge)}
@container(max-width:539px){
 .ink-head,.ink-bar{padding:6px 9px;font-size:13px}
 .ink-grid,.ink-observers{grid-template-columns:repeat(2,minmax(0,1fr));padding:9px;gap:9px}
 .ink-desc{font-size:12px;line-height:1.35;padding-inline:2px}
 .ink-job{font-size:14px}
 .ink-cover .ink-figure{width:74px}
 .ink-identity{gap:4px}
 .ink-identity .ink-figure{width:43px}
 .ink-attrs{grid-template-columns:repeat(3,minmax(0,1fr));gap:5px 0}
 .ink-attr{font-size:11px}
 .ink-stat{font-size:12px;margin-left:2px}
 .ink-scene,.ink-sheet,.ink-journal{margin:7px}
 .ink-scene{max-height:99px}
 .ink-journal{max-height:74px}
 .ink-control{padding-inline:7px}
}

/* Selected skill, roll and last public check follow reading order. */
.ink-skills{display:grid;padding:8px 12px;gap:6px 10px;grid-template-columns:repeat(3,minmax(0,1fr))}
.ink-rollbar{padding:6px 10px;gap:7px}
.ink-arrow{font-size:20px;opacity:.5}
.ink-primed .ink-arrow{opacity:1;color:#ffdc7b}
#gmain .ink-table .ink-roll{padding:1px 11px 1px 5px;min-height:54px;gap:5px}
.ink-toss{display:grid;font-size:16px;line-height:1.2}
.ink-scale{font:700 12px/1.2 monospace}
.ink-solid,.ink-prism{display:block;position:relative;flex:none}
.ink-result{display:grid;gap:1px;min-width:0;overflow-wrap:anywhere}
.ink-level{flex:none;margin-left:auto}
.ink-outcome{gap:9px;margin:9px;padding:4px 11px;min-height:63px}
.ink-control{padding-block:1px}
.ink-label{min-width:0;line-height:1.2}
.ink-binding{padding-block:9px}

/* A clipped index sheet, pencil marks and two resin percentile dice. */
.ink-folder .ink-sheet{background:linear-gradient(103deg,#eedcb4,#fff4d8 28%,#f4e3bb 85%,#e5ca96);
 border:1px solid #ad8657;border-radius:2px;box-shadow:1px 3px #cca570,2px 5px 3px #171a1670}
.ink-folder .ink-identity{position:relative;padding:6px 10px;background:#d8b78073;border-bottom:3px double #ac8557}
.ink-folder .ink-identity::before{content:"";position:absolute;left:20px;top:-5px;width:8px;height:16px;border:2px solid #71634d;border-radius:4px 4px 10px 10px;box-shadow:1px 1px #efeadc;z-index:1;transform:rotate(12deg)}
.ink-folder .ink-identity .ink-figure{background:#fffaed;padding:3px;transform:rotate(-6deg);box-shadow:0 2px 3px #51361366}
.ink-folder .ink-job{font-family:serif}
.ink-folder .ink-skills{gap:0 15px;padding-block:2px 7px}
#gmain .ink-folder .ink-pick{justify-content:start;border:0;border-radius:0;border-bottom:1px solid #a98b677a;box-shadow:none;background:transparent;gap:6px;padding:2px;min-height:45px}
.ink-tick{width:19px;flex:none}
.ink-check{visibility:hidden}
.ink-pick[aria-pressed=true] .ink-check{visibility:visible}
.ink-folder .ink-percent{margin-left:auto;color:#1c4c70;padding:3px 5px;min-width:34px;font:italic bold 18px/1.1 Georgia,serif;border:2px solid transparent}
#gmain .ink-folder .ink-pick[aria-pressed=true]{color:#8d2f1d;background:linear-gradient(177deg,transparent 28%,#e1b35766 29% 77%,transparent 79%)}
.ink-folder .ink-pick[aria-pressed=true] .ink-percent{border-color:#ac3b26;border-radius:55% 44% 53% 40%;transform:rotate(-6deg)}
.ink-folder .ink-rollbar{color:#faf0c9;background:#183e39;box-shadow:inset 0 0 0 3px #67472d,inset 0 0 0 4px #ce9f60;padding:9px 12px}
#gmain .ink-folder .ink-skill{border:0;border-radius:1px;background:#fbebc6;border-bottom:2px solid #ce9b56;font-weight:bold}
#gmain .ink-folder .ink-roll{background:linear-gradient(#89462b,#673428);border:1px solid #ffca7a;box-shadow:inset 0 0 0 3px #642a22,0 2px 0 #21130f}
.ink-dice{display:flex;align-items:center;flex:none;filter:drop-shadow(1px 3px 1px #21160870)}
.ink-solid{width:60px;transform:rotate(-14deg) translateY(-3px)}
.ink-solid+.ink-solid{margin-left:-7px;transform:rotate(17deg) translateY(4px)}
.ink-roll .ink-solid{width:44px}
.ink-facet{color:#50331f;position:absolute;inset:4% 0 0 3%;display:grid;place-items:center;text-shadow:0 1px 0 #fff4db;font:900 17px/1 Georgia,serif}
.ink-solid+.ink-solid .ink-facet{color:#fff8cb;text-shadow:0 1px 0 #611e12}
.ink-roll .ink-facet{font-size:13px}
.ink-folder .ink-outcome{background:#fff1cd;color:#493520;border-left:5px solid #cca064;box-shadow:1px 2px 3px #14211888}
.ink-folder .ink-value{font:bold 23px/1 monospace;color:#1b5265}
.ink-folder .ink-level{border:3px double #a23a28;border-radius:3px;transform:rotate(-6deg);color:#9b3426;font:bold 16px/1.3 serif;padding:4px 7px}

/* A constellation rack with pendant stars and a winged crystal. */
.ink-astral .ink-sheet{border-radius:18px;background:radial-gradient(#f9f4ff 1px,transparent 1.5px) 0 0/14px 14px,linear-gradient(140deg,#d4c6ff,#bce5ff)}
.ink-astral .ink-identity{background:#fff1ff;border-radius:18px 18px 48% 48% / 18px 18px 12px 12px;padding:6px 10px;border-bottom:2px solid #bd9ae3}
.ink-astral .ink-skills{padding:9px;gap:8px}
#gmain .ink-astral .ink-pick{display:grid;grid-template-columns:auto 1fr;grid-template-rows:26px auto;justify-items:center;gap:1px 2px;background:linear-gradient(#6c55ab,#483676);color:#fffbff;padding:3px 5px 7px;border-radius:9px 9px 45% 45% / 9px 9px 10px 10px;border:2px solid #fef0ff;box-shadow:0 3px 0 #6b469c;min-height:61px}
.ink-starlet{width:31px;grid-area:1/1/2/3;transform:translateX(-14px) rotate(-10deg)}
.ink-astral .ink-percent{grid-area:1/1/2/3;padding-left:29px;font-size:17px;line-height:1;color:#ffedaa}
.ink-astral .ink-label{grid-area:2/1/3/3}
#gmain .ink-astral .ink-pick[aria-pressed=true]{background:linear-gradient(#fff8cb,#ffcc83);border-color:#fff7c9;color:#582b65;box-shadow:0 0 0 2px #b13f7f,0 4px #763672;transform:translateY(-2px)}
.ink-astral .ink-pick[aria-pressed=true] .ink-percent{color:#803071}
.ink-pick[aria-pressed=true] .ink-starlet{filter:drop-shadow(0 0 2px #be539b);transform:translateX(-14px) rotate(12deg) scale(1.13)}
.ink-astral .ink-rollbar{background:#413373;border-radius:8px 8px 18px 18px}
#gmain .ink-astral .ink-skill{border-radius:28px;background:#fff3ff;padding-inline:13px}
#gmain .ink-astral .ink-roll{border-radius:32px 12px 32px 12px;padding:0 16px 0 0;gap:2px;background:linear-gradient(145deg,#5631a9,#ab397b);border:2px solid #ffe890}
.ink-prism{width:89px}
.ink-roll .ink-prism{width:64px}
.ink-prism .ink-star,.ink-prism .ink-value{position:absolute;inset:0;display:grid;place-items:center;color:white;font:900 18px/1 sans-serif;text-shadow:0 1px 2px #231155}
.ink-prism .ink-star{color:#fff69b}
.ink-astral .ink-outcome{border-radius:42px 14px 14px 42px;background:linear-gradient(90deg,#503891,#302154);border:1px solid #c5acff;padding:0 9px 0 0;color:white}
.ink-astral .ink-scale{color:#ffe395}
.ink-astral .ink-level{padding:7px 12px;background:#ffde89;color:#532153;clip-path:polygon(0 0,100% 0,93% 50%,100% 100%,0 100%,7% 50%)}
@media(prefers-reduced-motion:no-preference){
 .ink-roll:active .ink-dice,.ink-rollbar[aria-busy=true] .ink-dice{transform:rotate(14deg) translateY(-3px)}
 .ink-roll:active .ink-prism,.ink-rollbar[aria-busy=true] .ink-prism{transform:translateY(-5px) scale(1.1)}
}
@container(max-width:539px){
 .ink-folder .ink-skills{grid-template-columns:repeat(2,minmax(0,1fr));padding:0 8px 6px;gap:0 9px}
 #gmain .ink-folder .ink-pick{min-height:41px;gap:4px;font-size:13px}
 .ink-folder .ink-percent{font-size:16px;min-width:29px;padding-inline:2px}
 .ink-astral .ink-skills{gap:7px;padding:8px}
 #gmain .ink-astral .ink-pick{font-size:12px;padding:2px 2px 6px;min-height:58px}
 .ink-astral .ink-percent{font-size:15px;padding-left:26px}
 .ink-starlet{width:26px}
 .ink-rollbar{gap:4px;padding:5px 8px}
 .ink-arrow{font-size:15px}
 .ink-folder .ink-rollbar{padding:8px 9px}
 .ink-roll .ink-solid{width:39px}
 .ink-solid{width:49px}
 .ink-outcome{gap:6px;margin:8px 7px;padding-inline:6px;font-size:13px;min-height:60px}
 .ink-folder .ink-level{font-size:14px;padding:4px}
 .ink-folder .ink-value{font-size:20px}
 .ink-prism{width:78px}
 .ink-roll .ink-prism{width:57px}
 .ink-folder .ink-identity{padding:5px 8px}
}
"""
