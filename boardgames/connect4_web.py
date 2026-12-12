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
/* Night festival. Gold-ringed drum faces, lanterns above the live lanes and ripples in indigo. */
body[data-game-appearance="anime"] .connect4-table{--paper:#fbc98e;--ink:#292642;--metal:#ae5334;
  --timber:radial-gradient(ellipse 16px 12px at 50% 100%,transparent 42%,#7891bd3d 45% 51%,transparent 55% 81%,#7891bd3d 84% 90%,transparent 94%) 0 0/28px 14px,
    linear-gradient(#292249,#384f80 70%,#2d2b5c);
  border:2px solid #292642;background:radial-gradient(#b164393d .6px,transparent .9px) 0 0/4px 4px,#ffebc4}
body[data-game-appearance="anime"] .connect4-table .disc-field{border-color:#292642;box-shadow:0 4px #a64435}
body[data-game-appearance="anime"] #gmain .c4-lane{border-color:#cab3f330;background:transparent;grid-template-rows:34px repeat(6,1fr)}
body[data-game-appearance="anime"] #gmain .c4-lane:enabled:is(:hover,:focus-visible){background:#ffce622b;outline-color:#fff8ca}
body[data-game-appearance="anime"] .c4-inlet{position:relative;width:23px;height:26px;border:1.5px solid #281b38;border-radius:42%;
  background:repeating-linear-gradient(0deg,#e4523600 0 4px,#e4523659 4px 5px),radial-gradient(#fff1b2 20%,#ffbd79 55%,#e95333 80%);
  box-shadow:0 0 11px #ff967354}
body[data-game-appearance="anime"] .c4-inlet::before{content:"";position:absolute;top:-3px;left:20%;width:60%;height:3px;background:#dc6632;box-shadow:0 27px #dc6632,0 28px #1e172c}
body[data-game-appearance="anime"] .c4-inlet::after{border:6px solid transparent;border-top:8px solid #792124;transform:translateY(4px)}
body[data-game-appearance="anime"] .c4-lane:disabled .c4-inlet{opacity:.45;box-shadow:none}
body[data-game-appearance="anime"] .c4-slot::before{background:#17162f;border:1px solid #7773a4;box-shadow:0 1px #8879ad,inset 0 3px #0e0b25}
body[data-game-appearance="anime"] .c4-slot.target::after{width:42%;height:42%;border-color:#ffdf9c;background:#ffb15733;box-shadow:0 0 8px #ffb0717a}
body[data-game-appearance="anime"] .connect4-table .disc-piece{border:2px solid #291834;box-shadow:1px 2px #251830,inset 0 0 0 1px #ffe8b1}
body[data-game-appearance="anime"] .connect4-table [data-color="1"]{--piece:linear-gradient(135deg,#ff7659 34%,#dd313a 35%)}
body[data-game-appearance="anime"] .connect4-table [data-color="2"]{--piece:linear-gradient(135deg,#ffec97 34%,#ffb442 35%)}
body[data-game-appearance="anime"] .connect4-table .disc-piece::before{inset:14%;border:0;box-shadow:none;transform:none;
  background:radial-gradient(circle,#e24341 12%,#fff3d6 15%);
  clip-path:polygon(50% 8%,58% 0,66% 13%,65% 29%,80% 20%,96% 22%,91% 35%,100% 39%,87% 52%,73% 55%,86% 67%,87% 84%,74% 82%,72% 96%,56% 86%,50% 72%,44% 86%,28% 96%,26% 82%,13% 84%,14% 67%,27% 55%,13% 52%,0 39%,9% 35%,4% 22%,20% 20%,35% 29%,34% 13%,42% 0)}
body[data-game-appearance="anime"] .connect4-table [data-color="2"]::before{background:radial-gradient(circle,#fff1b4 12%,#823b21 15%);clip-path:polygon(50% 0,64% 35%,100% 50%,64% 65%,50% 100%,36% 65%,0 50%,36% 35%)}
body[data-game-appearance="anime"] .c4-slot.last .disc-piece::after{inset:-4px;width:auto;height:auto;background:none;border:2px solid #fffbe5}
body[data-game-appearance="anime"] .c4-slot.line .disc-piece{outline:3px solid #fff5a2;outline-offset:0;box-shadow:0 0 14px 3px #ffe45d}
"""
WEB_JS = r"""
const renderConnect4=DiscTable.renderer({
  colors:["红方","金方"],
  prompt:"点列投子",
  help:"点列口或列内任意位置投子。圆环标出落点，横、竖或斜向连成四枚获胜。求和须经对手同意。",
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
