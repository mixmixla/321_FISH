"""Responsive Kaituo table for the production chat page."""
import json
from games_pkg.kaituo import RES_COST, RES_ORDER
from boardgames.kaituo_objects import GOODS, HARBOUR, LAND, MODELS, PIPS

WEB_CSS = r"""
#gpanel .card:not(.full):has(.kt-table){width:min(1060px,97vw);max-height:96dvh;padding:10px;box-sizing:border-box}
#gpanel #gmain:has(.kt-table){max-height:calc(96dvh - 78px);min-height:0}
#gmain:has(.kt-table)~#glog{display:none}
.kt-sync{padding:16px;color:var(--txt)}
.kt-table{
 --ink:#163c46;--paper:#fff4d8;--gold:#f1c271;--hot:#ffd989;--sea:#154c59;
 --rim:1px solid #b3915d;--cut:9px;--shade:0 3px 0 #072d39;--gap:10px;
 position:relative;container-type:inline-size;overflow:hidden;border-radius:12px;color:var(--ink);
 background:repeating-radial-gradient(ellipse at 13% 90%,transparent 0 17px,#f6f0c510 18px 19px,transparent 20px 26px),linear-gradient(135deg,#216879,#0f3444);
 font:600 14px/1.25 'Noto Sans CJK SC','Microsoft YaHei UI',sans-serif;
}
.kt-table.kt-anime{
 --ink:#17224d;--paper:#fffdeb;--gold:#f9c82b;--hot:#ffde31;--sea:#2450a8;
 --rim:2px solid var(--ink);--cut:3px;--shade:3px 3px 0 #14204a;
 background:radial-gradient(#fff4 1px,transparent 1.5px) 0 0/6px 6px,linear-gradient(123deg,#53e0ef 0 37%,#1790d8 37% 66%,#4954ba 66%);
}
.kt-table *{box-sizing:border-box}
#gmain .kt-table button{
 color:inherit;font:inherit;touch-action:manipulation;min-width:0;min-height:0;margin:0;padding:0;
 background:none;box-shadow:none;border:0;border-radius:var(--cut);transform:none;transition:none;
}
#gmain .kt-table button:focus-visible,.kt-table summary:focus-visible{outline:3px solid #fff;outline-offset:1px;box-shadow:0 0 0 6px #061443;z-index:10}
#gmain .kt-table button:disabled{cursor:default;opacity:1}
#gmain .kt-table button:enabled{cursor:pointer}
.kt-piece{display:block;background-repeat:no-repeat;background-size:300% 200%;pointer-events:none;aspect-ratio:1}
.kt-deck{display:grid;grid-template-columns:minmax(0,1.22fr) minmax(340px,1fr);align-items:center;gap:var(--gap);padding:12px}
.kt-seats,.kt-nav,.kt-seat,.kt-dice-row,.kt-receipt,.kt-ticket,.kt-stock,.kt-stock>span,.kt-fees,.kt-chip{display:flex;align-items:center}
.kt-seats{gap:10px;padding:9px 12px;background:#0c2e3ce0;border-bottom:1px solid #ffdfa662}
.kt-anime .kt-seats{background:var(--ink)}
.kt-seat{flex:1;min-width:0;gap:7px;padding:4px 9px;color:#fff8e4;border-radius:var(--cut)}
.kt-seat i,.kt-turn i{flex:none;width:19px;height:22px;background:var(--kt-owner);clip-path:polygon(0 0,100% 0,100% 100%,50% 75%,0 100%);border-top:3px solid #fff8}
.kt-seat span,.kt-status,.kt-ticket span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kt-seat b{margin-left:auto;font:bold 17px Georgia,serif}
.kt-seat b::before{content:'★';font-size:13px;margin-right:3px}
.kt-seat.kt-current{color:var(--ink);background:var(--hot)}
.kt-anime .kt-current{transform:skew(-7deg)}
.kt-manual{position:relative;flex:none;color:var(--paper)}
.kt-manual summary{cursor:pointer;list-style:none;text-align:center;font:bold 20px/30px Georgia;width:32px;border:1px solid;border-radius:50%}
.kt-manual summary::-webkit-details-marker{display:none}
.kt-manual[open]{position:static}
.kt-notes{position:absolute;right:10px;top:55px;z-index:12;width:min(94%,340px);max-height:60dvh;overflow:auto;padding:16px;background:var(--paper);color:var(--ink);border:var(--rim);border-radius:var(--cut);box-shadow:var(--shade);line-height:1.65}
.kt-notes p{margin:6px 0;color:inherit}
.kt-notes hr{border:none;border-top:1px dashed}
.kt-nav{justify-content:space-between;gap:6px;grid-column:1/-1;color:white}
.kt-status{flex:1;text-align:center;font-size:16px;letter-spacing:.06em;text-shadow:0 1px 2px #0d344d}
.kt-tabs{display:none}
.kt-anime .kt-status{color:var(--ink);text-shadow:1px 1px white;background:white;box-shadow:var(--shade);transform:skew(-8deg);padding:4px 16px;border:var(--rim)}
.kt-anime .kt-nav{justify-content:center}
.kt-anime .kt-status{flex:0 1 auto}
.kt-dice-tray svg{width:42px}
.kt-map-frame{position:relative;min-width:0;width:100%;max-width:min(640px,calc(96dvh - 182px));margin:auto;padding:clamp(33px,4.7cqw,49px) 5% 5%;background:#0b343d80;border:var(--rim);border-radius:var(--cut);box-shadow:var(--shade)}
.kt-map-frame::before{content:'';position:absolute;inset:5px;border:1px solid #e4c88080;border-radius:inherit;pointer-events:none}
.kt-anime .kt-map-frame{background:repeating-linear-gradient(-48deg,#162c62 0 7px,#203875 8px 12px);outline:3px solid white;outline-offset:-5px}
.kt-map{position:relative;width:100%;aspect-ratio:1;box-shadow:0 0 0 3px #f3d899,0 0 0 6px #332e27}
.kt-land-grid{position:absolute;inset:0;display:grid;grid-template:repeat(5,1fr)/repeat(5,1fr);background:#463120}
.kt-land{position:relative;overflow:hidden;background:#afbf93;box-shadow:inset 0 0 0 1px #463120}
.kt-terrain{position:absolute;inset:1px;filter:saturate(.81)}
.kt-anime .kt-land{background:var(--ink)}
.kt-number{position:absolute;left:50%;top:55%;transform:translate(-50%,-50%);min-width:1.85em;line-height:1.7;text-align:center;border:1px solid #68502d;border-radius:50%;background:#fff4d4;color:#28261e;box-shadow:0 2px 0 #4b371f,0 0 0 2px #fffff184;font:bold clamp(13px,1.68cqw,19px)/1.75 Georgia,serif}
.kt-anime .kt-number{background:white;color:var(--ink);border:2px solid;box-shadow:2px 2px 0 var(--ink);border-radius:50% 47% 50% 33%;font-family:Arial,sans-serif;font-style:italic;line-height:1.55}
.kt-bandit{position:absolute;width:44%;right:1%;top:0;filter:drop-shadow(0 1px 1px white)}
.kt-land:has(.kt-bandit) .kt-number{top:64%;text-decoration:line-through;color:#844039}
.kt-produced::after{content:'';position:absolute;inset:2px;box-shadow:inset 0 0 0 4px #fff597,inset 0 0 15px 6px #ffd900;pointer-events:none}
.kt-produced .kt-number{background:var(--hot);box-shadow:0 0 0 3px white,0 0 15px 6px orange}
#gmain .kt-table .kt-land-action{position:absolute;inset:3px;border:2px dashed #fff3c9;border-radius:0;background:#fdf2bb12}
.kt-road-overlay{position:absolute;inset:0;pointer-events:none;width:100%;height:100%;overflow:visible}
#gmain .kt-table .kt-vertex,#gmain .kt-table .kt-edge{position:absolute;z-index:4;width:clamp(32px,4cqw,42px);height:clamp(32px,4cqw,42px);transform:translate(-50%,-50%);border-radius:50%;display:grid;place-items:center}
.kt-vertex:disabled{pointer-events:none}
.kt-road-overlay{z-index:1}
.kt-land-action{z-index:2}
.kt-vertex::after{content:'';width:39%;height:39%;border-radius:50%;border:2px solid #fff9d8;background:#ffcb42;box-shadow:0 0 0 2px #402f1f,0 3px 3px #241411}
.kt-anime .kt-vertex:enabled::after{border-radius:25%;transform:rotate(45deg);background:var(--hot);box-shadow:0 0 0 2px var(--ink)}
.kt-vertex.kt-marker::after{width:5px;height:5px;border:1px solid #fff6cf;background:#544735;box-shadow:none}
.kt-building{position:absolute;z-index:5;pointer-events:none;width:10%;aspect-ratio:1;transform:translate(-50%,-79%);filter:drop-shadow(0 1px 1px #180f0a)}
.kt-building .kt-piece{position:absolute;inset:0 0 9%;filter:drop-shadow(0 -1px 0 #fff)}
.kt-plinth{position:absolute;bottom:0;left:4%;right:4%;height:37%;border-radius:50%;border:2px solid white;background:var(--kt-owner)}
.kt-building.kt-draft{transform:translate(-50%,-55%)}
.kt-building.kt-draft .kt-piece{opacity:.9}
.kt-building.kt-draft::before,.kt-building:has(+.kt-vertex:enabled)::before{content:'';position:absolute;inset:-2px;border-radius:50%;background:#ffde50a6;border:2px dashed #fff;box-shadow:0 0 0 2px #4f2d05}
#gmain .kt-table .kt-edge{z-index:6;width:10%;height:30px}
#gmain .kt-table .kt-edge.kt-vertical{transform:translate(-50%,-50%) rotate(90deg)}
.kt-edge::before{content:'';width:70%;height:9px;border-radius:4px;background:repeating-linear-gradient(90deg,#ffcb42 0 6px,#ffec9a 6px 8px);border:2px solid white;box-shadow:0 0 0 2px #492d0a}
.kt-edge:hover::before,.kt-vertex:enabled:hover::after,.kt-vertex:focus-visible::after,.kt-edge:focus-visible::before{background:#57ffec;scale:1.2}
.kt-console{display:grid;min-width:0;gap:var(--gap)}
.kt-console>*{border:var(--rim);border-radius:var(--cut);box-shadow:var(--shade)}
.kt-dice-row{gap:8px;padding:6px;background:#103443dc;color:var(--paper)}
.kt-anime .kt-dice-row{background:var(--ink)}
#gmain .kt-table .kt-dice-tray,#gmain .kt-table .kt-turn{display:flex;align-items:center;justify-content:center;gap:8px;height:54px;border:1px solid #fff4;flex:1}
#gmain .kt-table .kt-dice-tray{flex:1.6}
#gmain .kt-table :is(.kt-turn,.kt-dice-tray,.kt-seal):enabled{background:var(--hot);color:var(--ink);box-shadow:inset 0 -4px 0 #81490042}
.kt-dice-tray .kt-piece,.kt-turn .kt-piece{width:48px}
.kt-die{position:relative;width:35px;aspect-ratio:1;border:1px solid #b39660;border-radius:7px;background:#fff9e8;box-shadow:1px 3px 0 #ab9b74}
.kt-die i{position:absolute;width:17%;aspect-ratio:1;transform:translate(-50%,-50%);border-radius:50%;background:var(--ink)}
.kt-anime .kt-die{rotate:-9deg;box-shadow:2px 3px 0 #73c6ee;border:2px solid var(--ink)}
.kt-anime .kt-die+.kt-die{rotate:10deg;background:#ff718b;box-shadow:2px 3px 0 #cb3960}
.kt-dice-tray b{font:bold 20px Georgia}.kt-turn svg{width:32px}.kt-turn:disabled{filter:saturate(.5);color:#fff9}
.kt-cargo em{top:1px;right:2px}
.kt-cargo.kt-selected::after{content:'✓';position:absolute;left:1px;top:1px;font:bold 14px/18px Arial;width:18px;background:var(--ink);border-radius:50%;color:white}
.kt-stock,.kt-rack,.kt-harbour{background:linear-gradient(110deg,#f5e3c3,#fff8e5 48%,#f1dbb6)}
.kt-anime :is(.kt-stock,.kt-rack,.kt-harbour){background:var(--paper)}
.kt-stock{justify-content:space-around;gap:2px;padding:5px}
.kt-stock>span{flex:1;justify-content:center;gap:3px;font-size:17px;position:relative}
.kt-stock>span+span{border-left:1px solid #76522155}
.kt-stock .kt-piece{width:min(53%,41px)}
.kt-stock em,.kt-cargo em{position:absolute;top:-6px;right:0;border-radius:12px;color:white;background:#176647;font:bold 12px Arial;padding:2px 4px}
.kt-rack,.kt-cargo-row{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;padding:6px}
#gmain .kt-table .kt-model,#gmain .kt-table .kt-cargo{display:grid;justify-items:center;align-content:center;position:relative;border:1px solid #78512555;background:#fffdf485;padding:4px 0}
.kt-model>.kt-piece{width:clamp(46px,7cqw,78px)}
.kt-fees{justify-content:center;gap:2px;min-height:21px}
.kt-chip{gap:1px;font-size:12px}
.kt-chip .kt-piece{width:clamp(15px,2.1cqw,22px)}
.kt-chip.kt-short{color:#ac3228;border-bottom:2px dotted #be4439}
#gmain .kt-table .kt-model:enabled,#gmain .kt-table .kt-cargo:enabled:not(.kt-short){border-color:#218163;background:#e0f5df;box-shadow:inset 0 -3px 0 #146b6733}
#gmain .kt-table button:is(.kt-model,.kt-cargo).kt-selected:enabled{background:var(--hot);border-color:var(--ink);box-shadow:inset 0 0 0 2px var(--ink)}
.kt-harbour{overflow:hidden}
.kt-scene{display:block;position:relative;height:clamp(68px,10cqw,125px);background:linear-gradient(#b4d8d8,#fae7b7 70%,#4d8d95 70%,#165061)}
.kt-anime .kt-scene{background:repeating-conic-gradient(from 3deg at 38% 78%,#fff4 0 8deg,transparent 8deg 18deg),linear-gradient(#54c8ff,#ebfaff 70%,#14bdd1 70%,#167dd7)}
.kt-scene svg{height:100%;width:100%;display:block}
.kt-scene img{position:absolute;right:0;top:0;height:100%;width:auto;clip-path:polygon(13% 0,100% 0,100% 100%,0 100%)}
.kt-scene b{position:absolute;left:3%;top:16%;color:var(--ink);font:italic bold clamp(23px,3.6cqw,42px)/1 Georgia;letter-spacing:.06em}
.kt-anime .kt-scene b{background:var(--hot);padding:2px 10px;transform:rotate(-7deg);border:var(--rim);box-shadow:var(--shade)}
.kt-ledger{padding:7px;display:grid;gap:6px}
.kt-cargo-row{grid-template-columns:repeat(5,1fr);padding:0}
.kt-cargo .kt-piece{width:min(90%,43px)}
.kt-count{font:bold 15px/1.2 Arial}
.kt-short .kt-count{color:#923726}
.kt-receipt{justify-content:space-between;gap:3px;min-height:50px;border-top:1px dashed #876742;padding-top:4px}
.kt-ticket{gap:5px;min-width:0;font-size:14px}
.kt-ticket .kt-piece{width:32px;flex:none}
.kt-ticket.kt-done{color:#09634b}
#gmain .kt-table .kt-seal{flex:none;display:grid;place-items:center;width:60px;height:48px}
.kt-seal .kt-piece{width:44px}
.kt-seal:disabled .kt-piece{opacity:.54;filter:grayscale(.55)}
#gmain .kt-table button:enabled:is(.kt-seal,.kt-model,.kt-cargo,.kt-dice-tray,.kt-turn):hover{outline:2px solid #30afd1;outline-offset:-2px}
@media(prefers-reduced-motion:no-preference){
 .kt-sail{animation:kt-arrive .28s ease-out}
 .kt-ticket.kt-done{animation:kt-stamp .28s ease-out}
 .kt-rolled .kt-produced .kt-number,.kt-rolled .kt-die[data-face]:not([data-face=""]){animation:kt-land .32s ease-out}
 @keyframes kt-arrive{from{translate:6% 0;opacity:.35}}
 @keyframes kt-stamp{from{scale:1.15;rotate:-5deg}}
 @keyframes kt-land{from{scale:.6;rotate:-25deg}}
}
@container(min-width:746px){
 .kt-stock{display:none}
 .kt-nav{margin:0 auto;justify-content:center}
 .kt-status{padding:3px 16px}
 .kt-console{align-self:stretch;grid-template-rows:auto auto 1fr}
 .kt-harbour{display:grid;grid-template-rows:minmax(72px,1fr) auto}
 .kt-scene{height:auto;min-height:0;overflow:hidden}
 .kt-scene svg{position:absolute;inset:0}
 .kt-scene img{width:32%;height:100%;object-fit:cover;object-position:50% 16%}
}
@media(max-height:820px) and (min-width:805px){
 #gpanel .card:not(.full):has(.kt-table){width:min(970px,97vw)}
 .kt-deck{--gap:7px;padding:8px}
 .kt-seats{padding:5px 10px}
 .kt-model>.kt-piece{width:56px}
 .kt-cargo .kt-piece{width:34px}
 .kt-dice-row{padding:4px}
}
@media(max-width:730px){
 #gpanel .card:has(.kt-table){padding:6px}
 #gpanel .card:not(.full):has(.kt-table){padding:6px;width:98vw}
}
@container(max-width:745px){
 .kt-deck{--gap:7px;display:flex;flex-direction:column;padding:7px}
 .kt-deck>*,.kt-console{width:100%}
 .kt-seats{gap:4px;padding:6px}
 .kt-seat{font-size:12px;gap:3px;padding:4px}
 .kt-seat b{font-size:15px}
 .kt-seat i{width:12px;height:18px}
 .kt-seats:has(.kt-seat:nth-child(4)) .kt-seat b::before{display:none}
 .kt-nav{gap:3px}
 .kt-status{font-size:13px;letter-spacing:0;background:#112849c2;border-radius:var(--cut);padding:6px 2px}
 .kt-anime .kt-status{flex:1;padding:6px 2px}
 .kt-tabs{display:flex;gap:5px}
 #gmain .kt-table .kt-tab{display:flex;align-items:center;justify-content:center;gap:3px;min-width:54px;height:42px;background:var(--paper);color:var(--ink);border:var(--rim);box-shadow:var(--shade);padding:0 6px}
 #gmain .kt-table .kt-tab[aria-pressed=true]{background:var(--hot)}
 .kt-tab svg{width:34px}
 .kt-map-frame{max-width:min(460px,calc(96dvh - 370px));min-width:min(100%,310px);padding:35px 5.4% 5.4%}
 .kt-deck[data-view=map] .kt-harbour,.kt-deck[data-view=harbour] :is(.kt-map-frame,.kt-dice-row,.kt-rack,.kt-stock){display:none}
 .kt-dice-row{padding:4px}
 #gmain .kt-table .kt-dice-tray,#gmain .kt-table .kt-turn{height:47px;gap:5px}
 .kt-turn .kt-piece,.kt-dice-tray .kt-piece{width:40px}
 .kt-die{width:30px}
 .kt-stock{padding:4px 0}
 .kt-stock .kt-piece{width:32px}
 .kt-rack{gap:3px;padding:3px}
 .kt-model>.kt-piece{width:44px}
 .kt-chip,.kt-fees{gap:0;font-size:11px}
 .kt-scene{height:clamp(100px,32cqw,150px)}
 .kt-scene b{font-size:26px}
 .kt-ledger{gap:12px;padding:12px 7px}
 .kt-cargo .kt-piece{width:min(90%,55px)}
 .kt-receipt{min-height:64px}
 .kt-ticket .kt-piece{width:27px}
 .kt-ticket{font-size:13px;gap:3px}
}

/* Comic plates leave the intersections and edge centres clear. */
.kt-anime .kt-map{box-shadow:0 0 0 4px white,0 0 0 7px var(--ink)}
.kt-anime .kt-land{box-shadow:none}
.kt-plate{display:block;position:absolute;top:1px;left:1px;width:calc(100% - 2px);height:calc(100% - 2px)}
.kt-anime .kt-number{top:66%;min-width:1.72em;font-size:clamp(12px,1.65cqw,18px);line-height:1.45;box-shadow:1px 2px 0 var(--ink)}
.kt-anime .kt-bandit{width:42%;top:6%;right:29%;filter:drop-shadow(1px 1px 0 white) drop-shadow(-1px -1px 0 white)}
.kt-anime .kt-land:has(.kt-bandit) .kt-number{top:70%;background:#ffddb3}
.kt-anime .kt-building{width:9%;transform:translate(-50%,-51%);filter:drop-shadow(1px 1px 0 #fff) drop-shadow(-1px -1px 0 #fff)}
.kt-anime .kt-building .kt-piece{inset:0;filter:none}
.kt-anime .kt-building .kt-plinth{display:none}
.kt-anime .kt-building[data-level=city]{width:10%}
.kt-anime .kt-building.kt-draft .kt-piece{opacity:1}
.kt-anime .kt-building:has(+.kt-vertex:enabled)::before{inset:-1px;box-shadow:0 0 0 2px var(--ink);border-color:#fffdce;background:var(--hot)}
.kt-anime .kt-edge::before{background:#fff443;border:2px solid var(--ink);box-shadow:0 0 0 2px #fff;box-sizing:border-box;width:76%;height:12px}
.kt-anime .kt-edge:hover::before,.kt-anime .kt-edge:focus-visible::before{background:#2affea}
.kt-anime .kt-vertex:enabled::after{background:#fff341;border:2px solid var(--ink);box-shadow:0 0 0 2px white}
.kt-anime .kt-vertex:enabled:hover::after,.kt-anime .kt-vertex:focus-visible::after{background:#49f7ee}
.kt-anime .kt-produced::after{inset:1px;box-shadow:inset 0 0 0 clamp(2px,.35cqw,4px) #fff990,inset 0 0 0 clamp(3px,.47cqw,6px) #964017}
.kt-anime .kt-produced:has(.kt-drop) .kt-number{left:31%;top:54%;background:var(--hot)}
.kt-drop{position:absolute;top:54%;left:66%;transform:translate(-50%,-50%);color:white;background:var(--kt-owner);font:900 clamp(11px,1.52cqw,17px)/1.46 Arial;text-align:center;min-width:1.65em;border-radius:6px;border:1px solid white;box-shadow:1px 1px 0 var(--ink);z-index:1;pointer-events:none}
.kt-anime .kt-stock,.kt-anime .kt-rack,.kt-anime .kt-ledger{background:repeating-linear-gradient(-42deg,#293b79 0 6px,#213469 6px 12px)}
.kt-anime .kt-stock{gap:4px;padding:5px}
.kt-anime .kt-stock>span{background:#fff;transform:skew(-5deg);border-radius:4px;border:0;box-shadow:inset 0 -4px var(--mat);padding:2px 0}
.kt-anime .kt-stock em,.kt-anime .kt-cargo em{background:var(--kt-owner);border:1px solid white;top:-5px;right:-3px}
.kt-anime :is(.kt-stock,.kt-cargo) em.kt-out{background:#ad1939}
#gmain .kt-table.kt-anime .kt-model{background:linear-gradient(152deg,#fff 37%,#d4edff 37%);border:2px solid var(--ink);border-radius:18px 4px 4px;padding:1px 0 0;overflow:hidden}
#gmain .kt-table.kt-anime .kt-model:enabled{background:repeating-conic-gradient(from 15deg at center,#4eddf9 0 10deg,#affaff 10deg 20deg);border-color:white}
#gmain .kt-table.kt-anime .kt-model.kt-selected{background:repeating-conic-gradient(from 15deg at center,#ffb033 0 10deg,#ffea47 10deg 20deg);border-color:white}
.kt-anime .kt-fees{width:100%;padding:1px 0;background:white;border-top:2px solid var(--ink)}
.kt-anime .kt-rack{gap:3px;padding:4px}
.kt-anime .kt-chip.kt-short{border:0;color:#bc1b37;background:#ffe2e0}
.kt-anime .kt-model>.kt-piece,.kt-sticker{filter:drop-shadow(1px 1px 0 white) drop-shadow(-1px -1px 0 white)}
.kt-anime .kt-cargo-row{gap:5px}
#gmain .kt-table.kt-anime .kt-cargo{background:#fff;box-shadow:inset 0 -5px var(--mat);border:1px solid var(--ink);padding:3px 0 6px;border-radius:4px 12px 4px 4px}
#gmain .kt-table.kt-anime .kt-cargo:enabled:not(.kt-short){background:#cbf9ff}
#gmain .kt-table.kt-anime .kt-cargo.kt-selected:enabled{background:var(--hot);outline:2px solid white;outline-offset:-3px}
.kt-anime .kt-receipt{background:white;border:0;border-radius:3px;padding:2px 5px}
.kt-anime .kt-stock .kt-piece{width:min(45%,34px)}
.kt-anime .kt-cargo .kt-piece{height:auto}
.kt-anime .kt-dice-row{background:linear-gradient(115deg,#213469 0 61%,#162042 61% 100%)}
.kt-anime .kt-dice-tray b{color:#ffdf56;font:900 italic 22px Arial}
.kt-anime .kt-from .kt-number{outline:2px dashed #f23956;outline-offset:1px}
.kt-anime .kt-from::after{content:'×';position:absolute;top:6%;left:36%;width:28%;text-align:center;background:#bb2548;color:white;border-radius:50%;font-size:clamp(12px,1.7cqw,18px)}
#gmain .kt-anime .kt-land-action{box-shadow:inset 0 0 0 1px #15214799;inset:5px;border:2px dashed white}
#gmain .kt-anime .kt-land-action:hover{background:#fff6}
@media(prefers-reduced-motion:no-preference){
 .kt-rolled .kt-drop,.kt-rolled.kt-anime em{animation:kt-land .35s ease-out}
}
"""

