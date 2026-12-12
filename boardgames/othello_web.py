"""Lacquer and ink-print Othello surfaces with two-sided discs."""
WEB_CSS = r"""
.othello-table{--scene:url('/game-art/othello-printmaker.webp');--ink:#2a392f;--paper:#d8dfd2;--pitch:#426354;--grid:#213f32;--mark:#f8e7b2;--wood:#5d4939}
.othello-table [data-color="1"]{--piece:radial-gradient(at 32% 24%,#676962,#242720 65%,#181b16)}
.othello-table [data-color="2"]{--piece:radial-gradient(at 32% 24%,#fffdf2,#e4decc 70%,#c6bba1)}
.othello-table .disc-field{display:grid;grid-template-columns:15px repeat(8,minmax(0,1fr));grid-template-rows:17px repeat(8,auto);padding:4px 7px 9px 1px;background:var(--grain),linear-gradient(110deg,#6f5b42,var(--wood) 65%);border:2px solid #443a31;border-radius:6px;box-shadow:0 3px 0 #3a312a,0 5px 7px #0003}
.ot-axis{display:grid;place-items:center;font:600 11px/1 ui-monospace,monospace;color:#f1e9d8}
#gmain .ot-square{box-shadow:none;position:relative;display:grid;place-items:center;aspect-ratio:1;width:100%;margin:0;padding:0;border:0;border-radius:0;border-right:1px solid var(--grid);border-bottom:1px solid var(--grid);background-color:var(--pitch);background-image:linear-gradient(120deg,#fff1,transparent 65%);perspective:260px}
.ot-square[data-x="0"]{border-left:1px solid var(--grid)}.ot-square[data-y="0"]{border-top:1px solid var(--grid)}
.ot-square.star::after{content:"";position:absolute;width:6px;height:6px;border-radius:50%;background:var(--grid);right:-3px;bottom:-3px;pointer-events:none;z-index:1}
.ot-square:enabled::before{content:"";width:26%;aspect-ratio:1;border:2px solid var(--mark);border-radius:50%;background:#fffbdd24}
#gmain .ot-square:enabled:is(:hover,:focus-visible){box-shadow:inset 0 0 0 3px var(--mark)}
.ot-flipper{position:absolute;width:79%;aspect-ratio:1;transform-style:preserve-3d}
.ot-flipper>.disc-piece{position:absolute;inset:0;backface-visibility:hidden}
.ot-flipper .disc-piece[data-color="2"]{transform:rotateY(180deg)}
.ot-square.last .disc-piece::after{content:"";position:absolute;inset:38%;border:2px solid #c68648;border-radius:50%}
body[data-game-appearance="anime"] .othello-table{--ink:#252322;--paper:#ecd6af;--pitch:#e6cd9e;--grid:#514134;--metal:#a34423;--mark:#9c3723;background:repeating-linear-gradient(165deg,#fff2d9 0px 3px,#f4e2bd 4px 5px);border:2px solid #29231e}
body[data-game-appearance="anime"] .othello-table .disc-field{background:#39312b;border-color:#201b17;box-shadow:3px 3px #a95136}
body[data-game-appearance="anime"] #gmain .ot-square{background-image:radial-gradient(#63442733 .6px,transparent .8px);background-size:4px 4px}
body[data-game-appearance="anime"] .othello-table [data-color="1"]{--piece:repeating-linear-gradient(-44deg,#282522 0px 4px,#38312a 5px 6px)}
body[data-game-appearance="anime"] .othello-table [data-color="2"]{--piece:linear-gradient(135deg,#fff8df 68%,#e9dabe 69%)}
body[data-game-appearance="anime"] .othello-table .disc-piece{border:2px solid #28221c;box-shadow:1px 2px #332b22}
body[data-game-appearance="anime"] .ot-square:enabled::before{border-radius:2px;transform:rotate(8deg);background:radial-gradient(circle,#9c3723 25%,#fff7df 30%)}
"""
WEB_JS = r"""
const renderOthello=DiscTable.renderer({
  colors:["黑方","白方"],
  prompt:"点印记落子",
  help:"黑先白后。点空格上的印记落子，夹住的对手棋子会翻面。对手无处可下时继续走。求和须经对手同意。",
  counts:s=>s.players.map((uid,i)=>s.scores?.[uid]??s.board.flat().filter(n=>n===i+1).length),
  build(v){
    v.squares=[];
    const axis=text=>{DiscTable.element("span","ot-axis",v.field).textContent=text;};
    axis("");
    for(const letter of "ABCDEFGH")axis(letter);
    for(let y=0;y<8;y++){
      axis(y+1);
      for(let x=0;x<8;x++){
        const square=DiscTable.button("ot-square",v.field,"");
        square.dataset.x=x;square.dataset.y=y;
        if([1,5].includes(x)&&[1,5].includes(y))square.classList.add("star");
        square.onclick=()=>{if(!square.disabled)DiscTable.send(v,{x,y});};
        v.squares.push(square);
      }
    }
  },
  update(v,s,mine){
    const legal=new Set(gLegal().map(m=>m.x+","+m.y));
    const hints=new Set((s.hints||[]).map(p=>p.join(",")));
    const [lx,ly]=s.last_move||[];
    const filled=s.board.flat().filter(Boolean).length;
    for(const square of v.squares){
      const x=Number(square.dataset.x),y=Number(square.dataset.y);
      const n=s.board[y][x],key=x+","+y,prior=Number(square.dataset.stone||0);
      square.disabled=!(mine&&!n&&hints.has(key)&&legal.has(key));
      const where=String.fromCharCode(65+x)+(y+1);
      DiscTable.labeled(square,where+" "+(["空格","黑子","白子"][n])+(square.disabled?"":"，可落子"));
      square.classList.toggle("last",x===lx&&y===ly);
      square.dataset.stone=n;
      if(!n){if(square.firstChild)square.replaceChildren();continue;}
      let disc=square.firstChild;
      if(!disc){
        disc=DiscTable.element("span","ot-flipper",square);
        for(const color of [1,2])DiscTable.element("i","disc-piece",disc).dataset.color=color;
      }
      const face=color=>color===2?"rotateY(180deg)":"rotateY(0deg)";
      disc.style.transform=face(n);
      if(prior&&prior!==n&&filled===v.filled+1&&!matchMedia("(prefers-reduced-motion:reduce)").matches){
        disc.animate([{transform:face(prior)},{transform:face(n)}],{duration:360,easing:"ease-in-out"});
      }
    }
    v.filled=filled;
  }
});
"""
