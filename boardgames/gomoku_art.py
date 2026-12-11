# -*- coding: utf-8 -*-
"""Gomoku-only bitmap layers; geometry, rules and input remain with the host.

Call draw_board BEFORE the existing grid/coordinates, draw_stone at each actual
intersection, then draw_last_move AFTER all pieces. False means the host should
use its existing vector fallback. Importing this module never creates Tk objects.
"""
from __future__ import annotations

from collections import OrderedDict
from functools import lru_cache
from pathlib import Path


ART_DIR = Path(__file__).resolve().parent.parent / "assets" / "boardgame" / "gallery"
BOARD_NAME = "gomoku-board.webp"
STONES_NAME = "gomoku-stones.png"
# Each 256px atlas cell contains a 224px generated stone, black then white.
STONE_FILL = 224 / 256
_PHOTO_LIMIT = 6


@lru_cache(maxsize=3)
def _source(name):
    try:
        from PIL import Image
        with Image.open(ART_DIR / name) as image:
            return image.convert("RGBA")
    except (ImportError, OSError, ValueError):
        return None


def _photo(cv, name, size, value=0):
    """Tk-thread only; two decoded sources and <=6 PhotoImages per canvas."""
    import tkinter as tk

    if not isinstance(cv, tk.Canvas):
        return None
    try:
        from PIL import Image, ImageTk, ImageOps
        cache = getattr(cv, "_gomoku_art_photos", None)
        if cache is None:
            cache = cv._gomoku_art_photos = OrderedDict()
        key = (name, size, value)
        if key in cache:
            cache.move_to_end(key)
            return cache[key]
        source = _source(name)
        if source is None:
            return None
        if value == -1:
            source=source.crop((0,0,round(source.width*.43),source.height))
            source=ImageOps.fit(source,size,Image.Resampling.LANCZOS,centering=(.5,.3))
        elif value:
            half = source.width // 2
            left = (value - 1) * half
            source = source.crop((left, 0, left + half, source.height))
        photo = ImageTk.PhotoImage(source.resize(size, Image.Resampling.LANCZOS), master=cv)
        cache[key] = photo
        while len(cache) > _PHOTO_LIMIT:
            cache.popitem(last=False)
        return photo
    except (ImportError, OSError, ValueError, tk.TclError):
        return None


def draw_board(cv, x0, y0, x1, y1):
    """Paste the blank wood underlay into the existing board rectangle."""
    if x1 <= x0 or y1 <= y0:
        return False
    size = (max(1, round(x1 - x0)), max(1, round(y1 - y0)))
    photo = _photo(cv, BOARD_NAME, size)
    if photo is None:
        return False
    cv.create_image(x0, y0, image=photo, anchor="nw", tags="_gomoku_art_board")
    return True


def draw_host(cv, width):
    """Keep the visible anime player outside all playable intersections."""
    cv.create_rectangle(8,48,width-8,122,fill='#fff7e9',outline='#d3bc8d')
    photo=_photo(cv,'cover-gomoku.webp',(92,68),-1)
    if photo is not None:
        cv.create_image(11,51,image=photo,anchor='nw',tags='_gomoku_art_host')
    cv.create_text(114,70,text='五子棋 · 棋馆',font=('Microsoft YaHei UI',12,'bold'),fill='#55452d',anchor='w')
    cv.create_text(114,96,text='点击交叉点，恰好五连获胜',font=('Microsoft YaHei UI',9),fill='#6b6255',anchor='w')
    return photo is not None


def draw_stone(cv, cx, cy, radius, value):
    """Draw black (1) / white (2); visible diameter matches 2*radius."""
    if value not in (1, 2) or radius <= 0:
        return False
    side = max(1, round(2 * radius / STONE_FILL))
    photo = _photo(cv, STONES_NAME, (side, side), value)
    if photo is None:
        return False
    cv.create_image(cx, cy, image=photo, anchor="center", tags="_gomoku_art_stone")
    return True


