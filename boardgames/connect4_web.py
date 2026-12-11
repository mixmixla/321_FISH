"""Seven physical drop lanes. All placements come from a public board and private legal list."""
WEB_CSS = r"""
.connect4-table{--scene:url('/game-art/connect4-matsuri.webp');--timber:repeating-linear-gradient(3deg,#ab75471c 0 2px,transparent 4px 8px),linear-gradient(100deg,#d4a471,#f2d9a4 45%,#bd8c60)}
.connect4-table [data-color="1"]{--piece:radial-gradient(at 35% 28%,#dc725c,#ac493d 65%,#7e342c)}
.connect4-table [data-color="2"]{--piece:radial-gradient(at 35% 28%,#ffdfa1,#dcab4e 65%,#b98738)}
.connect4-table .disc-piece::before{content:"";position:absolute;inset:16%;border:1px solid #48261055;border-radius:50%;box-shadow:0 1px #fff5,inset 0 1px #fff5}
.connect4-table [data-color="2"]::before{inset:28%;border-radius:15%;transform:rotate(45deg)}
.connect4-table .disc-field{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));border:solid #846348;border-width:5px 7px 10px;border-radius:8px;background:var(--timber);box-shadow:0 4px 0 #654d3c,0 6px 6px #3d2e261f;overflow:hidden}
#gmain .c4-lane{border-radius:0;box-shadow:none;display:grid;grid-template-rows:26px repeat(6,1fr);place-items:center;width:100%;padding:3px 0 5px;border:0;border-right:1px solid #72553a88;border-left:1px solid #fff9;background:linear-gradient(105deg,#ffffff66,#ffffff11 42%,#a5c4bf28);color:#332923;position:relative}
.c4-inlet{width:79%;border-radius:50%;height:12px;background:#574637;box-shadow:inset 0 3px 3px #352719,0 2px 0 #fff9;display:grid;place-items:center}
.c4-inlet::after{content:"";border:4px solid transparent;border-top-color:#f7e4c1;transform:translateY(2px)}
.c4-lane:disabled .c4-inlet::after{opacity:0}
.c4-slot{width:100%;aspect-ratio:1;display:grid;place-items:center;position:relative}
.c4-slot::before{content:"";position:absolute;inset:10%;border-radius:50%;background:linear-gradient(150deg,#593e2340,#fffc);box-shadow:inset 1px 2px 3px #493a2d35}
.c4-slot.target::after{content:"";position:absolute;width:28%;height:28%;border:2px solid #514a34;border-radius:50%;background:#fff5}
#gmain .c4-lane:enabled:is(:hover,:focus-visible){background:#fff5}
.c4-slot .disc-piece{width:82%}
.c4-slot.last .disc-piece::after{content:"";position:absolute;width:12%;height:12%;background:#fff5d5;left:44%;top:44%;border-radius:50%}
.c4-slot.line .disc-piece{outline:3px solid #fff6c7;outline-offset:-4px}
body[data-game-appearance="anime"] .connect4-table{--paper:#fbc98e;--ink:#292642;--metal:#ae5334;--timber:repeating-linear-gradient(110deg,#fce1a2 0 12px,#ffce83 12px 24px);border:2px solid #292642;background:repeating-linear-gradient(125deg,#ffebc4 0 8px,#ffdfac 8px 10px)}
body[data-game-appearance="anime"] .connect4-table .disc-field{border-color:#292642;box-shadow:0 4px #a64435}
body[data-game-appearance="anime"] #gmain .c4-lane{border-color:#3c2e51;background:#726aac33}
body[data-game-appearance="anime"] #gmain .c4-lane:enabled:is(:hover,:focus-visible){background:#fff8}
body[data-game-appearance="anime"] .connect4-table .disc-piece{border:2px solid #352540;box-shadow:1px 2px #352540}
body[data-game-appearance="anime"] .connect4-table [data-color="1"]{--piece:linear-gradient(135deg,#ff8462 46%,#ec5542 47%)}
body[data-game-appearance="anime"] .connect4-table [data-color="2"]{--piece:linear-gradient(135deg,#ffe184 46%,#ffb442 47%)}
"""
WEB_JS = r"""
const renderConnect4=DiscTable.renderer({
  colors:["红方","金方"],
  help:"点列口或列内筹码投子。小圆环是可落位置，连成四枚获胜。↶ 悔棋，½ 求和，⚑ 认输。",
  counts:s=>[1,2].map(n=>s.board.flat().filter(v=>v===n).length),
  build(v){
    v.lanes=[];v.slots=[];
    for(let x=0;x<7;x++){
      const lane=DiscTable.button("c4-lane",v.field,"第 "+(x+1)+" 列");lane.dataset.col=x;
      DiscTable.element("span","c4-inlet",lane);
      for(let y=0;y<6;y++){
        const slot=DiscTable.element("span","c4-slot",lane);
        slot.dataset.x=x;slot.dataset.y=y;v.slots[y*7+x]=slot;
      }
      lane.onclick=()=>{if(!lane.disabled)DiscTable.send(v,{col:x});};
      v.lanes.push(lane);
    }
  },
  update(v,s,mine){
    const legal=new Set(gLegal().map(m=>m.col));
    const [lx,ly]=s.last_move||[];
    const filled=s.board.flat().filter(Boolean).length;
    const line=new Set();
    if(s.winner_uid!=null&&!s.common?.ended&&s.board[ly]?.[lx]){
      for(const [dx,dy] of [[0,1],[1,0],[1,1],[1,-1]]){
        const run=[ly*7+lx];
        for(const sign of [-1,1]){
          let x=lx+dx*sign,y=ly+dy*sign;
          while(s.board[y]?.[x]===s.board[ly][lx]){run.push(y*7+x);x+=dx*sign;y+=dy*sign;}
        }
        if(run.length>=4)run.forEach(i=>line.add(i));
      }
    }
    v.lanes.forEach((lane,x)=>{
      const land=s.board.findLastIndex(row=>row[x]===0);
      lane.disabled=!mine||land<0||!legal.has(x);
      const marks=s.board.map(row=>["空","红","金"][row[x]]).join("、");
      DiscTable.labeled(lane,"第 "+(x+1)+" 列，"+(land<0?"已满":"落到第 "+(land+1)+" 行")+"。自上而下："+marks);
      s.board.forEach((row,y)=>{
        const slot=v.slots[y*7+x],n=row[x];
        slot.classList.toggle("target",!lane.disabled&&y===land);
        slot.classList.toggle("last",x===lx&&y===ly);slot.classList.toggle("line",line.has(y*7+x));
        if(n&&!slot.firstChild){
          const chip=DiscTable.element("i","disc-piece",slot);chip.dataset.color=n;
          if(x===lx&&y===ly&&filled===v.filled+1&&!matchMedia("(prefers-reduced-motion:reduce)").matches){
            chip.animate([{transform:"translateY(-"+(y+1)*125+"%)"},{transform:"translateY(0)"}],
              {duration:170+y*32,easing:"cubic-bezier(.5,.05,.85,.75)"});
          }
        }else if(!n&&slot.firstChild)slot.replaceChildren();
      });
    });
    v.filled=filled;
  }
});
"""