WEB_JS = r"""
const KaituoTable = (() => {
  const {resources, costs, pips, goods, models, land, harbour} = @@KAITUO_DATA@@;
  const names = ['木材','砖块','羊','麦穗','矿石'];
  const modelNames = {road:'道路', settle:'村庄', city:'城市'};
  const colours = ['#d3392e','#1462cb','#13814a','#9643a6'];
  const points = Array.from({length:36}, (_, i) => [Math.floor(i/6),i%6]);
  let pending = null, selection = null;

  function node(tag, cls, text) {
    const result = document.createElement(tag);
    if (cls) result.className = cls;
    if (text != null) result.textContent = text;
    return result;
  }
  function sprite(file, index, extra) {
    const result = node('span', 'kt-piece'+(extra?' '+extra:''));
    result.style.backgroundImage = `url('/game-art/${file}')`;
    result.style.backgroundPosition = `${index%3*50}% ${Math.floor(index/3)*100}%`;
    return result;
  }
  function button(cls, label, handler, enabled = true) {
    const result = node('button', cls);
    result.type = 'button';
    result.setAttribute('aria-label', label);
    result.title = label;
    result.disabled = !enabled;
    result.onclick = () => { if (result.isConnected && !result.disabled) handler(); };
    return result;
  }
  // Static chart artwork. Inventory, targets and dice always come from the snapshot.
  function chart(shape, viewBox='0 0 48 42') {
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox',viewBox);
    svg.setAttribute('aria-hidden','true');
    svg.innerHTML=shape;
    return svg;
  }
  const icons={
    roll:'<g fill="none" stroke="currentColor" stroke-width="2.5"><rect x="14" y="8" width="24" height="24" rx="4" transform="rotate(15 26 20)"/><path d="M9 35Q1 25 7 14M4 21 7 13 13 19M39 5Q47 15 41 26M44 19 41 27 35 21"/></g><text x="26" y="26" text-anchor="middle" font-size="17" fill="currentColor">?</text>',
    map:'<g stroke="#143452" stroke-width="2" stroke-linejoin="round"><path fill="#fff7df" d="M3 10 17 4 31 10 45 4V32L31 38 17 32 3 38Z"/><path fill="#73c4af" d="M17 4 31 10V38L17 32Z"/><path fill="none" stroke-dasharray="3" d="M7 29Q14 13 21 22T37 16"/><path stroke="#c43c2d" stroke-width="3" d="m33 12 8 8m0-8-8 8"/></g>',
    harbour:'<g stroke="#143452" stroke-width="2.3" stroke-linejoin="round"><path fill="#fff" d="M21 4 5 26H21ZM26 8 41 26H26Z"/><path fill="#ea6249" d="M3 30H45L37 38H10Z"/><path d="M21 3V30"/></g>',
    turn:'<path fill="currentColor" d="M2 30Q4 14 27 14V4L46 21 27 38V27Q13 24 2 35Z"/>',
  };
  function seascape(anime) {
    const scene=node('div','kt-scene');
    const sky=chart(`
      <circle cx="298" cy="48" r="36" fill="#fff0bb"/>
      <path d="M0 68Q14 45 29 55T59 54Q84 32 101 57Q126 42 148 65L171 68H0M252 47Q264 34 278 40Q291 20 306 32Q328 4 346 39L371 45Z" fill="#fffef3"/>
      <path d="M0 73 18 61 47 65 71 52 98 64 117 61 176 73M246 73 268 65 281 53 300 60 343 40 378 54 400 36V77Z" fill="${anime?'#429bc5':'#56868b'}"/>
      <path d="M0 76H400M28 83H103M9 91H50M78 97H148M240 90H323M290 81H360M184 100H215" stroke="#fff4c9" stroke-width="2" opacity=".8"/>
      <g fill="none" stroke="#17374b" stroke-width="1.6"><path d="M110 24q8-3 13 3 3-8 12-8m-4 15q6-3 9 1 3-6 9-6m85-15q6-3 9 1 3-6 9-6"/></g>
      <g stroke="#162f44" stroke-linejoin="round" stroke-width="${anime?2.5:1.5}">
        <path d="M130 74 190 10 247 75M190 7V81M218 33V76" fill="none"/>
        <path fill="${anime?'#ff5073':'#ac4731'}" d="M190 7Q202 13 219 7L210 14 217 19 190 16Z"/>
        <path fill="#fff4d3" d="M185 16Q147 42 143 69L184 63Q171 46 185 16ZM196 18Q219 41 210 66L195 63ZM221 40 241 68 221 66Z"/>
        <path fill="${anime?'#ef4c56':'#8f4c2e'}" d="M122 72Q184 84 253 71L232 89H143Z"/>
        <path d="M136 79Q186 88 241 78" fill="none" stroke="#ffd672" stroke-width="3"/>
      </g>
      <path d="M95 91l18-3 16 4 20-3 23 4 29-4 24 4 17-5 34 5" stroke="white" stroke-width="3" fill="none"/>`,'0 0 400 106');
    sky.setAttribute('preserveAspectRatio','none');
    scene.append(sky,node('b',null,'4:1'));
    if (anime) {
      const portrait=node('img');
      portrait.src=`/game-art/${harbour}`;portrait.alt='港务员';
      scene.appendChild(portrait);
    }
    return scene;
  }

  // Local comic plates, in RES_ORDER. Use the same cut-out shapes on the
  // terrain, the stock counters, the cost ribbons and both sides of the trade.
  const ink='#192044';
  const comic=(body,width=4)=>`<g stroke="${ink}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round">${body}</g>`;
  const place=(shape,x,y,k=1)=>`<g transform="translate(${x} ${y}) scale(${k})">${shape}</g>`;
  const shine='<path fill="#fffcee" d="M0 9 6 6 9 0 12 6 18 9 12 12 9 18 6 12Z"/>';
  const pine=comic(`<path fill="#953f33" d="M44 86h13v11H44Z"/>
    <path fill="#057578" d="M50 3 22 44l11-1-19 23 13-2L6 89h88L72 63l14 3-19-24 12 2Z"/>
    <path fill="#42dfaa" stroke="none" d="M50 9 26 41l11-1-16 22 12-3-20 26h26l13-21-12 6 13-25-10 6 10-22Z"/>
    <path stroke="#daff99" fill="none" d="m30 37 18-26M19 60l12-14"/>`,5);
  const rock=comic(`<path fill="#6454ae" d="M6 65 21 30 52 7 75 16 94 61 74 87 37 94Z"/>
    <path fill="#aca9ff" d="M21 30 52 7 75 16 55 38 33 75 6 65Z"/>
    <path fill="#e3f6ff" d="m55 38 20-22 7 19-9 14Z"/>
    <path fill="#393773" d="m35 76 36-16 23 1-20 26-37 7Z"/>
    <path fill="none" stroke="#fff" d="m26 33 22-16M13 59l8-17"/>`,5);
  const wool=comic(`<path fill="#53304d" d="M22 65v24h10l6-23M64 65v24h10l4-23"/>
    <path fill="#dfd1ec" d="M16 40Q4 21 28 20Q39 0 54 14Q77 4 80 24Q103 31 89 50Q98 71 78 72Q66 88 51 76Q31 89 24 74Q-2 71 16 40Z"/>
    <path fill="#fffef1" stroke="none" d="M20 43Q8 21 32 23Q39 7 55 18Q74 8 78 28Q94 31 86 45Q76 63 61 52Q40 73 32 55Q11 63 20 43Z"/>
    <path fill="#5b3946" d="M32 37Q17 25 8 39q6 12 21 8 0 24 21 24t21-24q16 4 21-8-11-14-24-2Z"/>
    <path fill="#fff9eb" d="M31 41Q23 26 38 25Q48 12 57 24Q76 20 70 39Q63 48 52 41Q45 49 31 41Z"/>
    <path stroke="#fff" stroke-width="6" d="M41 52v3m18-3v3"/>`,4.5);
  const wheat=comic(`<path fill="none" d="M48 95 52 30M47 95 21 37M50 95 79 40"/>
    <path fill="#ffb21b" d="M50 79Q19 73 15 51l11 3Q8 41 12 21q22 7 26 31L48 68 46 39Q32 22 52 4q14 17 4 34l-2 30 11-19Q69 28 89 22q2 21-14 32l10-4Q78 77 50 79Z"/>
    <path fill="#fff492" d="M50 67Q29 61 31 41l10 5Q24 33 32 18q21 10 19 31 2-23 19-30 6 13-8 28l9-5Q67 63 50 67Z"/>
    <path fill="#ea5353" d="M35 72h29v11H35Z"/>`,4);
  const brick=comic(`<path fill="#d54b33" d="M5 46 55 20 95 31V55L44 83 5 71Z"/>
    <path fill="#ff8860" d="m5 46 50-26 40 11-51 27Z"/>
    <path fill="#ac373b" d="m44 58 51-27v24L44 83Z"/>
    <path stroke="#ffd287" d="m14 45 40-20"/>`,5);
  const log=comic(`<path fill="#a9502b" d="M14 46 65 15Q89 8 94 42q1 8-9 14L36 86Z"/>
    <path stroke="#ffbd68" stroke-width="9" d="m29 47 44-25"/>
    <path d="m51 65 34-20M45 55l15-9"/>
    <ellipse cx="26" cy="66" rx="20" ry="23" fill="#ffe5a0"/>
    <path fill="none" stroke="#ae552c" d="M26 75q-16-1-8-16 10-10 17 5"/>`,5);
  const stickers=[
    place(log,27,21,.73)+place(log,1,21,.73)+place(log,13,-4,.73),
    place(brick,27,32,.72)+place(brick,1,28,.72)+place(brick,14,0,.72),
    wool,wheat,rock+place(shine,64,3,1.4),
  ];
  const inks=['#0f776f','#c73329','#54842b','#c07a03','#5d4bb8'];
  const hills=[
    `<path fill="#146772" d="M0 45 29 27 72 40 100 30V100H0Z"/>
      <path fill="#2cc3a4" d="M0 55Q60 87 100 49V100H0Z"/>
      ${place(pine,-14,18,.65)}${place(pine,53,14,.63)}${place(pine,17,0,.69)}
      <path fill="#b5f068" d="M0 97 9 76l5 12 15-7-4 13 39-3 9-11 6 6 19-14 2 28H0Z"/>`,
    `<path fill="#e55343" d="M0 20 14 30 25 28 52 45 91 32 100 17V100H0Z"/>
      <path fill="#a62f47" d="M0 42 17 49 19 59 69 61 80 54 92 55 100 43V100H0Z"/>
      <path fill="#ff9e62" d="M0 90 29 63 69 63 100 82V100H0Z"/>
      ${comic(`<path fill="#eb6248" d="M28 60Q27 36 41 27V9H60V26Q76 36 73 60Z"/>
      <path fill="#ffb86f" d="M37 9H64V18H37Z"/>
      <path fill="#6e2643" d="M39 60V46a12 12 0 0 1 24 0V60Z"/>
      <path fill="#ffe06b" stroke="none" d="M45 56Q41 47 52 38q0 8 5 8l1 10Z"/>`,3)}
      ${place(brick,-1,48,.39)}${place(stickers[1],61,37,.43)}`,
    `<path fill="#5baf41" d="M0 27Q59 57 100 23V100H0Z"/>
      <path fill="#bce750" d="M0 52Q76 26 100 55V100H0Z"/>
      <path stroke="#875839" stroke-width="4" d="M0 56 28 63M72 63 100 56M12 50v18m77-18v18"/>
      ${place(wool,21,3,.6)}
      <path fill="#71c540" d="M0 75 10 80 20 74 25 89 68 88 74 81 83 86 100 72V100H0Z"/>
      ${place(shine,11,67,.54)}${place(shine,78,72,.63)}`,
    `<path fill="#fda321" d="M0 29Q49 46 100 22V100H0Z"/>
      <path fill="#c97029" d="M0 48 31 40 0 76ZM0 100 41 41 23 100ZM77 100 58 41 100 99ZM100 71 65 39 100 48Z"/>
      <path fill="#ffde43" d="M0 52 36 42 0 64ZM0 98 43 43 13 100ZM91 100 57 41 100 86V100Z"/>
      ${place(wheat,18,0,.65)}${place(shine,69,28,.8)}`,
    `<path fill="#7972bf" d="M0 37 16 19 42 42 68 41 85 18 100 43V100H0Z"/>
      <path fill="#51448c" d="M0 70 14 49 37 63 70 33 100 56V100H0Z"/>
      <path fill="#a590eb" d="M0 93 34 69 81 73 100 89V100H0Z"/>
      ${place(rock,2,28,.45)}${place(rock,50,20,.52)}${place(rock,19,0,.64)}${place(shine,60,0,1.32)}`,
    `<circle cx="49" cy="29" r="18" fill="#fffadc"/>
      <path fill="#feb342" d="M0 66 25 39 55 55 82 32 100 51V100H0Z"/>
      <path fill="#c5744d" d="M82 32 96 73 64 52 19 87 25 39 55 55Z"/>
      <path fill="#ffe78f" d="M0 58Q42 89 100 54V100H0Z"/>
      <path fill="#ee9961" d="M0 73Q53 87 100 69V78Q38 99 0 73Z"/>`,
  ];
  const skies=['#87ebcb','#ffc697','#9ce8ff','#fff39a','#cbc8ff','#ffaa79'];
  function plate(index) {
    const tile=chart(`<rect width="100" height="100" fill="${skies[index]}"/>
      <path fill="white" opacity=".8" d="M0 23Q9 8 18 20Q27 18 29 26H0ZM73 14Q81 3 87 11Q98 9 100 19H71Z"/>
      ${hills[index]}`,'0 0 100 100');
    tile.classList.add('kt-plate');
    return tile;
  }

  const roof='var(--kt-owner,#ce3146)';
  const village=comic(`
    <path fill="#fff1c0" d="M17 50 48 22 83 49V85L53 92 17 86Z"/>
    <path fill="#fca545" d="M57 54 83 48V85L57 91Z"/>
    <path fill="${roof}" d="M9 54 40 11 72 14 94 55 58 60 39 34 22 58Z"/>
    <path d="m40 11 23 34 22-1" fill="none"/>
    <path fill="${ink}" d="M29 87V68q9-13 17 0v21M68 64h6v9h-6Z"/>
    <path stroke="white" d="m18 48 22-30 11 16" fill="none"/>`,6);
  const city=comic(`
    <path fill="#fff3dd" d="M30 80V33L48 14 68 35V83Z"/>
    <path fill="${roof}" d="M23 36 48 3 76 36Z"/>
    <path fill="#ffbd57" d="M38 53h22v30H38Z"/>
    <path fill="#fff8ec" d="M11 88V51H28V64H71V51H89V88Z"/>
    <path fill="${roof}" d="M4 54 20 25 38 54ZM62 54 79 25 96 54ZM11 83H89V93H11Z"/>
    <path fill="${ink}" d="M39 92V80a10 10 0 0 1 20 0V92M47 44h3v6h-3Z"/>`,5);
  const bridge=comic(`
    <path fill="#9c4c40" d="M5 59 61 14 96 36V56L38 92 5 77Z"/>
    <path fill="#ffc365" d="m5 59 56-45 35 22-58 39Z"/>
    <path d="M20 48 52 65M32 38 65 57M46 27 78 48M38 75V92"/>
    <path fill="#fff6cd" d="M7 62V41L61 6V23ZM37 81V62L94 27V46Z"/>`,5);
  function cutout(shape,cls) {
    const piece=chart(shape,'0 0 100 100');
    piece.classList.add('kt-piece',cls);
    return piece;
  }

  const samePoint = (a,b) => a && b && a[0]===b[0] && a[1]===b[1];
  const key = point => point.join(',');
  const edgeKey = (a,b) => [key(a),key(b)].sort().join('>');
  const neighbours = ([r,c]) => [[r-1,c],[r+1,c],[r,c-1],[r,c+1]].filter(([r,c]) => r>=0 && c>=0 && r<=5 && c<=5);
  const revision = s => s.action_seq ?? JSON.stringify(s);

  function frameFor(s,room) {
    return [state.token,state.uid,room.room_id,room.round,revision(s)];
  }
  const sameFrame = (a,b) => a && b && a.every((part,i) => part===b[i]);
  function reject(request) {
    if (!pending || pending.request!==request) return;
    pending = null;
    if (state.gst?.room?.game === 'kaituo') renderGamePanel();
  }

  function targets(s, me, model, start) {
    if (s.robber_pending) return {vertices:[], edges:[]};
    const free = p => !s.board[key(p)] && neighbours(p).every(q=>!s.board[key(q)]);
    if (s.phase === 'setup') {
      if (!start) return {vertices:points.filter(free), edges:[]};
      return {vertices:[start], edges:neighbours(start).filter(q=>!s.roads[edgeKey(start,q)]).map(q=>[start,q])};
    }
    const stock = s.res[me] || {};
    if (!s.rolled || !costs[model] || Object.entries(costs[model]).some(([r,n])=>(stock[r]||0)<n)) {
      return {vertices:[],edges:[]};
    }
    const anchors = new Set(Object.keys(s.board).filter(k=>s.board[k].owner===me));
    for (const [road,owner] of Object.entries(s.roads)) {
      if (owner===me) road.split('>').forEach(k=>anchors.add(k));
    }
    if (model==='road') {
      const edges = [];
      for (const a of points) for (const b of neighbours(a)) {
        if (key(a)<key(b) && !s.roads[edgeKey(a,b)] && (anchors.has(key(a))||anchors.has(key(b)))) edges.push([a,b]);
      }
      return {vertices:[],edges};
    }
    const vertices = points.filter(p => model==='city'
      ? s.board[key(p)]?.owner===me && !s.board[key(p)].city
      : free(p) && neighbours(p).some(q=>anchors.has(key(q))));
    return {vertices, edges:[]};
  }

  function paint(box,s) {
    const view = state.gst;
    const room = view?.room;
    const roomId = room?.room_id;
    const sameRoom = () => typeof roomId === 'string' && roomId === state.groom
      && room.room_id === roomId && view.room_id === roomId
      && room.game === 'kaituo' && s.game === 'kaituo';
    if (!sameRoom() || view.state !== s) {
      box.appendChild(node('p','kt-sync','正在同步牌桌…'));
      return;
    }
    const me = state.uid;
    const frame = frameFor(s,room);
    const resumeKeyboard=pending?.keyboard && sameFrame(pending.frame.slice(0,4),frame.slice(0,4));
    if (pending && !sameFrame(pending.frame,frame)) pending=null;
    if (!selection || !sameFrame(selection.frame.slice(0,4),frame.slice(0,4))) {
      selection={frame,rolled:s.rolled,stock:s.res[me],robber:s.robber,tab:'map',model:null,start:null,give:null,want:null};
    } else if (!sameFrame(selection.frame,frame)) {
      const rolled=s.rolled && !selection.rolled;
      // Compute only the local player's latest confirmed change. Don't attribute a
      // batch of missed broadcasts to a single build or trade after reconnecting.
      const contiguous=Number.isInteger(s.action_seq) && s.action_seq===selection.frame[4]+1;
      const change={};
      if (contiguous && s.rolled && s.res[me] && selection.stock) {
        for (const id of resources) change[id]=s.res[me][id]-selection.stock[id];
      }
      const from=contiguous && s.last_roll===7 && !samePoint(selection.robber,s.robber)?selection.robber:null;
      Object.assign(selection,{frame,rolled:s.rolled,freshRoll:rolled,showYield:rolled,start:null,give:null,want:null,model:null,
        stock:s.res[me],change,from,robber:s.robber});
      if (s.robber_pending || !s.rolled || s.phase==='setup') selection.tab='map';
    }
    const choice=selection;
    const anime=gameAppearance()==='anime';
    const shell=node('section','kt-table'+(anime?' kt-anime':''));
    box.appendChild(shell);
    const ownStock=s.res[me]||{};
    const setup=s.phase==='setup', robber=s.robber_pending;
    const canAct=()=>shell.isConnected && sameRoom() && state.gst===view && state.gst?.state===s && state.gst?.room===room
      && sameFrame(frame,frameFor(s,room)) && room?.status==='playing' && s.status==='playing'
      && s.winner_uid==null && s.turn_uid===me && s.players.includes(me)
      && (room.players||[]).includes(me) && !(room.spectators||[]).includes(me) && !pending;
    function send(action) {
      if (!canAct() || (robber && action.op!=='robber')) return;
      const request=Array.from(crypto.getRandomValues(new Uint8Array(16)), value=>value.toString(16).padStart(2,'0')).join('');
      pending={frame,request,keyboard:!!shell.querySelector(':focus-visible')};
      draw();
      gameAPI('action',{room_id:roomId,action:{...action,_kt_request:request}})
        .then(result=>{ if (result?.ok===false) reject(request); })
        .catch(()=>{ if (pending?.request===request) showStatus('等待房间同步，请勿重复操作'); });
    }
    function choose(field,value) {
      if (!canAct()) return;
      choice[field]=value;
      if (field==='model') choice.start=null;
      if (field==='give'||field==='want') choice.model=null;
      const keyboard=shell.querySelector(':focus-visible');
      const focus={start:value?'.kt-edge':`[data-vertex="${keyboard?.dataset.vertex}"]`,
        model:value==='road'?'.kt-edge':value?'.kt-vertex:enabled':`[data-mode="${keyboard?.dataset.mode}"]`,
        give:'[data-want]:enabled',want:choice.give&&choice.give!==value&&(ownStock[choice.give]||0)>=4&&value?
          '.kt-seal':`[data-want="${keyboard?.dataset.want}"]`};
      draw(keyboard?focus[field]:null);
    }
    const owner=uid=>colours[s.players.indexOf(uid)]||'#718880';

    const token=i=>anime?cutout(stickers[i],'kt-sticker'):sprite(goods,i);
    const modelArt=i=>anime?cutout([bridge,village,city][i],'kt-structure'):sprite(models,i);

    function map() {
      const frameEl=node('div','kt-map-frame'), board=node('div','kt-map');
      const landGrid=node('div','kt-land-grid');
      const produced=new Set((s.rolled?s.production||[]:[]).map(entry=>`${entry.r},${entry.c}`));
      for (let r=0;r<5;r++) for (let c=0;c<5;c++) {
        const coord=`${r},${c}`, terrain=s.tiles[coord];
        const square=node('div','kt-land'+(produced.has(coord)?' kt-produced':''));
        square.dataset.tile=coord;
        const material=resources.indexOf(terrain.res);
        const index=material<0?5:material;
        square.append(anime?plate(index):sprite(land,index,'kt-terrain'),node('span','kt-number',material<0?'沙':terrain.num));
        const blocked=samePoint([r,c],s.robber);
        square.title=`${material<0?'沙漠':names[material]+' '+terrain.num}${blocked?' · 盗匪':''}`;
        if (anime && choice.showYield && produced.has(coord)) {
          const yields=s.production.filter(t=>t.r===r && t.c===c);
          const mine=yields.filter(t=>t.uid===me);
          const credited=mine.length?mine:yields;
          const n=credited.reduce((sum,t)=>sum+t.n,0);
          const recipients=new Set(credited.map(t=>t.uid));
          const drop=node('b','kt-drop','+'+n);
          drop.style.setProperty('--kt-owner',recipients.size===1?owner(credited[0].uid):ink);
          drop.dataset.credit=mine.length?'self':'others';
          square.title+=' · '+yields.map(t=>gnick(t.uid)+' +'+t.n+names[material]).join('，');
          drop.setAttribute('role','img');drop.setAttribute('aria-label',square.title);
          square.appendChild(drop);
        }
        if (anime && samePoint(choice.from,[r,c])) {
          square.classList.add('kt-from');
          square.title+=' · 盗匪原位';
        }
        if (blocked) {
          const marker=anime?sprite(models,5,'kt-bandit'):chart('<path fill="#253139" stroke="#fff" stroke-width="2" d="M10 39Q12 29 18 23A11 11 0 1 1 30 23Q37 29 38 39Z"/><path stroke="#fff" stroke-width="3" d="m17 11 5 2m4 0 5-2"/>');
          marker.classList.add('kt-bandit');
          square.appendChild(marker);
        }
        else if (canAct() && robber) {
          const target=button('kt-land-action',`将盗匪移到${r+1}行 ${c+1}列 ${square.title}`,()=>send({op:'robber',r,c}));
          target.dataset.land=coord;
          square.appendChild(target);
        }
        landGrid.appendChild(square);
      }
      board.appendChild(landGrid);
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('class','kt-road-overlay');
      svg.setAttribute('viewBox','0 0 500 500');
      for (const [id,uid] of Object.entries(s.roads)) {
        const [a,b]=id.split('>').map(k=>k.split(',').map(Number));
        const strokes=anime?[[ink,17],['#fff',14],[owner(uid),10],['#fff',2]]:
          [['#322426',16],['#fff8de',13],[owner(uid),9]];
        for (const [colour,width] of strokes) {
          const line=document.createElementNS('http://www.w3.org/2000/svg','line');
          for (const [attribute,value] of Object.entries({x1:a[1]*100,y1:a[0]*100,x2:b[1]*100,y2:b[0]*100,stroke:colour,'stroke-width':width,'stroke-linecap':'round'})) line.setAttribute(attribute,value);
          if (anime && width===2) line.setAttribute('stroke-dasharray','6 8');
          svg.appendChild(line);
        }
      }
      board.appendChild(svg);
      const available=canAct()?targets(s,me,choice.model,choice.start):{vertices:[],edges:[]};
      for (const p of points) {
        const [r,c]=p, site=s.board[key(p)], draft=samePoint(p,choice.start);
        const allowed=available.vertices.some(q=>samePoint(q,p));
        if (site || draft) {
          const building=node('div','kt-building'+(draft&&anime?' kt-draft':''));
          building.dataset.level=site?.city?'city':'village';
          building.dataset.point=key(p);
          building.style.cssText=`left:${c*20}%;top:${r*20}%;--kt-owner:${owner(site?.owner??me)}`;
          building.append(node('span','kt-plinth'),modelArt(site?.city?2:1));
          board.appendChild(building);
        }
        const vertex=button('kt-vertex'+(allowed?'':' kt-marker'),`${r+1}行 ${c+1}列 ${draft?"撤回村庄":site?gnick(site.owner)+(site.city?"城市":"村庄")+(allowed?"，升级":""):"村址"}`,()=>{
          if (!allowed || !canAct()) return;
          if (setup) choose('start',draft?null:p);
          else send({op:'build',kind:choice.model,i:r,j:c});
        },allowed);
        vertex.dataset.vertex=key(p);
        vertex.style.left=c*20+'%';vertex.style.top=r*20+'%';
        board.appendChild(vertex);
      }
      for (const [a,b] of available.edges) {
        const action={op:setup?'setup':'build',i:a[0],j:a[1],b_i:b[0],b_j:b[1]};
        if (!setup) action.kind='road';
        const edge=button('kt-edge '+(a[0]===b[0]?'kt-horizontal':'kt-vertical'),`在此边放道路 ${a[0]+1}行${a[1]+1}列 至 ${b[0]+1}行${b[1]+1}列`,()=>send(action));
        edge.dataset.edge=edgeKey(a,b);
        edge.style.left=(a[1]+b[1])*10+'%';edge.style.top=(a[0]+b[0])*10+'%';
        board.appendChild(edge);
      }
      frameEl.appendChild(board);
      return frameEl;
    }

    const duringPlay=()=>canAct()&&!setup&&!robber&&s.rolled;
    const resourceName=id=>names[resources.indexOf(id)];
    const gains={};
    if (!anime && s.rolled && !s.last_trade) for (const item of s.production||[]) {
      if (item.uid===me) gains[item.res]=(gains[item.res]||0)+item.n;
    }
    function annotateStock(el,id,i) {
      const delta=anime?choice.change?.[id]:gains[id];
      if (anime) {
        el.style.setProperty('--mat',inks[i]);
        el.style.setProperty('--kt-owner',owner(me));
      }
      if (!delta) return '';
      const signed=delta>0?'+'+delta:'−'+Math.abs(delta);
      el.appendChild(node('em',delta<0?'kt-out':'',signed));
      return anime?'，库存变动 '+signed:'，本轮产出 '+delta;
    }
    function controls() {
      const row=node('div','kt-dice-row');
      const faces=s.rolled?s.last_dice:null;
      const dice=button('kt-dice-tray',s.rolled?`骰点 ${faces?.join(' + ')||''} 合计 ${s.last_roll}`:'掷骰',()=>send({op:'roll'}),canAct()&&!setup&&!robber&&!s.rolled);
      dice.dataset.control='roll';dice.appendChild(sprite(models,3));
      for (const value of faces||[]) {
        const face=node('span','kt-die');face.dataset.face=value;
        for (const [x,y] of pips[value]||[]) {
          const pip=node('i');pip.style.left=x+'%';pip.style.top=y+'%';face.appendChild(pip);
        }
        dice.appendChild(face);
      }
      if (s.rolled) dice.appendChild(node('b',null,s.last_roll));
      else dice.appendChild(chart(icons.roll));
      const next=s.players[(s.players.indexOf(s.turn_uid)+1)%s.players.length];
      const turn=button('kt-turn',`交接回合给${gnick(next)}`,()=>send({op:'skip'}),canAct()&&!setup&&!robber);
      turn.dataset.control='skip';
      turn.append(sprite(models,4),chart(icons.turn));
      const pennant=node('i');
      pennant.style.setProperty('--kt-owner',owner(next));
      turn.appendChild(pennant);
      row.append(dice,turn);

      const stock=node('div','kt-stock');
      for (const [i,material] of resources.entries()) {
        const count=ownStock[material]||0;
        const held=node('span');
        held.dataset.stock=material;
        held.append(token(i),node('b',null,count));
        held.title=names[i]+' 库存 '+count+annotateStock(held,material,i);
        held.setAttribute('role','img');held.setAttribute('aria-label',held.title);
        stock.appendChild(held);
      }
      const rack=node('div','kt-rack');
      for (const [i,model] of Object.keys(modelNames).entries()) {
        const fees=node('div','kt-fees'),labels=[];
        for (const [material,amount] of Object.entries(costs[model])) {
          const short=(ownStock[material]||0)<amount;
          const chip=node('span','kt-chip'+(short?' kt-short':''));
          labels.push(resourceName(material)+amount+(short?' 不足':''));
          chip.append(token(resources.indexOf(material)),node('b',null,amount));fees.appendChild(chip);
        }
        const active=choice.model===model;
        const legal=duringPlay()?targets(s,me,model):null;
        const item=button('kt-model'+(active?' kt-selected':''),`选择${modelNames[model]}，${labels.join('，')}`,
          ()=>choose('model',active?null:model),Boolean(legal&&(legal.vertices.length||legal.edges.length)));
        item.dataset.mode=model;item.setAttribute('aria-pressed',String(active));
        if (anime) item.style.setProperty('--kt-owner',owner(me));
        item.append(modelArt(i),fees);rack.appendChild(item);
      }
      return [row,stock,rack];
    }

    function port() {
      const section=node('div','kt-harbour');
      section.appendChild(seascape(anime));
      const ledger=node('div','kt-ledger');
      const enabled=duringPlay();
      for (const kind of ['give','want']) {
        const offer=kind==='give';
        const row=node('div','kt-cargo-row');
        row.setAttribute('role','group');row.setAttribute('aria-label',offer?'交货 4 件，显示当前库存':'取货 1 件');
        for (const [i,material] of resources.entries()) {
          const count=ownStock[material]||0;
          const chosen=choice[kind]===material;
          const extra=(chosen?' kt-selected':'')+(offer&&count<4?' kt-short':'');
          const cargo=button('kt-cargo'+extra,`${names[i]} ${offer?`库存 ${count}，交货需 4`:'取 1'}`,
            ()=>choose(kind,chosen?null:material),enabled);
          cargo.dataset[kind]=material;cargo.setAttribute('aria-pressed',String(chosen));
          cargo.append(token(i),node('b','kt-count',offer?count:'+1'));
          if (anime) cargo.style.setProperty('--mat',inks[i]);
          if (offer) cargo.setAttribute('aria-label',cargo.title+annotateStock(cargo,material,i));
          row.appendChild(cargo);
        }
        ledger.appendChild(row);
      }
      const {give,want}=choice;
      const good=Boolean(give&&want&&give!==want&&(ownStock[give]||0)>=4);
      const trade=s.last_trade;
      const done=trade && !give && !want && !pending;
      const ticket=node('div','kt-ticket'+(done?' kt-done':''));
      ticket.setAttribute('role','status');
      if (good || done) {
        const from=done?trade.give:give,to=done?trade.want:want,n=done?trade.n:4;
        const label=done?(trade.uid===me?'已成交':gnick(trade.uid)+' 成交'):pending?'确认中':'';
        ticket.append(node('span',null,label),token(resources.indexOf(from)),node('b',null,'−'+n),
          node('b',null,'→'),token(resources.indexOf(to)),node('b',null,'+1'));
        ticket.setAttribute('aria-label',`${label} ${resourceName(from)} −${n}，${resourceName(to)} +1`);
      } else {
        ticket.textContent=!enabled?'交货 4 → 取货 1':give&&(ownStock[give]||0)<4?
          `${resourceName(give)}库存 ${ownStock[give]||0}，需 4`:
          give&&give===want?'请选择不同货物':give?'取货 +1':want?'交货 −4':'交货 4 ↓ 取货 1';
      }
      const receipt=node('div','kt-receipt'+(enabled&&good?' kt-ready':''));
      const seal=button('kt-seal','盖章成交',()=>{if (enabled&&good) send({op:'trade',give,want,n:4});},enabled&&good);
      seal.dataset.control='swap';seal.appendChild(sprite(goods,5));
      receipt.append(ticket,seal);ledger.appendChild(receipt);section.appendChild(ledger);
      return section;
    }

    function crew() {
      const seats=node('div','kt-seats');
      for (const uid of s.players) {
        const seat=node('div','kt-seat'+(uid===s.turn_uid?' kt-current':''));
        seat.title=gnick(uid)+(uid===me?'（我）':'')+' '+s.score[uid]+' 分';
        seat.setAttribute('role','img');
        seat.setAttribute('aria-label',seat.title+(uid===s.turn_uid?'，当前回合':''));
        seat.style.setProperty('--kt-owner',owner(uid));
        seat.append(node('i'),node('span',null,gnick(uid)+(uid===me?' · 我':'')),node('b',null,s.score[uid]));
        seats.appendChild(seat);
      }
      const help=node('details','kt-manual'),summary=node('summary',null,'?');
      summary.setAttribute('aria-label','玩法与近期记录');
      const notes=node('div','kt-notes');
      notes.append(node('b',null,'先到 10 分获胜'),node('p',null,'点亮点放村，再点相邻的亮边铺路。再点预放的村可撤回。布置两轮，第二轮顺序相反。'),
        node('p',null,'点骰盅掷骰，邻村得 1，城市得 2。掷出 7 时，库存超过 7 件的玩家弃半，再点地块移盗匪。'),
        node('p',null,'选道路、村庄或城市，再点亮起的位置。红色虚线表示材料不足。村 1 分，城市 2 分，独占最长路且至少 5 段加 2 分。'),
        node('p',null,'港口上排交 4，下排取 1，点章成交。点旗帜交接回合。'),node('hr'));
      if (anime) notes.appendChild(node('p',null,'产地优先标出你的收获，底色对应玩家。仓库贴章显示上一步实际增减，负号为支出。移动盗匪后，叉号标出原位。'));
      for (const event of (state.glog||[]).slice(-8)) notes.appendChild(node('p',null,event));
      help.append(summary,notes);seats.appendChild(help);
      return seats;
    }

    function draw(focus,travelling=false) {
      const nav=node('div','kt-nav');
      const status=s.winner_uid!=null?`${gnick(s.winner_uid)} 获胜`:!s.players.includes(me)?'旁观'
        :pending?'等待确认':s.turn_uid!==me?`等待 ${gnick(s.turn_uid)}`
        :robber?'移动盗匪':setup?(choice.start?'选择相邻道路':'选择村址')
        :!s.rolled?'掷骰':choice.model?'建造'+modelNames[choice.model]:'建造 · 交易 · 交接';
      const prompt=node('span','kt-status',status);prompt.setAttribute('role','status');
      const tabs=node('nav','kt-tabs');
      for (const [tab,label] of [['map','地图与建造'],['harbour','港口贸易']]) {
        const control=button('kt-tab',label,()=>{
          if (choice.tab===tab) return;
          if (tab==='harbour') choice.model=null;
          choice.tab=tab;
          draw(`[data-tab="${tab}"]`,true);
        });
        control.dataset.tab=tab;control.setAttribute('aria-pressed',String(choice.tab===tab));
        control.appendChild(chart(icons[tab]));
        if (tab==='harbour') control.appendChild(node('b',null,'4:1'));
        tabs.appendChild(control);
      }
      nav.append(prompt,tabs);
      const layout=node('div','kt-deck');layout.dataset.view=choice.tab;
      const consoleEl=node('div','kt-console');
      consoleEl.append(...controls(),port());
      layout.append(nav,map(),consoleEl);
      shell.replaceChildren(crew(),layout);
      if (travelling) layout.querySelector(choice.tab==='map'?'.kt-map-frame':'.kt-harbour').classList.add('kt-sail');
      shell.classList.toggle('kt-rolled',!!choice.freshRoll);
      choice.freshRoll=false;
      if (focus) shell.querySelector(focus)?.focus({preventScroll:true});
    }
    draw();
    if (resumeKeyboard && canAct()) {
      const next=shell.querySelector('.kt-land-action:enabled,.kt-vertex:enabled,.kt-dice-tray:enabled,.kt-turn:enabled');
      next?.focus({preventScroll:true});
    }
  }
  return {paint,reject};
})();
""".replace("@@KAITUO_DATA@@", json.dumps({
    "resources":RES_ORDER, "costs":RES_COST, "pips":PIPS, "goods":GOODS,
    "models":MODELS, "land":LAND, "harbour":HARBOUR,
}, separators=(",",":")))