def draw_last_move(cv, cx, cy, radius):
    """Red centre + ivory rim reads on either colour, even at compact sizes."""
    if radius <= 0:
        return
    dot = max(2.2, min(4.0, radius * 0.25))
    cv.create_oval(cx - dot, cy - dot, cx + dot, cy + dot,
                   fill="#d72f36", outline="#fff3df", width=1,
                   tags="_gomoku_art_last")


# Both Web entrances consume the same public board and submit native x/y moves.
WEB_CSS = r"""
#gmain:has(.gmk-table){max-height:72dvh}
.gmk-table{
  --ink:#453420;--line:#7c5428;--accent:#a53424;--star:#563617;
  display:grid;grid-template-columns:minmax(0,1fr) minmax(130px,25%);align-items:center;
  gap:clamp(12px,2vw,24px);padding:clamp(12px,2vw,22px);border-radius:10px;
  background:radial-gradient(ellipse at 55% 5%,#4f6055,#354a40 60%,#253830);
  box-shadow:inset 0 0 0 1px #1c3027,inset 0 0 25px #101c174d;
  color:#f4ede1;box-sizing:border-box;isolation:isolate
}
.gmk-board{position:relative;width:100%;aspect-ratio:1;box-sizing:border-box;color:var(--ink);
  border-radius:2.2%;background:#dfae69 url('/game-art/gomoku-board.webp') center/100% 100%;
  box-shadow:0 2px 0 #9d6832,0 5px 0 #744520,0 8px 0 #563318,1px 13px 12px #0a100b7a}
.gmk-field{position:absolute;inset:5.2%;display:grid;grid-template:repeat(var(--size),1fr)/repeat(var(--size),1fr)}
.gmk-field:before{content:"";position:absolute;inset:calc(50% / var(--size));pointer-events:none;
  border:1px solid var(--line);background:
  linear-gradient(to right,var(--line) 1px,transparent 1px),
  linear-gradient(to bottom,var(--line) 1px,transparent 1px);
  background-origin:border-box;background-size:calc(100% / (var(--size) - 1)) calc(100% / (var(--size) - 1))}
#gmain .gmk-point{appearance:none;box-shadow:none;transition:none;transform:none;opacity:1;cursor:default;display:grid;place-items:center;position:relative;box-sizing:border-box;
  min-width:0;min-height:0;padding:0;margin:0;background:transparent;border:0;border-radius:0;
  font:inherit;color:inherit;touch-action:manipulation}
#gmain .gmk-point[aria-disabled=false]{cursor:pointer}
.gmk-point:focus-visible{outline:2px dashed var(--accent);outline-offset:-1px;border-radius:4px;z-index:2}
.gmk-point[data-star]:before{content:"";position:absolute;width:18%;aspect-ratio:1;border-radius:50%;background:var(--star)}
.gmk-axis{font:600 clamp(8px,1vw,11px)/1 ui-monospace,monospace;position:absolute;pointer-events:none;color:var(--ink)}
.gmk-axis.col{bottom:105%}.gmk-axis.row{right:110%}
.gmk-stone,.gmk-sample{display:block;box-sizing:border-box;position:relative;
  width:94%;aspect-ratio:1;border-radius:50%;pointer-events:none}
.gmk-stone[data-v="1"],.gmk-sample[data-v="1"]{background:radial-gradient(circle at 32% 24%,#848888,#252827 30%,#080a0b 74%);box-shadow:1px 2px 2px #40271980}
.gmk-stone[data-v="2"],.gmk-sample[data-v="2"]{background:radial-gradient(circle at 32% 24%,white,#f3f0e9 63%,#b7b1a2);box-shadow:1px 2px 2px #40271980}
.gmk-stone:before,.gmk-sample:before{content:"";position:absolute;inset:-7%;
  background:url('/game-art/gomoku-stones.png') left center/200% 100% no-repeat}
.gmk-stone[data-v="2"]:before,.gmk-sample[data-v="2"]:before{background-position:right center}
.gmk-last:after{content:"";position:absolute;width:21%;aspect-ratio:1;border-radius:50%;
  border:1px solid #fff3dc;background:#c54429}
.gmk-wins.gmk-last:after{z-index:1}
.gmk-wins .gmk-stone{outline:2px solid #ffed95;outline-offset:-2px}
.gmk-winpath{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
.gmk-wins .gmk-stone:after{content:"";position:absolute;inset:0;border:2px solid #fcd276;border-radius:50%;pointer-events:none}
.gmk-winpath line{stroke:#c64a26;stroke-width:.09;stroke-linecap:round}
.gmk-side{min-width:0;display:flex;flex-direction:column;gap:10px;position:relative}
.gmk-seat{display:flex;position:relative;align-items:center;gap:9px;background:#f3e9d4;color:#302a20;
  border:1px solid #b7a07f;border-radius:5px;padding:9px;min-width:0;box-shadow:0 3px 0 #17261e66}
.gmk-seat[data-current],.gmk-seat[data-winner]{border-color:#e6c388;box-shadow:inset 3px 0 #a54429,0 3px 0 #17261e66}
.gmk-bowl{position:relative;flex:none;width:46px;height:46px;border-radius:50%;
  background:radial-gradient(ellipse at 50% 55%,#6c3820 58%,#321c12 64%,#ba8852 67%,#edc28a 71%,#85522d 75%);box-shadow:1px 3px 3px #30201166}
.gmk-sample{width:41%;position:absolute;left:15%;top:40%}
.gmk-sample:nth-child(2){top:16%;left:40%}.gmk-sample:nth-child(3){top:48%;left:49%}
.gmk-name{display:block;font:650 14px/1.25 system-ui,sans-serif;text-overflow:ellipsis;overflow:hidden;white-space:nowrap}
.gmk-number{font:600 13px/1.4 ui-monospace,monospace;opacity:.8}
.gmk-identity{min-width:0}.gmk-marker{margin-left:auto;align-self:center;color:#933825;font-size:17px}
.gmk-scene{display:none}
.gmk-help{position:relative;font:13px/1.6 system-ui,sans-serif}
.gmk-help summary{cursor:pointer;display:grid;place-items:center;width:32px;height:32px;border:1px solid #ffffff70;
  border-radius:50%;color:#fff9eb;font:bold 17px Georgia,serif;list-style:none}
.gmk-help summary::-webkit-details-marker{display:none}.gmk-help p{margin:5px 0;color:inherit}
.gmk-table[data-style=anime]{
  --ink:#d0dcff;--line:#8293c8;--star:#e9c382;--accent:#ffda85;
  background:linear-gradient(135deg,#15193096,#1f204158 65%,#11172a8a),
    url('/game-art/matchpairs-rooftops.webp') right 46%/280% auto no-repeat,#202446;border-radius:3px;
  box-shadow:inset 0 0 0 2px #151728,inset 0 0 0 3px #6477ab
}
.gmk-table[data-style=anime] .gmk-board{border-radius:1%;
  background:radial-gradient(circle at 96% 4%,#e7ce9a 0 .42%,transparent .55%),
  radial-gradient(circle at 94.6% 5%,#c8b4ce 0 .18%,transparent .28%),
  linear-gradient(144deg,transparent 33%,#96abed14 33.3%,transparent 39%,#a1b4ff12 39.5%,transparent 60%),
  radial-gradient(ellipse at 20% 4%,#465982,#293a63 60%,#202743);
  border:3px solid #778ab4;outline:1px solid #18243c;
  box-shadow:inset 0 0 0 2px #27314f,inset 0 0 0 3px #a7b9e06b,0 3px 0 #313953,0 5px 0 #7886ab,0 8px 12px #071026}
.gmk-table[data-style=anime] .gmk-bowl{background:linear-gradient(145deg,#73789f,#282d4e 45%,#1a203a);border:1px solid #bdafe6;border-radius:30%}
.gmk-table[data-style=anime] :is(.gmk-stone,.gmk-sample):before{display:none}
.gmk-table[data-style=anime] :is(.gmk-stone,.gmk-sample)[data-v="1"]{
  background:radial-gradient(ellipse at 30% 19%,#d3caff 0 6%,transparent 9%),
  linear-gradient(148deg,#9988d0 4%,#635185 21%,#291e47 34%,#171728 67%,#47365f 72%,#493659 80%,#221d32 83%);
  border:1px solid #c2ace1;box-shadow:1px 2px 0 #101328}
.gmk-table[data-style=anime] :is(.gmk-stone,.gmk-sample)[data-v="2"]{
  background:radial-gradient(ellipse at 32% 21%,#fff 0 10%,transparent 12%),
  linear-gradient(148deg,#fff9dc 0 28%,#efeee5 30% 58%,#b4cfe5 59% 75%,#e2e8f7 76%);
  border:1px solid #a8bdda;box-shadow:1px 2px 0 #11223b}
.gmk-table[data-style=anime] .gmk-last:after{border-radius:0;width:23%;background:#ffdb72;border-color:#60284d;transform:rotate(45deg)}
.gmk-table[data-style=anime] .gmk-wins .gmk-stone{outline:2px solid #fff2b4;box-shadow:0 0 7px #efaf60}
.gmk-table[data-style=anime] .gmk-winpath line{stroke:#ffdf89;stroke-width:.11}
.gmk-table[data-style=anime] .gmk-seat{border-radius:0;border-color:#8882ac;background:#292c49;color:#f6f0ff}
.gmk-table[data-style=anime] .gmk-marker{color:#ffe299}
.gmk-table[data-style=anime] .gmk-seat[data-current],.gmk-table[data-style=anime] .gmk-seat[data-winner]{box-shadow:inset 3px 0 #ffd575;border-color:#dda95f}
.gmk-table[data-style=anime] .gmk-scene{display:block;position:relative;min-height:115px;aspect-ratio:1.1;
  background:linear-gradient(140deg,#161c4966,#b3a3ff18 44%,#17193691),
  url('/game-art/cover-gomoku.webp') 9% 45%/auto 100% no-repeat,#303954;
  border:1px solid #99a9cd;box-shadow:3px 3px #11182b;clip-path:polygon(0 0,100% 0,100% 92%,0 100%)}
@media(max-width:620px){
  .gmk-table{grid-template-columns:minmax(0,1fr);padding:10px 6px 12px;gap:14px}
  .gmk-side{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto;gap:5px;align-items:center}
  .gmk-table[data-style=anime] .gmk-side{grid-row:1;grid-template-columns:clamp(48px,18%,68px) minmax(0,1fr) minmax(0,1fr) auto}
  .gmk-table[data-style=anime] .gmk-scene{min-height:0;height:49px;aspect-ratio:auto;
    background-position:left center,8% 32%;background-size:auto,auto 145%}
  .gmk-seat{padding:5px 4px;gap:4px}.gmk-bowl{width:28px;height:28px}
  .gmk-name{font-size:12px}.gmk-number{font-size:11px}.gmk-marker{font-size:13px}
  .gmk-help{position:static}.gmk-help[open] p{position:absolute;bottom:100%;right:0;max-width:245px;
    z-index:4;background:#232c36;color:#fff;border:1px solid #a6b2b8;padding:8px;border-radius:5px}
}
@media (prefers-reduced-motion:no-preference){
  .gmk-table[data-style=plain] .gmk-land .gmk-stone{
    animation:gmk-settle 240ms ease-out both;animation-delay:var(--move-delay)}
  .gmk-table[data-style=anime] .gmk-land .gmk-stone:before{content:"";display:block;
    position:absolute;inset:10%;border:1.5px solid #ffe19b;background:none;
    animation:gmk-spark 400ms ease-out both;animation-delay:var(--move-delay)}
}
@keyframes gmk-settle{from{transform:translateY(-15%) scale(1.1)}to{transform:none}}
@keyframes gmk-spark{from{transform:rotate(45deg) scale(.55);opacity:1}
  to{transform:rotate(45deg) scale(1.35);opacity:0}}
/* The rail shares the lower edge of the tabletop. Keep its controls outside
   #gmain so SSE board replacements leave the open journal and its focus intact. */
#gpanel:has(.gmk-rail) .gmk-table{border-bottom-left-radius:0;border-bottom-right-radius:0}
.gmk-rail{--metal:#ead6a7;display:flex;align-items:center;gap:4px;flex:none;
  padding:1px 10px;margin-top:-8px;border-top:1px solid #b68f61;border-radius:0 0 8px 8px;
  background:linear-gradient(#694a31,#46311f 65%,#38271b);color:var(--metal);
  box-shadow:inset 0 -2px #261e16}
.gmk-rail[data-style=anime]{--metal:#ece1ff;background:linear-gradient(112deg,#191d36,#354264 65%,#252740);
  border-color:#8b86a8;border-radius:0 0 3px 3px;box-shadow:inset 0 -2px #53577e}
#gpanel .gmk-tool{display:grid;place-items:center;flex:0 0 44px;width:44px;height:44px;padding:0;
  color:inherit;background:transparent;border:0;border-radius:4px;box-shadow:none;transform:none;
  touch-action:manipulation;cursor:pointer}
#gpanel .gmk-tool[hidden],.gmk-rail + #glog[hidden]{display:none}
#gpanel .gmk-tool:hover,#gpanel .gmk-tool:focus-visible,#gpanel .gmk-tool[aria-expanded=true]{
  background:#ffffff1f;opacity:1;outline:1px solid currentColor;outline-offset:-4px}
#gpanel .gmk-tool:disabled{opacity:.65;cursor:default}
.gmk-tool svg{width:25px;height:25px;display:block}
.gmk-tool[data-op=journal]{margin-left:auto}
#gpanel .gmk-rail + #glog{margin-top:-8px;border:1px solid #776651;border-radius:0 0 6px 6px;
  background:#322c24;color:#f5eddf;max-height:min(115px,15dvh);min-height:0;overscroll-behavior:contain}
#gpanel .gmk-rail[data-style=anime] + #glog{background:#22273b;border-color:#69759a;color:#e5e9ff}

"""

WEB_JS = r"""
const renderGomoku = (() => {
  const directions = [[1,0],[0,1],[1,1],[1,-1]];
  function element(tag, cls, text) {
    const node = document.createElement(tag);
    node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function finishLines(s) {
    // Decorate only a server-confirmed stone win, never prospective threats.
    if (s.winner_uid == null || !s.last_move || s.common?.ended) return [];
    const [x,y] = s.last_move, value = s.board[y][x];
    if (!value) return [];
    const lines = [];
    for (const [dx,dy] of directions) {
      let a=x, b=y;
      while (s.board[b-dy]?.[a-dx] === value) { a-=dx; b-=dy; }
      const run=[];
      while (s.board[b]?.[a] === value) { run.push([a,b]); a+=dx; b+=dy; }
      if (run.length===5) lines.push(run);
    }
    return lines;
  }
  function drawLines(field, lines, size) {
    const ns="http://www.w3.org/2000/svg";
    const path=document.createElementNS(ns,"svg");
    path.classList.add("gmk-winpath");
    path.setAttribute("viewBox","0 0 "+size+" "+size);
    path.setAttribute("aria-hidden","true");
    for (const run of lines) {
      const line=document.createElementNS(ns,"line");
      [run[0],run[4]].forEach(([x,y],index)=>{
        line.setAttribute("x"+(index+1),x+.5);
        line.setAttribute("y"+(index+1),y+.5);
      });
      path.appendChild(line);
    }
    field.appendChild(path);
  }
  function seat(uid, value, s, count, ended) {
    const name=gnick(uid), colour=value===1?"黑":"白";
    const current=!ended && s.turn_uid===uid, winner=s.winner_uid===uid;
    const place=element("div","gmk-seat");
    place.toggleAttribute("data-current",current);
    place.toggleAttribute("data-winner",winner);
    const bowl=element("div","gmk-bowl");
    bowl.setAttribute("aria-hidden","true");
    for (let i=0;i<3;i++) {
      const sample=element("i","gmk-sample");
      sample.dataset.v=value; bowl.appendChild(sample);
    }
    const identity=element("div","gmk-identity");
    identity.append(element("span","gmk-name",name),element("span","gmk-number",String(count)));
    const marker=element("span","gmk-marker",winner?"♛":current?"▶":ended && s.winner_uid==null?"＝":"");
    const phase=winner?"获胜":current?"轮到落子":ended && s.winner_uid==null?"和局":"";
    place.setAttribute("role","img");
    place.title=place.ariaLabel=name+(uid===state.uid?"（你）":"")+"执"+colour+"，盘上 "+count+" 子"+(phase?"，"+phase:"");
    place.append(bowl,identity,marker);
    return place;
  }
  // The room panel rebuilds on SSE updates. Keep the roving tab stop and
  // disclosure on the panel element, whose lifetime is one open window.
  return function renderGomoku(box,s) {
    const n=s.board.length, mid=Math.floor(n/2), mode=gameAppearance();
    const round=state.groom+"/"+state.gst.room.round;
    if (box.gomokuView?.round!==round) box.gomokuView={round,x:mid,y:mid,help:false,focus:null};
    const view=box.gomokuView;
    const ended=state.gst.room.status==="ended" || s.winner_uid!=null || s.draw || s.common?.ended;
    // Ended rooms disable gameplay in the shell. Keep this read-only board and
    // its winner names exposed to assistive technology during the result frame.
    box.inert=false;
    const mine=!ended && s.turn_uid===state.uid;
    const table=element("section","gmk-table");
    table.dataset.style=mode;
    table.setAttribute("aria-label",s.solo?"五子棋陪练":"五子棋双人对局");
    const board=element("div","gmk-board"), field=element("div","gmk-field");
    field.style.setProperty("--size",n);
    field.setAttribute("role","group");
    field.setAttribute("aria-label","棋盘，方向键选交点，回车或空格落子");
    const lines=finishLines(s), winning=new Set(lines.flat().map(point=>point.join(",")));
    const counts=[0,0,0], points=[];
    for (let y=0;y<n;y++) for (let x=0;x<n;x++) {
      const v=s.board[y][x], last=s.last_move?.[0]===x && s.last_move[1]===y;
      const col=String.fromCharCode(65+x), ref=col+(y+1);
      const button=element("button","gmk-point");
      button.type="button"; button.dataset.x=x; button.dataset.y=y;
      button.tabIndex=view.x===x && view.y===y?0:-1;
      button.setAttribute("aria-disabled",String(!mine || !!v));
      button.setAttribute("aria-label",ref+"，"+(["空点","黑子","白子"][v])+
        (last?"，最近落子":"")+(winning.has(x+","+y)?"，五连":""));
      if (y===0) button.appendChild(element("small","gmk-axis col",col));
      if (x===0) button.appendChild(element("small","gmk-axis row",String(y+1)));
      if (v) {
        counts[v]++;
        const stone=element("i","gmk-stone");
        stone.dataset.v=v; button.appendChild(stone);
        button.classList.toggle("gmk-last",last);
        button.classList.toggle("gmk-wins",winning.has(x+","+y));
      } else if ((x===3 || x===n-4) && (y===3 || y===n-4) || x===mid && y===mid) {
        button.dataset.star="";
      }
      points.push(button); field.appendChild(button);
    }
    const total=counts[1]+counts[2];
    if(view.total!==undefined && total>view.total) view.landed=performance.now();
    if(total<view.total) view.landed=undefined;
    view.total=total;
    const elapsed=performance.now()-view.landed;
    if(s.last_move && elapsed<400){
      const [x,y]=s.last_move, last=points[y*n+x];
      last.classList.add("gmk-land");last.style.setProperty("--move-delay",(-elapsed)+"ms");
    }
    if (lines.length) drawLines(field,lines,n);
    board.appendChild(field);
    const side=element("aside","gmk-side");
    if (mode==="anime") {
      const scene=element("div","gmk-scene"); scene.setAttribute("aria-hidden","true"); side.appendChild(scene);
    }
    const white=s.solo?s.ai_uid:s.players[1];
    side.append(seat(s.players[0],1,s,counts[1],ended),seat(white,2,s,counts[2],ended));
    const help=element("details","gmk-help"), summary=element("summary","","?");
    summary.setAttribute("aria-label","棋规与操作说明");
    help.open=view.help;
    help.ontoggle=()=>{if(help.isConnected) view.help=help.open;};
    help.append(summary,element("p","","黑先白后。点击空交点，或用方向键选择后按回车或空格。横、竖或斜向恰好五连取胜，长连不计胜。三角表示行棋方，冠形表示胜方，棋子上的小记号是末手。翻开的书页是战报。"+(s.common?"白旗认输，回箭头退一手，双子等号提议和棋；对方可按勾或叉回应。":"")));
    side.appendChild(help); table.append(board,side); box.appendChild(table);
    function select(button) {
      points[view.y*n+view.x].tabIndex=-1;
      view.x=Number(button.dataset.x); view.y=Number(button.dataset.y);
      button.tabIndex=0;
    }
    field.addEventListener("focusin",e=>{
      if(e.target.matches(".gmk-point")) {select(e.target); view.focus="board";}
    });
    help.addEventListener("focusin",()=>{view.focus="help";});
    table.addEventListener("focusout",e=>{if(e.relatedTarget && !table.contains(e.relatedTarget)) view.focus=null;});
    field.onkeydown=e=>{
      const offsets={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
      const offset=offsets[e.key];
      if (!offset) return;
      e.preventDefault();
      const x=Math.max(0,Math.min(n-1,view.x+offset[0])), y=Math.max(0,Math.min(n-1,view.y+offset[1]));
      points[y*n+x].focus({preventScroll:true});
    };
    field.onclick=e=>{
      const target=e.target.closest(".gmk-point");
      if (!target || !mine || target.getAttribute("aria-disabled")==="true") return;
      select(target);
      gameAPI("action",{room_id:state.groom,action:{x:view.x,y:view.y}});
    };
    if (!ended && document.activeElement===document.body && view.focus) {
      (view.focus==="help"?summary:points[view.y*n+view.x]).focus({preventScroll:true});
    }
  };
})();
// The disclosure and log nodes live for the lifetime of the room window.
// A new public/private frame may replace the board, but never opens the journal.
const updateGomokuRail = (() => {
  const icons={
    resign:["认输",'<path d="M5 21V3m1 1q4-3 8 0t6 0v9q-3 2-7 0t-7 0z" fill="#fff8ed"/>'],
    undo:["悔棋，退一步",'<path d="m8 3-5 5 5 5M4 8h9a7 7 0 0 1 7 7"/><circle cx="17" cy="18" r="3" fill="currentColor"/>'],
    draw:["提议和棋",'<circle cx="5" cy="12" r="3.3" fill="#272437"/><circle cx="19" cy="12" r="3.3" fill="#f7f2df"/><path d="M10 10h4m-4 4h4"/>'],
    pending:["等待对方回应和棋",'<path d="M6 3h12M6 21h12M8 3c0 6 2 7 4 9-2 2-4 3-4 9m8-18c0 6-2 7-4 9 2 2 4 3 4 9"/>'],
    draw_accept:["同意和棋",'<circle cx="12" cy="12" r="9"/><path d="m7 12 3 3 7-7"/>'],
    draw_reject:["拒绝和棋",'<circle cx="12" cy="12" r="9"/><path d="m8.5 8.5 7 7m0-7-7 7"/>'],
    journal:["战报",'<path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1zm0 0v14M5 9l4 1m6 0 4-1"/>']
  };
  // Carry an explicitly open game report over a reload of this tab. Consume
  // the temporary copy on load; normal navigation always starts closed.
  const readingKey="fish.gomoku.reading";
  let savedReading=null;
  try{
    if(performance.getEntriesByType("navigation")[0]?.type==="reload")
      savedReading=JSON.parse(sessionStorage.getItem(readingKey));
    sessionStorage.removeItem(readingKey);
  }catch(_){}
  window.addEventListener("pagehide",()=>{
    const log=document.getElementById("glog"), room=state.gst?.room;
    if(!log?.gomokuRail || log.hidden || !room)return;
    try{
      sessionStorage.setItem(readingKey,JSON.stringify({
        uid:state.uid,room:room.room_id,game:room.game,round:room.round,
        lines:log.gomokuRail.lines,scroll:log.scrollTop
      }));
    }catch(_){}
  });
  function takeReading(room){
    const saved=savedReading;
    if(!saved || saved.uid!==state.uid || saved.room!==room.room_id || saved.game!==room.game ||
       saved.round!==room.round || !Array.isArray(saved.lines))return null;
    savedReading=null;return saved;
  }
  function makeRail(log){
    const rail=document.createElement("div");
    rail.className="gmk-rail"; rail.setAttribute("role","group"); rail.ariaLabel="棋盘边缘操作";
    const buttons={};
    for(const [op,[label,paths]] of Object.entries(icons)){
      const button=document.createElement("button");
      button.type="button";button.className="gmk-tool";button.dataset.op=op;
      button.title=button.ariaLabel=label;
      button.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+paths+'</svg>';
      buttons[op]=button;rail.appendChild(button);
    }
    log.before(rail);log.hidden=true;log.tabIndex=0;
    log.setAttribute("role","region");log.ariaLabel="本局战报";
    buttons.journal.setAttribute("aria-controls",log.id);
    buttons.journal.setAttribute("aria-expanded","false");
    rail.onclick=event=>{
      const button=event.target.closest("button");
      if(!button || button.disabled || button.hidden)return;
      const op=button.dataset.op;
      if(op==="journal"){
        log.hidden=!log.hidden;
        button.setAttribute("aria-expanded",String(!log.hidden));
      }else if(op!=="resign" || window.confirm("确认认输并结束本局？")){
        gameAPI("action",{room_id:state.groom,action:{op}});
      }
    };
    return {rail,buttons,lines:[],prior:[],round:null};
  }
  function syncLines(log,view,lines){
    // Keep the overlapping nodes (and any selection) when the host caps its
    // rolling history. Never scroll to a new event while someone is reading.
    const old=view.lines;
    let keep=Math.min(old.length,lines.length);
    while(keep && !old.slice(old.length-keep).every((line,i)=>line===lines[i]))keep--;
    for(let i=0;i<old.length-keep;i++)log.firstChild.remove();
    for(let i=keep;i<lines.length;i++){
      const entry=document.createElement("div");
      entry.className="glogl";entry.textContent=lines[i];log.appendChild(entry);
    }
    view.lines=lines.slice();
  }
  return function updateGomokuRail(log,st){
    const view=log.gomokuRail || (log.gomokuRail=makeRail(log));
    const {room,state:s}=st, {buttons,rail}=view;
    rail.dataset.style=gameAppearance();
    const playing=room.status==="playing" && !s?.common?.ended && s?.winner_uid==null && !s?.draw;
    const player=playing && s?.common && room.players.includes(state.uid);
    const offer=s?.common?.draw_offer;
    const reply=player && offer!=null && offer!==state.uid;
    const shown={resign:player,undo:player && s.common.can_undo,draw:player && offer==null,
      pending:player && offer===state.uid,draw_accept:reply,draw_reject:reply,journal:true};
    for(const [op,button] of Object.entries(buttons)){
      button.hidden=!shown[op];button.disabled=!shown[op] || op==="pending";
    }
    if(view.round!==room.round){
      const reading=takeReading(room);
      view.round=room.round;view.lines=[];log.replaceChildren();
      view.prior=reading?reading.lines.slice(-200):[];
      log.hidden=!reading;buttons.journal.setAttribute("aria-expanded",String(!!reading));
      if(reading)requestAnimationFrame(()=>{log.scrollTop=reading.scroll;});
    }else if(room.status==="created" && view.phase==="ended"){
      // During the three-second reset the shared shell clears its event list.
      // Keep this round's report available until the next round begins.
      view.prior=view.lines.slice(-200);
    }
    view.phase=room.status;
    const current=state.glog || [];
    const lines=view.prior.length?[...view.prior,...current].slice(-200):current;
    if(room.status==="ended"){
      const notice="本局结束，3 秒后返回房间。";
      syncLines(log,view,lines.at(-1)===notice?lines:[...lines,notice]);
    }else{
      syncLines(log,view,lines);
    }

  };
})();

"""
