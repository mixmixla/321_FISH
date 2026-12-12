# -*- coding: utf-8 -*-
"""网页端聊天：轻量 HTTP + SSE（纯标准库，无外部依赖）。

与 TCP 客户端完全互通（同一 Hub / ChatBus / 名单 / 群组）：
    GET  /            → 聊天页（单文件 HTML：EventSource 收消息 + fetch 发消息）
    POST /api/login   → {nick, password?} → {ok, uid, nick, token, roster, groups, stickers, history}
                        （成功后 Set-Cookie: mt_token=… HttpOnly，登录态走 Cookie）
    POST /api/send    → {token, channel, to, text, sticker, reply?} → {ok}
                        （reply={nick,text,seq} 引用快照，R41G）
    POST /api/sched   → {token, action=set|cancel|list, ...} → {ok}   （R51 定时消息）
    POST /api/del     → {token, seq, scope=self|both} → {ok}          （R51 撤回）
    GET  /api/history → {channel, to}（鉴权取 Cookie；?token= 为旧客户端兼容回退）
    GET  /api/events  → SSE 长连接（Cookie 鉴权；心跳 ": ping" 每 15s）

安全（P0 加固）：serve(https=True) 时走自签证书 HTTPS（tls_cert 零依赖生成）；
登录态用 HttpOnly Cookie 携带，token 不再出现在 URL（防浏览器历史/日志/Referer
泄漏）；登录失败按 IP 指数退避限速（_LoginGuard，内存态）。网页端 = 服务器
（用户自己机器）上的附加入口，口令为空时局域网免密（config.WEB_PASSWORD 可设
口令）；聊天正文依旧不落盘（见 server.ChatBus）。
"""
import json
import hmac
import os
import base64
import queue
import re
import ssl
import select
import sys
import threading
import time
import urllib.parse
from dataclasses import replace
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from protocol import MsgType
import credential_ops as credential_mod
from ui_design import (icon_svg, game_icon_svg, role_icon_svg, resource_icon_svg,
                       GAME_ICONS, ROLE_ICONS, RESOURCE_ICONS, web_chat_css)
import bots as _bots                     # R46：登录下发机器人清单（网页端入口）
try:
    import _art as _art_assets            # 原创美术：登录横幅/吉祥物（内嵌 base64）
except Exception:
    _art_assets = None
try:
    import _art_boardgame as _bg_assets   # 原创桌游对局位图（内嵌 base64 data-URI）
except Exception:
    _bg_assets = None

def _js_json_literal(obj):
    """把对象编码成可嵌进 JS 双引号字符串的 JSON 文本（配合模板里的 JSON.parse("…")）。"""
    return json.dumps(json.dumps(obj))[1:-1]


_BG_ASSET_KEYS = ("azulejo",
                  "azul_tile_r", "azul_tile_w", "azul_tile_b", "azul_tile_y", "azul_tile_k",
                  "azul_plate", "azul_floor",
                  "azul_wall_cell_r", "azul_wall_cell_w", "azul_wall_cell_b",
                  "azul_wall_cell_y", "azul_wall_cell_k",
                  "azul_wall_bg", "azul_board", "azul_plate_center", "azul_track_ring", "azul_chip",
                  "azul_marker_r", "azul_marker_w", "azul_marker_b", "azul_marker_y", "azul_marker_k",
                  "gem_o", "gem_d", "gem_r", "gem_e", "gem_s", "gem_g",
                  "card_frame", "panel", "tielu_travel")


def _bg_assets_all():
    """合并素材源：内嵌美术（_art_boardgame）+ 各展示包素材（包优先）。"""
    out = {}
    if _bg_assets is not None and getattr(_bg_assets, "ASSETS", None):
        out.update(_bg_assets.ASSETS)
    try:
        from boardgames.registry import package_assets
        out.update(package_assets() or {})
    except Exception:
        pass
    # Railway-specific original art: one compact bitmap shared with Tk.
    try:
        from pathlib import Path
        art = Path(__file__).resolve().parent / "assets/boardgame/tielu_travel.jpg"
        out["tielu_travel"] = "data:image/jpeg;base64," + base64.b64encode(art.read_bytes()).decode("ascii")
    except OSError:
        pass
    return out


def _bg_assets_subset():
    src = _bg_assets_all()
    if not src:
        return {}
    return {k: src[k] for k in _BG_ASSET_KEYS if k in src}


def _SERVED_PAGE():
    """登录页注入原创美术数据 URI（src 模式；_art 缺失时回退为纯色横幅）。"""
    if _art_assets:
        hero, mas = _art_assets.BANNER, _art_assets.MASCOT
    else:
        hero, mas = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='600' height='180'><rect width='600' height='180' fill='%23f6eee0' rx='18'/></svg>", "")
    page = PAGE.replace("@@HERO@@", hero).replace("@@MASCOT@@", mas)
    page = page.replace('@@UX_CHAT_CSS@@', web_chat_css())
    for name in ('chat', 'game', 'moments', 'image', 'attach', 'send'):
        page = page.replace('@@UX_ICON_'+name+'@@', icon_svg(name))
    # E1：47 款游戏统一矢量图标（单源 ui_design.GAME_ICONS → SVG），大厅房间行复用
    _gico = {k: game_icon_svg(k, 18) for k in GAME_ICONS}
    _gico['__fallback'] = game_icon_svg('', 18)
    page = page.replace('@@UX_GAME_ICONS@@', _js_json_literal(_gico))
    # E2/E3：角色卡 + 资源图标（单源 ui_design.ROLE_ICONS / RESOURCE_ICONS → SVG）
    _rico = {k: role_icon_svg(k, 18) for k in ROLE_ICONS}
    _rico['__fallback'] = role_icon_svg('', 18)
    page = page.replace('@@UX_ROLE_ICONS@@', _js_json_literal(_rico))
    _resico = {k: resource_icon_svg(k, 18) for k in RESOURCE_ICONS}
    _resico['__fallback'] = resource_icon_svg('', 18)
    page = page.replace('@@UX_RESOURCE_ICONS@@', _js_json_literal(_resico))
    page = page.replace('@@UX_BG_ASSETS@@', _js_json_literal(_bg_assets_subset()))
    from boardgames.halma_web import WEB_JS as halma_js, WEB_CSS as halma_css
    page = page.replace("/*@@HALMA_RENDER@@*/", halma_js).replace("@@HALMA_CSS@@", halma_css)
    from boardgames.connect4_web import WEB_CSS as connect4_css, WEB_JS as connect4_js
    page = page.replace("/*@@CONNECT4_JS@@*/", connect4_js).replace("@@CONNECT4_CSS@@", connect4_css)
    from boardgames.disc_table_web import WEB_CSS as disc_css, WEB_JS as disc_js
    page = page.replace('/*@@DISC_JS@@*/', disc_js).replace('@@DISC_CSS@@', disc_css)
    from boardgames.rps_table import HANDS as rps_hands
    from boardgames.gallery import COVERS, FEATURED, cover_url
    page = page.replace('@@UX_GALLERY@@', _js_json_literal({
        "covers": {name: cover_url(name) for name in COVERS},
        "featured": FEATURED, "rpsHands": rps_hands,
    }))
    from boardgames.gomoku_art import WEB_JS as gomoku_art_js, WEB_CSS as gomoku_css
    page = page.replace("@@GOMOKU_CSS@@", gomoku_css)
    page = page.replace('/*@@GOMOKU_ART@@*/', gomoku_art_js)
    try:
        from boardgames.registry import web_parts
        _gjs, _gcss = web_parts()
    except Exception:
        _gjs, _gcss = "", ""
    page = page.replace('/*@@UX_GAME_RENDERERS@@*/', _gjs)
    page = page.replace('@@UX_GAME_CSS@@', _gcss)
    from boardgames.card_table_web import WEB_JS as card_js, WEB_CSS as card_css
    page = page.replace('/*@@CARD_TABLE_JS@@*/', card_js)
    page = page.replace('@@CARD_TABLE_CSS@@', card_css)
    from boardgames.nimmt_web import WEB_CSS as nimmt_css, WEB_JS as nimmt_js
    page = page.replace("/*@@NIMMT_JS@@*/", nimmt_js).replace("@@NIMMT_CSS@@", nimmt_css)
    from boardgames.kaituo_web import WEB_JS as kaituo_js, WEB_CSS as kaituo_css
    page = page.replace("/*@@KAITUO_JS@@*/", kaituo_js).replace("@@KAITUO_CSS@@", kaituo_css)
    from boardgames.checkers_web import WEB_JS as checkers_js, WEB_CSS as checkers_css
    page = page.replace("/*@@CHECKERS_RENDER@@*/", checkers_js).replace("@@CHECKERS_CSS@@", checkers_css)
    from boardgames.othello_web import WEB_CSS as othello_css, WEB_JS as othello_js
    page = page.replace("/*@@OTHELLO_JS@@*/", othello_js).replace("@@OTHELLO_CSS@@", othello_css)
    from boardgames.davinci_web import WEB_CSS as davinci_css, WEB_JS as davinci_js
    page = page.replace("/*@@DAVINCI_JS@@*/", davinci_js).replace("@@DAVINCI_CSS@@", davinci_css)
    from boardgames.rail_table_web import WEB_JS as rail_js, WEB_CSS as rail_css
    from games_pkg.tielu import TICKETS as route_tickets
    page = page.replace('/*@@RAIL_JS@@*/', rail_js).replace('@@RAIL_CSS@@', rail_css)
    page = page.replace('const RAIL_TICKET_COUNT=0;',
                        f'const RAIL_TICKET_COUNT={len(route_tickets)};')
    from boardgames.manor_web import WEB_JS as manor_js, WEB_CSS as manor_css
    try:
        from boardgames.manor_catalog import ATLASES
    except ImportError:
        ATLASES = {}
    page = page.replace('/*@@MANOR_JS@@*/', manor_js)
    page = page.replace('@@MANOR_CSS@@', manor_css)
    page = page.replace('@@MANOR_ATLASES@@', _js_json_literal(ATLASES))
    from boardgames.arcade_halloween import WEB_JS as orchard_js, WEB_CSS as orchard_css
    page = page.replace('/*@@ARCADE_ORCHARD_JS@@*/', orchard_js)
    page = page.replace('@@ARCADE_ORCHARD_CSS@@', orchard_css)
    from boardgames.arcade_yahtzee import WEB_JS as yacht_js, WEB_CSS as yacht_css
    page = page.replace('/*@@ARCADE_YACHT_JS@@*/', yacht_js)
    page = page.replace('@@ARCADE_YACHT_CSS@@', yacht_css)
    from boardgames.arcade_drawguess import WEB_JS as atelier_js, WEB_CSS as atelier_css
    page = page.replace('/*@@ARCADE_ATELIER_JS@@*/', atelier_js)
    page = page.replace('@@ARCADE_ATELIER_CSS@@', atelier_css)
    from boardgames.arcade_calc24 import WEB_JS as math_js, WEB_CSS as math_css
    page = page.replace('/*@@ARCADE_MATH_JS@@*/', math_js)
    page = page.replace('@@ARCADE_MATH_CSS@@', math_css)
    from boardgames.arcade_numbers import WEB_JS as number_js, WEB_CSS as number_css
    page = page.replace('/*@@ARCADE_NUMBER_JS@@*/', number_js)
    page = page.replace('@@ARCADE_NUMBER_CSS@@', number_css)
    from boardgames.cards_uno_web import WEB_JS as uno_js, WEB_CSS as uno_css
    page = page.replace('/*@@CARDS_UNO@@*/', uno_js)
    page = page.replace('/*@@CARDS_UNO_CSS@@*/', uno_css)
    from boardgames.cards_blackjack_web import WEB_JS as blackjack_js, WEB_CSS as blackjack_css
    page = page.replace('/*@@CARDS_BLACKJACK@@*/', blackjack_js)
    page = page.replace('/*@@CARDS_BLACKJACK_CSS@@*/', blackjack_css)
    from boardgames.cards_matchpairs_web import WEB_JS as matchpairs_js, WEB_CSS as matchpairs_css
    page = page.replace('/*@@CARDS_MATCHPAIRS@@*/', matchpairs_js)
    page = page.replace('/*@@CARDS_MATCHPAIRS_CSS@@*/', matchpairs_css)
    from boardgames.liar_web import WEB_CSS as liar_css, WEB_JS as liar_js
    page = page.replace("/*@@LIAR_JS@@*/", liar_js).replace("/*@@LIAR_CSS@@*/", liar_css)
    from boardgames.spy_web import WEB_JS as spy_js, WEB_CSS as spy_css
    page = page.replace('/*@@SPY_WEB_JS@@*/', spy_js)
    page = page.replace('/*@@SPY_WEB_CSS@@*/', spy_css)
    return page.encode("utf-8")

COOKIE_NAME = "mt_token"                 # 登录态 Cookie（HttpOnly）
# Web 安全响应头（每响应统一附加）。页面为单文件内联模板（1 个 <script>/<style>、
# 516 个内联事件处理器、无外部资源），故 CSP 用 'unsafe-inline' 保兼容，同时用
# default-src 'self' + object-src/base-uri/frame-ancestors/form-action 收紧：
# 阻止外部脚本/插件注入、<base> 劫持、点击劫持、表单外发；img/media 放行
# data:/blob:（头像 data URI、语音/视频 blob 播放）。
_SEC_HEADERS = (
    ("Content-Security-Policy",
     "default-src 'self' data: blob:; script-src 'unsafe-inline' 'self'; "
     "style-src 'unsafe-inline' 'self'; img-src 'self' data: blob:; "
     "font-src 'self' data:; object-src 'none'; base-uri 'self'; "
     "frame-ancestors 'none'; form-action 'self'"),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),      # 登录态 token 走 Cookie，Referer 不外泄
    ("X-XSS-Protection", "0"),               # 现代浏览器建议关闭旧式 XSS 过滤器（易被绕过）
)
_IMG_EXT_RE = re.compile(r"\.(png|jpe?g|gif|bmp|webp)$", re.I)   # 图片扩展名（📎 传图自动按图片内联）
_IMG_CTYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".bmp": "image/bmp", ".webp": "image/webp"}

_SSE_MAX = 256                            # SSE 长连接全局上限（防连接耗尽）
_sse_lock = threading.Lock()
_sse_active = 0

PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="mist">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>内部办公助手</title>
<style>
:root{--bg:#fdf6ec;--card:#fffdf8;--line:#f2e2cc;--txt:#4a3b32;--dim:#b39378;--accent:#ff8a5c;--self:#6fcba0;--bub-in:#f6eee0;--side:#fbefe0;--blur:blur(22px) saturate(150%);--shadow-sm:0 2px 10px rgba(172,121,72,.10);--shadow-md:0 6px 22px rgba(172,121,72,.14);--shadow-lg:0 14px 40px rgba(172,121,72,.18);--coral:#ff8a5c;--peri:#8f9bff;--sun:#ffd166;--mint:#6fcba0;--ring-a:#ff8a5c;--ring-b:#c58bff;--r1:10px;--r2:16px;--r3:22px}
/* R60 UI① 一键深色主题 */
:root[data-theme="dark"]{
  --bg:#28221d;--card:#352c26;--line:#4d4136;--txt:#f2e8dc;--dim:#b49c84;
  --bub-in:#3a302a;--side:#2f2721;--mint:#3fb989;--self:#3fb989;
  --shadow-sm:0 3px 10px rgba(0,0,0,.4);--shadow-lg:0 12px 38px rgba(0,0,0,.5)}
:root[data-theme="dark"] body{color:var(--txt);
  background-image:
    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160' viewBox='0 0 160 160'><g fill='%233d3540' opacity='.45'><circle cx='30' cy='26' r='5'/><circle cx='122' cy='18' r='3'/><circle cx='70' cy='140' r='4'/></g><g fill='%23ff8a5c' opacity='.07'><circle cx='40' cy='110' r='6'/><circle cx='132' cy='92' r='4'/><circle cx='10' cy='70' r='3'/></g></svg>"),
    radial-gradient(1100px 480px at 85% -8%,rgba(255,138,92,.10),transparent 60%),
    radial-gradient(900px 420px at 8% 108%,rgba(143,155,255,.10),transparent 60%),
    linear-gradient(178deg,#2b251f 0%,#211c17 100%)}
:root[data-theme="dark"] #head{background:rgba(40,34,29,.88);color:#f2e8dc;border-color:var(--line)}
:root[data-theme="dark"] #side{background:rgba(47,39,33,.94)}
:root[data-theme="dark"] #input{background:rgba(53,44,38,.92)}
:root[data-theme="dark"] #input textarea{background:#241f1a;color:var(--txt)}
:root[data-theme="dark"] .msg .bub{border-color:var(--line)}
:root[data-theme="dark"] .msg.self .bub{background:linear-gradient(135deg,var(--mint),#2f8a66);box-shadow:0 3px 10px rgba(63,185,137,.28)}
:root[data-theme="dark"] #emoji{background:var(--card)}
:root[data-theme="dark"] #sbar,#selbar{background:var(--card)}
:root[data-theme="dark"] #login,#mpanel .mcard,#apanel input{background:var(--card)}
:root[data-theme="dark"] .pv,.fwd .it,.qb,.daysep span{background:var(--card)}
:root[data-theme="dark"] button.ghost{background:linear-gradient(135deg,#43372f,#514239);color:var(--txt)}
:root[data-theme="dark"] ::-webkit-scrollbar{width:9px}
:root[data-theme="dark"] ::-webkit-scrollbar-thumb{background:var(--line);border-radius:6px}
:root[data-theme="dark"] ::-webkit-scrollbar-track{background:transparent}
/* —— 主题包二：扁平极简冷灰（flat 家族）——
   data-theme="flat"（冷灰浅）/ "flat-dark"（墨蓝黑）。浅灰底/白卡/冷描边/单一
   强调色（钢蓝），扁平小圆角、去除渐变噪点，与暖粉手绘风形成两极。
   只覆写本套需要的 CSS 变量与元素；聊天主题(data-chat)叠层照常叠加。 */
:root[data-theme="flat"]{
  --bg:#f3f4f6;--card:#ffffff;--line:#dfe2e7;--txt:#2b3036;--dim:#8b9199;
  --accent:#2e63e0;--mint:#2e63e0;--self:#2e63e0;--bub-in:#ffffff;--side:#eceef1;
  --chat-bg:var(--bg);--bub-self:var(--self);
  --coral:#2e63e0;--peri:#6f8fe8;--sun:#6f8fe8;--ring-a:#2e63e0;--ring-b:#6f8fe8;
  --shadow-sm:0 1px 2px rgba(20,24,34,.06);--shadow-md:0 4px 12px rgba(20,24,34,.08);--shadow-lg:0 8px 24px rgba(20,24,34,.10);
  --r1:8px;--r2:12px;--r3:16px}
:root[data-theme="flat-dark"]{
  --bg:#171a21;--card:#1f232c;--line:#303744;--txt:#e0e5ec;--dim:#8b95a3;
  --accent:#5b8def;--mint:#3f6fd8;--self:#3f6fd8;--bub-in:#232834;--side:#1c2028;
  --chat-bg:var(--bg);--bub-self:var(--self);
  --coral:#5b8def;--peri:#7d9cf0;--sun:#7d9cf0;--ring-a:#5b8def;--ring-b:#7d9cf0;
  --shadow-sm:0 1px 3px rgba(0,0,0,.35);--shadow-md:0 4px 12px rgba(0,0,0,.40);--shadow-lg:0 10px 28px rgba(0,0,0,.50);
  --r1:8px;--r2:12px;--r3:16px}
/* 冷灰下：去暖色噪点渐变、按钮回归单强调色、气泡改用冷灰细描边、自气泡纯色 */
:root[data-theme="flat"] body,:root[data-theme="flat-dark"] body{background-image:none}
:root[data-theme="flat"] button,:root[data-theme="flat-dark"] button{background:var(--accent);box-shadow:var(--shadow-sm)}
:root[data-theme="flat"] button.ghost,:root[data-theme="flat-dark"] button.ghost{background:var(--card)}
:root[data-theme="flat"] #head{background:rgba(236,238,241,.9);border-color:var(--line)}
:root[data-theme="flat-dark"] #head{background:rgba(28,32,40,.9);border-color:var(--line)}
:root[data-theme="flat"] #side{background:rgba(236,238,241,.85)}
:root[data-theme="flat-dark"] #side{background:rgba(28,32,40,.9)}
:root[data-theme="flat"] #input{background:rgba(255,255,255,.92)}
:root[data-theme="flat-dark"] #input{background:rgba(31,35,44,.94)}
:root[data-theme="flat"] .msg .bub,:root[data-theme="flat-dark"] .msg .bub{border-color:var(--line)}
:root[data-theme="flat"] .msg.self .bub,:root[data-theme="flat-dark"] .msg.self .bub{box-shadow:var(--shadow-sm)}
*{box-sizing:border-box;margin:0;padding:0}
body{font:14px/1.55 "PingFang SC","Microsoft YaHei","Hiragino Sans GB",-apple-system,"Segoe UI",sans-serif;color:var(--txt);height:100vh;display:flex;flex-direction:column;-webkit-font-smoothing:antialiased;
  background-color:var(--bg);
  background-image:
    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160' viewBox='0 0 160 160'><g fill='%23ffd166' opacity='.10'><circle cx='30' cy='26' r='5'/><circle cx='122' cy='18' r='3'/><circle cx='70' cy='140' r='4'/></g><g fill='%23ff8a5c' opacity='.07'><circle cx='40' cy='110' r='6'/><circle cx='132' cy='92' r='4'/><circle cx='10' cy='70' r='3'/></g></svg>"),
    radial-gradient(1200px 500px at 12% -8%,rgba(255,255,255,.55),transparent 60%),
    radial-gradient(1000px 460px at 92% 108%,rgba(255,209,102,.16),transparent 60%),
    linear-gradient(178deg,#fdf7ee 0%,#fbf1e0 100%);
  background-attachment:fixed}
#login{max-width:360px;margin:12vh auto;background:var(--card);border:1px solid var(--line);border-radius:24px;padding:30px 34px 32px;box-shadow:var(--shadow-lg),0 0 0 6px rgba(255,209,102,.10)}
#login .mascot{text-align:center;margin:-58px auto 4px}
#login .mascot img{width:76px;height:76px;border-radius:50% 50% 46% 50%;box-shadow:0 6px 18px rgba(255,138,92,.30),inset 0 -3px 6px rgba(0,0,0,.06);border:4px solid #fff}
#login .hbanner{width:100%;border-radius:18px 18px 18px 8px;display:block;margin:6px 0 14px;box-shadow:var(--shadow-sm)}
#login h1{font-size:20px;margin-bottom:4px;color:#3d3a54;font-weight:900;text-align:center}
#login input{width:100%;padding:11px 14px;border:1.5px solid var(--line);border-radius:14px 14px 14px 6px;margin-bottom:12px;font-size:15px;background:var(--bg);color:var(--txt);transition:border-color .2s,box-shadow .2s}
#login input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 4px rgba(255,138,92,.14)}
button{cursor:pointer;border:none;border-radius:16px 16px 16px 8px;background:linear-gradient(135deg,var(--coral),#ffb28a);color:#fff;padding:9px 20px;font-size:14px;font-weight:600;box-shadow:0 3px 12px rgba(255,138,92,.28);transition:opacity .15s,transform .12s}
button:hover{opacity:.92;transform:translateY(-1px)}
button:active{transform:scale(.96)}
button.ghost{background:linear-gradient(135deg,var(--side),#fff);color:var(--txt);box-shadow:var(--shadow-sm);border:1px solid var(--line)}
button.sm{padding:4px 12px;font-size:12px;border-radius:12px 12px 12px 6px;box-shadow:none}
#main{flex:1;display:flex;align-items:stretch;min-height:0;display:none}
#chat{display:flex;flex-direction:column;flex:1;min-width:0;min-height:0;overflow:hidden;isolation:isolate}
#chat > :not(#msgs){flex-shrink:0}
#chat #msgs{min-height:0;overflow:auto;overflow-wrap:anywhere}
#chat #head{overflow-x:auto}
#side{width:248px;flex:0 0 248px;background:rgba(251,239,224,.62);backdrop-filter:var(--blur);-webkit-backdrop-filter:var(--blur);border-right:1px solid var(--line);padding:18px 12px;overflow:auto}
#side h2{font-size:11px;color:var(--dim);margin:20px 4px 8px;font-weight:700;text-transform:uppercase;letter-spacing:.6px;display:flex;align-items:center;gap:6px}
#side h2::after{content:"";height:3px;flex:1;border-radius:2px;background:
    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='60' height='6' viewBox='0 0 60 6'><path d='M1 4c10-4 18 3 28-1 7-3 16-3 22-1 5 2 8 1 9 0' stroke='%23ff8a5c' stroke-width='2' fill='none' stroke-linecap='round' opacity='.5'/></svg>") repeat-x center;background-size:60px 6px;opacity:.5}
#side .item{padding:9px 12px;border-radius:14px;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;transition:background .16s,transform .12s,box-shadow .16s;font-size:13px;margin:2px 0}
#side .item:hover{background:var(--card);transform:translateX(3px);box-shadow:var(--shadow-sm)}
#side .item.on{background:linear-gradient(135deg,var(--coral),#ffb28a);color:#fff;box-shadow:0 4px 14px rgba(255,138,92,.30)}
#side .dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#34c759;margin-right:6px}
/* R52：头像（列表行 26px / 消息 30px / 资料 88px；无图回退首字色块） */
#side .rowav{display:inline-block;width:26px;height:26px;border-radius:50%;vertical-align:middle;margin-right:6px;overflow:hidden;background:linear-gradient(135deg,var(--ring-a),var(--ring-b));color:#fff;text-align:center;line-height:26px;font-size:12px;font-weight:600;box-shadow:0 0 0 1.5px rgba(255,255,255,.6),0 2px 6px rgba(172,121,72,.2)}
.avc{display:inline-flex;align-items:center;justify-content:center;border-radius:50%;background:linear-gradient(135deg,var(--ring-a),var(--ring-b));color:#fff;font-weight:600;flex:0 0 auto;overflow:hidden;box-shadow:0 0 0 1.5px rgba(255,255,255,.6),0 2px 6px rgba(172,121,72,.16)}
.av{border-radius:50%;object-fit:cover;flex:0 0 auto;background:var(--side);vertical-align:middle;display:block}
.msgav{float:left;margin:2px 8px 0 0}
.msg.self .msgav{display:none}
#side .grpdot{background:#ff9500}
#side .botdot{background:#8e8e93}                      /* R46 bot 恒在线灰点 */
#side .svdot{background:#ffd60a}                        /* R63 收藏夹（发给自己）金色点 */
#side .unread{float:right;background:#ff3b30;color:#fff;border-radius:10px;font-size:10px;padding:0 6px;min-width:16px;text-align:center;line-height:16px;font-weight:600}
#side .blk{float:right;color:#e57373;border:1px solid #e57373;border-radius:8px;font-size:10px;padding:0 5px;line-height:15px;font-weight:400}
#side .sign{margin-left:6px;color:var(--dim);font-size:10px;overflow:hidden;text-overflow:ellipsis;max-width:90px;display:inline-block;vertical-align:middle}
#side .g-open-lobby{display:flex;align-items:center;gap:8px;width:100%;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:9px;
  color:var(--accent);background:var(--card);box-shadow:none;cursor:pointer;font-size:14px;font-weight:700}
#side .g-open-lobby svg{width:21px;height:21px}
#side .g-open-lobby:after{content:"›";margin-left:auto;font:22px/1 system-ui}
#side .g-open-lobby:is(:focus-visible,:hover){outline:2px solid currentColor;outline-offset:-2px}
#side .add{float:right;cursor:pointer;color:var(--accent);font-weight:700;padding:0 4px}
/* R63（任务6）会话级星标：行尾 ⭐/☆ 切换钮 */
#side .stbtn{float:right;margin-left:8px;cursor:pointer;color:#c9a227;font-size:15px;line-height:1;opacity:.55;transition:opacity .15s,transform .15s}
#side .item:hover .stbtn{opacity:1;transform:scale(1.12)}
#side .stbtn.on{opacity:1}
#side .item:hover .stbtn{color:#f0b90b}
/* R69C11 标为未读：名称前蓝点 + 行尾 ⏳ 切换钮 */
#side .umark{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--accent);margin-right:5px;vertical-align:middle}
#side .mkbtn{float:right;margin-left:6px;cursor:pointer;color:#9aa0aa;font-size:13px;line-height:1;opacity:.45;transition:opacity .15s,transform .15s}
#side .item:hover .mkbtn{opacity:1;transform:scale(1.12)}
#side .mkbtn.on{opacity:1;color:var(--accent)}
#void{flex:1;display:flex;align-items:center;justify-content:center;color:var(--dim);gap:6px}
#apanel{max-width:300px;background:rgba(255,255,255,.72);backdrop-filter:var(--blur);-webkit-backdrop-filter:var(--blur);border-left:1px solid var(--line);overflow:auto;padding:12px}
#apanel h3{font-size:14px;margin:4px 0 10px;color:var(--accent);font-weight:600}
#apanel .ann{background:#fff8e6;border:1px solid #f0dfb4;border-radius:10px;padding:8px 10px;font-size:12px;margin-bottom:10px;white-space:pre-wrap}
#apanel .mrow{display:flex;align-items:center;gap:6px;padding:6px 8px;border-bottom:1px solid var(--line);font-size:12px}
#apanel .mrow .nick{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#apanel .tag{font-size:10px;color:#fff;border-radius:4px;padding:1px 6px;font-weight:500}
#apanel .tag.o{background:#ff3b30}#apanel .tag.a{background:#ff9500}
#apanel .row-btn{font-size:11px;padding:2px 8px;cursor:pointer;border:none;border-radius:6px;background:var(--side);color:var(--txt);transition:background .15s}
#apanel .row-btn:hover{background:rgba(0,0,0,.08)}
/* ============ 朋友圈 · 微信风格 ============ */
#mpanel{display:none;position:fixed;inset:0;z-index:40;background:rgba(40,32,24,.46);backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px)}
#mwrap{position:absolute;top:0;left:50%;transform:translateX(-50%);width:min(660px,100vw);height:100%;display:flex;flex-direction:column;overflow:hidden;background:#f2f2f2;box-shadow:0 0 48px rgba(0,0,0,.35)}
/* 顶部导航 */
#mnav{flex:0 0 auto;background:linear-gradient(90deg,#2a2a2a,#3d3d3d);color:#fff;padding:0 16px;height:44px;display:flex;align-items:center;justify-content:space-between}
#mnav .t{font-weight:600;font-size:15px;letter-spacing:.5px}
#mnav button{border:0;background:none;color:#fff;font-size:16px;cursor:pointer;padding:0 6px;opacity:.85}
#mnav button:hover{opacity:1}
/* 封面 */
#mcover{flex:0 0 auto;height:120px;background:
  radial-gradient(circle at 20% 30%,rgba(255,255,255,.55),transparent 45%),
  radial-gradient(circle at 85% 20%,rgba(181,255,214,.35),transparent 40%),
  linear-gradient(135deg,#a8d8ea 0%,#f4e3c1 55%,#ffd6e0 100%);
  position:relative}
#mcovCap{position:absolute;right:16px;bottom:10px;color:#fff;font-size:14px;font-weight:700;text-shadow:0 1px 4px rgba(0,0,0,.35);letter-spacing:.3px}
#mcovMe{position:absolute;right:16px;bottom:-24px;width:56px;height:56px;border-radius:8px;box-shadow:0 3px 10px rgba(0,0,0,.28);display:flex;align-items:center;justify-content:center;color:#fff;font-size:22px;font-weight:700;border:3px solid #fff}
#mcovSig{position:absolute;right:16px;bottom:32px;color:#fff;font-size:11px;text-shadow:0 1px 3px rgba(0,0,0,.4);cursor:pointer;max-width:62%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#mcovBtn{position:absolute;right:8px;top:8px;background:#fff;border:none;border-radius:12px 12px 12px 4px;padding:3px 9px;font-size:11px;color:#8a6a55;cursor:pointer;box-shadow:0 2px 6px rgba(120,80,40,.25)}
#mcovPrevs{position:absolute;right:8px;top:32px;display:none;background:#fff;border:1px solid #efdcc4;border-radius:10px 10px 10px 3px;padding:6px 5px 4px;box-shadow:0 4px 14px rgba(120,80,40,.2);z-index:3}
#mcovPrevs .pv{width:56px;height:34px;border-radius:8px;margin:2px 3px;cursor:pointer;border:2px solid transparent;display:inline-block;vertical-align:top;background-size:cover;background-position:center}
#mcovPrevs .pv.sel{border-color:#ff8a5c}
#mcovPrevs .pvup{display:block;margin:4px 3px 2px;font-size:11px;color:#8a6a55;cursor:pointer}
#mcovPrevs .pvdef{display:block;margin:2px 3px;font-size:11px;color:#b08968;cursor:pointer}
/* 发布区 */
#mwrite{flex:0 0 auto;background:#fff;margin:34px 0 0;padding:10px 14px}
#mwrite textarea{width:100%;height:58px;border:1px solid #e5e5e5;border-radius:8px;padding:8px 10px;resize:none;background:#fff;color:#333;outline:none;font:inherit}
#mwrite textarea:focus{border-color:#07c160}
.mwb{display:flex;align-items:center;gap:8px;margin-top:6px}
.cam{width:34px;height:34px;border-radius:6px;background:#f5f5f5;border:1px dashed #c8c8c8;display:flex;align-items:center;justify-content:center;font-size:16px;cursor:pointer;color:#888}
.cam:hover{background:#f0f0f0}
#mping{font-size:12px;color:#999}
.mwb .sp{flex:1}
#mpub{background:#07c160;color:#fff;border:0;border-radius:6px;padding:8px 20px;font-size:15px;font-weight:600;cursor:pointer;box-shadow:none}
#mpub:hover{opacity:.9;transform:none}
/* 时间轴 */
#mfeed{flex:1;overflow:auto;padding:14px 12px 24px}
/* 卡片：微信式——头像左上，内容居右下 */
.mpc{background:#fff;border-radius:10px;margin-bottom:12px;padding:12px}
.mpc-hd{display:flex;align-items:flex-start;gap:10px}
.mpc-av{width:40px;height:40px;border-radius:6px;flex:0 0 auto;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:16px}
.mpc-me{flex:1;min-width:0}
.mpc-nm{color:#576b95;font-weight:600;font-size:14px;margin-bottom:2px}
.mpc-tm{color:#999;font-size:11px}
.mpc-del{flex:0 0 auto;margin-left:6px}
.mpc-del button{border:0;background:none;color:#999;cursor:pointer;font-size:15px;padding:0}
.mpc-tx{margin:8px 0;white-space:pre-wrap;word-break:break-word;color:#2b2b2b;font-size:14px;line-height:1.6}
/* 图片九宫格 */
.mpc-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:5px}
.mpc-grid.row1{grid-template-columns:repeat(1,1fr)}
.mpc-grid.row1 img{max-width:160px;height:200px;object-fit:cover;border-radius:4px;width:auto}
.mpc-grid.row2{grid-template-columns:repeat(2,1fr)}
.mpc-grid img{width:100%;height:86px;object-fit:cover;border-radius:4px;display:block;background:#f0f0f0}
/* 操作行 */
.mpc-act{display:flex;align-items:center;gap:14px;margin-top:8px;font-size:13px}
.mpc-act a{cursor:pointer;color:#576b95;user-select:none}
.mpc-act a:active{opacity:.6}
.mpc-act .acnt{color:#888;font-size:12px}
/* 点赞 + 评论 合并框 */
.mpc-soc{background:#f7f7f7;border-radius:6px;padding:8px 10px;margin-top:4px}
.mpc-like{color:#2b2b2b;font-size:13px;margin-bottom:4px}
.mpc-like .lk{color:#f18c2b;font-weight:600}
.mpc-cmt-list{font-size:13px;line-height:1.7;border-top:1px solid #ececec;padding-top:4px}
.mpc-cmt{cursor:pointer}
.mpc-cmt .cwho{color:#576b95}
.mpc-cmt .cmine{color:#e53935}
.mpc-write{display:flex;gap:6px;margin-top:8px}
.mpc-write input{flex:1;border:1px solid #e5e5e5;border-radius:6px;padding:6px 10px;font:13px/1.4 inherit;outline:none}
.mpc-write input:focus{border-color:#07c160}
.mpc-write button{border:0;background:#07c160;color:#fff;border-radius:6px;padding:6px 12px;cursor:pointer;box-shadow:none}
.mpc-empty{text-align:center;color:#999;padding:48px 0;font-size:13px}
@media (max-width:520px){#mwrap{width:100%}}
.msg .rd{font-size:10px;color:#8e8e93;margin-top:2px;text-align:right;min-height:0}
.msg .rd .xdel{cursor:pointer;color:var(--dim);margin-left:6px;font-weight:400;font-size:12px}
.msg .rd .xdel:hover{color:#e33}
.ed{color:var(--dim);font-size:12px;text-decoration:line-through}
.react{display:inline-block;font-size:12px;background:var(--side);border:1px solid var(--line);border-radius:14px;padding:2px 10px;margin-right:4px;cursor:pointer;transition:transform .15s;animation:popIn .22s ease}
.react:hover{transform:scale(1.08)}
.react.mine{background:#d8e6ff;border-color:var(--accent);color:var(--accent);font-weight:600}
.rr{margin-top:4px;min-height:18px}
.kbrow{margin-top:4px;display:flex;flex-wrap:wrap;gap:4px}   /* R46 bot 键盘行 */
.kbtn{border:none;border-radius:12px;background:var(--side);border:1px solid var(--line);color:var(--txt);font-size:12px;padding:3px 12px;cursor:pointer;transition:transform .15s,background .15s;animation:popIn .22s ease}
.kbtn:hover{transform:scale(1.06);background:#d8e6ff}
.th{margin-top:3px;font-size:12px;color:var(--accent);cursor:pointer;user-select:none;min-height:16px}
.thr{margin:2px 0;padding:4px 8px;border-left:2px solid var(--line);max-height:180px;overflow:auto}
.tli{font-size:12px;line-height:1.7;color:var(--txt)}
.tin{display:flex;gap:4px;margin-top:3px}
.tin input{flex:1;border:1px solid var(--line);border-radius:6px;padding:3px 8px;font:12px/1.4 inherit;background:var(--card);color:var(--txt);outline:none}
.tin button{border:0;background:var(--accent);color:#fff;border-radius:6px;padding:3px 10px;cursor:pointer}
/* R41G 引用前缀块 + 跳转高亮 + 引用回复条 */
.rq{font-size:12px;color:var(--accent);background:rgba(0,122,255,.08);border-left:2px solid var(--accent);border-radius:6px;padding:3px 8px;margin-bottom:5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rq.j{cursor:pointer}
.rq.j:hover{background:rgba(0,122,255,.15)}
.msg.hl .bub{box-shadow:0 0 0 2px var(--accent);transition:box-shadow .25s}
#rbar{display:none;align-items:center;gap:8px;padding:6px 16px;background:var(--card);border-top:1px solid var(--line);font-size:12px;color:var(--dim)}
#rbar span{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#rbar b{cursor:pointer;padding:2px 8px;border-radius:6px;font-weight:400}
#rbar b:hover{background:rgba(0,0,0,.08)}
/* R55-2 会话内搜索条 */
#sbar{display:none;align-items:center;gap:8px;padding:6px 16px;background:var(--card);border-bottom:1px solid var(--line);font-size:12px}
#sbar input{flex:1;padding:5px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);outline:none}
#sbar input:focus{border-color:var(--accent)}
#sbar button{cursor:pointer;border:none;background:none;font-size:14px;color:var(--dim)}
#sbar #scount{color:var(--dim);min-width:48px;text-align:center}
.msg.smatch{background:rgba(255,193,7,.18);border-radius:8px}
.msg.smatch.cur{background:rgba(255,193,7,.42)}
/* R27 快速回应：hover 消息时浮出的表情条 */
.qb{display:inline-flex;gap:2px;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:3px 6px;box-shadow:var(--shadow-lg);margin-bottom:4px;vertical-align:top}
.qb b{font-size:18px;cursor:pointer;padding:0 5px;border-radius:14px;line-height:24px;transition:background .12s}
.qb b:hover{background:rgba(0,0,0,.06)}
.qb b.mine{background:#d8e6ff}
@keyframes popIn{0%{transform:scale(.35);opacity:0}70%{transform:scale(1.12)}100%{transform:scale(1);opacity:1}}
#head{height:56px;background:rgba(255,253,248,.72);backdrop-filter:var(--blur);-webkit-backdrop-filter:var(--blur);border-bottom:1px solid var(--line);border-radius:0 0 20px 20px;display:flex;align-items:center;padding:0 22px;font-weight:700;font-size:15px;color:#3d3a54;gap:6px}
#head .sub{font-weight:400;color:var(--dim);font-size:12px;margin-left:2px}
#msgs{flex:1;overflow:auto;padding:18px 24px;background:var(--chat-bg,#fdf6ec);transition:background .25s}
.msg{margin-bottom:12px;max-width:72%;position:relative;animation:msgIn .28s cubic-bezier(.18,.7,.3,1)}
.msg .who{font-size:12px;color:var(--dim);margin-bottom:4px}
.msg .who .burn{color:#ff5544;font-size:11px}
/* R70A 剧透文字：默认 blur 遮盖，点击揭示（.on） */
.msg .bub .spoiler{background:#c9c3ba;color:transparent;border-radius:6px;padding:0 3px;cursor:pointer;user-select:none;text-shadow:none}
.msg .bub .spoiler:not(.on){filter:blur(4px)}
.msg .bub .spoiler.on{background:transparent;color:inherit;filter:none}
/* R70E 消息伪装：三风格外观（正文默认遮盖，复用 .spoiler 点击揭示） */
.msg .bub .dishdr{font-family:ui-monospace,Consolas,Menlo,monospace;font-size:12px;opacity:.85;margin-bottom:4px;letter-spacing:.3px}
.msg .bub.dis-code{background:#1f2633;color:#c8d3e0;border-color:#2b3444}
.msg .bub.dis-code .dishdr{color:#8fd3a8;border-bottom:1px solid #3a4658;padding-bottom:3px}
.msg .bub.dis-log{background:#f2f3f5;color:#3d4552;border-color:#dfe3e8;font-family:ui-monospace,Consolas,Menlo,monospace}
.msg .bub.dis-log .dishdr{color:#5b6b7c}
.msg .bub.dis-excel{background:#fff;color:#2c333a;border-color:#d8dee4}
.msg .bub.dis-excel .dishdr{color:#3c4a3f;border-bottom:1px solid #d8dee4;padding-bottom:3px}
/* R70B 编辑历史：who 行的「（已编辑）」标签可点 */
.msg .who .edtag{color:var(--dim);font-size:11px;cursor:default}
.msg .who .edtag[onclick]{cursor:pointer;text-decoration:underline dotted}
.msg .bub{background:var(--bub-in,#f6eee0);border:1px solid #f6ead7;border-radius:18px 18px 18px 8px;padding:10px 14px;word-break:break-word;font-size:14px;line-height:1.55;box-shadow:var(--shadow-sm);color:var(--bub-txt,var(--txt))}
.msg.self{margin-left:auto}
.msg.self .bub{background:var(--bub-self,linear-gradient(135deg,var(--mint),#a5e6c8));color:var(--bub-self-txt,#fff);border-radius:18px 18px 8px 18px;box-shadow:0 4px 14px rgba(111,203,160,.30)}
/* R__ 聊天主题叠层（data-chat 选择器切换气泡/聊天区配色，深浅主题可叠加）
   注：data-chat 切换的浅色气泡需自带深色文字(--bub-txt/--bub-self-txt)，
   否则在深色模式下气泡文字会继承 --txt 的近白而几乎不可见(对比度≈1.2)。 */
:root[data-chat="mint"]{--chat-bg:#eef7ef;--bub-in:#ffffff;--bub-self:linear-gradient(135deg,#4fc38d,#a5e6c8);--bub-txt:#2f4a3c;--bub-self-txt:#0a3d2a}
:root[data-chat="coral"]{--chat-bg:#fff3ed;--bub-in:#ffffff;--bub-self:linear-gradient(135deg,#ff8a5c,#ffb28a);--bub-txt:#6a3d2a;--bub-self-txt:#4a2414}
:root[data-chat="peach"]{--chat-bg:#fff0f2;--bub-in:#ffffff;--bub-self:linear-gradient(135deg,#f7a8b8,#ffd6de);--bub-txt:#6b3140;--bub-self-txt:#4a1a28}
:root[data-chat="ink"]{--chat-bg:#eef1f8;--bub-in:#ffffff;--bub-self:linear-gradient(135deg,#4a6fa5,#bdcbe0);--bub-txt:#2e3a52;--bub-self-txt:#16233c}
/* @全体 广播消息醒目样式（区别于普通私聊/群聊气泡） */
.msg.evb .who .evtag{background:#ffd66e;color:#6b4a00;border-radius:8px;padding:0 6px;font-size:11px;font-weight:700;margin-right:6px}
.msg.evb .bub,.msg.self.evb .bub{background:linear-gradient(135deg,#fff3cd,#ffe2a8);border-color:#ffd66e;color:#5a4300;box-shadow:0 0 0 2px rgba(255,190,0,.30)}
@keyframes msgIn{0%{opacity:0;transform:translateY(8px) scale(.97)}100%{opacity:1;transform:none}}
.msg.self .who{display:none}
.msg .bub .st{font-size:32px;line-height:1}
.msg .bub img{max-width:220px;max-height:220px;border-radius:14px;display:block;cursor:zoom-in;background:#fff}
.msg .bub.file a{color:var(--accent);text-decoration:none;word-break:break-all}
.msg.self .bub.file a{color:#9ec5ff}
.msg .bub.file a:hover{text-decoration:underline}
/* R63（任务5）语音气泡：▶ 图标 + 时长，暖粉手绘风格 */
.msg .bub.voice{display:inline-flex;align-items:center;gap:8px;min-width:120px;max-width:220px}
.msg .bub.voice .vmic{font-size:22px;animation:vmicw 1.6s ease-in-out infinite;transform-origin:50% 70%}
@keyframes vmicw{0%,100%{transform:rotate(-8deg) scale(1)}50%{transform:rotate(8deg) scale(1.06)}}
.msg .bub.voice .vtxt{font-size:14px}
.msg.self .bub.voice .vtxt{color:#fff}
.msg .bub.voice .vdur{font-size:12px;opacity:.78;white-space:nowrap}
/* R60 web 消息多选 */
.msg .mulsel{position:absolute;left:6px;top:14px;font-size:16px;cursor:pointer;color:var(--accent);background:var(--card);border-radius:6px;width:20px;height:20px;line-height:18px;text-align:center;box-shadow:0 1px 4px rgba(0,0,0,.12);opacity:0;transform:scale(.7);transition:opacity .12s,transform .12s}
.msg:hover .mulsel{opacity:1;transform:scale(1)}
.msg.self .mulsel{left:auto;right:6px}
.msg.sel .mulsel{opacity:1;transform:scale(1);content:"☑"}
.msg.sel{outline:2px solid var(--accent);outline-offset:2px;border-radius:12px;background:rgba(255,138,92,.06)}
.msg.sel .mulsel{background:var(--accent);color:#fff;border-radius:6px}
/* R60 批量操作条 */
#selbar{display:none;position:fixed;left:50%;transform:translateX(-50%);top:12px;z-index:60;background:var(--card);border:1px solid var(--line);border-radius:14px 14px 14px 6px;box-shadow:0 6px 22px rgba(91,68,51,.25);padding:8px 12px;align-items:center;gap:8px;font-size:13px}
#selbar #selcnt{color:var(--accent);font-weight:700;white-space:nowrap}
#selbar button{border:1px solid var(--line);background:var(--bg);border-radius:10px 10px 10px 4px;padding:4px 10px;cursor:pointer;white-space:nowrap}
#selbar button:hover{background:var(--accent);color:#fff;border-color:var(--accent)}
#selbar .delbtn:hover{background:#e0413f;border-color:#e0413f}
/* R26A 投票气泡 */
.poll .q{font-weight:600;margin-bottom:6px}
.poll .opt{position:relative;border:1px solid var(--line);border-radius:10px;padding:8px 12px;margin:4px 0;cursor:pointer;overflow:hidden;background:var(--bg);transition:border-color .15s}
.poll .opt:hover{border-color:var(--accent)}
.poll .opt .bar{position:absolute;left:0;top:0;bottom:0;background:rgba(0,122,255,.12);z-index:0}
.poll .opt span{position:relative;z-index:1}
.poll .opt .cnt{float:right;color:var(--dim);font-size:11px}
.poll .opt.mine{border-color:var(--accent)}
.poll .st{font-size:11px;color:var(--dim);margin-top:6px}
/* R26D 链接预览卡片 */
.pv{margin-top:6px;border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:10px;padding:8px 12px;background:var(--card);font-size:12px;word-break:break-all}
.pv .d{color:var(--accent);font-size:11px}
.pv .t{font-weight:600;color:var(--txt)}
.pv .s{color:var(--dim);font-size:11px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* R26C 静默开关 */
#input .sil{margin-left:auto;align-self:center;font-size:12px;color:var(--dim);white-space:nowrap;cursor:pointer;display:flex;align-items:center;gap:3px}
.sys{text-align:center;color:var(--dim);font-size:12px;margin:10px 0}
.nudge{font-style:italic;opacity:.92}
@keyframes moeyu-shake{0%,100%{transform:translate(0,0)}12%{transform:translate(-8px,0)}25%{transform:translate(8px,0)}38%{transform:translate(-6px,3px)}50%{transform:translate(6px,-3px)}62%{transform:translate(-4px,0)}75%{transform:translate(4px,0)}88%{transform:translate(-2px,0)}}
body.shaking{animation:moeyu-shake .6s ease-in-out}
.momdot{display:inline-block;min-width:16px;height:16px;line-height:16px;padding:0 4px;margin-left:6px;border-radius:9px;background:#e5484d;color:#fff;font-size:10px;text-align:center;vertical-align:middle}
/* R55-9 日期分隔线 / 未读分隔线 */
.daysep{text-align:center;color:var(--dim);font-size:11px;margin:14px 0 8px;position:relative}
.daysep::before{content:"";position:absolute;left:0;right:0;top:50%;height:1px;background:var(--line);z-index:0}
.daysep{background:transparent}
.daysep span{background:var(--bg);padding:0 10px;position:relative;z-index:1}
.unsep{text-align:center;color:#1890ff;font-size:11px;margin:10px 0;background:rgba(24,144,255,.06);border-radius:6px;padding:3px 0}
#emoji{padding:8px 14px 10px;border-top:1px solid var(--line);background:var(--card)}
#epacks{white-space:nowrap;overflow-x:auto;padding-bottom:6px;margin-bottom:4px;border-bottom:1px dashed var(--line)}
#epacks .pkt{display:inline-flex;align-items:center;gap:4px;font-size:12px;cursor:pointer;padding:3px 9px;margin-right:6px;border-radius:12px;border:1px solid var(--line);background:var(--side);color:var(--txt);vertical-align:middle;max-width:130px}
#epacks .pkt .lab{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#epacks .pkt:hover{border-color:var(--accent)}
#epacks .pkt.on{background:linear-gradient(135deg,var(--coral),#ffb28a);color:#fff;border-color:transparent}
#epacks .pkt .pkcv{width:16px;height:16px;border-radius:4px;object-fit:cover;flex:0 0 auto}
#epacks .pkt .lk{font-size:11px;opacity:.75}
#epacks .pkadd{font-size:14px;padding:3px 8px}
#egrid{white-space:normal;max-height:150px;overflow-y:auto}
#egrid .trial{font-size:11px;color:var(--dim);margin:4px 0 6px}
#egrid .subbtn{font-size:11px;cursor:pointer;border:1px solid var(--accent);color:var(--accent);background:transparent;border-radius:10px;padding:2px 10px;margin-left:8px}
#eshop .sp{border:1px solid var(--line);border-radius:12px;padding:6px 10px;margin:4px 0;display:flex;align-items:center;gap:8px;font-size:12px}
#eshop .sp .nm{font-weight:700}
#eshop .sp .em{font-size:16px;letter-spacing:1px}
#eshop .sp button{margin-left:auto;cursor:pointer;border:1px solid var(--line);background:var(--side);color:var(--txt);border-radius:10px;padding:2px 10px;font-size:11px}
#eshop .sp button.on{border-color:var(--accent);color:var(--accent)}
#emoji b{font-size:22px;cursor:pointer;padding:0 4px;display:inline-block;transition:transform .1s}
#emoji b:hover{transform:scale(1.2)}
#emoji b.trialoff{opacity:.42;filter:grayscale(1)}
#emoji .favlab{font-size:11px;color:var(--accent);font-weight:700;margin-right:2px;vertical-align:middle}
#emoji .favdiv{display:inline-block;width:2px;height:22px;background:var(--line);vertical-align:middle;margin:0 8px;border-radius:2px}
#emoji hr{display:none}
#emoji b.fav-ged{outline:1px dashed var(--accent);outline-offset:2px;border-radius:6px}
#ctxmenu{position:fixed;z-index:120;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow-lg);padding:4px 0;min-width:132px}
#ctxmenu .mi{padding:6px 14px;font-size:12px;cursor:pointer;color:var(--txt);white-space:nowrap}
#ctxmenu .mi:hover{background:var(--side);color:var(--accent)}
#ctxmenu .hr{height:1px;background:var(--line);margin:4px 6px}
#input{display:flex;gap:10px;padding:14px 20px;background:rgba(255,253,248,.80);backdrop-filter:var(--blur);-webkit-backdrop-filter:var(--blur);border-top:1px solid var(--line);border-radius:20px 20px 0 0;align-items:flex-end;position:relative}  /* autogrow 时工具栏按钮贴底对齐，不拉伸；R67 相对定位供 @浮层锚点 */
/* R67 网页端 @成员选择器浮层：贴输入框正上方 */
#atpick{position:absolute;left:10px;right:10px;bottom:calc(100% - 4px);display:none;
  background:var(--card);border:1px solid var(--line);border-radius:14px;
  box-shadow:var(--shadow-lg);max-height:200px;overflow:auto;z-index:80}
#atpick b{display:block;padding:7px 14px;font-weight:400;font-size:13px;cursor:pointer}
#atpick b.on{background:var(--accent);color:#fff}
#atpick .h{font-size:11px;color:var(--dim);padding:6px 14px 2px}
#input textarea{flex:1;resize:none;border:1.5px solid var(--line);border-radius:16px;padding:10px 14px;height:42px;max-height:160px;overflow-y:auto;font:14px/1.5 inherit;background:var(--bg);transition:border-color .2s,box-shadow .2s}
#input textarea:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 4px rgba(255,138,92,.12),var(--shadow-sm)}
/* 输入工具栏按钮：hover 上浮、按下回落、只读 disabled 降透明（对等桌面按钮反馈） */
#input button{transition:transform .1s,opacity .15s,box-shadow .15s}
#input button:hover:not(:disabled){transform:translateY(-1px);box-shadow:0 5px 16px rgba(255,138,92,.34)}
#input button:active:not(:disabled){transform:translateY(0) scale(.96);box-shadow:0 1px 4px rgba(255,138,92,.2)}
#input button:disabled{opacity:.4;cursor:not-allowed;box-shadow:none}
#status{position:fixed;right:8px;bottom:4px;font-size:11px;color:var(--dim)}
/* R43B1 合并转发折叠卡 / R43B2 图片灯箱 */
.fwd{border:1px solid var(--line);border-radius:10px;background:var(--card);font-size:12px;min-width:180px}
.fwd summary{cursor:pointer;padding:7px 12px;color:var(--accent);font-weight:600;list-style:none}
.fwd summary::-webkit-details-marker{display:none}
.fwd .it{padding:6px 12px;border-top:1px solid var(--line)}
.fwd .it:first-child{border-top:none}
.fwd .n{color:var(--accent);font-size:11px;margin-right:6px}
.fwd .ts{color:var(--dim);font-size:10px}
.fwd .t{white-space:pre-wrap;word-break:break-word;margin-top:2px}
#lb{position:fixed;inset:0;background:rgba(0,0,0,.78);display:none;align-items:center;justify-content:center;z-index:99;cursor:zoom-out}
#lb.on{display:flex}
#lb img{max-width:92vw;max-height:92vh;border-radius:8px;box-shadow:0 8px 40px rgba(0,0,0,.5)}
#lb .lbnav{position:fixed;top:50%;transform:translateY(-50%);font-size:34px;color:#fff;opacity:.5;cursor:pointer;padding:8px 14px;user-select:none;font-weight:400}
#lb .lbnav:hover{opacity:1}
#lb .prev{left:12px}
#lb .next{right:12px}
#lb .lbnum{position:fixed;right:20px;bottom:18px;color:#fff;opacity:.8;font-size:13px;font-style:normal}
/* R69B5 会话图片墙（聚合已加载消息图片，九宫格） */
#alb{position:fixed;inset:0;background:rgba(30,28,40,.55);display:none;align-items:center;justify-content:center;z-index:98}
#alb.on{display:flex}
#alb .card{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:22px 22px 22px 10px;padding:12px;width:min(720px,94vw);max-height:88vh;display:flex;flex-direction:column;gap:8px;box-shadow:var(--shadow-lg)}
#alb .hd{display:flex;align-items:center;gap:8px;font-weight:700;font-size:14px}
#alb .hd span{flex:1}
#alb .grid{overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:8px}
#alb .cell{aspect-ratio:1/1;border-radius:12px;overflow:hidden;background:var(--side);cursor:zoom-in;border:1px solid var(--line)}
#alb .cell img{width:100%;height:100%;object-fit:cover;display:block}
/* R69B6/B7 群待办 / 接龙 / 签到面板 */
#tkpanel{position:fixed;inset:0;background:rgba(30,28,40,.55);display:none;align-items:center;justify-content:center;z-index:98}
#tkpanel.on{display:flex}
#tkpanel .card{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:22px 22px 22px 10px;padding:12px;width:min(560px,94vw);max-height:80vh;display:flex;flex-direction:column;gap:6px;box-shadow:var(--shadow-lg)}
#tkpanel #tkList{overflow:auto;display:flex;flex-direction:column;gap:6px}
/* R49 桌游：面板/按钮/卡片统一走「雾岸」Token（色·圆角·字号·禁用态），与桌面画师同源 */
#gpanel{position:fixed;inset:0;background:rgba(16,30,26,.55);display:flex;align-items:center;justify-content:center;z-index:97}
#gpanel .card{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:var(--r2);padding:16px;width:min(740px,94vw);max-height:90vh;display:flex;flex-direction:column;gap:8px;box-shadow:var(--shadow-lg)}
/* 放大对局：接近全屏，棋盘区吃掉剩余高度（小窗口玩花砖太挤） */
#gpanel .card.full{width:98vw;max-width:98vw;height:96vh;max-height:96vh}
#gpanel .card.full #gmain{max-height:none;flex:1 1 auto}
#gpanel .card.full #glog{max-height:12vh}
/* C · 有同源位图子集时：对局面板卡面叠一层白纱 + 花砖底纹（--azulejo 由 boot IIFE 注入）。 */
body.hasBgArt #gpanel .card{background-image:linear-gradient(rgba(255,255,255,.90),rgba(255,255,255,.90)),var(--azulejo);background-size:auto,256px 256px;background-repeat:no-repeat,repeat;background-position:center,top left}
#ghead{display:flex;align-items:center;gap:8px;font-weight:700;font-size:var(--body-font,14px);color:var(--txt)}
.g-room-title{display:flex;align-items:center;gap:6px;flex:1 1 auto;min-width:0}
.g-room-title>img,.g-room-title>svg{flex:none}
.g-room-label{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#ghead>.gbtn{flex:none;white-space:nowrap}
.g-window-actions{
  --g-window-ink:#29453f;--g-window-paper:#f4f6f1;--g-window-hover:#dfe9e2;--g-window-line:#a1afa4;--g-window-leave:#843d3e;
  display:flex;flex:none;align-items:center;border:1px solid var(--g-window-line);border-radius:8px;
  background:var(--g-window-paper);color:var(--g-window-ink);
}
body[data-game-appearance="anime"] .g-window-actions{
  --g-window-ink:#4c3561;--g-window-paper:#f3eaf6;--g-window-hover:#e6d7ed;--g-window-line:#a78daf;--g-window-leave:#923d50;
}
body[data-game-appearance="anime"] #gpanel.fish-deck-room .g-window-actions{
  --g-window-ink:#402b4d;--g-window-paper:#fff1d4;--g-window-hover:#efdcba;--g-window-line:#89647d;--g-window-leave:#953641;
}
#ghead .g-window-button{
  display:inline-flex;align-items:center;justify-content:center;gap:5px;min-width:44px;min-height:44px;
  padding:0 8px;border:0;border-radius:0;background:transparent;color:inherit;box-shadow:none;
  cursor:pointer;font:700 12px/1 system-ui,sans-serif;
  touch-action:manipulation;
}
#ghead .g-window-button+.g-window-button{border-left:1px solid var(--g-window-line)}
#ghead .g-window-button:first-child{border-radius:7px 0 0 7px}
#ghead .g-window-button:last-child{border-radius:0 7px 7px 0}
#ghead .g-window-button[data-window-action="leave"]{color:var(--g-window-leave)}
#ghead .g-window-button:hover,#ghead .g-window-button:active{background:var(--g-window-hover)}
#ghead .g-window-button:focus-visible{outline:2px solid currentColor;outline-offset:-3px;z-index:1}
.g-window-icon{display:block;width:16px;height:16px;position:relative;box-sizing:border-box;flex:none}
.g-window-icon:before,.g-window-icon:after{position:absolute;box-sizing:border-box}
.g-window-icon.leave{width:18px;height:18px;background:
  linear-gradient(currentColor,currentColor) 100% 50% / 11px 2px no-repeat}
.g-window-icon.leave:before{content:'';inset:0 8px 0 0;border:2px solid currentColor;border-right:0;border-radius:3px 0 0 3px}
.g-window-icon.leave:after{content:'';width:8px;height:8px;right:1px;top:5px;border:solid currentColor;border-width:2px 2px 0 0;transform:rotate(45deg)}
.g-window-icon.expand{
  background:linear-gradient(currentColor,currentColor) left top/6px 1.5px,
    linear-gradient(currentColor,currentColor) left top/1.5px 6px,
    linear-gradient(currentColor,currentColor) right top/6px 1.5px,
    linear-gradient(currentColor,currentColor) right top/1.5px 6px,
    linear-gradient(currentColor,currentColor) left bottom/6px 1.5px,
    linear-gradient(currentColor,currentColor) left bottom/1.5px 6px,
    linear-gradient(currentColor,currentColor) right bottom/6px 1.5px,
    linear-gradient(currentColor,currentColor) right bottom/1.5px 6px;
  background-repeat:no-repeat;
}
.g-window-icon.restore:before{content:'';width:11px;height:11px;right:0;top:0;border:1.5px solid currentColor;border-radius:2px}
.g-window-icon.restore:after{content:'';width:11px;height:11px;left:0;bottom:0;border:1.5px solid currentColor;border-radius:2px;background:var(--g-window-paper)}
.g-window-icon.close:before,.g-window-icon.close:after{content:'';inset:7px 0;background:currentColor;border-radius:1px;transform:rotate(45deg)}
.g-window-icon.close:after{transform:rotate(-45deg)}
@media(max-width:540px){
  #ghead{gap:4px}
  #ghead .g-window-button{flex-direction:column;gap:3px;padding:2px 4px;font-size:11px}
  .g-room-label{white-space:normal;overflow-wrap:anywhere;line-height:1.35}
  #ghead:has(>.gbtn){display:grid;grid-template-columns:minmax(0,1fr) auto;row-gap:8px}
  #ghead>.gbtn{grid-area:2/1/3/-1;min-height:44px;font-size:14px}
}
#ghead>.gbtn{min-height:44px}
#gpanel.spy-room #ghead>.gbtn:disabled{cursor:default;filter:grayscale(1);opacity:.62}
#gpanel .card #glog:empty{display:none}
#gpanel .card #glog:has(>.glogl:only-child),#gpanel .card:has(.g-match-actions) #glog{height:auto;max-height:10dvh}
#gmain .g-match-actions{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:6px;margin:8px 0 0}
#gmain .g-match-actions button{
  display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid #8da79d;background:#edf6ef;
  color:#164637;box-shadow:none;border-radius:9px;min-width:76px;min-height:44px;padding:4px 10px;
  font:650 13px/1.25 system-ui,sans-serif;touch-action:manipulation}
body[data-game-appearance=anime] #gmain .g-match-actions button{background:#f1ecfb;border-color:#b3a1cc;color:#472c63}
#gpanel #gmain .g-match-actions .g-resign{border-color:#d8bdb0;background:#fff7ee;color:#813829}
.g-match-actions .g-resign:before{content:"";width:14px;height:16px;background:currentColor;
  clip-path:polygon(0 0,45% 0,61% 15%,100% 15%,100% 65%,54% 65%,38% 50%,15% 50%,15% 100%,0 100%)}
#gmain .g-match-actions button:enabled:is(:focus-visible,:hover){outline:2px solid currentColor;outline-offset:-3px}
/* Negotiation and window controls must stay under the pointer as the room updates. */
#ghead .g-window-button:hover,#gmain .g-match-actions button:hover{transform:none;opacity:1}
#ghead .g-window-button:active,#gmain .g-match-actions button:enabled:active{transform:none;filter:brightness(.91)}
#gpanel .card:has(.g-wait) .gmk-rail:has(button[aria-expanded="false"]):has(+ #glog:empty){display:none}
/* Room ticket uses only the public seat list, in the same order as the lobby. */
.g-wait{--felt:#164e45;--paper:#fffaf0;--ink:#223932;--gold:#f9d998;
  display:grid;gap:16px;padding:22px clamp(14px,4vw,28px);border-radius:12px;color:#fff;
  background:radial-gradient(ellipse at top,#317765,transparent 90%),var(--felt);
  box-shadow:inset 0 0 0 4px var(--felt),inset 0 0 0 5px #ecce836b}
.g-wait .g-ticket-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.g-wait .g-ticket-top b{font-size:17px;color:var(--gold);line-height:1.3}
.g-wait .g-ticket-top small{font:600 13px/1.4 system-ui;margin-left:auto}
.g-wait .g-seats{display:flex;flex-wrap:wrap;gap:8px;margin:0;padding:0;list-style:none}
.g-wait .g-place{box-sizing:border-box;flex:1 1 126px;min-width:0;display:flex;align-items:center;gap:8px;
  padding:10px;background:var(--paper);color:var(--ink);border-radius:8px;box-shadow:0 3px 0 #0003}
.g-wait .g-place i{display:grid;place-items:center;border:2px dashed #ffe09e;border-radius:50%;
  width:28px;height:28px;flex:none;background:#844936;color:#fff;font:bold 14px/1 Georgia;box-shadow:0 0 0 1px #844936}
.g-wait .g-place span{font-size:14px;font-weight:700;overflow-wrap:anywhere}
.g-wait .g-place small{display:block;font-size:12px;font-weight:500;color:#715339}
.g-wait .g-place.empty{box-shadow:none;background:#0001;border:1px dashed #ffffff90;color:#fff}
.g-wait .g-place.empty i{border:1px dashed #ffffff90;box-shadow:none;background:none;font:20px/1 system-ui}
.g-wait .g-invite{border-top:1px solid #ffffff45;padding-top:11px;font-size:13px;line-height:1.6;color:#fff}
[data-game-appearance=anime] .g-wait{--felt:#30204f;--gold:#ffdf87;--paper:#fff3df;--ink:#342155;
  border-radius:4px;background:radial-gradient(#ffffff24 1px,transparent 1.2px) 0 0/8px 8px,
  linear-gradient(120deg,#2c2257,#644084 74%,#844786);box-shadow:inset 0 0 0 3px #2e1942,inset 0 0 0 5px #e2b5ed}
[data-game-appearance=anime] .g-wait .g-ticket-top b{font-style:italic;text-shadow:2px 2px #331e4b}
[data-game-appearance=anime] .g-wait .g-place:not(.empty){border-radius:3px 15px 3px 3px;
  background:linear-gradient(124deg,#ffc0cb 0 12px,transparent 12px),var(--paper);
  box-shadow:inset 0 0 0 2px #291936,3px 3px #ff99b9}
[data-game-appearance=anime] .g-wait .g-place:not(.empty) i{border:none;border-radius:0;background:#59318e;
  width:34px;height:34px;clip-path:polygon(50% 0,64% 14%,87% 10%,88% 35%,100% 50%,88% 65%,87% 90%,64% 86%,50% 100%,36% 86%,13% 90%,12% 65%,0 50%,12% 35%,13% 10%,36% 14%)}
@media(max-width:360px){.g-wait .g-place{flex-basis:105px}}
#gmain{overflow:auto;max-height:50vh}
/* Lobby has its own scrolling shelf. The style switch and open rooms stay in reach. */
#globby{
  --gl-ink:#203a36;--gl-sub:#526a65;--gl-line:#d7e3df;--gl-paper:#f5f8f5;--gl-card:#fff;
  --gl-key:#176557;--gl-wash:#e4f1eb;--gl-on:#fff;--gl-gap:12px;
  position:fixed;inset:0;z-index:98;display:grid;place-items:center;
  background:rgba(19,38,38,.47);color:var(--gl-ink)
}
[data-game-appearance="anime"] #globby{
  --gl-ink:#302648;--gl-sub:#645971;--gl-line:#e1d9ea;--gl-paper:#f8f5fa;
  --gl-key:#704293;--gl-wash:#efe5f6
}
:root:is([data-theme="dark"],[data-theme="flat-dark"]) #globby{
  --gl-ink:#f0f6f2;--gl-sub:#bdccc7;--gl-line:#405954;--gl-paper:#152725;--gl-card:#203632;
  --gl-key:#95e0c5;--gl-on:#17322e;--gl-wash:#304b44
}
:root:is([data-theme="dark"],[data-theme="flat-dark"]) [data-game-appearance="anime"] #globby{
  --gl-ink:#faf5ff;--gl-sub:#d6c9df;--gl-line:#514363;--gl-paper:#211b30;--gl-card:#2e263e;
  --gl-key:#dcb6ff;--gl-on:#2f1645;--gl-wash:#433655
}
#globby .gl-shell{
  width:min(956px,96vw);height:min(850px,92vh);height:min(850px,92dvh);border-radius:22px;
  background:var(--gl-paper);box-shadow:0 18px 68px #071d2340;display:flex;flex-direction:column;
  overflow:hidden;box-sizing:border-box;border:1px solid var(--gl-line)
}
#globby .gl-header,#globby .gl-title,#globby .game-appearance,#globby .gl-summary,#globby .gl-caption{
  display:flex;gap:8px;align-items:center
}
#globby .gl-header{padding:14px 18px;background:var(--gl-card);border-bottom:1px solid var(--gl-line);gap:14px}
#globby .gl-title{font-weight:800;font-size:20px;letter-spacing:.03em;margin:0 auto 0 0}
#globby .gl-title svg{color:var(--gl-key)}
#globby .gl-header .gl-memory{font-size:12px;color:var(--gl-sub)}
#globby button,#globby input,#globby select{
  border-radius:9px;border:1px solid var(--gl-line);box-shadow:none;background:var(--gl-card);color:var(--gl-ink);
  padding:6px 10px;min-height:38px;font-size:13px;margin:0;min-width:0;box-sizing:border-box
}
#globby button{white-space:nowrap;font-weight:650}
#globby button:hover{opacity:1;transform:none;border-color:var(--gl-key);background:var(--gl-wash)}
#globby button:active{transform:translateY(1px)}
#globby :is(button,input,select):focus-visible{outline:2px solid var(--gl-key);outline-offset:2px}
#globby .gl-close{display:grid;place-items:center;width:38px;border-color:transparent;padding:0}
#globby .gl-close:hover{border-color:var(--gl-line)}
#globby .game-appearance{background:var(--gl-paper);border:1px solid var(--gl-line);padding:3px;border-radius:12px;gap:3px}
#globby .game-appearance button{background:transparent;border:0;min-height:34px;padding:5px 12px}
#globby .game-appearance button:hover{background:var(--gl-wash)}
#globby .game-appearance button[aria-pressed="true"],#globby #glRooms button,#globby button.go:hover{
  color:var(--gl-on);background:var(--gl-key)
}
#globby .game-appearance button[aria-pressed="true"]:before{
  content:"";display:inline-block;width:8px;height:4px;border-left:2px solid;border-bottom:2px solid;
  transform:translateY(-3px) rotate(-45deg);margin-right:7px
}
#globby .gl-filters{display:grid;grid-template-columns:minmax(0,1fr) 114px auto;gap:8px;padding:14px 18px 0}
#globby .gl-filters label{display:flex;align-items:center;position:relative;color:var(--gl-sub)}
#globby .gl-filters label>span,#globby .gl-filters svg{position:absolute;left:10px;font-size:13px;pointer-events:none}
#globby .gl-filters input{width:100%;padding-left:36px;font-size:14px}
#globby #glPlayers{padding-left:44px;padding-right:4px}
#globby input::placeholder{color:var(--gl-sub);opacity:1}
#globby .gl-summary{padding:10px 18px;font-size:13px;color:var(--gl-sub);justify-content:space-between}
#globby #glCount{font-weight:700;color:var(--gl-ink)}
#globby #glRooms{max-height:138px;overflow:auto;margin:0 18px 12px;flex:none;border-radius:12px;
  background:var(--gl-card);border:1px solid var(--gl-line)}
#globby #glRooms:empty{display:none}
#globby #glRooms>div{display:flex;align-items:center;gap:10px;font-size:13px;padding:6px 10px}
#globby #glRooms>div+div{border-top:1px solid var(--gl-line)}
#globby .gl-room-name{display:flex;align-items:center;gap:6px;min-width:0;overflow-wrap:anywhere}
#globby .gl-room-name svg{color:var(--gl-key);flex:none}
#globby .gl-room-id,#globby .gl-room-status{font-size:12px;color:var(--gl-sub);font-variant-numeric:tabular-nums}
#globby #glRooms button{margin-left:auto;min-width:68px}
#globby #glRooms button:hover{box-shadow:0 0 0 2px var(--gl-card),0 0 0 4px var(--gl-key)}
#globby #glGames{overflow:auto;padding:2px 18px 18px;overscroll-behavior:contain;scrollbar-color:var(--gl-line) transparent}
#globby .gl-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));gap:var(--gl-gap)}
#globby .gcard{
  border-color:var(--gl-line);background:var(--gl-card);border-radius:14px;padding:10px;
  gap:6px;box-shadow:0 2px 3px #13252105
}
#globby .gcard:hover{transform:none;box-shadow:0 3px 10px #1325210d}
#globby .gallery-cover{margin:-10px -10px 2px;border-radius:0;aspect-ratio:2/1;background:var(--gl-wash)}
#globby [data-game="kaituo"] img[data-gallery-cover]{object-position:center 8%}
#globby [data-game="spy"] img[data-gallery-cover]{object-position:center 32%}
#globby [data-game="liar"] img[data-gallery-cover]{object-position:center 22%}
#globby [data-game="blackjack"] img[data-gallery-cover],#globby [data-game="blokus"] img[data-gallery-cover]{object-position:center top}
/* Use the top pair of artisans and the bottom-right pilot in the two 2 × 2 sheets. */
#globby [data-game="ludo"] img[data-gallery-cover]{object-position:center 62%;transform:scale(2.02);transform-origin:bottom right}
#globby [data-game="uno"] img[data-gallery-cover]{object-position:left center}
#globby .gallery-fallback{width:100%;height:100%;display:block}
#globby .gallery-fallback[hidden]{display:none}
#globby .gl-caption{justify-content:space-between;line-height:1.35;flex-wrap:wrap;gap:2px 4px}
#globby .gl-caption b{font-size:15px;color:var(--gl-ink)}
#globby .gl-caption span{font-size:12px;color:var(--gl-sub);white-space:nowrap}
#globby .gl-desc,#globby .gl-empty{color:var(--gl-sub);font-size:12px;line-height:1.5}
#globby .gl-empty{padding:24px 0;text-align:center;font-size:14px}
#globby button.go{background:var(--gl-wash);border-color:transparent;color:var(--gl-key);margin-top:auto}
#globby button.go:before{content:"";display:inline-block;width:12px;height:12px;vertical-align:-1px;margin-right:6px;
  background:linear-gradient(currentColor,currentColor) center/100% 2px no-repeat,linear-gradient(currentColor,currentColor) center/2px 100% no-repeat}
@media(max-width:740px){
  #globby{--gl-gap:9px}
  #globby .gl-header .gl-memory{display:none}
  #globby .gl-header{gap:8px;padding:10px 12px}
  #globby .gl-filters{padding:10px 12px 0;grid-template-columns:minmax(0,1fr) 92px auto;gap:6px}
  #globby .gl-summary{padding:8px 12px}
  #globby #glGames{padding:2px 12px 12px}
  #globby #glRooms{margin:0 12px 10px;max-height:125px}
  #globby .gl-grid{grid-template-columns:repeat(auto-fill,minmax(144px,1fr))}
}
@media(max-width:520px){
  #globby .gl-shell{height:96vh;height:96dvh;border-radius:16px}
  #globby .gl-header{display:grid;grid-template-columns:1fr auto}
  #globby .gl-title{font-size:18px}
  #globby .game-appearance{grid-column:1 / -1;grid-row:2}
  #globby .game-appearance button{flex:1;min-height:38px;font-size:14px}
  #globby .gl-filters input{min-height:42px;font-size:16px}
  #globby .gl-filters input::placeholder{font-size:13px}
  #globby #glRooms>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 6px;padding:7px 10px}
  #globby #glRooms button{grid-column:2;grid-row:1 / 3;min-height:42px}
  #globby .gl-room-status{padding-left:24px}
  #globby .gl-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  #globby .gcard{padding:9px;gap:5px}
  #globby .gallery-cover{margin:-9px -9px 2px}
  #globby .gl-caption b{font-size:14px}
  #globby button.go{min-height:40px}
}
@media(max-width:375px){
  #globby .gl-filters{grid-template-columns:minmax(0,1fr) 81px auto}
  #globby #glClear{padding-inline:6px;font-size:12px}
  #globby .gl-filters label>span{left:6px}
  #globby #glPlayers{padding-left:36px}
  #globby .gl-filters svg{display:none}
  #globby #glQuery{padding-left:7px}
  #globby .gl-caption span{font-size:11px}
}
@media(max-height:560px){
  #globby .gl-shell{display:block;overflow:auto}
  #globby #glRooms,#globby #glGames{overflow:visible;max-height:none}
}

/*@@LIAR_CSS@@*/
/*@@SPY_WEB_CSS@@*/
/* Splendor needs more room than the default half-height game pane. */
#gpanel.fish-deck-room #gmain{max-height:calc(96dvh - 112px);min-height:0}
#gpanel.fish-deck-room .card.full #gmain{max-height:none}
@media(max-width:540px){
  #gpanel.fish-deck-room .card{padding:9px;box-sizing:border-box}
}
/* Railway map and its controls share the available height, including phones. */
#gmain:has(.tl-map){max-height:calc(90vh - 180px)}
#gpriv{background:var(--side);border:1px dashed var(--line);border-radius:var(--r1);padding:8px 12px;font-size:var(--secondary-font,12px);color:var(--txt)}
#glog{background:var(--side);border:1px solid var(--line);border-radius:var(--r1);padding:7px 12px;font-size:var(--secondary-font,12px);max-height:15vh;overflow:auto;color:var(--dim)}
.gbtn{cursor:pointer;border:1px solid var(--line);background:var(--side);color:var(--txt);border-radius:var(--r1);padding:5px 14px;font-size:var(--secondary-font,12px);font-weight:600;transition:background .15s,border-color .15s}
.gbtn:hover{background:var(--accent);color:var(--on-accent,#fff);border-color:var(--accent)}
.gbtn:disabled{background:var(--ux-disabled-background,var(--side));color:var(--ux-disabled-text,var(--dim));cursor:default;box-shadow:none;opacity:1}
.gbtn.go{background:var(--accent);color:var(--on-accent,#fff);border-color:var(--accent)}
.gbtn.go:hover{background:var(--ux-accent-hover,var(--accent))}
.gcard{border:1px solid var(--line);border-radius:var(--r2);padding:12px;font-size:var(--secondary-font,12px);display:flex;flex-direction:column;gap:4px;overflow:hidden;background:var(--card);box-shadow:var(--shadow-sm);transition:transform .15s,box-shadow .15s}
.gcard:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.gcard b{font-size:var(--body-font,14px)}
.gcard .go{margin-top:auto}
.rps-table{box-sizing:border-box;padding:12px 10px 8px;border-radius:12px;background:#fff8ec;color:#322e46;text-align:center}
.rps-table header,.rps-table h4{font-weight:700}.rps-table p,.rps-table h4{margin:5px 0 9px}
.rps-cards{display:flex;align-items:stretch;justify-content:center;gap:clamp(4px,1.5vw,12px)}
.rps-card{flex:0 1 102px;min-width:0;overflow:hidden;border:2px solid var(--hand-color);border-radius:9px;padding:0;background:#fffcf6;color:#302d43;cursor:pointer}
.rps-face{display:block;aspect-ratio:1/2;background-image:url("/game-art/rps-hands.webp");background-size:300% 100%;background-repeat:no-repeat}
.rps-card strong{display:block;padding:6px 0;font-size:14px}.rps-card:disabled{cursor:default}.rps-card:focus-visible,.rps-card:enabled:hover{outline:3px solid var(--hand-color);outline-offset:1px}
.gallery-cover{aspect-ratio:2/1;border-radius:16px 16px 16px 7px;margin:-12px -12px 8px;position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center}
.gallery-cover img[data-gallery-cover]{width:100%;height:100%;object-fit:cover;object-position:center;display:block}
.gallery-cover img[hidden]{display:none}
@@HALMA_CSS@@
#gmain:has(.ttt-table){max-height:calc(90dvh - 106px)}
#gmain:has(.ttt-table)~#glog{display:none}
#gmain[inert] .ttt-table + .gsec{display:none!important}
.ttt-table{padding:14px;background:repeating-linear-gradient(95deg,#ffffff09 0 2px,transparent 2px 6px),linear-gradient(125deg,#e1bf93,#f5dfbd 45%,#d3a672);color:#463320;border-radius:18px;box-shadow:inset 0 0 0 3px #bf9067,inset 0 0 0 6px #ffe8c9}
.ttt-turn{display:flex;align-items:center;justify-content:center;gap:7px;font-weight:700;font-size:16px;margin-bottom:10px;overflow-wrap:anywhere}
.ttt-turn svg{width:32px;flex:none}
.ttt-grid{position:relative;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));width:min(100%,48dvh,418px);margin:auto;aspect-ratio:1;background:#82593c;border-radius:16px;box-shadow:0 0 0 3px #82593c,0 5px 0 2px #f8e0b7}
#gmain .ttt-cell{position:relative;margin:3px;padding:0;display:grid;place-items:center;background:linear-gradient(155deg,#efdbb8,#fff3d7);border-radius:12px;box-shadow:inset 2px 3px 5px #76503063;opacity:1;transform:none}
#gmain .ttt-cell:disabled{cursor:default}
.ttt-cell svg{position:absolute;width:90%;height:90%;filter:drop-shadow(0 3px 1px #491d163d)}
.ttt-cell:empty:enabled:after{content:"";width:9px;height:9px;border-radius:50%;background:#967448}
#gmain .ttt-cell:enabled:hover,#gmain .ttt-cell:focus-visible{outline:4px solid #007369;outline-offset:-4px}
#gmain .ttt-cell.won{background:#ffdd81;box-shadow:inset 0 0 0 4px #ffb036}
.ttt-line{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;filter:drop-shadow(0 1px 2px #572f1c)}
[data-game-appearance=anime] .ttt-table{background:radial-gradient(#ffecbbcb 1px,transparent 1.5px) 0 0/38px 43px,radial-gradient(#ffffff89 .8px,transparent 1.5px) 6px 8px/23px 28px,linear-gradient(155deg,#26204b,#6b488d 65%,#e16e99);color:white;box-shadow:inset 0 0 0 3px #493373,inset 0 0 0 5px #ffdba6}
[data-game-appearance=anime] .ttt-grid{background:linear-gradient(45deg,#ef8eac,#ffeba1,#ed9fbd);box-shadow:0 0 0 3px #ffddb7,0 6px 0 2px #38194f}
[data-game-appearance=anime] #gmain .ttt-cell{border-radius:17%;background:radial-gradient(#674996,#332258);box-shadow:inset 0 0 0 2px #97649c}
[data-game-appearance=anime] #gmain .ttt-cell:enabled:after{content:"✧";background:none;width:auto;height:auto;color:#d3bbee;font-size:24px}
[data-game-appearance=anime] #gmain .ttt-cell:enabled:hover,[data-game-appearance=anime] #gmain .ttt-cell:focus-visible{outline-color:#fff6a8}
[data-game-appearance=anime] #gmain .ttt-cell.won{background:radial-gradient(#8f3e85,#c04d85);box-shadow:inset 0 0 0 4px #fff3a2}
@@CHECKERS_CSS@@
.gcell{width:36px;height:36px;border:1.5px solid var(--line);display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:17px;border-radius:var(--r1);background:var(--card);transition:transform .1s,box-shadow .1s}
.gcell:hover{transform:scale(1.06);box-shadow:var(--shadow-sm)}
.gmap{display:grid;gap:3px;font-size:10px}
.gmap>div{border:1px solid var(--line);border-radius:var(--r1);padding:2px;min-height:26px;text-align:center;background:var(--card)}
.glogl{padding:1px 0;border-bottom:1px dashed var(--line)}
/*@@CARDS_UNO_CSS@@*/
/*@@CARDS_BLACKJACK_CSS@@*/
/*@@CARDS_MATCHPAIRS_CSS@@*/
.unocard{display:inline-block;border:1.5px solid var(--line);border-radius:var(--r1);padding:3px 9px;margin:2px;cursor:pointer;background:var(--card);color:var(--txt);font-size:var(--secondary-font,12px);font-weight:600;box-shadow:var(--shadow-sm)}
.unocard.dis{background:var(--ux-disabled-background,var(--side));color:var(--ux-disabled-text,var(--dim));cursor:default;box-shadow:none;opacity:1}
.gsec{font-weight:700;margin:8px 0 3px;font-size:var(--secondary-font,12px);color:var(--dim)}
/* R__D6 web 统一卡面/棋子图形：扑克·UNO·数字·角色·彩色棋子；与桌面画师同源「雾岸」圆角/描边 */
.vcard{position:relative;display:inline-flex;flex-direction:column;align-items:center;justify-content:center;width:38px;height:52px;border-radius:var(--r1);background:var(--card);border:1.5px solid var(--line);box-shadow:var(--shadow-sm);margin:2px;vertical-align:middle;overflow:hidden;font-weight:800;line-height:1;color:var(--txt);text-align:center;user-select:none}
.vcard .cor{position:absolute;top:2px;left:4px;font-size:10px;font-weight:800}
.vcard .sym{font-size:18px}
.vcard .sub{position:absolute;bottom:2px;font-size:8px;font-weight:600;color:var(--dim)}
.vcard.red{color:#c2362c}
.vcard.blk{color:#39424a}
.vcard.sm{width:28px;height:40px;margin:1px}
.vcard.sm .sym{font-size:14px}
.vcard.sm .cor{font-size:8px;top:1px;left:3px}
.vcard.wide{width:auto;min-width:54px;height:auto;padding:6px 10px;flex-direction:row;gap:5px;font-size:15px}
.vcard.dimmed{opacity:.45}
.vcard.click{cursor:pointer;transition:transform .1s,box-shadow .1s,border-color .15s}
.vcard.click:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg);border-color:var(--accent)}
.vcard.back{background:repeating-linear-gradient(45deg,var(--accent) 0 5px,var(--ux-accent-pressed,var(--accent)) 5px 10px);border-color:var(--ux-navigation,var(--accent))}
.vcard.back .sym{color:var(--on-accent,#fff);font-size:15px}
.vcard.uno{border-color:transparent;color:#fff}
.vcard.uno.c0{background:#d8514a}
.vcard.uno.c1{background:#e0a83a}
.vcard.uno.c2{background:#3f9d5c}
.vcard.uno.c3{background:#4a7de0}
.vcard.uno.cw{background:linear-gradient(135deg,#d8514a 0 25%,#e0a83a 25% 50%,#3f9d5c 50% 75%,#4a7de0 75% 100%)}
.vcard.uno .sym{font-size:15px;text-shadow:0 1px 2px rgba(0,0,0,.28)}
.vcard.role{border-color:var(--accent);background:var(--ux-selected-background,var(--side))}
.vcard.role .sym{color:var(--accent)}
.vtile{display:inline-flex;align-items:center;justify-content:center;min-width:24px;height:30px;padding:0 4px;border-radius:var(--r1);background:var(--card);border:1.5px solid var(--line);box-shadow:var(--shadow-sm);margin:1px;font-weight:800;font-size:13px;color:var(--txt)}
.vtile.r{background:#d8514a;color:#fff;border-color:#b93f39}
.vtile.b{background:#4a7de0;color:#fff;border-color:#3a63b8}
.vtile.y{background:#e0a83a;color:#fff;border-color:#bd8624}
.vtile.k{background:#39424a;color:#fff;border-color:#28303a}
.vtile.w{background:#f5f2e8;color:#7a6a3a;border-color:#d9cfae}
/* Apple 风格滚动条 */
::-webkit-scrollbar{width:8px;height:8px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:rgba(0,0,0,.14);border-radius:99px;border:2px solid transparent;background-clip:content-box}
::-webkit-scrollbar-thumb:hover{background:rgba(0,0,0,.26);background-clip:content-box;border:2px solid transparent}
/* R__ web 「回到最新」浮动按钮（对等桌面 R31A 吸底跳底键） */
#jumpBottom{position:fixed;right:26px;bottom:104px;display:none;align-items:center;justify-content:center;z-index:55;width:40px;height:40px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--accent);font-size:16px;box-shadow:var(--shadow-lg);cursor:pointer;transition:transform .12s,background .15s}
#jumpBottom:hover{transform:translateY(-2px);background:var(--accent);color:#fff;border-color:var(--accent)}
#jumpBottom:active{transform:translateY(0) scale(.92)}
/* R67 手机端适配：窄屏会话列表转抽屉 */
#btnSide{display:none}
#scrim{display:none}
@media (max-width:640px){
  #side{position:fixed;left:0;top:0;bottom:0;width:min(280px,86vw);
        transform:translateX(-105%);transition:transform .22s ease;z-index:90;
        box-shadow:var(--shadow-lg);background:var(--card);border-right:none}
  #side.open{transform:translateX(0)}
  #scrim{position:fixed;inset:0;background:rgba(0,0,0,.35);z-index:89}
  #scrim.on{display:block}
  #btnSide{display:block;margin-right:6px;font-size:18px;cursor:pointer;color:var(--dim)}
  #head{padding:0 10px;height:52px;font-size:14px;border-radius:0}
  #head .sub,#selThemeFamily,#selChatTheme{display:none}
  #msgs{padding:10px 12px}
  .msg{max-width:92%}
  #input{padding:10px;gap:6px;border-radius:0}
  #login{margin:6vh auto;width:92vw;padding:20px 16px}
}
#chat #input{flex-wrap:wrap;gap:8px}
#chat #input textarea{flex:1 0 100%;min-width:0;width:100%;font-family:inherit}
#chat #input button{padding:7px 12px}
#chat #input #btnSend{margin-left:auto}
#chat #input .sil{margin-left:0}

/* Keep primary reading/composing space usable; secondary tools remain named and reachable. */
#chat #head{overflow:visible;position:relative;z-index:60}
#chat #input{z-index:50}
#headTitle{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.head-tools,.compose-tools{position:relative;flex-shrink:0;font-size:12px;font-weight:400}
.head-tools summary,.compose-tools summary{cursor:pointer;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--txt);white-space:nowrap}
.head-tools summary:focus-visible,.compose-tools summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.toolmenu{position:absolute;right:0;z-index:80;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;width:300px;max-width:calc(100vw - 20px);padding:12px;background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow-lg)}
.head-tools .toolmenu{top:calc(100% + 8px)}
.compose-tools .toolmenu{bottom:calc(100% + 8px);right:auto;left:-86px}
.toolmenu>.add{cursor:pointer;display:flex;align-items:center;gap:4px;min-width:0;margin:0;padding:5px;font-size:14px;float:none}
.toolmenu>.add::after{content:attr(title);font-size:11px;font-weight:400;line-height:1.4}
.toolmenu select{max-width:100%}
#chat .toolmenu .sil{margin-left:0}
.toolmenu button{min-width:0}
@media(max-width:640px){
  .compose-tools{position:static}
  .compose-tools .toolmenu{left:10px;right:10px;width:auto;max-width:none;bottom:calc(100% + 8px)}
}
@@UX_CHAT_CSS@@
@@UX_GAME_CSS@@
@@DISC_CSS@@
@@CONNECT4_CSS@@
@@GOMOKU_CSS@@
@@CARD_TABLE_CSS@@
@@DAVINCI_CSS@@
@@RAIL_CSS@@
@@NIMMT_CSS@@
@@KAITUO_CSS@@
@@ARCADE_ORCHARD_CSS@@
@@ARCADE_YACHT_CSS@@
@@OTHELLO_CSS@@
@@ARCADE_ATELIER_CSS@@
@@ARCADE_MATH_CSS@@
@@ARCADE_NUMBER_CSS@@
@@MANOR_CSS@@
</style>
</head>
<body>
<div id="login">
  <div class="mascot"><img src="@@MASCOT@@" alt=""></div>
  <img class="hbanner" src="@@HERO@@" alt="摸鱼助手">
  <h1>局域网摸鱼助手</h1>
  <input id="nick" placeholder="昵称" maxlength="20" autocomplete="off">
  <input id="pwd" placeholder="密码（选填：昵称已设密码必填；首次填入即绑定）" type="password" autocomplete="off">
  <input id="npwd" placeholder="昵称密码（选填：已设密码必填；首次填入即绑定）" type="password" autocomplete="off" style="display:none">
  <button id="btnLogin" style="width:100%">进入</button>
</div>
<div id="main">
  <nav id="uxRail" aria-label="主要功能">
    <div class="brand">m.</div>
    <button class="on" data-ux-nav="chat" aria-current="page" title="消息" onclick="selectChannel({type:'public'})">@@UX_ICON_chat@@<span>消息</span></button>
    <button data-ux-nav="game" title="游戏大厅" onclick="gameLobby()">@@UX_ICON_game@@<span>桌游</span></button>
    <button data-ux-nav="moments" title="朋友圈动态" onclick="openMoments()">@@UX_ICON_moments@@<span>动态</span></button>
  </nav>
  <div id="side">
    <h2>⭐ 星标<span class="add" title="展开/收起星标会话" onclick="toggleStarPanel()">⌄</span></h2>
    <div id="starsec" style="display:none"></div>
    <h2>⏳ 稍后处理<span class="add" title="展开/收起待处理清单" onclick="toggleMarkPanel()">⌄</span></h2>
    <div id="marksec" style="display:none"></div>
    <h2>频道</h2>
    <div class="item on" data-ch="public" role="button" tabindex="0" onclick="selectChannel({type:'public'})" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();this.click()}"><span class="dot"></span>公共聊天</div>
    <div class="item" data-ch="saved" onclick="openSaved()" title="发给自己：收藏夹 / 我的笔记"><span class="dot svdot"></span>📌 收藏夹（我的笔记）</div>
    <div class="item" onclick="openFavMsgs()" title="⭐消息收藏（本地）：跨会话聚合浏览"><span class="dot svdot"></span>⭐ 我的收藏</div>
    <h2>群聊<span class="add" title="创建群" onclick="createGroup()">＋</span><span class="add" title="凭邀请码加入" onclick="joinByInvite()">✉</span></h2>
    <div id="groups"></div>
    <h2>最近私聊</h2>
    <div id="convos"></div>
    <h2>在线成员（点击私聊）</h2>
    <div id="roster"></div>
    <h2>机器人</h2>
    <div id="bots"></div>
    <h2><button type="button" class="g-open-lobby" title="游戏大厅" onclick="gameLobby()">@@UX_ICON_game@@ 桌游大厅</button></h2>
    <div id="games"></div>
    <h2>朋友圈<span id="momDot" class="momdot" style="display:none"></span></h2>
    <div class="item" onclick="openMoments()"><span class="dot"></span>看看大家的动态</div>
  </div>
  <div id="chat">
    <div id="head"><span id="btnSide" title="会话列表" onclick="toggleSide()">☰</span><span id="headTitle">公共聊天</span><span class="sub" id="headSub"></span><details class="head-tools"><summary>更多</summary><div class="toolmenu"><span id="btnBlock" class="add" style="display:none" title="屏蔽/解除屏蔽"></span><span id="btnAdmin" class="add" style="display:none" title="管理员面板" onclick="adminPanel()">🧹</span><span id="btnExport" class="add" title="导出本会话记录（txt）" onclick="exportChat()">⬇</span><span class="add" title="图片墙（聚合本会话已加载图片）" onclick="openAlbum()">🖼</span><span class="add" title="我的资料" onclick="profilePanel()">👤</span><span class="add" title="退出登录" onclick="logout()">⏻</span><span class="add" title="昵称密码" onclick="pwdPanel()">🔑</span><span class="add" title="新消息提示音（关闭/轻柔/默认/叮咚）" onclick="soundPanel()">🔊</span><span class="add" title="勿扰时段（抑制通知/提示音）" onclick="dndPanel()">🔕</span><span class="add" title="关键词提醒（命中关键词始终系统通知）" onclick="kwPanel()">🔔</span><span class="add" title="敏感词打码（仅本机显示，点击揭示）" onclick="guardPanel()">🕶️</span><span class="add" title="摸鱼排行榜（只读，按游戏累计积分）" onclick="fishBoardPanel()">🏆</span><span class="add" title="主题风格（暖粉手绘/冷灰极简）"><select id="selThemeFamily" onchange="setThemeFamily(this.value)" style="height:24px;font-size:12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--txt)"><option value="mist">雾岸</option><option value="retro">暖粉</option><option value="flat">冷灰</option></select></span><span id="btnTheme" class="add" title="深浅色主题切换" onclick="toggleTheme()">🌙</span><select id="selChatTheme" class="add" title="聊天主题（气泡配色）" onchange="setChatTheme(this.value)" style="height:24px;font-size:12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--txt)"><option value="">跟随皮肤</option><option value="mint">薄荷</option><option value="coral">珊瑚</option><option value="peach">暖粉</option><option value="ink">墨蓝</option></select></div></details></div>
    <div id="sbar" style="display:none">
      <input id="sinput" placeholder="搜索本会话消息（Ctrl+F，Enter 下一个）" autocomplete="off">
      <span id="scount"></span>
      <button onclick="searchClose()" title="关闭搜索">✕</button>
    </div>
    <div id="msgs"></div>
    <div id="emoji"></div>
    <div id="rbar">↩ <span id="rprev"></span><b onclick="cancelBar()" title="取消引用/编辑">✕</b></div>
    <div id="input">
      <textarea id="text" placeholder="输入消息，Enter 发送，:smile: 表情"></textarea>
      <button id="btnImg" title="发送图片">@@UX_ICON_image@@图片</button>
      <button id="btnFile" title="发送文件">@@UX_ICON_attach@@附件</button>
      <details class="compose-tools"><summary>更多</summary><div class="toolmenu">
      <button id="btnPoll" title="发起投票">🗳</button>
      <button id="btnEvbody" title="群内@全体（醒目广播）" onclick="insertEvbody()">📣@所有</button>
      <button id="btnSched" title="定时发送（服务器托管）">⏰</button>
      <button id="btnBurn" title="阅后即焚（全体读完自动删除）">🔥</button>
      <label class="sil"><input type="checkbox" id="silent">🔕静默</label>
      <select id="disguise" title="消息伪装外观（正文遮盖，点击揭示）">
        <option value="">🎭关</option>
        <option value="code">🎭代码</option>
        <option value="log">🎭日志</option>
        <option value="excel">🎭表格</option>
      </select>
      </div></details>
      <span class="ux-send-hint">Enter 发送 · Shift+Enter 换行</span>
      <button id="btnSend">@@UX_ICON_send@@发送</button>
    </div>
    <input type="file" id="fimg" accept="image/*" style="display:none">
    <input type="file" id="ffile" style="display:none">
    <input type="file" id="fpackcover" accept="image/*" style="display:none">
    <button id="jumpBottom" title="回到最新"></button>
  </div>
  <div id="mpanel">
    <div id="mwrap">
      <div id="mnav">
        <div class="t">📸 朋友圈</div>
        <button onclick="closeMoments()" title="关闭">✕</button>
      </div>
      <div id="mcover">
        <div id="mcovMe"></div>
        <div id="mcovCap">生活原本沉闷，但跑起来就有风</div>
        <div id="mcovSig" title="点击修改个性签名">点击设置个性签名</div>
        <button id="mcovBtn" onclick="toggleCovMenu()">🖼 换封面</button>
        <div id="mcovPrevs"></div>
        <input type="file" id="mcovFile" accept="image/*" style="display:none">
      </div>
      <div id="mwrite">
        <textarea id="mptext" placeholder="分享新鲜事…"></textarea>
        <div class="mwb">
          <div class="cam" title="添加图片" onclick="document.getElementById('mpfile').click()">➕</div>
          <span id="mping"></span>
          <span class="sp"></span>
          <button id="mpub" onclick="publishMoment()">发布</button>
        </div>
        <input type="file" id="mpfile" accept="image/*" multiple style="display:none">
      </div>
      <div id="mfeed"></div>
    </div>
  </div>
  <div id="apanel" style="display:none"></div>
</div>
<div id="status"></div>
<script>
const $=s=>document.querySelector(s);
const state={token:null,uid:0,nick:"",stickers:{},cur:{type:"public"},es:null,esRetry:null,
  meIn:{},reads:{},panelGid:null,panelRole:"",serverGroups:[],
  convos:[],unread:{},pollData:{},drafts:{},reply:null,blocked:[],scheds:[],
  is_admin:false,editSeq:null,lastDay:null,burnMode:false,groupTotal:0,   // R50：屏蔽名单 / R51：定时消息 / R53：管理员标识 / R55-3：编辑态 / R55-9：日期分隔线 / R14：阅后即焚模式 // C9② 群成员总数
  packMeta:{},subs:null,shopPacks:null,curPack:"",shopOpen:false,coverV:1,
  gmembers:{},atOpen:false,atCands:[],atIdx:0,
  remarkCache:{},
  marks:[],   // R69C11：本地「标为未读」会话键（稍后处理清单）
  memByStatus:true,   // R69C12：群成员面板按在线状态分组（默认开）
  tasks:[],taskGid:null,   // R69B6/B7：群任务清单 / 面板所属群
  momUnread:0,momSig:{},   // R65 贴纸包封面元数据/订阅/商店目录/当前包/商店视图/封面缓存戳 // R67 群成员缓存 + @选择器状态 // R68 朋友圈红点 // R69C9 好友备注缓存
  ktmode:"road",ktsel:null};   // 开拓：建造模式（路/村/城，默认路）+ 已选中顶点
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
// R69C9 好友备注名：本人视角优先（本地缓存 > 名单 remark），无则回退昵称
function dnid(uid,fb){
  const c=state.remarkCache[uid];
  if(c)return c;
  const u=(state.roster||[]).find(x=>x.uid===uid)||(state.known||[]).find(x=>x.uid===uid);
  const r=u?String(u.remark||"").trim():"";
  return r||((u&&u.nick)||fb||("用户"+uid));
}
// R69C9 备注名设置：右键好友行 → prompt（留空清除）
function remarkDlg(uid){
  const cur=String(state.remarkCache[uid]||"").trim();
  const v=prompt("设置备注名（留空=清除，最多 24 字）",cur);
  if(v===null)return;
  const rem=String(v).trim().slice(0,24);
  fetch("/api/remark",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token: state.token, uid: uid, remark: rem})})
    .then(r=>r.json()).then(r=>{if(!r.ok)showStatus(r.error||"设置失败")});
}
// R60 UI① 深浅色 + 主题家族（retro 暖粉 / flat 冷灰）
// 单 token 保存在 localStorage['web_theme']，取值：
//   light     暖粉浅（默认） / dark     暖粉深
//   flat      冷灰浅         / flat-dark 冷灰深（墨蓝黑）
function webThemeMode(){let m="";try{m=localStorage.getItem("web_theme")||""}catch(e){}
  return ["light","dark","flat","flat-dark","mist","mist-dark"].includes(m)?m:"mist";}
function applyWebTheme(mode){
  const m=(arguments.length===1)?mode:webThemeMode();
  const r=document.documentElement;
  if(m==="light")r.removeAttribute("data-theme");else r.setAttribute("data-theme",m);
  const b=$("#btnTheme");if(b)b.textContent=(m==="dark"||m==="flat-dark"||m==="mist-dark")?"☀️":"🌙";
  const fam=$("#selThemeFamily");if(fam)fam.value=m.startsWith('mist')?'mist':(m==="flat"||m==="flat-dark")?"flat":"retro";
  try{localStorage.setItem("web_theme",m)}catch(e){}
}
function setTheme(dark){          // 兼容旧布尔调用：布尔=当前家族内切深浅；字符串=整 token
  const cur=webThemeMode();let m;
  if(typeof dark==="string")m=dark;
  else{const fam=cur.startsWith('mist')?'mist':(cur==="flat"||cur==="flat-dark")?"flat":"retro";
       m=fam==='mist'?(dark?'mist-dark':'mist'):fam==="flat"?(dark?"flat-dark":"flat"):(dark?"dark":"light");}
  applyWebTheme(m);
}
function toggleTheme(){           // 🌙/☀️：当前家族内切换深浅、保留家族
  const cur=webThemeMode();if(cur.startsWith('mist')){applyWebTheme(cur==='mist'?'mist-dark':'mist');return;}const fam=(cur==="flat"||cur==="flat-dark")?"flat":"retro";
  applyWebTheme(fam==="flat"?(cur==="flat"?"flat-dark":"flat"):(cur==="dark"?"light":"dark"));
}
function setThemeFamily(fam){     // 家族切换（暖粉/冷灰）：保留当前深浅
  const cur=webThemeMode();const dark=(cur==="dark"||cur==="flat-dark"||cur==="mist-dark"); if(fam==='mist'){applyWebTheme(dark?'mist-dark':'mist');return;}
  applyWebTheme(fam==="flat"?(dark?"flat-dark":"flat"):(dark?"dark":"light"));
}
applyWebTheme();                  // 启动恢复：默认 light（暖粉浅）；旧的 "dark" 仍落在暖粉深
// ---- 功能① 被引用聚合徽标 + 功能④ 头像相框 的补充样式（一次性注入） ----
function ensureFeatureCss(){
  if(document.getElementById("featCss"))return;
  const st=document.createElement("style");st.id="featCss";
  st.textContent=
    ".msg .quo{position:absolute;right:6px;top:2px;font-size:11px;color:var(--col,#06c);"
    +"background:var(--qb,#ececec);padding:1px 6px;border-radius:9px;cursor:pointer;z-index:3}"
    +".msg .quo:hover{filter:brightness(.93)}"
    +"@keyframes avpulse{0%,100%{box-shadow:0 0 0 2px #2e9e5b}50%{box-shadow:0 0 0 4px rgba(46,158,91,.55)}}"
    +".avf-ring .avc,.avf-ring img.av{box-shadow:0 0 0 2px #3d7bff}"
    +".avf-gold .avc,.avf-gold img.av{box-shadow:0 0 0 3px #f0b429}"
    +".avf-glow .avc,.avf-glow img.av{box-shadow:0 0 0 2px #2e9e5b;animation:avpulse 2.2s ease-in-out infinite}"
    +".bub.cc{display:flex;align-items:center;gap:8px;cursor:pointer;border:1px solid var(--line,#ddd);"
    +"background:var(--card,#f4f7fb);padding:6px 10px;border-radius:10px;min-width:150px}"
    +".bub.cc:hover{filter:brightness(.96)}"
    +".bub.cc .ccn{font-weight:600}"
    +".bub.cc .ccs{font-size:11px;color:var(--dim,#888)}";
  (document.head||document.documentElement).appendChild(st);
}
// 功能④：头像相框样式（localStorage 持久化，坏数据回落 none）
function avFrame(){let v="";try{v=localStorage.getItem("web_avframe")||""}catch(e){}return ["","none","ring","gold","glow"].includes(v)?v:"none";}
function setAvFrame(v){v=(["","none","ring","gold","glow"].includes(String(v))?String(v):"none");try{localStorage.setItem("web_avframe",v)}catch(e){}}
// R__ 聊天主题（气泡配色叠层）：localStorage 持久化，应用即改 CSS 变量
function setChatTheme(v){
  const r=document.documentElement;
  if(v){r.setAttribute("data-chat",v);}else r.removeAttribute("data-chat");
  try{localStorage.setItem("web_chat_theme",v||"")}catch(e){}
}
function applyChatTheme(){
  let v="";try{v=localStorage.getItem("web_chat_theme")||""}catch(e){}
  const s=$("#selChatTheme");if(s)s.value=v;
  setChatTheme(v);
}
applyChatTheme();
function discardGroupDraft(gid,discardLocal=true){
  const key=convKey("group",gid);
  if(discardLocal)delete state.drafts[key];
  const versions=state.draftVersions||(state.draftVersions={});
  versions[key]=(versions[key]||0)+1;
  const epochs=state.groupDraftEpoch||(state.groupDraftEpoch={});
  epochs[gid]=(epochs[gid]||0)+1;
  if(state.cur.type==="group"&&state.cur.gid===gid)clearTimeout(pushDraft.t);
}
function writeDraft(c,text,token,epoch=(state.groupDraftEpoch||{})[c.gid]||0){
  // One writer per account/channel: a slow older save cannot resurrect a cleared draft.
  const key=token+"|"+convKey(c.type,c.type==="group"?c.gid:c.uid);
  const queues=writeDraft.pending||(writeDraft.pending=new Map());
  const previous=queues.get(key)||Promise.resolve();
  const next=previous.then(()=>{
    if(!token||state.token!==token)return;
    if(c.type==="group"&&(!state.meIn[c.gid]||state.groupAccessPending===c.gid||
      ((state.groupDraftEpoch||{})[c.gid]||0)!==epoch))return;
    const body={token:token,channel:c.type,text:text};
    if(c.type!=="public")body.to=c.uid||c.gid;
    return fetch("/api/draft",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
      .then(r=>r.json()).then(d=>{if(!d.ok)throw Error("draft rejected");});
  }).catch(()=>{if(state.token===token)showStatus("草稿同步失败，本页内容已保留");});
  queues.set(key,next);
  next.then(()=>{if(queues.get(key)===next)queues.delete(key);});
  return next;
}
function pushDraft(immediate=false){
  // Capture the owner and text at input time, before another channel is selected.
  clearTimeout(pushDraft.t);
  if(state.editSeq!=null)return;
  const c={...state.cur},text=$("#text").value,key=convKey();
  const versions=state.draftVersions||(state.draftVersions={});
  if(immediate!==true||state.drafts[key]!==text)versions[key]=(versions[key]||0)+1;
  state.drafts[key]=text;
  const token = state.token;
  const epoch=(state.groupDraftEpoch||{})[c.gid]||0;
  const save=()=>writeDraft(c,text,token,epoch);
  if(immediate===true)save();else pushDraft.t=setTimeout(save,1000);}
function applyDraft(force=false){
  // R29B：切会话时若输入为空且服务器有草稿 → 回填
  const t=$("#text");if(!force&&t.value.trim())return;
  const d=state.drafts[convKey()]||"";
  if(t.value!==d){t.value=d;t.focus();}growTextArea();}
function expand(t){return (t||"").replace(/:([A-Za-z0-9_]+):/g,(m,c)=>state.stickers[c]?state.stickers[c].emoji:m)}
function fmtTime(ts){const d=new Date(ts*1000);return String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")}
function fmtText(t){                             // R41G + R70F：贴纸码展开 → 本地打码 → 安全 HTML
  return guardHtml(expand(t));}
// ---- R59 富文本：Markdown 解析 + 安全 HTML 渲染（粗/斜/代码/链接） ----
function richSegs(t){                         // 解析 Markdown → [[text,kind,href],...]（与桌面端同构）
  if(!t)return [];
  const out=[],re=/(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\|\|[^|\n]+\|\||\[[^\]\n]+\]\([^()\s]+\))/g;
  let pos=0,m;
  while((m=re.exec(t))){
    if(m.index>pos)out.push([t.slice(pos,m.index),"plain",""]);
    const s=m[0];
    if(s.startsWith("**")&&s.endsWith("**"))out.push([s.slice(2,-2),"bold",""]);
    else if(s.startsWith("*")&&s.endsWith("*"))out.push([s.slice(1,-1),"italic",""]);
    else if(s.startsWith("`"))out.push([s.slice(1,-1),"code",""]);
    else if(s.startsWith("||"))out.push([s.slice(2,-2),"spoiler",""]);
    else{const lm=/^\[([^\[\]()\n]+)\]\s*\(\s*([^()\s]+)\s*\)$/.exec(s);
      if(lm)out.push([lm[1],"link",lm[2]]);else out.push([s,"plain",""]);}
    pos=m.index+s.length;}
  if(pos<t.length)out.push([t.slice(pos),"plain",""]);
  return out;}
function disHdr(s){                           // R70E：伪装风格表头文案（与桌面端同款）
  if(s==="code")return "📄 config.py · UTF-8 · LF";
  if(s==="log")return "["+fmtTime(Date.now()/1000)+"] INFO  connection established";
  if(s==="excel")return "Sheet1     A     B     C";
  return "";}
function disguiseHtml(e){                     // R70E：风格表头 + 正文遮盖（点击揭示）
  const hdr=disHdr(e.disguise);
  return "<div class='bub dis-"+esc(e.disguise)+"'>"
    +(hdr?"<div class='dishdr'>"+esc(hdr)+"</div>":"")
    +"<span class='spoiler' onclick=\"this.classList.toggle('on')\" title='点击揭示/遮盖'>"
    +esc(e.text||"")+"</span></div>";}
function richHtml(rich){                      // Q：rich 段 → 安全 HTML
  let h="";
  (rich||[]).forEach(seg=>{
    const t=esc(String(seg[0]||"")).replace(/\n/g,"<br>"),k=seg[1]||"plain",href=seg[2]||"";
    if(k==="bold")h+="<b>"+t+"</b>";
    else if(k==="italic")h+="<i>"+t+"</i>";
    else if(k==="code")h+="<code style='background:rgba(0,0,0,.07);padding:1px 4px;border-radius:4px;font-family:monospace;font-size:.93em'>"+t+"</code>";
    else if(k==="spoiler")h+="<span class='spoiler' onclick=\"this.classList.toggle('on')\" title='点击揭示/遮盖'>"+t+"</span>";
    else if(k==="link"){const u=/^www\./i.test(href)?("http://"+href):href;
      h+="<a href='"+esc(u)+"' target='_blank' rel='noopener'>"+t+"</a>";}
    else if(k==="hashtag")h+="<span style='color:var(--accent)'>"+t+"</span>";
    else h+=guardHtml(seg[0]===undefined?"":seg[0]);   // R70F：纯文本段走本地打码
  });
  return h||"";}
function showStatus(s){$("#status").textContent=s;setTimeout(()=>{if($("#status").textContent===s)$("#status").textContent=""},3000)}
// ---- R55-1 通知体系：标题未读计数 + 浏览器通知 + 提示音 ----
function updateTitle(){
  const total=Object.values(state.unread).reduce((a,b)=>a+b,0);
  document.title=total?"("+total+") 内部办公助手":"内部办公助手";
}
function requestNotif(){try{if("Notification"in window&&Notification.permission==="default")Notification.requestPermission()}catch(e){}}
function showNotification(e){
  try{
    if(inDnd())return;   // R61 勿扰时段：抑制浏览器通知（未读/已读计数不受影响）
    if(!("Notification"in window)||Notification.permission!=="granted")return;
    if(document.visibilityState!=="hidden")return;
    const prefix=e.everyone?"📣全体通知 · ":"";
    new Notification(prefix+(e.nick||"消息")+" 发来消息",{body:String(e.text||"").slice(0,80)||"新消息",icon:avUrl(e.uid)});
  }catch(err){}
}

// ---- R60 关键词提醒：命中关键词 → 即使当前正在看该会话也弹系统通知（勿扰仍最高优先） ----
function kwList(){
  let s="";try{s=localStorage.getItem("web_kw")||""}catch(e){}
  return String(s).replace(/，/g,",").split(",").map(x=>x.trim().toLowerCase()).filter(Boolean);}
function kwHit(e){
  const kws=kwList();if(!kws.length||!e.text)return false;
  const t=String(e.text).toLowerCase();return kws.some(w=>t.indexOf(w)>=0);}
function kwPanel(){
  let cur="";try{cur=localStorage.getItem("web_kw")||""}catch(e){}
  const v=prompt("关键词提醒（逗号分隔）：收到含关键词的消息时始终弹系统通知（免打扰仍最高优先）\n\n当前：",cur);
  if(v!==null){try{localStorage.setItem("web_kw",v)}catch(e){}showStatus("关键词已保存（"+(kwList().length)+" 个）");}}
// ---- R70F 敏感词本地打码（纯显示层；localStorage 持久化，不影响服务端存储/搜索） ----
function guardWords(){
  let s="";try{s=localStorage.getItem("web_guard_words")||""}catch(e){}
  return String(s).replace(/，/g,",").split(",").map(x=>x.trim()).filter(Boolean).slice(0,200);}
function guardOn(){try{return localStorage.getItem("web_guard_on")==="1"}catch(e){return false}}
function guardHours(){
  let s="";try{s=localStorage.getItem("web_guard_hours")||""}catch(e){}
  return String(s).trim();}
function guardActive(){                         // 开关开 + 时段命中（空=全天；支持跨天如 22-6）
  if(!guardOn())return false;
  const spec=guardHours();if(!spec)return true;
  const cur=new Date(),now=cur.getHours()*60+cur.getMinutes();
  const toM=s=>{const m=String(s||"").trim().split(":").map(x=>parseInt(x,10));
    if(!m.length||isNaN(m[0]))return null;return m[0]*60+(isNaN(m[1])?0:m[1]);};
  return spec.replace(/，/g,",").split(",").some(p=>{
    p=p.trim();if(p.indexOf("-")<0)return false;
    const a=p.split("-"),lo=toM(a[0]),hi=toM(a[1]);
    if(lo==null||hi==null)return false;
    return lo<=hi?(now>=lo&&now<hi):(now>=lo||now<hi);});}
function guardHtml(raw){                        // 纯文本 → 命中词包 .spoiler（点击揭示）
  const s=String(raw==null?"":raw),ws=guardWords();
  let out;
  if(!guardActive()||!ws.length){out=esc(s);}
  else{
    const rx=new RegExp("("+ws.map(w=>w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")).join("|")+")","gi");
    out="";let pos=0,m;
    while((m=rx.exec(s))){
      if(m.index>pos)out+=esc(s.slice(pos,m.index));
      out+="<span class='spoiler' onclick=\"this.classList.toggle('on')\" title='敏感词已打码，点击揭示'>"+esc(m[0])+"</span>";
      pos=m.index+m[0].length;if(!m[0].length)rx.lastIndex++;}
    if(pos<s.length)out+=esc(s.slice(pos));
  }
  return out.replace(/#[^\s#]{1,32}/g,mm=>"<span style='color:var(--accent)'>"+mm+"</span>").replace(/\n/g,"<br>");}
function refreshGuardView(){                     // 开关/词表变更 → 重载当前会话以套用打码
  try{const box=$("#msgs");if(box)box.innerHTML="";loadHistory(state.cur);}catch(e){}}
function guardPanel(){
  let m=document.getElementById("guarddlg");if(m)m.remove();
  m=document.createElement("div");m.id="guarddlg";
  m.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  let cur="";try{cur=localStorage.getItem("web_guard_words")||""}catch(e){}
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:16px;width:min(320px,88vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:10px'>🕶️ 敏感词打码（仅本机显示）</div>"
    +"<div style='display:flex;align-items:center;gap:6px;margin-bottom:8px'><input type='checkbox' id='gdOn'"+(guardOn()?" checked":"")+"><label for='gdOn'>启用打码（命中词遮盖，点击揭示）</label></div>"
    +"<div style='font-size:12px;color:var(--dim);margin-bottom:4px'>敏感词（逗号或换行分隔）</div>"
    +"<textarea id='gdWords' rows='5' style='width:100%;box-sizing:border-box;resize:vertical'>"+esc(cur)+"</textarea>"
    +"<div style='font-size:12px;color:var(--dim);margin:8px 0 4px'>生效时段（留空=全天，如 9-18 或 22-6）</div>"
    +"<input id='gdHours' value='"+esc(guardHours())+"' placeholder='全天' style='width:100%;box-sizing:border-box'>"
    +"<div style='font-size:11px;color:var(--dim);margin-top:6px'>仅影响本机显示，不影响消息存储、搜索与复制。</div>"
    +"<div style='display:flex;gap:6px;margin-top:12px'><button id='gdOk' style='flex:1'>保存</button><button class='ghost' id='gdX' style='flex:1'>关闭</button></div>";
  m.appendChild(card);m.onclick=e=>{if(e.target===m)m.remove()};document.body.appendChild(m);
  $("#gdX").onclick=()=>m.remove();
  $("#gdOk").onclick=()=>{
    const on=document.getElementById("gdOn").checked;
    const ws=document.getElementById("gdWords").value.replace(/，/g,",");
    const hh=document.getElementById("gdHours").value.trim();
    try{localStorage.setItem("web_guard_on",on?"1":"0");
      localStorage.setItem("web_guard_words",ws);
      localStorage.setItem("web_guard_hours",hh);}catch(e){}
    m.remove();
    showStatus(on?("🕶️ 打码已开启（"+guardWords().length+" 个词，点击遮盖可揭示）"):"打码已关闭");
    refreshGuardView();};
}
// ---- R70H 摸鱼排行榜（只读展示；服务器 opt-in 关闭时恒为空榜，网页端不上报） ----
function fishGames(){                          // 可选游戏：注册目录 ∪ 已收榜单 ∪ 当前房间
  const s=new Set(Object.keys(state.gmeta||{}));
  Object.keys(state.fish||{}).forEach(k=>s.add(k));
  const rm=state.gst&&state.gst.room;if(rm&&rm.game)s.add(rm.game);
  return Array.from(s).filter(Boolean).sort();}
window.fishRender=function(){
  const box=document.getElementById("fishList");if(!box)return;
  const es=((state.fish||{})[state.fishGame])||[];
  if(!es.length){box.innerHTML="<div style='color:var(--dim);font-size:12px;padding:12px 0'>（暂无数据，点击「刷新」拉取）</div>";return;}
  const md=["🥇","🥈","🥉"];
  box.innerHTML=es.map((e,i)=>"<div style='display:flex;justify-content:space-between;padding:6px 2px;border-bottom:1px solid var(--line)'>"
    +"<span>"+(md[i]||((i+1)+"."))+" "+esc(e.nick||"?")+"</span>"
    +"<b>"+(parseInt(e.score,10)||0)+" 分</b></div>").join("");};
function fishFetch(){
  const g=state.fishGame||"";
  fetch("/api/fish_board"+(g?("?game="+encodeURIComponent(g)):""))
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"拉取失败");return;}
      if(d.game){state.fish=Object.assign({},state.fish||{});state.fish[d.game]=d.entries||[];}
      window.fishRender();}).catch(()=>showStatus("拉取失败"));}
function fishBoardPanel(){
  let m=document.getElementById("fishdlg");if(m)m.remove();
  m=document.createElement("div");m.id="fishdlg";
  m.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:16px;width:min(340px,90vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:4px'>🏆 摸鱼排行榜</div>"
    +"<div style='font-size:11px;color:var(--dim);margin-bottom:8px'>按游戏累计积分（每结束一局 +1），仅显示昵称与总分</div>"
    +"<div style='display:flex;gap:6px;margin-bottom:8px'><select id='fishSel' style='flex:1'></select><button id='fishGo'>刷新</button></div>"
    +"<div id='fishList' style='min-height:80px;max-height:300px;overflow:auto'></div>"
    +"<button class='ghost' id='fishX' style='width:100%;margin-top:12px'>关闭</button>";
  m.appendChild(card);document.body.appendChild(m);
  const close=()=>{state.fishOpen=false;m.remove();};
  m.onclick=e=>{if(e.target===m)close()};
  $("#fishX").onclick=close;
  state.fishOpen=true;
  const sel=$("#fishSel");
  const fill=()=>{
    const gs=fishGames();sel.innerHTML="";
    if(!gs.length){const o=document.createElement("option");o.value="";o.textContent="（暂无游戏）";sel.appendChild(o);state.fishGame="";return;}
    if(!state.fishGame||gs.indexOf(state.fishGame)<0)state.fishGame=gs[0];
    gs.forEach(g=>{const o=document.createElement("option");o.value=g;o.textContent=g;if(g===state.fishGame)o.selected=true;sel.appendChild(o);});};
  fill();
  sel.onchange=()=>{state.fishGame=sel.value;fishFetch();};
  $("#fishGo").onclick=()=>fishFetch();
  window.fishRender();
  if(Object.keys(state.gmeta||{}).length===0){     // 目录未载入 → 顺带拉一次元数据补齐下拉
    fetch("/api/game_list").then(r=>r.json()).then(d=>{
      if(d.ok){state.gmeta={};(d.games||[]).forEach(g=>state.gmeta[g.name]=g);fill();}
      fishFetch();}).catch(()=>fishFetch());
  }else fishFetch();
}
function notifySound(){                       // R67：网页端提示音档位（与桌面 prefs['notify_sound'] 语义一致）
  let s="";try{s=localStorage.getItem("notify_sound")||""}catch(e){}
  return ["off","soft","default","ding"].indexOf(s)>=0?s:"default";}
function playSound(){                       // WebAudio 合成提示音，无需静态文件
  try{
    if(inDnd())return;   // R61 勿扰时段：抑制提示音
    const s=notifySound();if(s==="off")return;
    const ctx=window.__ac||(window.__ac=new (window.AudioContext||window.webkitAudioContext)());
    if(ctx.state==="suspended")ctx.resume();
    const o=ctx.createOscillator(),g=ctx.createGain();
    if(s==="soft"){o.type="sine";o.frequency.value=660;g.gain.value=0.035;}     // 轻柔：低音轻短
    else if(s==="ding"){o.type="triangle";o.frequency.value=1568;g.gain.value=0.05;}  // 叮咚：清脆
    else{o.type="sine";o.frequency.value=880;g.gain.value=0.05;}                // 默认：原 880Hz
    o.connect(g);g.connect(ctx.destination);
    const dur=s==="soft"?160:(s==="ding"?260:220);
    o.start();
    setTimeout(()=>{o.stop();g.disconnect()},dur);
  }catch(err){}
}
function soundPanel(){                                    // R67：新消息提示音设置弹层（localStorage 存取，点选即试听+保存）
  let m=document.getElementById("sounddlg");if(m)m.remove();
  m=document.createElement("div");m.id="sounddlg";
  m.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const cur=notifySound(),labels={"off":"🔇 关闭","soft":"🔈 轻柔","default":"🔔 默认","ding":"🔔 叮咚"};
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:16px;width:min(280px,84vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:12px'>🔔 新消息提示音</div>"
    +Object.keys(labels).map(k=>{const on=k===cur;
      return "<div class='sndopt' data-k='"+k+"' style='display:flex;align-items:center;gap:8px;padding:7px 8px;border-radius:8px;cursor:pointer;margin-bottom:4px;background:"+(on?"var(--bub2,#fff)":"transparent")+"'>"
        +"<span style='flex:1'>"+labels[k]+"</span>"+(on?"<span style='font-size:11px;color:var(--dim)'>✓</span>":"")+"</div>";}).join("")
    +"<div style='display:flex;gap:6px;margin-top:12px'><button id='soundX' class='ghost' style='flex:1'>关闭</button></div>";
  m.appendChild(card);m.onclick=e=>{if(e.target===m)m.remove()};document.body.appendChild(m);
  $("#soundX").onclick=()=>m.remove();
  card.querySelectorAll(".sndopt").forEach(d=>{d.onclick=()=>{
    try{localStorage.setItem("notify_sound",d.dataset.k)}catch(e){}
    playSound();                                  // 立即试听
    card.querySelectorAll(".sndopt").forEach(x=>{x.style.background="transparent";
      const ck=x.querySelector("span:last-child");if(ck&&ck.textContent==="✓")ck.textContent="";});
    d.style.background="var(--bub2,#fff)";
    const dd=d.querySelector("span:last-child");if(dd)dd.textContent="✓";
    showStatus("提示音已保存："+labels[d.dataset.k]);};});
}
// ---- R61 勿扰时段（网页端本地设置，与桌面统一：只抑制打扰，不影响未读/已读） ----
function dndRange(){try{const r=JSON.parse(localStorage.getItem("dnd_range")||"null");return r&&typeof r==="object"?r:{};}catch(e){return{}}}
function inDnd(){const r=dndRange();if(!r.on)return false;   // 支持跨天（如 23:00~08:00）
  const toM=s=>{const m=String(s||"").split(":").map(x=>parseInt(x,10));if(m.length!==2||isNaN(m[0])||isNaN(m[1]))return null;return m[0]*60+m[1];};
  const a=toM(r.start),b=toM(r.end);if(a==null||b==null)return false;
  const d=new Date(),cur=d.getHours()*60+d.getMinutes();
  if(a===b)return true;if(a<b)return a<=cur&&cur<b;return cur>=a||cur<b;}
function insertEvbody(){const t=$("#text");const s=t.selectionStart,en=t.selectionEnd;
  t.value=t.value.slice(0,s)+"@全体 "+t.value.slice(en);t.focus();try{t.setSelectionRange(s+4,s+4)}catch(e){}}
function dndPanel(){                                    // 勿扰时段设置弹层（localStorage 存取）
  let m=document.getElementById("dnddlg");if(m)m.remove();
  m=document.createElement("div");m.id="dnddlg";
  m.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const r=dndRange(),st=r.start||"23:00",en=r.end||"08:00";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:16px;width:min(280px,84vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:12px'>🔕 勿扰时段</div>"
    +"<div style='display:flex;align-items:center;gap:6px;margin-bottom:10px'><input type='checkbox' id='dndOn'"+(r.on?" checked":"")+"><label for='dndOn'>启用勿扰（时段内不弹通知/提示音）</label></div>"
    +"<div style='display:flex;gap:8px;align-items:center;margin-bottom:6px'><span style='font-size:12px;color:var(--dim)'>开始</span><input id='dndStart' type='time' value='"+st+"' style='flex:1'></div>"
    +"<div style='display:flex;gap:8px;align-items:center;margin-bottom:12px'><span style='font-size:12px;color:var(--dim)'>结束</span><input id='dndEnd' type='time' value='"+en+"' style='flex:1'></div>"
    +"<div style='display:flex;gap:6px'><button id='dndOk' style='flex:1'>保存</button><button class='ghost' id='dndX' style='flex:1'>关闭</button></div>";
  m.appendChild(card);m.onclick=e=>{if(e.target===m)m.remove()};document.body.appendChild(m);
  $("#dndX").onclick=()=>m.remove();
  $("#dndOk").onclick=()=>{const on=document.getElementById("dndOn").checked;
    let s=document.getElementById("dndStart").value||"23:00",e=document.getElementById("dndEnd").value||"08:00";
    if(!/^\d{2}:\d{2}$/.test(s)||!/^\d{2}:\d{2}$/.test(e)){showStatus("时间格式需为 HH:MM");return;}
    try{localStorage.setItem("dnd_range",JSON.stringify({on:on,start:s,end:e}))}catch(err){}
    m.remove();showStatus(on?"🔕 勿扰已开启（"+s+"~"+e+"，时段内不弹通知/提示音）":"勿扰已关闭");};
}
const LB={list:[],i:0};                          // R69B5：灯箱多图态（←/→ 循环翻页）
function lightbox(src){                          // R43B2 页内灯箱：替代 window.open（不弹新标签，Esc/点击关闭）
  lbOpen(src,null,null);
}
function lightboxList(list,idx){                 // R69B5：多图灯箱（图片墙点格进入，←/→ 循环翻页）
  const ls=(list||[]).slice();
  lbOpen(ls[Math.max(0,Math.min(idx||0,ls.length-1))],ls,idx||0);
}
function lbOpen(src,list,idx){
  let lb=document.getElementById("lb");
  if(!lb){
    lb=document.createElement("div");lb.id="lb";
    lb.innerHTML="<img alt='查看大图'><b class='lbnav prev' title='上一张（←）'>‹</b>"
      +"<b class='lbnav next' title='下一张（→）'>›</b><i class='lbnum'></i>";
    lb.onclick=ev=>{if(!ev.target.classList||!ev.target.classList.contains("lbnav"))lb.classList.remove("on");};
    document.body.appendChild(lb);
    lb.querySelector(".prev").onclick=ev=>{ev.stopPropagation();lbStep(-1);};
    lb.querySelector(".next").onclick=ev=>{ev.stopPropagation();lbStep(1);};
    document.addEventListener("keydown",e=>{
      const x=document.getElementById("lb");
      if(!x||!x.classList.contains("on"))return;
      if(e.key==="Escape")x.classList.remove("on");
      else if(e.key==="ArrowLeft")lbStep(-1);
      else if(e.key==="ArrowRight")lbStep(1);});
  }
  LB.list=(list&&list.length)?list.slice():[src];
  let i=(idx==null)?LB.list.indexOf(src):idx;
  LB.i=Math.max(0,Math.min(i<0?0:i,LB.list.length-1));
  lbShow();
  lb.classList.add("on");
}
function lbShow(){
  const lb=document.getElementById("lb");if(!lb)return;
  lb.querySelector("img").src=LB.list[LB.i]||"";
  const many=LB.list.length>1;
  lb.querySelector(".prev").style.display=many?"":"none";
  lb.querySelector(".next").style.display=many?"":"none";
  lb.querySelector(".lbnum").textContent=many?((LB.i+1)+" / "+LB.list.length):"";
}
function lbStep(d){
  if(LB.list.length<2)return;
  LB.i=(LB.i+d+LB.list.length)%LB.list.length;   // 循环翻页（与桌面灯箱一致）
  lbShow();
}
// R69B5 会话图片墙：聚合当前会话已加载消息里的图片（不含头像/贴纸/表情包）
function albumSrcs(){
  return [...document.querySelectorAll("#msgs .bub img.mimg")]
    .map(im=>im.getAttribute("src")).filter(Boolean);}
function closeAlbum(){const x=document.getElementById("alb");if(x)x.classList.remove("on");}
function openAlbum(){
  const srcs=albumSrcs();
  if(!srcs.length){showStatus("本会话暂无图片（图片墙聚合已加载消息的图片）");return;}
  let box=document.getElementById("alb");
  if(!box){
    box=document.createElement("div");box.id="alb";
    box.innerHTML="<div class='card'><div class='hd'><span id='albTitle'></span>"
      +"<button class='ghost' id='albX' title='关闭（Esc）'>✕</button></div>"
      +"<div class='grid' id='albGrid'></div></div>";
    box.onclick=ev=>{if(ev.target===box)closeAlbum();};
    document.body.appendChild(box);
    document.getElementById("albX").onclick=closeAlbum;
    document.addEventListener("keydown",e=>{if(e.key==="Escape")closeAlbum();});
  }
  const g=document.getElementById("albGrid");
  g.innerHTML="";
  srcs.forEach((s,i)=>{
    const d=document.createElement("div");d.className="cell";
    const im=document.createElement("img");im.src=s;im.loading="lazy";im.alt="";
    d.appendChild(im);
    d.onclick=()=>lightboxList(srcs,i);
    g.appendChild(d);});
  document.getElementById("albTitle").textContent=
    "🖼 图片墙 · "+channelName()+" · 共 "+srcs.length+" 张";
  box.classList.add("on");
}
// ---- R69B6/B7 群待办 / 接龙 / 签到（服务端权威：TASK_* + task_state 广播） ----
const TK_MODE={todo:"待办",relay:"接龙",checkin:"签到"};
const TK_DO={todo:"✓ 完成",relay:"＋ 接龙",checkin:"📍 打卡"};
function tkMode(){
  const r=document.querySelector("input[name='tkmode']:checked");
  return r?r.value:"todo";}
function openTasksPanel(){
  const c=state.cur;
  if(c.type!=="group"||!state.panelGid){showStatus("请先打开群聊");return;}
  state.taskGid=state.panelGid;
  let box=document.getElementById("tkpanel");
  if(!box){
    box=document.createElement("div");box.id="tkpanel";
    box.innerHTML="<div class='card'><div style='display:flex;align-items:center;gap:6px'>"
      +"<b style='flex:1'>🧾 群待办 / 接龙 / 签到</b>"
      +"<button class='ghost' id='tkX' title='关闭'>✕</button></div>"
      +"<div style='display:flex;align-items:center;gap:6px;flex-wrap:wrap'>"
      +"<label><input type='radio' name='tkmode' value='todo' checked> 待办</label>"
      +"<label><input type='radio' name='tkmode' value='relay'> 接龙</label>"
      +"<label><input type='radio' name='tkmode' value='checkin'> 签到</label>"
      +"<input id='tkText' placeholder='内容，Enter 发起' maxlength='200' style='flex:1;min-width:120px'>"
      +"<button id='tkAdd'>发起</button></div>"
      +"<div id='tkList'></div></div>";
    box.onclick=ev=>{if(ev.target===box)box.classList.remove("on");};
    document.body.appendChild(box);
    document.getElementById("tkX").onclick=()=>box.classList.remove("on");
    document.getElementById("tkAdd").onclick=tkAdd;
    document.getElementById("tkText").addEventListener("keydown",
      e=>{if(e.key==="Enter"){e.preventDefault();tkAdd();}});
  }
  box.classList.add("on");
  groupApi("task_list",{gid:state.taskGid});      // 拉最新清单（回帧走 SSE）
  renderTasks();
}
function tkAdd(){
  const el=document.getElementById("tkText");
  const t=(el.value||"").trim();
  if(!t){showStatus("内容不能为空");return;}
  el.value="";
  groupApi("task_add",{gid:state.taskGid,text:t,mode:tkMode()});
}
function tkDo(tid,on){groupApi("task_do",{gid:state.taskGid,tid:tid,on:on?1:0});}
function tkDel(tid){groupApi("task_del",{gid:state.taskGid,tid:tid});}
function renderTasks(){
  const box=document.getElementById("tkList");if(!box)return;
  const ts=state.tasks||[];
  if(!ts.length){box.innerHTML="<div style='color:#999;font-size:12px'>暂无任务，输入内容后点「发起」</div>";return;}
  box.innerHTML=ts.map(t=>{
    const done=t.done||{},n=Object.keys(done).length;
    const mine=done[String(state.uid)]!=null;
    const mark=t.closed?"✅":(mine?"☑":"☐");
    const tail="<span style='color:#999;font-size:11px'> · "+n+" 人 · "+esc(dnid(t.uid))+"</span>";
    if(t.closed)return "<div class='mrow'>"+mark+" <span class='tag'>"+esc(TK_MODE[t.mode]||"待办")
      +"</span> "+esc(t.text)+tail+"</div>";
    return "<div class='mrow'>"+mark+" <span class='tag'>"+esc(TK_MODE[t.mode]||"待办")
      +"</span> "+esc(t.text)+tail
      +" <button class='row-btn' onclick='tkDo("+t.tid+","+(mine?0:1)+")'>"
      +(mine?"↩ 撤销":(TK_DO[t.mode]||"＋ 参与"))+"</button>"
      +" <button class='row-btn' onclick='tkDel("+t.tid+")'>关闭</button></div>";}).join("");
}
function channelName(){const c=state.cur;
  if(c.type==="public")return "公共聊天";
  if(c.type==="group"){const g=[...document.querySelectorAll("#groups .item")].find(e=>e.dataset.gid==c.gid);return g?g.textContent.trim():"群聊"}
  if(c.type==="private"){                      // R46：私聊标题解析 bot/会话昵称
    const b=(state.bots||[]).find(x=>x.uid===c.uid);
    const cv=(state.convos||[]).find(x=>x.uid===c.uid);
    const u=(state.roster||[]).find(x=>x.uid===c.uid);
    return "私聊："+dnid(c.uid,(b&&b.nick)||(cv&&cv.nick)||(u&&u.nick))}   // R69C9 备注名优先
  return "私聊："+c.uid}
// ---- R20：会话键 / 已读 / 群管理 ----
function convKey(type,to){const c=type||state.cur.type;
  if(type==null)to=c==="group"?state.cur.gid:state.cur.uid;
  if(c==="public")return "public";
  if(c==="group")return "group:"+to;
  const lo=Math.min(state.uid,to),hi=Math.max(state.uid,to);return "private:"+lo+":"+hi;}
function groupApi(action,data){
  const token = state.token,navigation=state.navigationRequest;
  const body=Object.assign({token:state.token,action:action},data||{});
  fetch("/api/group",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{
      if(state.token!==token)return;
      if(d.ok&&d.groups){
        if(action==="join"&&data.gid!=null)state.meIn[data.gid]=true;
        if(action==="leave"&&data.gid!=null){
          const sameNavigation=state.navigationRequest===navigation;
          const inSameGroup=state.cur.type==="group"&&state.cur.gid===data.gid;
          // Always invalidate writes captured before this leave. A newer visit
          // keeps its local text until fresh detail confirms current membership.
          discardGroupDraft(data.gid,sameNavigation||!inSameGroup);
          if(sameNavigation){
            delete state.meIn[data.gid];
            if(inSameGroup)selectChannel({type:"public"},false);
          }
        }
        if(action==="join_invite")showStatus("已凭邀请码加入群");   // R28
        syncGroups(d.groups);
        if(action==="join"&&data.gid!=null&&state.navigationRequest===navigation){openGroup({gid:data.gid});}
        if(action==="ann_mode"||action==="announce"||action==="slow")refreshPanel();   // C9①/R70D：模式/公告/慢速变化刷新面板
      }else if(!d.ok&&d.error){showStatus(d.error);}});}
function createGroup(){
  const name=prompt("输入新群名");
  if(!name)return;
  const isPub=confirm("设为公开群？\n\n公开群：所有人都能看到并直接加入。\n私有群（默认）：仅群成员可见，需凭邀请码加入。");
  groupApi("create",{name:name.slice(0,20),public:isPub?1:0});}
function openGroup(g){
  const token = state.token,navigation=state.navigationRequest=(state.navigationRequest||0)+1;
  // 成员关系一律由 detail 判定；已加入则进会话+面板，否则提示加入
  fetch("/api/group_detail?gid="+g.gid).then(r=>r.json()).then(d=>{
    if(state.token!==token||state.navigationRequest!==navigation)return;
    if((!d.ok||!d.member)&&state.cur.type==="group"&&state.cur.gid===g.gid){
      state.meIn[g.gid]=false;state.groupAccessPending=null;
      discardGroupDraft(g.gid);closePanel();selectChannel({type:"public"},false);
      showStatus("群不可用或已不在该群，返回公共聊天");return;
    }
    if(!d.ok){showStatus("群不存在或无权访问");return;}
    state.meIn[g.gid]=!!d.member;
    if(!d.member){ if(confirm("加入群「"+g.name+"」？"))groupApi("join",{gid:g.gid});return; }
    state.gmembers[g.gid]=d.members||[];   // R67：缓存群成员供 @ 候选
    state.groupAccessPending=null;
    selectChannel({type:"group",gid:g.gid});
    renderGroupPanel(d);
    // R9H：进群时把 detail 的 avatar 同步到列表项，群头像即刻可见
    const lg=(state.serverGroups.length?state.serverGroups:state.groups||[]).find(x=>x.gid===g.gid);
    if(lg&&d.avatar){(lg.avatar=d.avatar);renderGroups();}
    });}
function renderGroupPanel(d){
  state.panelGid=d.gid;state.panelRole=d.my_role||"member";
  state.panelDetail=d;state.hideInvis=state.hideInvis||false;   // R57 可选隐藏隐身成员
  state.groupTotal=(d.members||[]).length;   // C9②：群成员总数（供 N/M 已读）
  const p=$("#apanel");p.style.display="block";
  const isAdmin=(d.my_role==="owner"||d.my_role==="admin");
  let h="<h3>"+esc(d.name)+"（成员管理）</h3>";
  if(d.announce)h+="<div class='ann'>📢 "+esc(d.announce)+"</div>";
  if(d.announce_mode)h+="<div style='font-size:11px;color:#c0392b;margin-bottom:6px'>🔒 已开启「仅公告说话」模式，普通成员只能回复引用公告</div>";
  if(d.slow)h+="<div style='font-size:11px;color:#2e7d32;margin-bottom:6px'>🐢 已开启群慢速模式（"+d.slow+" 秒）</div>";   // R70D
  // R9H：群资料——头像 + 群简介（有图贴图，无图回退首字）
  h+="<div style='display:flex;align-items:center;gap:8px;margin-bottom:6px'>"
     +"<span id='gAv' style='width:36px;height:36px'></span>"
     +"<div style='flex:1;line-height:1.4'>"
     +"<div style='font-size:12px;color:#1890ff;font-weight:600'>群简介</div>"
     +"<div style='font-size:12px;color:#555'>"+(d.about?"📝 "+esc(d.about):"<span style='color:#aaa'>（暂无群简介）</span>")+"</div>"
     +"</div></div>";
  h+="<div style='margin-bottom:6px'>"
     +"<button class='row-btn' onclick='setAnnounce()'>"+((isAdmin)?"修改公告":"查看公告")+"</button>"
     +"<button class='row-btn' onclick='leaveGroup()'>退出该群</button>";
  if(isAdmin){  // R28：群主/管理员专属邀请码 + 改名 + R9H 群资料编辑
    h+="<button class='row-btn' onclick='getInvite()'>复制邀请码</button>"
       +"<button class='row-btn' onclick='renameGroup()'>重命名群</button>"
       +"<button class='row-btn' onclick='setGroupAbout()'>编辑群简介</button>"
       +"<button class='row-btn' onclick='setAnnMode()'>"
       +(d.announce_mode?"🔓 关闭仅公告":"🔒 开启仅公告")+"说话</button>"
       // R70D：群慢速档位下拉（0/5/10/30/60/300 秒，服务端白名单校验）
       +"<select class='row-btn' onchange='setGroupSlow(this.value)'>"
       +[0,5,10,30,60,300].map(s=>"<option value='"+s+"'"+(Number(d.slow||0)===s?" selected":"")+">"
         +(s?("🐢 慢速 "+s+" 秒"):"🐢 关闭慢速")+"</option>").join("")
       +"</select>"
       +"<button class='row-btn' onclick='uploadGroupAvatar()'>上传群头像</button>"
       +"<button class='row-btn' onclick='delGroupAvatar()'>清除群头像</button>";
  }
  // R57：普通成员可选开关——把「隐身上线」的成员从这份成员列表里临时隐藏
  h+="<button class='row-btn' onclick='toggleHideInvis()'>"
     +(state.hideInvis?"🙈 显示隐身成员":"👻 隐藏隐身成员")+"</button>"
     // R69C12：按在线状态分组开关（默认开）
     +"<button class='row-btn' onclick='toggleMemGroup()'>"
     +(state.memByStatus===false?"按状态分组 ●":"关闭分组 ○")+"</button>"
     // R69B6/B7：群待办/接龙/签到面板
     +"<button class='row-btn' onclick='openTasksPanel()'>🧾 群任务</button>"
     +"</div>";
  const memStatus=m=>{const u=(state.roster||[]).find(x=>x.uid===m.uid);
    return u?((u.status)||"online"):"offline";};
  const memRank=m=>(m.role==="owner"||m.role==="admin")?0:1;
  const memRow=m=>{
    const tag=m.role==="owner"?"<span class='tag o'>群主</span>":(m.role==="admin"?"<span class='tag a'>管理</span>":"");
    const muted=m.muted?"（禁言中）":"";
    const invLbl=m.invisible?"<span style='color:#8e24aa;font-size:11px'>👻隐身</span>":"";
    let btns="";
    if(m.uid!==state.uid&&isAdmin&&m.role!=="owner"){
      btns+="<button class='row-btn' onclick='groupApi(\"kick\",{gid:"+d.gid+",target:"+m.uid+"})'>踢</button>"
         +"<button class='row-btn' onclick='toggleMute("+d.gid+","+m.uid+","+m.muted+")'>"+(m.muted?"解禁":"禁言")+"</button>";
      if(d.my_role==="owner"){
        btns+="<button class='row-btn' onclick='groupApi(\"admin\",{gid:"+d.gid+",target:"+m.uid+",enable:"+(m.role!=="admin")+"})'>"
           +(m.role==="admin"?"撤管":"设管")+"</button>";}}
    const s=memStatus(m),stLbl=ST_TEXT[s]||ST_TEXT.offline;
    return "<div class='mrow'>"+(ST_COLOR[s]?"<span style='color:"+ST_COLOR[s]+"'>●</span> ":"")
       +"<span class='nick'>"+esc(dnid(m.uid,m.nick))+" "+esc(muted)+" "+invLbl+"</span>"   // R69C9 备注名优先
       +"<span style='color:#999;font-size:11px;margin-left:4px'>"+stLbl+"</span>"+tag+btns+"</div>";};
  const visible=d.members.filter(m=>!(state.hideInvis&&m.invisible));   // R57：按开关过滤
  if(state.memByStatus!==false){                 // R69C12：在线/离开/忙碌/离线 分组
    const cnt={};
    visible.forEach(m=>{const s=memStatus(m);cnt[s]=(cnt[s]||0)+1;});
    ["online","away","busy","offline"].forEach(s=>{
      const grp=visible.filter(m=>memStatus(m)===s);
      if(!grp.length)return;
      grp.sort((a,b)=>memRank(a)-memRank(b)||a.uid-b.uid);
      h+="<div style='margin:6px 0 2px;font-size:11px;font-weight:600;color:"
        +(ST_COLOR[s]||ST_COLOR.offline)+"'>● "+ST_TEXT[s]+"（"+cnt[s]+"）</div>";
      grp.forEach(m=>{h+=memRow(m);});});
  }else{
    visible.sort((a,b)=>memRank(a)-memRank(b)||a.uid-b.uid);
    visible.forEach(m=>{h+=memRow(m);});
  }
  p.innerHTML=h;
  setGroupAv(p.querySelector("#gAv"),d,36);}   // R9H：面板头像（拖过 DOM 挂载后填充）
// R9H：群资料编辑（仅群主/管理员按钮可见；服务器仍强制校验权限）
function setGroupAbout(){                       // 编辑群简介（支持清空）
  const cur=(state.panelDetail&&state.panelDetail.about)||"";
  const t=prompt("输入群简介（≤80 字；留空=清除）",cur);
  if(t!==null)groupApi("about",{gid:state.panelGid,text:t.slice(0,80)});}
function uploadGroupAvatar(){                   // 上传/更换群头像（≤1MB）
  const inp=document.createElement("input");inp.type="file";inp.accept="image/*";
  inp.onchange=()=>{
    const f=inp.files[0];if(!f)return;
    if(f.size>1048576){showStatus("群头像不能超过 1MB");return}
    const rd=new FileReader();
    rd.onload=()=>{
      const b64=String(rd.result).split(",")[1]||"";
      const ext=(f.name.split(".").pop()||"png").toLowerCase().replace(/[^a-z0-9]/g,"");
      const body=Object.assign({token:state.token,action:"avatar_set"},
        {gid:state.panelGid,ext:ext,data:b64});
      fetch("/api/group",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
        .then(r=>r.json()).then(d=>{if(!d.ok){showStatus(d.error||"上传失败");return}
          showStatus("✅ 群头像已更新，已同步全员");});};
    rd.readAsDataURL(f);};
  inp.click();}
function delGroupAvatar(){                      // 清除群头像
  if(!confirm("确认清除该群头像？"))return;
  groupApi("avatar_del",{gid:state.panelGid});}
function toggleHideInvis(){
  state.hideInvis=!state.hideInvis;
  if(state.panelDetail)renderGroupPanel(state.panelDetail);
}
function toggleMemGroup(){   // R69C12：群成员面板「按在线状态分组」开关
  state.memByStatus=(state.memByStatus===false);
  if(state.panelDetail)renderGroupPanel(state.panelDetail);}
function toggleMute(gid,target,on){groupApi("mute",{gid:gid,target:target,duration:on?0:600});}
function setAnnounce(){const t=prompt("输入群公告（清空=清除）");if(t!==null)groupApi("announce",{gid:state.panelGid,text:t});}
function setAnnMode(){   // C9①：仅公告说话模式开关（owner/admin）
  const on=state.panelDetail&&state.panelDetail.announce_mode;
  if(!confirm("确定"+(on?"关闭":"开启")+"「仅公告说话」模式？"))return;
  groupApi("ann_mode",{gid:state.panelGid,on:!on});}
function setGroupSlow(v){   // R70D：群慢速档位（秒，0=关闭；owner/admin，服务端校验）
  groupApi("slow",{gid:state.panelGid,seconds:Number(v)||0});}
function getInvite(){groupApi("invite",{gid:state.panelGid});}                    // R28：取邀请码（SSE 回 group_invite）
function renameGroup(){const n=prompt("输入新群名");if(n)groupApi("rename",{gid:state.panelGid,name:n.slice(0,20)});}  // R28：群改名
function joinByInvite(){const code=prompt("输入 8 位群邀请码");if(code)groupApi("join_invite",{code:code.trim()});}       // R28：凭邀请码入群
function showInviteCode(code){   // R28：弹窗显示邀请码，并尝试复制到剪贴板
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(code||"").catch(()=>{});
  prompt("群邀请码（已尝试复制到剪贴板）",code||"");}
function leaveGroup(){if(state.panelGid&&confirm("确认退出该群？")){groupApi("leave",{gid:state.panelGid});closePanel();}}
function syncGroups(list){
  state.groups=list;state.serverGroups=list;
  renderGroups();
  refreshPanel();
}
// R9H：群状态/群头像回帧 → 把 about/avatar 同步进群对象并重绘列表与面板
function syncGroupProfile(d){
  const gid=d.gid,src=(state.serverGroups.length?state.serverGroups:state.groups)||[];
  const g=src.find(x=>x.gid===gid);
  const avatar=("ext" in d)?(d.ext||""):("avatar" in d?(d.avatar||""):null);
  const about=("about" in d)?(d.about||""):null;
  if(g){
    if(avatar!==null)g.avatar=avatar;
    if(about!==null)g.about=about;
  }
  if(state.panelDetail&&state.panelDetail.gid===gid){
    if(avatar!==null)state.panelDetail.avatar=avatar;
    if(about!==null)state.panelDetail.about=about;
    renderGroupPanel(state.panelDetail);
  }
  renderGroups();}
function closePanel(){state.panelGid=null;$("#apanel").style.display="none";}
function renderRead(){
  const key=convKey();const recs=state.reads[key]||{};
  document.querySelectorAll("#msgs .msg").forEach(node=>{
    const rd=node.querySelector(".rd");
    if(!rd)return;
    if(node.dataset.own==="1"){
      const seq=+node.dataset.seq||0;
      // C9②：群@(所有人)消息显示「✓ N/M 已读」逐人统计
      const isGroupAt=state.cur&&state.cur.type==="group"&&node.classList.contains("evb")&&state.groupTotal>1;
      const readN=isGroupAt?Object.keys(recs).filter(u=>u!=state.uid&&recs[u]>=seq).length:0;
      if(isGroupAt&&readN>0){
        rd.textContent="✓ "+readN+"/"+state.groupTotal+" 已读";
        rd.style.cursor="pointer";
        rd.title="点击查看谁已读（N/M）";
        rd.onclick=()=>showReadDetail(seq);
      }else{
        const anyRead=Object.keys(recs).some(u=>u!=state.uid&&recs[u]>=seq);
        if(anyRead){
          rd.textContent="✓ 已读";
          rd.style.cursor="pointer";
          rd.title="点击查看谁已读";
          rd.onclick=()=>showReadDetail(seq);   // R33③：点击弹已读成员
        }else{rd.textContent="";rd.onclick=null;}
      }
    }else{rd.textContent="";}
  });
}
function showReadDetail(seq){   // R33③：已读详情 → 列出读到本条的成员；群会话用 /api/readers 逐人统计（C9②）
  const isGroup=state.cur&&state.cur.type==="group";
  const body={token:state.token,key:convKey()};
  if(isGroup)body.seq=seq;
  fetch(isGroup?"/api/readers":"/api/read_detail",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"获取失败");return}
      if(isGroup){
        const read=(d.members||[]).map(x=>x.uid===state.uid?"我":x.nick);
        const unread=(d.unread||[]).map(x=>x.uid===state.uid?"我":x.nick);
        if(!read.length){showStatus("还没有人已读");return}
        let s="👀 已读 "+d.count+"/"+d.total+"："+read.slice(0,8).join("、")+(read.length>8?"…":"");
        if(unread.length)s+="　⚠未读:"+unread.slice(0,6).join("、")+(unread.length>6?"…":"");
        showStatus(s);
      }else{
        const names=(d.readers||[]).filter(x=>+x.seq>=seq)
          .map(x=>x.uid===state.uid?"我":x.nick);
        if(!names.length){showStatus("还没有人已读");return}
        showStatus("👀 已读："+names.slice(0,8).join("、")+(names.length>8?"…":""));
      }});}
function markRead(){
  const c=state.cur,elt=$("#msgs");
  if(c.type==="group"&&!state.meIn[c.gid])return;
  const nodes=elt.querySelectorAll(".msg");let last=0;
  // 只看非自己消息的 seq 作为已读线
  nodes.forEach(n=>{if(n.dataset.own!=="1"&&+n.dataset.seq>last)last=+n.dataset.seq;});
  if(!last)return;
  const body={token:state.token,channel:c.type,seq:last};
  if(c.type!=="public")body.to=c.gid||c.uid;
  fetch("/api/read",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
    .then(r=>r.json()).catch(()=>{});}
function syncMeInFromGroups(list){state.meIn={};Object.keys(list||state.serverGroups||{}).forEach(()=>{});}
// 由 detail 决定成员关系；进入群时拉 detail 即可。这里 meIn 由 detail 设置
function matchActive(e){
  if(e.channel==="public")return state.cur.type==="public";
  if(e.channel==="group")return state.cur.type==="group"&&e.to===state.cur.gid;
  if(e.channel==="private")return state.cur.type==="private"&&
    ((e.to===state.uid&&e.uid===state.cur.uid)||(e.to===state.cur.uid&&e.uid===state.uid));
  return false}
function dayStr(ts){const d=new Date(ts*1000);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");}
function dayLabel(ts){                            // R68：今天/昨天/N天前/日期（对齐桌面端）
  const d=new Date(ts*1000),n=new Date();
  const d0=new Date(d.getFullYear(),d.getMonth(),d.getDate());
  const n0=new Date(n.getFullYear(),n.getMonth(),n.getDate());
  const diff=Math.round((n0-d0)/86400000);
  if(diff<=0)return "今天";
  if(diff===1)return "昨天";
  if(diff<7)return diff+"天前";
  return dayStr(ts)+" 星期"+"日一二三四五六".charAt(d.getDay());}
function addDateSep(ts){                          // R55-9：跨天插入日期分隔线
  const ds=dayStr(ts);
  if(state.lastDay===ds)return;
  state.lastDay=ds;
  const sep=document.createElement("div");sep.className="daysep";
  sep.innerHTML="<span>"+dayLabel(ts)+"</span>";
  $("#msgs").appendChild(sep);
}
function addMsg(e,self){
  if(kwHit(e)&&!inDnd()){requestNotif();showNotification(e);}   // R60：关键词命中 → 强制系统通知（勿扰仍最高优先）
  if(e.thread_root!=null){threadReply(e);return}   // R34：话题回复 → 内联进根消息折叠块
  const box=document.createElement("div");box.className="msg"+(self?" self":"")+(e.everyone?" evb":"");
  const enk=dnid(e.uid,e.nick);              // R69C9 备注名优先
  const who=enk+(self?"（我）":"");
  box.dataset.seq=e.seq||"";box.dataset.own=self?1:0;
  let key=e.key||"public";
  if(e.channel==="private"){const pr=(e.uid===state.uid?e.to:e.uid);key=convKey("private",pr);}
  else if(e.channel==="group"){key="group:"+(e.to!=null?e.to:"");}
  box.dataset.key=key;
  let body="";
  if(e.poll){body=pollHtml(e);}     // R26A 投票气泡
  else if(e.file){            // R23 图片/文件消息
    const f=e.file,dl="/api/file?fid="+f.fid;
    if(f.kind==="image"){
      body="<div class='bub'><img class='mimg' src='"+dl+"' title='点击查看大图' onclick='lightbox(\""+dl+"\")'></div>";
    }else{
      body="<div class='bub file'><a href='"+dl+"' download='"+esc(f.name)+"'>📎 "+esc(f.name)+"（"+fmtSize(f.size)+"）</a></div>";
    }
  }
  else if(e.voice){              // R63（任务5）：语音气泡——Web 端无原生 P2P 语音通道，仅展示时长
    const d=Math.round((+e.duration||0)*10)/10;
    let suf=""+d;if(Number.isInteger(d))suf=""+d;
    body="<div class='bub voice' title='网页端暂无法播放本地录制的 P2P 语音（仅显示时长）'>"
      +"<span class='vmic'>🎙</span> <span class='vtxt'>语音消息</span>"
      +"<span class='vdur'>"+suf+" 秒</span></div>";
  }
  else if(e.fp){                  // R43B1 合并转发卡：details 折叠块（fp={n,items[]} 服务器白名单透传）
    let rows="";
    (e.fp.items||[]).forEach(it=>{
      rows+="<div class='it'><span class='n'>"+esc(it.nick||"?")+"</span>"
        +"<span class='ts'>"+(it.ts?fmtTime(it.ts):"")+"</span>"
        +"<div class='t'>"+fmtText(it.text||"")+"</div></div>";
    });
    body="<div class='bub'><details class='fwd'><summary>📚 合并转发 · "
      +(+e.fp.n||(e.fp.items||[]).length)+" 条消息（点击展开）</summary>"+rows+"</details></div>";
  }
  else if(e.card){                // R71 联系人名片：可点小卡（服务器白名单透传 uid+nick）
    const cu=+e.card.uid||0,cn=e.card.nick||("用户"+cu);
    body="<div class='bub cc' data-card-uid='"+cu+"' data-card-nick=\""+esc(cn)
      +"\" title='点击查看资料'><span class='ccav'></span>"
      +"<span class='ccn'>👤 "+esc(cn)+"</span><span class='ccs'>联系人名片</span></div>";
  }
  else if(e.text!==undefined||e.sticker){   // 纯表情消息服务器只带 sticker 无 text → 同样进气泡
    // R30C：整条消息就是单个自定义贴纸 → 大图渲染；普通文本走 fmtText（贴纸内联 + hashtag）
    const solo=(e.text||"").trim().match(/^\[:([A-Za-z0-9_]{1,24}):\]$/);
    if(solo&&state.customStickers[solo[1]]){
      body="<div class='bub'><img class='cst big' src='/api/sticker/"+encodeURIComponent(solo[1])+"' title=':"+solo[1]+":'></div>";
    }else if(e.disguise){                    // R70E 消息伪装：风格外观 + 正文遮盖
      body=disguiseHtml(e);
    }else{
      body="<div class='bub'>"+(e.sticker?"<div class='st'>"+esc(state.stickers[e.sticker]?state.stickers[e.sticker].emoji:":"+e.sticker+":")+"</div>":"")+(e.rich&&e.rich.length?richHtml(e.rich):fmtText(e.text||""))+"</div>";
    }
  }
  if(e.preview)body+="<div class='pv'>"+pvHtml(e.preview)+"</div>";  // R26D 链接预览卡片
  box.innerHTML="<span class='msgav' data-uid='"+e.uid+"' data-nick='"+esc(enk||"")+"'></span><div class='who'>"+(e.everyone?"<span class='evtag' title='群内@全体通知'>📣全体</span>":"")+esc(who)+" "+fmtTime(e.ts)+(e.burn?" <span class='burn' title='阅后即焚：全体读完自动删除'>🔥</span>":"")+(e.edited?" <span class='edtag'"+(e.edits&&e.edits.length?" title='点击查看编辑历史' onclick='showEdits("+(e.seq||0)+")'":"")+">（已编辑）</span>":"")+"</div>"+body+"<div class='rd'></div>";
  if(e.uid!=null)setAv(box.querySelector(".msgav"),e.uid,enk||"?",30);   // R52：消息头像
  box.__raw={nick:enk||"?",text:e.voice?("🎙 语音消息 · "+(+e.duration||0)+" 秒"):(e.text!==undefined?String(e.text):""),seq:e.seq||0,sticker:e.sticker||null,uid:e.uid,edits:e.edits||null,disguise:e.disguise||null,card:e.card||null};   // R41G：引用快照源 + R60 多选快照 + R70B 编辑历史 + R70E 伪装 + R71 名片
  if(e.card)box.__raw.text="👤 名片："+(e.card.nick||e.card.uid);
  const cc=box.querySelector(".bub.cc");       // R71 名片：头像是占位符，点击开资料卡
  if(cc){
    ensureFeatureCss();
    const cu=+cc.dataset.cardUid||0;
    setAv(cc.querySelector(".ccav"),cu,cc.dataset.cardNick||"?",30);
    cc.onclick=ev=>{ev.stopPropagation();userCard(cu);};
  }
  if(curIsChannel()&&!e.deleted)ensureTh(box);   // R71 频道：贴下始终留「💬 评论」入口
  // R60 多选：悬停勾选钮 + 提示文字；ctrl/cmd+点击整行切换选中
  if(e.seq&&!e.deleted){
    const mk=document.createElement("b");mk.className="mulsel";mk.title="多选（Ctrl+点击行另可勾选）";mk.textContent="◻";
    mk.onclick=ev=>{ev.stopPropagation();ev.preventDefault();toggleSel(box);};
    box.appendChild(mk);
    box.onclick=ev=>{if((ev.ctrlKey||ev.metaKey)){toggleSel(box);}};
    box.ondblclick=ev=>{                          // R68 双击消息快速引用（对齐微信 PC）
      if(state.selSet&&state.selSet.size)return;
      ev.preventDefault();startReply(Number(box.dataset.seq),box);};
  }
  if(e.reply){                                     // R41G：引用前缀块（可点跳原消息）
    box.__reply=e.reply;
    const bub=box.querySelector(".bub");
    const qh=replyHtml(e.reply);
    if(bub)bub.insertAdjacentHTML("afterbegin",qh);
  }
  box.__reacts=e.reactions||{};                    // R27：回应快照（悬浮条标"我已回"）
  box.insertAdjacentHTML("beforeend",reactHtml(e.seq,box.__reacts));
  if(e.kb){                                       // R46：bot inline 键盘按钮
    box.insertAdjacentHTML("beforeend",kbHtml(e.uid,e.kb));}
  if(e.seq){                                       // R27：hover 浮出快速回应条
    box.onmouseenter=()=>showQuick(e.seq,box);
    box.onmouseleave=()=>{const q=box.querySelector(".qb");if(q)q.remove();};
    // R51：撤回——自己消息任何频道可删；私聊中对方消息也可删（scope=both）
    // R53：管理员可撤回任何频道/任何人的消息
    const me=e.uid===state.uid;
    if(!e.deleted&&(me||state.cur.type==="private"||state.is_admin)){
      const x=document.createElement("b");x.className="xdel";x.title=me?"撤回":(state.is_admin?"管理员撤回":"撤回对方消息");
      x.textContent="✕";
      x.onclick=()=>delMsg(e.seq,me?"self":"both");
      box.querySelector(".rd").appendChild(x);
    }
    if(!e.deleted&&me&&!e.poll&&!e.file&&!e.fp&&!e.sticker){   // R55-3：编辑——仅自己的纯文本消息
      const x=document.createElement("b");x.className="xdel";x.title="编辑";
      x.textContent="✎";
      x.onclick=()=>startEdit(e);
      box.querySelector(".rd").appendChild(x);
    }}
  // 功能②：消息收藏/取消（localStorage 本地，跨会话聚合，点击徽标可看列表）
  if(e.seq&&!e.deleted){
    const sk=favMsgKey(e.seq);
    const sb=document.createElement("b");sb.className="xdel";sb.title="⭐收藏/取消收藏消息";
    sb.textContent=favMsgHas(e.seq)?"★":"☆";
    sb.onclick=()=>{favMsgToggle(e.seq,e);sb.textContent=favMsgHas(e.seq)?"★":"☆";};
    box.querySelector(".rd").appendChild(sb);
  }
  if(e.ts)addDateSep(e.ts);                          // R55-9：跨天日期分隔线
  $("#msgs").appendChild(box);scrollToBottom(false); // 吸底：仅当用户已在底部时才自动滚（上翻阅读时不动）
  refreshQuoteBadges();                              // 功能①：重算「被引用 N」徽标
  if(state.cur.type!==null)markReadDelay();}
let _markTimer=null;
function markReadDelay(){clearTimeout(_markTimer);_markTimer=setTimeout(markRead,250);}
function findMsg(seq){
  let nd=null;document.querySelectorAll("#msgs .msg").forEach(n=>{if(n.dataset.seq==String(seq))nd=n;});return nd;}
// 功能①：扫描已渲染消息统计「被引用 N」，为目标消息挂/撤徽标；点徽标高亮所有引用行
function refreshQuoteBadges(){
  ensureFeatureCss();
  const cnt={},refs={};
  document.querySelectorAll("#msgs .msg").forEach(n=>{
    const r=n.__raw,rp=n.__reply;
    if(r&&rp&&rp.seq&&rp.seq!==(r.seq||0)&&n.dataset.seq){cnt[rp.seq]=(cnt[rp.seq]||0)+1;refs[rp.seq]=refs[rp.seq]||[];refs[rp.seq].push(n);}});
  document.querySelectorAll("#msgs .quo").forEach(x=>x.remove());
  document.querySelectorAll("#msgs .msg").forEach(n=>{
    const r=n.__raw;if(!r||!r.seq)return;
    const c=cnt[r.seq]||0;
    if(c>0){
      const s=document.createElement("span");s.className="quo";s.textContent="↩"+c;
      s.title="被引用 "+c+" 次（已加载范围内），点击查看引用它的消息";   // C9③：标注统计范围为「已加载」
      s.onclick=ev=>{ev.stopPropagation();const hit=refs[r.seq]||[];hit.forEach(x=>{x.classList.add("hl");setTimeout(()=>x.classList.remove("hl"),1400);});if(hit.length)hit[0].scrollIntoView({behavior:"smooth",block:"center"});};
      n.querySelector(".rd")?n.querySelector(".rd").appendChild(s):n.appendChild(s);
    }});
}
// 功能②：消息收藏（localStorage 本地，无服务端通道，跨会话按时间聚合）
function favMsgArr(){try{return JSON.parse(localStorage.getItem("web_msg_stars_"+(state.uid||0))||"[]")}catch(_e){return[]}}
function favMsgSave(a){if(a.length>200)a=a.slice(a.length-200);try{localStorage.setItem("web_msg_stars_"+(state.uid||0),JSON.stringify(a))}catch(_e){}}
function favMsgHas(seq){return favMsgArr().some(x=>x.seq===seq)}
function favMsgKey(seq){
  const c=state.cur||{};return (c.type==="group"?("group:"+(c.gid||"")):(c.type==="private"?("private:"+(c.uid||"")):("public:"+seq)));}
function favMsgToggle(seq,e){
  let a=favMsgArr();const t=Date.now();
  if(favMsgHas(seq)){a=a.filter(x=>x.seq!==seq);}
  else{
    const c=state.cur||{};const convo=c.type==="group"?"group:"+(c.gid||""):(c.type==="private"?"private:"+(c.uid||""):"public");
    a.push({seq:seq,convo:convo,nick:e.nick||"?",text:(e.voice?("🎙 语音消息 · "+(+e.duration||0)+" 秒"):(String(e.text==null?"":e.text))),ts:t});
  }
  favMsgSave(a);}
function openFavMsgs(){
  ensureFeatureCss();
  const a=favMsgArr();if(!a.length){showStatus("暂无收藏的消息");return}
  const t=document.createElement("div");t.style.cssText="position:fixed;right:12px;bottom:42px;width:300px;max-height:60vh;overflow:auto;background:var(--panel,#fff);color:var(--fg,#222);border:1px solid #ccc;border-radius:10px;box-shadow:0 4px 20px rgba(0,0,0,.25);z-index:99;padding:8px";
  t.innerHTML="<b style='display:block;margin-bottom:6px'>⭐ 我的收藏（"+a.length+"，本地）</b>";
  a.slice().sort((x,y)=>x.ts-y.ts).forEach(x=>{
    const row=document.createElement("div");row.style.cssText="padding:5px 8px;border-radius:6px;cursor:pointer;font-size:13px";row.textContent=("["+x.convo+"] "+x.nick+": "+(x.text||"").replace(/\s+/g," ").slice(0,26));
    row.onclick=()=>{t.remove();jumpFavMsg(x);};
    row.onmouseenter=()=>row.style.background="var(--qb,#eee)";row.onmouseleave=()=>row.style.background="";
    t.appendChild(row);});
  const close=()=>t.remove();
  t.addEventListener("click",ev=>{ev.stopPropagation();});
  document.body.appendChild(t);
  setTimeout(()=>{document.body.onclick=close;},0);document.body.onclick=close;
}
// 功能②：跳转到收藏消息——若当前会话不符提示（跨会话需重新加载历史，此处做尽力跳序）
function jumpFavMsg(x){
  const c=state.cur||{};
  const curKey=c.type==="group"?"group:"+(c.gid||""):(c.type==="private"?"private:"+(c.uid||""):"public");
  if(curKey!==x.convo){showStatus("收藏消息在其它会话「"+x.convo+"」，请切换后查看（网页端暂不自动切会话）");return}
  const nd=findMsg(x.seq);if(!nd){showStatus("原消息不在当前视图（可能已撤回或未加载）");return}
  nd.scrollIntoView({behavior:"smooth",block:"center"});nd.classList.add("hl");setTimeout(()=>nd.classList.remove("hl"),1400);}
function updateMsg(d){
  const nd=findMsg(d.seq);if(!nd)return;
  const bub=nd.querySelector(".bub");if(!bub)return;
  nd.__raw.text=d.text==null?"":d.text;nd.__raw.rich=d.rich;nd.__raw.edited=true;   // R55-3：回写原始数据，二次编辑载入最新文本
  if(d.edits&&d.edits.length)nd.__raw.edits=d.edits;   // R70B：编辑历史版本
  const edc=d.edits&&d.edits.length?" title='点击查看编辑历史' onclick='showEdits("+(d.seq||0)+")'":"";
  const _dg=nd.__raw.disguise;
  bub.innerHTML=replyHtml(nd.__reply)+(d.rich&&d.rich.length?richHtml(d.rich):fmtText(d.text==null?"":d.text))+"<span class='edtag' style='color:var(--dim);font-size:11px'"+edc+"> （已编辑）</span>";
  if(_dg)bub.insertAdjacentHTML("afterbegin",(disHdr(_dg)?"<div class='dishdr'>"+esc(disHdr(_dg))+"</div>":""));   // R70E：编辑后保留伪装表头
}
function showEdits(seq){                          // R70B：编辑历史弹层（逐版本列出）
  const nd=findMsg(seq);if(!nd)return;
  const eds=(nd.__raw&&nd.__raw.edits)||[];
  let h="<div style='min-width:280px;max-width:520px;max-height:70vh;overflow:auto;background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:14px;padding:12px 14px'>"
    +"<div style='font-size:13px;color:var(--dim);margin-bottom:8px'>编辑历史 · "+eds.length+" 个更早版本 <b style='float:right;cursor:pointer' class='edx'>✕</b></div>";
  eds.forEach((s,i)=>{h+="<div style='border-top:1px solid var(--line);padding:8px 0'><div style='font-size:11px;color:var(--dim)'>版本 "+(i+1)+" · "+esc(s.ts?fmtTime(s.ts):"?")+"</div><div style='font-size:14px;white-space:pre-wrap;word-break:break-word'>"+esc(String(s.text||"（空）"))+"</div></div>";});
  h+="<div style='border-top:1px solid var(--line);padding:8px 0;background:rgba(0,0,0,.03)'><div style='font-size:11px;color:var(--dim)'>当前版本</div><div style='font-size:14px;white-space:pre-wrap;word-break:break-word'>"+esc(String((nd.__raw&&nd.__raw.text)||"（空）"))+"</div></div></div>";
  const m=document.createElement("div");m.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  m.innerHTML=h;document.body.appendChild(m);
  m.onclick=ev=>{if(ev.target===m||ev.target.classList.contains("edx"))m.remove();};}
function replyHtml(q){                           // R41G：引用前缀块（seq 可点 → 跳原消息）
  if(!q)return "";
  const qt=String(q.text||"").replace(/\s+/g," ").slice(0,80);
  return "<div class='rq"+(q.seq?" j":"")+"'"+(q.seq?" onclick='jumpSeq("+Number(q.seq)+")'":"")
    +">↩ "+esc(q.nick||"?")+": "+esc(qt)+"</div>";}
function jumpSeq(seq){                           // R41G：引用点击 → 滚动定位 + 短暂高亮
  const nd=findMsg(seq);
  if(!nd){showStatus("原消息不在当前视图（可能已撤回或未加载）");return}
  nd.scrollIntoView({behavior:"smooth",block:"center"});
  nd.classList.add("hl");
  setTimeout(()=>nd.classList.remove("hl"),1400);}
// ---- R71 消息永久链接：位置形如 #<会话键>/<seq>（桌面端「🔗 复制消息链接」生成）----
function parseDeepLink(){
  const h=String(location.hash||"").replace(/^#/,"");
  const i=h.lastIndexOf("/");
  if(i<=0)return null;
  const seq=parseInt(h.slice(i+1),10);
  if(!seq)return null;
  const key=h.slice(0,i);
  let c=null;
  if(key==="public")c={type:"public"};
  else if(key.indexOf("group:")===0)c={type:"group",gid:+key.slice(6)};
  else if(key.indexOf("private:")===0){
    const p=key.split(":"),a=+p[1],b=+p[2];
    c={type:"private",uid:(state.uid===a?b:a)};}
  if(!c||!c.uid&&c.type==="private")return null;
  return {convo:c,seq:seq};}
function gotoDeepLink(){
  const t=parseDeepLink();
  if(!t)return false;
  history.replaceState(null,"",location.pathname+location.search);   // 消费后抹掉 hash，免得刷新反复定位
  selectChannel(t.convo);
  let tries=0;                                    // 历史为异步拉取 → 轮询等目标行出现
  const timer=setInterval(()=>{
    if(findMsg(t.seq)){clearInterval(timer);jumpSeq(t.seq);return}
    if(++tries>25){clearInterval(timer);showStatus("消息不存在或已超出保留期");}
  },150);
  return true;}
window.addEventListener("hashchange",()=>gotoDeepLink());
function eraseMsg(d){
  const nd=findMsg(d.seq);if(!nd)return;
  nd.querySelectorAll(".bub,.react,.pv,.rr,.qb,.th").forEach(x=>x.remove());
  nd.querySelector(".rd")&&nd.querySelector(".rd").remove();
  const b=document.createElement("div");b.className="bub ed";b.textContent="（已撤回）";
  nd.appendChild(b);refreshQuoteBadges();}
// ---- R34 群内话题：根消息下的「N 条回复」内联折叠块 ----
function ensureTh(root){
  let th=root.querySelector(".th");
  if(!th){
    root.__thr=root.__thr||[];
    th=document.createElement("div");th.className="th";th.dataset.root=root.dataset.seq||"";
    th.onclick=ev=>{if(ev.target===th)toggleTh(th,root);};   // R71：仅点徽标本体才折叠（避免点回复框/发送按钮误收起）
    root.insertBefore(th,root.querySelector(".rd"));
  }
  if(!root.__thr)root.__thr=[];
  return th;}
function threadReply(e){
  const root=findMsg(e.thread_root);if(!root)return;   // 根不在视图（历史未载）→ 忽略
  ensureTh(root);
  root.__thr.push(e);
  const th=root.querySelector(".th");
  th.innerHTML=thHtml(root);
  if(th.classList.contains("open"))renderThOpen(th,root);}  // 展开态实时追加
function thHtml(root){
  const n=(root.__thr||[]).length;
  return n?("💬 "+n+" 条回复"):"💬 评论";}   // R71：频道贴 0 条评论时也作入口（文案「💬 评论」）
function toggleTh(th,root){
  const open=th.classList.toggle("open");
  if(!open){th.innerHTML=thHtml(root);return}
  renderThOpen(th,root);
  const b={token:state.token,channel:state.cur.type,root_seq:th.dataset.root};
  if(state.cur.type!=="public")b.to=state.cur.uid||state.cur.gid;
  fetch("/api/thread",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)})
    .then(r=>r.json()).then(d=>{
      if(!d.ok)return;
      root.__thr=d.msgs||[];                       // 服务器环形为准（覆盖换端/丢帧）
      th.innerHTML=thHtml(root);
      renderThOpen(th,root);});}
function renderThOpen(th,root){
  let h="<div class='thr'>";
  (root.__thr||[]).slice().sort((a,b)=>(a.seq||0)-(b.seq||0)).forEach(m=>{
    h+="<div class='tli'>"+esc(m.uid!=null?dnid(m.uid,m.nick):(m.nick||"?"))+": "+fmtText(m.text||"")+"</div>";});
  h+="</div><div class='tin'><input placeholder='回复话题…'><button>发送</button></div>";
  th.innerHTML=h;
  const inp=th.querySelector("input");
  const doSend=()=>{
    const t=inp.value.trim();if(!t)return;
    const b={token:state.token,channel:state.cur.type,text:t,thread_root:+th.dataset.root,rich:richSegs(t)};
    if(state.cur.type!=="public")b.to=state.cur.uid||state.cur.gid;
    fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});
    inp.value="";};
  th.querySelector("button").onclick=doSend;
  inp.addEventListener("keydown",ev=>{if(ev.key==="Enter")doSend()});}
// ---- R27 表情回应扩展：渲染药丸 / 点击切换 / hover 快速条 / SSE 更新 ----
const QUICK_EMOJIS=["👍","❤️","😂","😮","🔥"];
function reactHtml(seq,reactions){
  const rs=Object.entries(reactions||{}).sort((a,b)=>Object.keys(b[1]).length-Object.keys(a[1]).length);
  if(!rs.length)return "";
  let h="<div class='rr'>";
  rs.forEach(([emoji,users])=>{
    const cnt=Object.keys(users||{}).length;if(!cnt)return;
    const mine=users[state.uid]!==undefined;
    h+="<span class='react"+(mine?" mine":"")+"' data-e='"+esc(emoji)+"' onclick='reactToggle("+seq+",this)'>"+esc(emoji)+" "+cnt+"</span>";
  });
  return h+"</div>";
}
function reactToggle(seq,el){
  const emoji=el.getAttribute("data-e");
  const on=!el.classList.contains("mine");
  postReaction(seq,emoji,on);
}
// ---- R46：bot inline 键盘（kb=[[{t,c}],...]，点按钮=向 bot 发送指令文本） ----
function kbHtml(uid,kb){
  let h="";
  (kb||[]).forEach(row=>{
    h+="<div class='kbrow'>";
    (row||[]).forEach(b=>{
      const cmd=String(b.c||"")
        .replace(/\\/g,"\\\\")     // JS 字符串：先转义反斜杠
        .replace(/'/g,"\\x27")     // 再用 \x27 表达单引号，防 onclick 注入
        .replace(/"/g,"\\x22")
        .replace(/&/g,"&amp;").replace(/</g,"&lt;");   // HTML 属性安全
      h+="<button class='kbtn' onclick='kbClick("+Number(uid)+",\""+cmd+"\")'>"+esc(b.t||"")+"</button>";});
    h+="</div>";});
  return h;}
function kbClick(uid,cmd){
  if(state.cur.type!=="private"||state.cur.uid!==uid)
    selectChannel({type:"private",uid:uid});          // 不在 bot 会话 → 先切过去
  fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,channel:"private",to:uid,text:cmd})})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"发送失败")}).catch(()=>{});}
function showQuick(seq,box){
  if(!seq||box.querySelector(".qb")||box.querySelector(".ed"))return;
  const rs=box.__reacts||{};
  let h="<div class='qb'>";
  QUICK_EMOJIS.forEach(e=>{
    const mine=rs[e]&&rs[e][state.uid]!==undefined;
    h+="<b class='"+(mine?"mine":"")+"' data-e='"+e+"' onclick='quickToggle(this)'>"+e+"</b>";
  });
  h+="<b class='rp' title='引用回复' onclick='startReply("+seq+",this)'>↩</b>";   // R41G：引用入口
  if((state.cur.type==="private"||state.cur.type==="group")&&box.__raw&&box.__raw.uid!=null){
    h+="<b class='rp' title='拍一拍' onclick='nudgeMsg(this)'>👋</b>";}          // R67 拍一拍入口
  if(state.cur.type==="private"||state.cur.type==="group"){
    h+="<b class='rp' title='窗口抖动' onclick='shakeMsg(this)'>📳</b>";}         // R68 窗口抖动入口
  h+="<b class='rp' title='提醒我' onclick='remindMsg(this)'>⏰</b>";            // R68 消息提醒入口
  box.insertAdjacentHTML("afterbegin",h+="</div>");
}
function startReply(seq,el){                     // R41G：设置引用态 + 输入区上方预览条
  const box=el.closest(".msg"),raw=box.__raw||{};
  state.reply={seq:+seq,nick:raw.nick,text:raw.text};
  $("#rprev").textContent=(raw.nick||"?")+": "+String(raw.text||"").replace(/\s+/g," ").slice(0,60);
  $("#rbar").style.display="flex";$("#text").focus();}
function cancelReply(){state.reply=null;$("#rbar").style.display="none";}
function cancelBar(){if(state.editSeq!=null)cancelEdit();else cancelReply();}   // R55-3：✕ 同时退出编辑态（防下一条误发成编辑）
// ---- R55-3 消息编辑：✎ 载入输入框 → send 走 /api/edit ----
function startEdit(e){
  cancelReply();                                    // 编辑态退出引用态，防状态串扰
  state.editSeq=+e.seq;
  const t=$("#text");t.value=e.text!=null?String(e.text):"";t.focus();
  $("#rbar").style.display="flex";$("#rprev").textContent="✎ 正在编辑消息 #"+e.seq+"（Enter 保存）";}
function cancelEdit(){
  if(state.editSeq==null)return;
  state.editSeq=null;$("#text").value="";$("#rbar").style.display="none";growTextArea();}
function quickToggle(el){
  const box=el.closest(".msg");
  postReaction(Number(box.dataset.seq),el.getAttribute("data-e"),!el.classList.contains("mine"));
}
function postReaction(seq,emoji,on){
  fetch("/api/reaction",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,seq:seq,emoji:emoji,on:on})})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"回应失败")});
}
function nudgeMsg(el){                        // R67 拍一拍：向 /api/nudge 发帧，成功本地乐观渲染
  const box=el.closest(".msg"),target=box.__raw.uid;if(target==null)return;
  const c=state.cur,body={token:state.token,channel:c.type,target:target};
  if(c.type!=="public")body.to=c.uid||c.gid;
  fetch("/api/nudge",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"拍一拍失败");return;}
      addNudge(state.nick+" 拍了拍 "+(target===state.uid?"自己":(box.__raw.nick||"ta")));});
}
function shakeMsg(el){                        // R68 窗口抖动：向 /api/shake 发帧，成功本地提示
  const box=el.closest(".msg"),c=state.cur;
  const body={token: state.token, channel: c.type};
  if(c.type!=="public")body.to=c.uid||c.gid;
  fetch("/api/shake",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"窗口抖动失败");return;}
      shakeWindow();addShake("你发送了窗口抖动");});
}
function shakeWindow(){                       // R68 本窗口抖动动画（CSS keyframes，~0.6s）
  const el=document.body;if(!el)return;
  el.classList.remove("shaking");void el.offsetWidth;el.classList.add("shaking");
  setTimeout(()=>el.classList.remove("shaking"),700);}
// ---- R68 消息「提醒我」：localStorage 持久化 + 定时检查 → 系统通知 ----
function loadReminders(){try{return JSON.parse(localStorage.getItem("web_reminders")||"[]")||[]}catch(e){return[]}}
function saveReminders(l){try{localStorage.setItem("web_reminders",JSON.stringify(l))}catch(e){}}
function remindMsg(el){                        // 给某条消息设提醒（分钟数，1-1440）
  const box=el.closest(".msg"),raw=box.__raw||{};
  const s=prompt("几分钟后提醒你？（1-1440）","5");if(s===null)return;
  const m=parseInt(s,10);if(!(m>=1&&m<=1440)){showStatus("请输入 1-1440 分钟");return;}
  const l=loadReminders();
  l.push({at:Date.now()+m*60000,nick:raw.nick||"有人",text:String(raw.text||"")});
  saveReminders(l);
  addSys("⏰ 已设置提醒（"+m+" 分钟后）");
}
function reminderTick(){                       // 到点：系统通知 + 提示音 + 会话内提示
  const now=Date.now(),l=loadReminders(),keep=[];
  l.forEach(r=>{
    if((r.at||0)<=now){
      const msg="⏰ 提醒："+(r.nick||"有人")+":"+String(r.text||"").replace(/\s+/g," ").slice(0,40);
      try{if("Notification"in window&&Notification.permission==="granted"){new Notification("⏰ 摸鱼助手提醒",{body:msg});}}catch(e){}
      playSound();addSys(msg);showStatus(msg);
    }else{keep.push(r);}
  });
  if(keep.length!==l.length)saveReminders(keep);
}
setInterval(reminderTick,20000);
function updateReactions(d){
  const nd=findMsg(d.seq);if(!nd)return;
  if(d.reactions)nd.__reacts=d.reactions;
  // R33②：增量加/摘单药丸（只动 .rr，不重建整块，quick bar 与选中态不闪）
  if(d.emoji&&d.actor!==undefined){
    const rs=nd.__reacts||(nd.__reacts={});
    const b=rs[d.emoji]||(rs[d.emoji]={});
    if(d.on)b[d.actor]=Date.now()/1000;else delete b[d.actor];
    if(!Object.keys(b).length)delete rs[d.emoji];
  }
  const old=nd.querySelector(".rr");if(old)old.remove();
  const html=reactHtml(d.seq,nd.__reacts);
  if(html)nd.insertAdjacentHTML("beforeend",html);}
// ---- R26A 投票 / R26D 链接预览 ----
function pollHtml(e){
  const p=e.poll||{},opts=p.options||[],votes=p.votes||{};
  const st=p.state||null;
  const anon=!!p.anonymous,multi=!!p.multi,quiz=!!p.quiz;   // R70C
  let mine=[],counts=null,total=0,correct=null,end=p.end||0;
  if(st){
    counts=(st.counts||[]).slice();while(counts.length<opts.length)counts.push(0);
    total=(st.total!=null)?st.total:counts.reduce((a,b)=>a+b,0);
    mine=st.mine||[];correct=(st.correct!=null)?st.correct:null;end=st.end||end;
  }else{
    counts=opts.map(()=>0);const by={};
    Object.keys(votes).forEach(u=>{const v=votes[u];const arr=Array.isArray(v)?v:[v];
      const idx=arr.map(Number);by[+u]=idx;
      idx.forEach(x=>{if(x>=0&&x<opts.length)counts[x]++;});});
    total=counts.reduce((a,b)=>a+b,0);
    mine=by[state.uid]||(Array.isArray(p.mine)?p.mine.map(Number):[]);   // 匿名历史只回本人 mine
    correct=(p.correct!=null)?p.correct:null;
  }
  if(!mine.length&&votes&&Object.keys(votes).length&&state.uid!=null){
    Object.keys(votes).forEach(u=>{if(+u===+state.uid){const v=votes[u];
      mine=(Array.isArray(v)?v:[v]).map(Number);}});}
  const ended=Date.now()/1000>=end;
  state.pollData[e.seq]={question:p.question,options:opts,end:end,votes:votes,
    anonymous:anon,multi:multi,quiz:quiz,state:st};
  let tags="";if(anon)tags+="🕶 匿名 ";if(multi)tags+="☑ 多选 ";if(quiz)tags+="🎯 测验 ";
  let h="<div class='bub poll'><div class='q'>🗳 "+esc(p.question||"投票")
    +(tags?("<span class='cnt'>"+tags+"</span>"):"")+"</div>";
  opts.forEach((o,i)=>{
    const cnt=counts[i]||0;
    const pct=total?Math.round(cnt*100/total):0;
    const sel=mine.indexOf(i)>=0;
    let res="";
    if(quiz&&correct!=null){if(i===+correct)res=" <b>✅正确答案</b>";else if(sel)res=" <b>❌选错</b>";}
    h+="<div class='opt"+(sel?" mine":"")+"'"+(ended?"":" onclick='pollVote("+e.seq+","+i+")'")+">"
      +"<div class='bar' style='width:"+pct+"%'></div>"
      +"<span>"+esc(o)+(sel?" <b>✓</b>":"")+"</span>"+res
      +(total?("<span class='cnt'>"+cnt+"票 "+pct+"%</span>"):"")+"</div>";
  });
  h+="<div class='st'>"+(ended?"已结束 · 共 "+total+" 票":"剩余"+fmtLeft(end)+" · 共 "+total+" 票")+"</div></div>";
  return h;
}
function fmtLeft(end){
  const s=Math.max(0,Math.floor(end-Date.now()/1000));
  if(s>=3600)return Math.floor(s/3600)+" 小时";
  if(s>=60)return Math.floor(s/60)+" 分钟";
  return Math.max(1,s)+" 秒";
}
function pvHtml(p){
  let h="";
  if(p.domain)h+="<div class='d'>🔗 "+esc(p.domain)+"</div>";
  if(p.title)h+="<div class='t'>"+esc(p.title)+"</div>";
  if(p.desc)h+="<div class='s'>"+esc(p.desc)+"</div>";
  return h;
}
function pollVote(seq,option){
  fetch("/api/poll",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,action:"vote",seq:seq,option:option})})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"投票失败")});
}
function updatePoll(d){
  const p=state.pollData[d.seq];if(!p)return;
  const nd=findMsg(d.seq);if(!nd)return;
  const old=nd.querySelector(".bub.poll");if(!old)return;
  if(d.counts!==undefined||d.mine!==undefined||d.correct!==undefined){   // R70C 新形状
    p.state=Object.assign({},p.state||{});
    ["counts","total","mine","correct","end"].forEach(k=>{if(k in d)p.state[k]=d[k];});
  }else{p.votes=d.votes||{};}
  const nb=document.createElement("div");nb.innerHTML=pollHtml({seq:d.seq,poll:p});
  old.replaceWith(nb.firstChild);}
function updatePreview(d){
  const nd=findMsg(d.seq);if(!nd)return;
  if(nd.querySelector(".pv"))return;
  const dv=document.createElement("div");dv.className="pv";dv.innerHTML=pvHtml(d.preview||{});
  nd.appendChild(dv);}
function sendPoll(){
  const q=prompt("投票问题：");
  if(!q)return;
  const o1=prompt("选项 1（至少 2 个选项）：");
  if(!o1)return;
  const o2=prompt("选项 2：");
  const o3=prompt("选项 3（可留空）：");
  const options=[o1,o2,o3].filter(x=>x&&x.trim());
  if(options.length<2){showStatus("至少需要两个选项");return}
  // R70C：匿名 / 多选 / 测验
  const anon=confirm("匿名投票？\n\n确定 = 匿名（只显示票数，不显示投票人）");
  const multi=confirm("多选？\n\n确定 = 可投多项（再点一次取消）");
  let quiz=false,correct=0;
  if(confirm("测验？\n\n确定 = 结束前不公布答案，需指定正确项")){
    quiz=true;
    const c=parseInt(prompt("正确选项序号（1 起）：","1"),10);
    if(!(c>=1&&c<=options.length)){showStatus("正确选项序号无效");return}
    correct=c-1;
  }
  const body={token:state.token,action:"create",channel:state.cur.type,
    question:q,options:options,anonymous:anon?1:0,multi:multi?1:0,quiz:quiz?1:0};
  if(quiz)body.correct=correct;
  if(state.cur.type!=="public")body.to=state.cur.uid||state.cur.gid;
  fetch("/api/poll",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)}).then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"投票失败")});
}
function refreshPanel(){
  if(state.cur.type!=="group")return;
  const gid=state.cur.gid,token = state.token,navigation=state.navigationRequest;
  const request=state.groupAccessRequest=(state.groupAccessRequest||0)+1;
  state.groupAccessPending=gid;applyRO();
  const current=()=>state.token===token&&state.navigationRequest===navigation&&state.groupAccessRequest===request&&state.cur.type==="group"&&state.cur.gid===gid;
  fetch("/api/group_detail?gid="+gid).then(r=>r.json()).then(d=>{
    if(!current())return;
    state.groupAccessPending=null;
    state.meIn[gid]=!!d.ok&&!!d.member;
    if(!state.meIn[gid]){discardGroupDraft(gid);closePanel();selectChannel({type:"public"},false);showStatus("已不在该群，返回公共聊天");return;}
    const key=convKey("group",gid);
    if(Object.prototype.hasOwnProperty.call(state.drafts,key))writeDraft({type:"group",gid:gid},state.drafts[key],token);
    if(state.panelGid===gid)renderGroupPanel(d);
    applyRO();renderGroups();
  }).catch(()=>{if(current())showStatus("群权限暂无法确认，请重新打开该群");});}
function addSys(t){const d=document.createElement("div");d.className="sys";d.textContent=t;$("#msgs").appendChild(d);scrollToBottom(false)}
function addNudge(t){const d=document.createElement("div");d.className="sys nudge";d.textContent=t;$("#msgs").appendChild(d);scrollToBottom(false)}   // R67 拍一拍轻量行
function addShake(t){const d=document.createElement("div");d.className="sys nudge";d.textContent=t;$("#msgs").appendChild(d);scrollToBottom(false)}   // R68 窗口抖动轻量行
function clearMsgs(){$("#msgs").innerHTML="";state.lastDay=null;searchReset()}
// ---- R__ web 消息吸底 + 「回到最新」浮动按钮（对等桌面 R31A）----
// 顶在底部：scrollHeight 与 viewport 底差 ≤40px 视为在底部；上翻阅读则解除。
function scrollToBottom(hard){                        // hard=切会话强制钉底；否则仅底部用户吸底
  if(!state.atBottom&&!hard)return;
  const m=$("#msgs");m.scrollTop=m.scrollHeight;}
function applyMsgScroll(){                            // 滚动后：刷新吸底态 + 浮动按键显隐
  const m=$("#msgs");
  state.atBottom=(m.scrollHeight-m.scrollTop-m.clientHeight)<=40;
  const b=$("#jumpBottom");
  const show=!state.atBottom&&(m.scrollHeight>m.clientHeight+10);
  b.style.display=show?"flex":"none";
  b.textContent="⬇";}
function jumpToLatest(){                              // 点击「回到最新」→ 立即钉底
  const m=$("#msgs");m.scrollTop=m.scrollHeight;state.atBottom=true;applyMsgScroll();m.focus();}
// ---- R55-2 会话内搜索：Ctrl+F 打开搜索条，Enter 下一个，高亮定位 ----
function searchReset(){if(window.__sidx!==undefined){document.querySelectorAll(".msg.smatch").forEach(n=>n.classList.remove("smatch","cur"));window.__sidx=undefined;$("#scount").textContent="";}}
function searchClose(){$("#sbar").style.display="none";searchReset()}
function searchOpen(){
  $("#sbar").style.display="flex";
  const inp=$("#sinput");inp.value="";inp.focus();
  inp.oninput=searchRun;inp.onkeydown=e=>{
    if(e.key==="Enter"){e.preventDefault();searchJump(e.shiftKey?-1:1);}
    else if(e.key==="Escape"){searchClose();}};
  searchRun();
}
function searchRun(){
  const q=$("#sinput").value.toLowerCase().trim();
  document.querySelectorAll(".msg.smatch").forEach(n=>n.classList.remove("smatch","cur"));
  if(!q){window.__sidx=undefined;$("#scount").textContent="";return}
  const nodes=[...document.querySelectorAll("#msgs .msg")].filter(n=>{
    const txt=n.__raw?String(n.__raw.nick+" "+(n.__raw.text||"")).toLowerCase():n.textContent.toLowerCase();
    return txt.includes(q);});
  nodes.forEach(n=>n.classList.add("smatch"));
  window.__smList=nodes;window.__sidx=nodes.length?-1:0;
  $("#scount").textContent=nodes.length?("0/"+nodes.length):"无结果";
  if(nodes.length)searchJump(1);
}
function searchJump(dir){
  const list=window.__smList||[];
  if(!list.length)return;
  window.__sidx=(window.__sidx+dir+list.length)%list.length;
  const n=list[window.__sidx];
  list.forEach(x=>x.classList.remove("cur"));
  n.classList.add("cur");
  n.scrollIntoView({behavior:"smooth",block:"center"});
  $("#scount").textContent=(window.__sidx+1)+"/"+list.length;
}
document.addEventListener("keydown",e=>{           // R55-2：Ctrl+F 打开会话内搜索（主界面内）
  if(e.key==="f"&&(e.ctrlKey||e.metaKey)&&!e.shiftKey){
    if($("#main").style.display!=="none"){e.preventDefault();searchOpen();}}});
function uxSelectNavigation(key){
  document.querySelectorAll('[data-ux-nav]').forEach(button=>{
    const selected=button.dataset.uxNav===key;
    button.classList.toggle('on',selected);
    if(selected)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
  });
}
function selectChannel(c,saveDraft=true){
  uxSelectNavigation('chat');
  state.navigationRequest=(state.navigationRequest||0)+1;
  const unreadBefore=state.unread[convKey(c.type,c.type==="group"?c.gid:c.uid)]||0;
  if(state.editSeq==null&&saveDraft)pushDraft(true);else clearTimeout(pushDraft.t);
  cancelEdit();                                    // R55-3：切会话退出编辑态
  closeSide();                                      // R67：窄屏点会话自动收起抽屉
  state.cur=c;$("#headTitle").textContent=channelName()+"  ";
  unmarkConvo(convKey(c.type,c.type==="group"?c.gid:c.uid));   // R69C11：打开会话即清未读标记
  state.atBottom=true;    // R__：切会话默认钉底，加载历史落到底部
  document.querySelectorAll("#side .item").forEach(e=>e.classList.remove("on"));
  if(c.type==="public")document.querySelector('[data-ch="public"]').classList.add("on");
  if(c.type==="private"&&c.uid===state.uid)document.querySelector('[data-ch="saved"]').classList.add("on");
  if(c.type==="private"){state.unread[convoKey(c.uid)]=0;renderConvos();updateTitle();}
  if(c.type!=="group")$("#apanel").style.display="none";
  renderHeadActions();
  clearMsgs();loadHistory(c,unreadBefore);renderRoster();renderGroups();applyRO();
  applyDraft(true);cancelReply();}          // Replace the composer with this channel's draft.
function renderHeadActions(){               // R50：私聊标题右侧屏蔽/解除按钮
  const c=state.cur,b=$("#btnBlock");
  if(c.type==="private"&&c.uid!==state.uid){
    const on=(state.blocked||[]).includes(c.uid);
    b.style.display="";
    b.textContent=on?"🚫 解除":"🚫 屏蔽";
    b.onclick=()=>toggleBlock();
  }else{b.style.display="none";b.onclick=null;}
}
function toggleBlock(){                     // R50：屏蔽/解除当前私聊对象
  const c=state.cur;
  if(c.type!=="private"||c.uid===state.uid)return;
  const on=!(state.blocked||[]).includes(c.uid);
  fetch("/api/block",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,op:on?"block":"unblock",uid:c.uid})})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"操作失败")});
}
function loadHistory(c,unreadBefore=null){
  const key=convKey(c.type,c.type==="group"?c.gid:c.uid),token = state.token;
  const request=state.historyRequest=(state.historyRequest||0)+1;
  const q={channel:c.type};
  if(c.type==="private")q.to=c.uid;
  if(c.type==="group")q.to=c.gid;
  const un=unreadBefore==null?(state.unread[key]||0):unreadBefore;
  fetch("/api/history?"+new URLSearchParams(q)).then(r=>r.json()).then(d=>{
    if(!d.ok||state.token!==token||state.historyRequest!==request||convKey()!==key)return;
    const msgs=d.msgs||[];
    msgs.forEach(e=>addMsg(e,e.uid===state.uid));
    if(un>0&&msgs.length){                        // R55-9：在末尾 un 条前插「未读分隔线」
      const nodes=[...document.querySelectorAll("#msgs .msg")];
      const n=Math.min(un,nodes.length);
      const sep=document.createElement("div");sep.className="unsep";
      sep.textContent="── "+n+" 条未读消息 ──";
      if(nodes.length>n)nodes[nodes.length-n].insertAdjacentElement("beforebegin",sep);
      else $("#msgs").appendChild(sep);
      state.unread[convKey()]=0;renderConvos();updateTitle();
    }
    renderRead();refreshQuoteBadges();markReadDelay();});}   // C9③：历史加载完成后重算引用徽标
// ---- R63：收藏夹（发给自己）/ 会话导出 / 最后在线相对文案 ----
function openSaved(){
  // 打开「收藏夹（我的笔记）」：即发给自己（private:self）的会话，可发文字/表情/文件
  selectChannel({type:"private",uid:state.uid});
  $("#headTitle").textContent="📌 收藏夹（我的笔记）  ";
}
function exportChat(){
  const c=state.cur,q={channel:c.type};
  if(c.type==="private")q.to=c.uid;
  if(c.type==="group")q.to=c.gid;
  fetch("/api/export?"+new URLSearchParams(q),{credentials:"include"})
    .then(r=>{if(!r.ok)throw 0;return r.blob()})
    .then(b=>{const a=document.createElement("a");
      a.href=URL.createObjectURL(b);a.download="chat-"+Date.now()+".txt";
      a.click();URL.revokeObjectURL(a.href)})
    .catch(()=>showStatus("导出失败"));
}
function lastOnlineText(ts){
  if(!ts)return "";
  const age=(Date.now()/1000)-Number(ts);
  if(age<60)return "最后在线 刚刚";
  if(age<3600)return "最后在线 "+Math.floor(age/60)+" 分钟前";
  if(age<86400)return "最后在线 "+Math.floor(age/3600)+" 小时前";
  if(age<7*86400)return "最后在线 "+Math.floor(age/86400)+" 天前";
  const d=new Date(Number(ts)*1000);
  return "最后在线 "+d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
}
// ---- R68：在线状态点（在线绿/离开黄/忙碌红/离线灰） ----
const ST_COLOR={online:"#2e9e5b",away:"#e0a33e",busy:"#e05252",offline:"#b9bec4"};
const ST_TEXT={online:"在线",away:"离开",busy:"忙碌",offline:"离线"};
function stDot(u,isOnline){
  const st=isOnline?((u&&u.status)||"online"):"offline";
  return "<span style='color:"+(ST_COLOR[st]||ST_COLOR.offline)+"'>●</span>";
}
// ---- R52：头像（有图贴 <img>，无图回退首字色块） ----
function avUrl(uid){return "/api/avatar?uid="+(uid||0)}
function setAv(el,uid,nick,size){
  const s=size||28,init=esc(String(nick||"?")).slice(0,1).toUpperCase()||"?";
  const u=(state.roster||[]).find(x=>x.uid===uid);
  el.classList.add("avf-"+avFrame());        // 功能④：头像相框样式类（none→avf-none 无效果）
  if(u&&u.avatar){
    el.innerHTML="<img class='av' style='width:"+s+"px;height:"+s+"px'>";
    const im=el.firstChild;
    im.src=avUrl(uid);
    im.onerror=()=>{el.innerHTML="<span class='avc' style='width:"+s+"px;height:"+s+"px'>"+init+"</span>"};
  }else{
    el.innerHTML="<span class='avc' style='width:"+s+"px;height:"+s+"px'>"+init+"</span>";
  }
}
function renderRoster(){
  const box=$("#roster");box.innerHTML="";
  const online={};(state.roster||[]).forEach(u=>online[u.uid]=1);
  // 在线 ∪ 已知离线（R63：离线联系人补「最后在线 X 前」）
  const merged=(state.roster||[]).concat(
    (state.known||[]).filter(u=>!online[u.uid]&&u.uid!==state.uid));
  merged.forEach(u=>{
    if(u.uid===state.uid)return;
    const key=convKey(u.uid);
    const blk=(state.blocked||[]).includes(u.uid);   // R50：屏蔽标记
    const st=isStarred(key);
    const dn=dnid(u.uid,u.nick);   // R69C9 备注名优先
    state.starMeta[key]=state.starMeta[key]||{type:"private",id:u.uid,nick:dn};
    const d=document.createElement("div");d.className="item"+(state.cur.type==="private"&&state.cur.uid===u.uid?" on":"");
    d.innerHTML=markDot(key)+stDot(u,online[u.uid])+" <span class='rowav'></span><span>"+esc(dn)+(u.type==="web"?"（网）":"")
      +"</span>"+(online[u.uid]?"":"<span class='sign'>"+lastOnlineText(u.last_online)+"</span>")
      +(u.sign?"<span class='sign' title='"+esc(u.sign)+"'>"+esc(u.sign)+"</span>":"")
      +(blk?"<span class='blk'>已屏蔽</span>":"")
      +markBtn(key)
      +"<span class='stbtn"+(st?" on":"")+"' onclick='toggleStar(\""+key+"\",event)' title='星标会话'>"+(st?"★":"☆")+"</span>";
    setAv(d.querySelector(".rowav"),u.uid,dn,26);
    const rav=d.querySelector(".rowav");      // R69C10：点头像看资料
    rav.style.cursor="pointer";rav.title="查看资料";
    rav.onclick=ev=>{ev.stopPropagation();userCard(u.uid);};
    d.onclick=()=>selectChannel({type:"private",uid:u.uid});
    d.oncontextmenu=ev=>{ev.preventDefault();remarkDlg(u.uid);};   // R69C9 右键设备注名
    box.appendChild(d);});
}
// ---- R46：机器人区（登录下发 bots 清单，点击开 bot 私聊） ----
function renderBots(){
  const box=$("#bots");if(!box)return;box.innerHTML="";
  (state.bots||[]).forEach(b=>{
    const d=document.createElement("div");
    d.className="item"+(state.cur.type==="private"&&state.cur.uid===b.uid?" on":"");
    d.innerHTML="<span class='dot botdot'></span>🤖 "+esc(b.nick);
    d.title=b.desc||"";
    d.onclick=()=>selectChannel({type:"private",uid:b.uid});box.appendChild(d);});
}
// ---- R22：最近私聊会话列表（含未读角标） ----
function convoKey(uid){return convKey("private",uid);}
function renderConvos(){
  const box=$("#convos");box.innerHTML="";
  state.convos.forEach(c=>{
    const n=state.unread[convoKey(c.uid)]||0;
    const blk=(state.blocked||[]).includes(c.uid);     // R50：屏蔽标记
    const key=convoKey(c.uid),st=isStarred(key);
    const cn=dnid(c.uid,c.nick);   // R69C9 备注名优先
    state.starMeta[key]=state.starMeta[key]||{type:"private",id:c.uid,nick:cn};
    const d=document.createElement("div");
    d.className="item"+(state.cur.type==="private"&&state.cur.uid===c.uid?" on":"");
    d.innerHTML=(n?"":markDot(key))+"<span class='rowav'></span><span>"+esc(cn)
      +"</span>"+(blk?"<span class='blk'>已屏蔽</span>":"")
      +(n?("<span class='unread'>"+n+"</span>"):"")
      +markBtn(key)
      +"<span class='stbtn"+(st?" on":"")+"' onclick='toggleStar(\""+key+"\",event)' title='星标会话'>"+(st?"★":"☆")+"</span>";
    setAv(d.querySelector(".rowav"),c.uid,cn,26);
    const cav=d.querySelector(".rowav");     // R69C10：点头像看资料
    cav.style.cursor="pointer";cav.title="查看资料";
    cav.onclick=ev=>{ev.stopPropagation();userCard(c.uid);};
    d.onclick=()=>selectChannel({type:"private",uid:c.uid});
    box.appendChild(d);});
}
function bumpConvo(e){
  // SSE 收到私聊消息：更新最近列表，非当前会话才累计未读
  const other=e.uid===state.uid?e.to:e.uid;
  const c=state.convos.find(x=>x.uid===other);
  if(c){c.nick=e.nick;c.last_ts=e.ts;}
  else state.convos.push({uid:other,nick:e.nick,last_ts:e.ts});
  state.convos.sort((x,y)=>(y.last_ts||0)-(x.last_ts||0));
  if(!matchActive(e)){
    const k=convoKey(other);state.unread[k]=(state.unread[k]||0)+1;}
  renderConvos();
}
function renderGroups(){
  const box=$("#groups");box.innerHTML="";
  (state.serverGroups.length?state.serverGroups:state.groups||[]).forEach(g=>{
    const d=document.createElement("div");d.className="item"+(state.cur.type==="group"&&state.cur.gid===g.gid?" on":"");
    d.dataset.gid=g.gid;
    const inGroup=state.meIn[g.gid];
    const key=starKey("group",g.gid),st=isStarred(key);
    state.starMeta[key]=state.starMeta[key]||{type:"group",id:g.gid,gid:g.gid,name:g.name};
    d.innerHTML=markDot(key)+"<span class='rowav'></span><span class='dot "+(inGroup?"":"grpdot")+"'></span>"
      +"<span style='font-size:10px;color:#1890ff;border:1px solid #1890ff;border-radius:3px;padding:0 3px;margin-right:4px;vertical-align:1px'>公</span>".repeat(g.public?1:0)
      +esc(g.name)+"（"+g.member_count+"/"+(g.member_max||64)+"）"
      +markBtn(key)
      +"<span class='stbtn"+(st?" on":"")+"' onclick='toggleStar(\""+key+"\",event)' title='星标会话'>"+(st?"★":"☆")+"</span>";
    setGroupAv(d.querySelector(".rowav"),g,26);
    d.onclick=()=>openGroup(g);box.appendChild(d);});
}
// ---- R63（任务6）会话级星标：本地 localStorage 持久化（对标桌面 prefs['stars']），无服务端通道 ----
function loadStars(){try{return JSON.parse(localStorage.getItem("wstars_"+(state.uid||0))||"[]")}catch(_e){return []}}
function saveStars(){try{localStorage.setItem("wstars_"+(state.uid||0),JSON.stringify(state.stars))}catch(_e){}}
function isStarred(key){return state.stars.indexOf(key)>=0;}
function toggleStar(key,ev){
  if(ev){ev.stopPropagation();ev.preventDefault();}
  const i=state.stars.indexOf(key);
  if(i>=0)state.stars.splice(i,1);else state.stars.push(key);
  saveStars();renderStars();renderRoster();renderConvos();renderGroups();
}
function starKey(type,id){return type+":"+id;}
function renderStars(){
  const box=$("#starsec");if(!box)return;
  box.innerHTML="";
  state.stars.forEach(key=>{
    const m=state.starMeta[key];if(!m){return;}
    const d=document.createElement("div");d.className="item"+
      ((m.type==="private"&&state.cur.type==="private"&&state.cur.uid===m.id)||
       (m.type==="group"&&state.cur.type==="group"&&state.cur.gid===m.id)?" on":"");
    d.innerHTML="<span class='rowav'></span><span>⭐ "+(m.nick||m.name||"?")+"</span>";
    if(m.type==="private")setAv(d.querySelector(".rowav"),m.id,m.nick,26);
    else setGroupAv(d.querySelector(".rowav"),{avatar:0,name:m.name},26);
    d.onclick=()=>{if(m.type==="private")selectChannel({type:"private",uid:m.id});else openGroup(m.gid);};
    box.appendChild(d);
  });
}
function toggleStarPanel(){
  const box=$("#starsec");
  box.style.display=(box.style.display==="none")?"":"none";
  if(box.style.display!=="none"&&!state.starInit){state.starInit=1;renderStars();}
}
// ---- R69C11 标为未读（本地 localStorage，对标桌面 prefs['unread_marks']）+ 稍后处理清单 ----
function loadMarks(){try{return JSON.parse(localStorage.getItem("wmarks_"+(state.uid||0))||"[]")}catch(_e){return []}}
function saveMarks(){try{localStorage.setItem("wmarks_"+(state.uid||0),JSON.stringify(state.marks))}catch(_e){}}
function isMarked(key){return (state.marks||[]).indexOf(key)>=0;}
function markDot(key){return isMarked(key)?"<span class='umark' title='标为未读'></span>":"";}
function markBtn(key){const on=isMarked(key);
  return "<span class='mkbtn"+(on?" on":"")+"' onclick='toggleMark(\""+key+"\",event)' title='"+(on?"取消未读标记":"标为未读")+"'>⏳</span>";}
function toggleMark(key,ev){
  if(ev){ev.stopPropagation();ev.preventDefault();}
  const i=state.marks.indexOf(key);
  if(i>=0)state.marks.splice(i,1);else state.marks.push(key);
  saveMarks();renderRoster();renderConvos();renderGroups();renderMarkPanel();
  showStatus(i>=0?"已取消未读标记":"已标为未读");}
function unmarkConvo(key){          // 打开会话即清标记（对齐桌面）
  if(!key||!isMarked(key))return;
  state.marks.splice(state.marks.indexOf(key),1);saveMarks();
  renderRoster();renderConvos();renderGroups();renderMarkPanel();}
function markLabel(key){
  if(key==="public")return "公共频道";
  if(key.indexOf("group:")===0){const gid=+key.slice(6);
    const g=(state.serverGroups.length?state.serverGroups:state.groups||[]).find(x=>x.gid===gid);
    return g?g.name:("群"+gid);}
  if(key.indexOf("private:")===0){const p=key.split(":");
    const other=(+p[1]===state.uid)?+p[2]:+p[1];
    const u=(state.roster||[]).find(x=>x.uid===other)||(state.known||[]).find(x=>x.uid===other);
    return dnid(other,u&&u.nick);}
  return key;}
function gotoConvKey(key){
  if(key==="public"){selectChannel({type:"public"});return;}
  if(key.indexOf("group:")===0){const gid=+key.slice(6);
    const g=(state.serverGroups.length?state.serverGroups:state.groups||[]).find(x=>x.gid===gid);
    if(g)openGroup(g);return;}
  if(key.indexOf("private:")===0){const p=key.split(":");
    const other=(+p[1]===state.uid)?+p[2]:+p[1];
    selectChannel({type:"private",uid:other});}}
function renderMarkPanel(){
  const box=$("#marksec");if(!box)return;
  box.innerHTML="";
  if(!state.marks.length){
    box.innerHTML="<div class='item' style='color:var(--dim);font-size:12px;padding:6px 8px'>暂无待处理会话</div>";
    return;}
  state.marks.forEach(key=>{
    const d=document.createElement("div");d.className="item";
    d.innerHTML=markDot(key)+"<span>"+esc(markLabel(key))+"</span>"
      +"<span class='mkbtn on' title='标为已处理'>✓</span>";
    d.onclick=ev=>{if(String(ev.target.className).indexOf("mkbtn")>=0){
      ev.stopPropagation();unmarkConvo(key);return;}gotoConvKey(key);};
    box.appendChild(d);});
}
function toggleMarkPanel(){
  const box=$("#marksec");
  box.style.display=(box.style.display==="none")?"":"none";
  if(box.style.display!=="none")renderMarkPanel();}
// ---- R9H：群头像（有图贴 <img>，无图回退首字色块；带时间戳换缓存即时刷新） ----
function gavUrl(gid){return "/api/group_avatar?gid="+(gid||0)+"&v="+Math.random().toString(36).slice(2,8)}
function setGroupAv(el,g,size){
  const s=size||26,init=esc(String((g&&g.name)||"?").slice(0,1).toUpperCase()||"?");
  if(g&&g.avatar){
    el.innerHTML="<img class='av' style='width:"+s+"px;height:"+s+"px'>";
    const im=el.firstChild;
    im.src=gavUrl(g.gid);
    im.onerror=()=>{el.innerHTML="<span class='avc' style='width:"+s+"px;height:"+s+"px'>"+init+"</span>"};
  }else{
    el.innerHTML="<span class='avc' style='width:"+s+"px;height:"+s+"px'>"+init+"</span>";
  }
}
function enterMain(d){
  // R47-A2：登录成功 / whoami 会话恢复共用初始化
  Object.assign(state,{token:d.token,uid:d.uid,nick:d.nick,roster:d.roster,groups:d.groups,serverGroups:d.groups||[],
    bots:d.bots||[],                                   // R46：机器人清单（登录下发）
    convos:d.convos||[],known:d.known||[],unread:{},drafts:{},blocked:d.blocked||[],scheds:d.scheds||[],
    is_admin:!!d.is_admin});   // R29B/R50/R51/R53：管理员标识（仅管理员见面板入口）
  state.stars=loadStars();state.starMeta={};   // R63（任务6）：会话级星标 localStorage
  state.marks=loadMarks();                     // R69C11：标为未读（稍后处理清单）
  (d.convos||[]).forEach(c=>{if(c.unread>0)state.unread[convoKey(c.uid)]=c.unread;});
  updateTitle();                                   // R55-1：登录恢复未读计数
  (d.drafts||[]).forEach(x=>state.drafts[x.key]=x.text);   // R29B：草稿同步带回
  d.stickers.forEach(s=>state.stickers[s.code]=s);
  state.customStickers={};(d.custom_stickers||[]).forEach(s=>state.customStickers[s.code]=s);  // R30C
  state.packMeta=d.sticker_pack_meta||{};state.subs=d.sticker_subs||[];   // R65：包封面元数据 + 订阅
  state.curPack="";state.shopOpen=false;
  $("#login").style.display="none";$("#main").style.display="flex";
  $("#headSub").textContent=state.nick;
  $("#btnAdmin").style.display=state.is_admin?"":"none";   // R53：管理员面板入口仅管理员可见
  buildEmoji();renderRoster();renderConvos();renderGroups();renderBots();
  shopPost({op:"list"});                           // R65：拉内置包目录（导航条列包 + 🔒 判定）
  (d.history||[]).forEach(e=>addMsg(e,e.uid===state.uid));
  openStream();
  gotoDeepLink();                                  // R71：带 #会话键/seq 打开 → 切会话并定位高亮
}
function leaveLogin(){
  if(state.esRetry){clearTimeout(state.esRetry);state.esRetry=null;}
  const es=state.es;state.es=null;if(es)es.close();
  state.token=null;state.uid=0;state.nick="";state.is_admin=false;
  state.roster=[];state.groups=[];state.convos=[];state.unread={};
  state.drafts={};state.blocked=[];state.scheds=[];state.cur={type:"public"};
  if(typeof RailTable!=='undefined')RailTable.reset();
  SpyWeb.reset();
  state.groom=null;state.gst=null;state.gpriv=null;state.glog=[];state.grooms=[];state.gleft={};
  const msgs=document.getElementById("msgs");if(msgs)msgs.innerHTML="";
  const gpanel=document.getElementById("gpanel");if(gpanel)gpanel.remove();
  if(typeof renderGames==="function")renderGames();
  if(typeof closeLobby==="function")closeLobby();
  const loginBox=document.getElementById("login");
  const main=document.getElementById("main");
  if(main)main.style.display="none";
  if(loginBox)loginBox.style.display="";
  $("#pwd").value="";$("#npwd").value="";
}
function installSessionFetch(){
  const nativeFetch=window.fetch.bind(window);
  window.fetch=(input,options)=>{
    const currentToken=state.token;
    let protectedApi=false;
    try{
      const raw=typeof input==="string"?input:(input.url||input.href);
      const url=new URL(raw,window.location.href);
      protectedApi=url.origin===window.location.origin&&url.pathname.startsWith("/api/")
        &&!["/api/login","/api/meta"].includes(url.pathname)
        &&!url.pathname.startsWith("/api/sticker/");
    }catch(_e){}
    return nativeFetch(input,options).then(response=>{
      if(response.status===401&&protectedApi&&currentToken&&state.token===currentToken){
        leaveLogin();showStatus("登录已失效，请重新登录");
      }
      return response;
    });
  };
}
installSessionFetch();
function logout(){
  const tok=state.token;
  if(!tok){leaveLogin();return}
  fetch("/api/logout",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:tok})})
    .then(async r=>{let d={};try{d=await r.json()}catch(_e){};
      return {status:r.status,data:d};})
    .then(({status,data})=>{
      if(state.token!==tok)return;
      if((status===200&&data.ok)||status===401){leaveLogin();return}
      showStatus(data.error||"退出失败");
    })
    .catch(()=>showStatus("退出失败，请检查网络后重试"));
}
function login(){
  const nick=$("#nick").value.trim();
  if(!nick){showStatus("请输入昵称");return}
  // R48：站点口令启用时 password=站点口令、昵称密码走独立 nick_pwd 字段（与服务器语义对齐）
  const body={nick:nick,password:$("#pwd").value};
  if(state.sitePwd)body.nick_pwd=$("#npwd").value;
  fetch("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"登录失败");return}
      $("#pwd").value="";$("#npwd").value="";
      requestNotif();                               // R55-1：登录后请求通知权限（用户手势内）
      enterMain(d);
    });
}
// R48：登录页探测站点口令——启用则拆出第二个密码框（站点口令/昵称密码分列）
fetch("/api/meta").then(r=>r.json()).then(d=>{
  if(d.ok&&d.site_pwd){state.sitePwd=true;
    $("#npwd").style.display="";
    $("#pwd").placeholder="站点口令";}
}).catch(()=>{});
// R47-A2：页面加载先探活 Cookie 会话——命中则免登录直达主界面（刷新无感）；
// 未命中静默留在登录页（首次访问/会话过期属正常路径，不报错）。
fetch("/api/whoami").then(r=>r.json()).then(d=>{if(d.ok)enterMain(d)}).catch(()=>{});
// R47-B：昵称密码面板（设置/修改/清除；新密码留空=清除）
function pwdPanel(){
  let d=document.getElementById("pwdlg");
  if(d)d.remove();
  d=document.createElement("div");d.id="pwdlg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:14px;width:min(280px,84vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:8px'>🔑 昵称密码</div>"
    +"<input id='pwdOld' type='password' placeholder='旧密码（未设过可留空）' style='width:100%;box-sizing:border-box;margin-bottom:6px'>"
    +"<input id='pwdNew' type='password' placeholder='新密码（留空=清除密码）' style='width:100%;box-sizing:border-box'>"
    +"<div style='margin-top:10px;text-align:right'><button id='pwdOk'>保存</button> <button id='pwdCancel'>取消</button></div>";
  d.appendChild(card);
  d.onclick=e=>{if(e.target===d)d.remove()};
  document.body.appendChild(d);
  $("#pwdCancel").onclick=()=>d.remove();
  $("#pwdOk").onclick=()=>{
    fetch("/api/passwd",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({token:state.token,old:$("#pwdOld").value,new:$("#pwdNew").value})})
      .then(r=>r.json()).then(r=>{
        if(!r.ok){showStatus(r.error||"操作失败");return}
        d.remove();
        showStatus($("#pwdNew").value?"✅ 昵称密码已保存，下次登录需输入":"✅ 昵称密码已清除");
      });
  };
}
// ---- R69C10 用户资料卡（点消息/好友头像打开；只读）----
function commonGroups(uid){
  // 共同群：已缓存成员表的群里包含该 uid（键为 gid，成员含 uid 字段）
  const out=[];
  Object.keys(state.gmembers).forEach(gid=>{
    const ms=state.gmembers[gid]||[];
    if(ms.some(m=>+m.uid===uid)){
      const g=(state.serverGroups||[]).find(x=>String(x.gid)===String(gid))
        ||(state.groups||[]).find(x=>String(x.gid)===String(gid))||{};
      out.push({gid:+gid,name:g.name||("群"+gid)});
    }
  });
  out.sort((a,b)=>String(a.name).localeCompare(String(b.name),"zh"));
  return out;
}
function userCard(uid){
  uid=+uid||0;if(!uid)return;
  if(uid===state.uid){profilePanel();return}   // 自己 → 个人资料（可编辑）
  const u=(state.roster||[]).find(x=>x.uid===uid)
    ||(state.known||[]).find(x=>x.uid===uid);
  if(!u){showStatus("该用户资料不可用");return}
  let d=document.getElementById("ucdlg");
  if(d)d.remove();
  const online=(state.roster||[]).some(x=>x.uid===uid);
  const st=online?(u.status||"online"):"offline";
  const dn=dnid(uid,u.nick);
  const cgs=commonGroups(uid);
  const isBot=u.type==="bot";
  d=document.createElement("div");d.id="ucdlg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:16px;width:min(300px,84vw);text-align:center";
  card.innerHTML=
    "<div id='ucAv' style='width:88px;height:88px;margin:0 auto 6px'></div>"
    +"<div style='font-weight:600'>"+esc((isBot?"🤖 ":"")+dn)+"</div>"
    +((u.nick&&u.nick!==dn)?"<div style='font-size:11px;color:var(--dim)'>昵称："+esc(u.nick)+"</div>":"")
    +"<div style='font-size:12px;margin:6px 0 2px'><span style='color:"+(ST_COLOR[st]||ST_COLOR.offline)+"'>●</span> "+esc(ST_TEXT[st]||st)
      +((!online&&u.last_online)?"（"+esc(lastOnlineText(u.last_online))+"）":"")+"</div>"
    +"<div style='font-size:11px;color:var(--dim);text-align:left;margin-top:8px'>个性签名</div>"
    +"<div style='font-size:12px;text-align:left;word-break:break-all'>"+esc(String(u.sign||"").trim()||"（未设置）")+"</div>"
    +"<div style='font-size:11px;color:var(--dim);text-align:left;margin-top:8px'>共同群（"+cgs.length+"）</div>"
    +"<div style='font-size:12px;text-align:left;word-break:break-all'>"
      +(cgs.length?cgs.slice(0,8).map(g=>"· "+esc(g.name)).join("<br>")
        +(cgs.length>8?"<br>…等 "+cgs.length+" 个群":""):"（暂无共同群）")+"</div>"
    +"<div style='display:flex;gap:6px;margin-top:12px'>"
    +(isBot?"":"<button id='ucDm' style='flex:1'>发消息</button>")
    +"<button class='ghost' id='ucRem' style='flex:1'>备注名</button>"
    +"<button class='ghost' id='ucClose' style='flex:1'>关闭</button></div>";
  d.appendChild(card);
  d.onclick=ev=>{if(ev.target===d)d.remove()};
  document.body.appendChild(d);
  setAv(d.querySelector("#ucAv"),uid,dn,88);
  const dm=d.querySelector("#ucDm");
  if(dm)dm.onclick=()=>{d.remove();selectChannel({type:"private",uid:uid})};
  d.querySelector("#ucRem").onclick=()=>remarkDlg(uid);
  d.querySelector("#ucClose").onclick=()=>d.remove();
}
// ---- R52：个人资料（头像上传/删除 + 个性签名 + 改密码；昵称=登录标识不可改）----
function profilePanel(){
  let d=document.getElementById("pfdlg");
  if(d)d.remove();
  d=document.createElement("div");d.id="pfdlg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const me=(state.roster||[]).find(u=>u.uid===state.uid)||{};
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:16px;width:min(300px,84vw);text-align:center";
  card.innerHTML="<div style='font-weight:600;margin-bottom:10px'>我的资料</div>"
    +"<div id='pfAv' style='width:88px;height:88px;margin:0 auto 6px;position:relative'></div>"
    +"<div style='color:var(--dim);font-size:11px;margin-bottom:10px'>点击头像更换 · 右键删除</div>"
    +"<div style='margin-bottom:2px;font-size:12px;color:var(--dim)'>昵称（登录标识，不可修改）</div>"
    +"<div style='font-weight:600;margin-bottom:10px'>"+esc(state.nick)+"</div>"
    +"<div style='font-size:12px;color:var(--dim);text-align:left'>个性签名</div>"
    +"<input id='pfSign' maxlength='60' value='"+esc(me.sign||"")+"' style='width:100%;box-sizing:border-box;margin:2px 0 8px'>"
    +"<div id='pfInvis' style='text-align:left;padding:6px 2px;font-size:12px;display:flex;align-items:center;gap:6px'>"
    +"  <input type='checkbox' id='pfInvisCk'>"
    +"  <label for='pfInvisCk'>隐身上线（不出现在他人可见名单）</label>"
    +"</div>"
    +"<div style='text-align:left;padding:2px 2px;font-size:12px;display:flex;align-items:center;gap:6px'>"
    +"  <label for='pfStatus'>在线状态</label>"
    +"  <select id='pfStatus' style='flex:1'>"
    +"    <option value='online'>● 在线</option><option value='away'>● 离开</option><option value='busy'>● 忙碌</option>"
    +"  </select>"
    +"</div>"
    +"<div style='display:flex;gap:6px'><button id='pfOk' style='flex:1'>保存</button>"
    +"<button class='ghost' id='pfPwd' style='flex:1'>改密码</button>"
    +"<button class='ghost' id='pfCancel' style='flex:1'>关闭</button></div>";
  d.appendChild(card);
  d.onclick=e=>{if(e.target===d)d.remove()};
  document.body.appendChild(d);
  // R56：拉取当前隐身状态
  fetch("/api/invis",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token})})
    .then(r=>r.json()).then(d=>{$("#pfInvisCk").checked=!!(d.ok&&d.on);});
  // R68：拉取当前在线状态
  fetch("/api/status",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token})})
    .then(r=>r.json()).then(r=>{if(r.ok)$("#pfStatus").value=r.status||"online";});
  const av=d.querySelector("#pfAv");
  av.style.cursor="pointer";
  av.onclick=()=>{
    const inp=document.createElement("input");inp.type="file";inp.accept="image/*";
    inp.onchange=()=>{
      const f=inp.files[0];if(!f)return;
      if(f.size>1048576){showStatus("头像不能超过 1MB");return}
      const rd=new FileReader();
      rd.onload=()=>{
        const b64=String(rd.result).split(",")[1]||"";
        const ext=(f.name.split(".").pop()||"png").toLowerCase().replace(/[^a-z0-9]/g,"");
        fetch("/api/avatar",{method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({token:state.token,op:"set",ext:ext,data:b64})})
          .then(r=>r.json()).then(r=>{
            if(!r.ok){showStatus(r.error||"头像上传失败");return}
            showStatus("✅ 头像已上传，已同步全员");updateRosterAll();setAv(av,state.uid,state.nick,88);
          });
      };
      rd.readAsDataURL(f);
    };
    inp.click();
  };
  av.oncontextmenu=e=>{e.preventDefault();
    if(confirm("删除头像？")){
      fetch("/api/avatar",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({token:state.token,op:"del"})})
        .then(r=>r.json()).then(r=>{
          if(!r.ok){showStatus(r.error||"删除失败");return}
          showStatus("头像已删除");updateRosterAll();setAv(av,state.uid,state.nick,88);
        });
    }};
  setAv(av,state.uid,state.nick,88);
  $("#pfCancel").onclick=()=>d.remove();
  $("#pfPwd").onclick=()=>{d.remove();pwdPanel();};
  $("#pfOk").onclick=()=>{
    const sign=$("#pfSign").value.trim().slice(0,60);
    const invis=!!$("#pfInvisCk").checked;
    const status=$("#pfStatus").value||"online";
    Promise.resolve(fetch("/api/profile",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({token:state.token,sign:sign})})
      .then(r=>r.json()).then(r=>{
        if(!r.ok){showStatus(r.error||"保存失败");return false}
        return true;
      })).then(ok=>{
      if(!ok){return}
      fetch("/api/invis",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({token:state.token,on:invis})})
        .then(r=>r.json()).then(r=>{
          if(!r.ok){showStatus(r.error||"隐身状态保存失败");return}
          // R68：状态一并提交（服务器权威，SSE 回 status_ack）
          fetch("/api/status",{method:"POST",headers:{"Content-Type":"application/json"},
            body:JSON.stringify({token:state.token,status:status})});
          d.remove();
          showStatus("✅ 已保存"+(invis?"，已开启隐身上线（仅自己和管理员可见）":"")
            +"（状态："+(ST_TEXT[status]||status)+"）");
        });
    });
  };
}
function updateRosterAll(){   // R52：头像/签名变更 → 重绘依赖区
  renderRoster();renderConvos();
  document.querySelectorAll("#msgs .msgav").forEach(el=>{
    setAv(el,+el.dataset.uid||0,el.dataset.nick||"?",30);});
}
function favEmojiKey(){return "web_fav_emoji_"+state.uid;}
function loadFavEmoji(){try{const a=JSON.parse(localStorage.getItem(favEmojiKey()));return Array.isArray(a)?a:[]}catch(e){return []}}
function saveFavEmoji(a){try{localStorage.setItem(favEmojiKey(),JSON.stringify(a))}catch(e){}}
function toggleFavEmoji(code){
  let a=loadFavEmoji();
  const has=a.includes(code);
  if(has)a=a.filter(x=>x!==code);else{a.unshift(code);a=a.slice(0,24);}
  saveFavEmoji(a);buildEmoji();
  showStatus(has?"⭐ 已取消收藏":"⭐ 已收藏 "+code);
}
// ---- R65 贴纸包：自定义包分组 / 封面 / 导航条 / 商店订阅 / 包内排序 ----
const STICKER_TRIAL_MAX=8;      // 未订阅内置包试看条数（与桌面端一致）
function customPackGroups(){          // {包名: [meta...]}，包内按 (order, code) 升序
  const g={};
  Object.values(state.customStickers).forEach(s=>{
    const p=(s.pack||"").trim()||"未分组";
    (g[p]=g[p]||[]).push(s);});
  Object.keys(g).forEach(p=>g[p].sort((a,b)=>((+a.order||0)-(+b.order||0))||(a.code<b.code?-1:1)));
  return g;
}
function packIsSub(pid){return (state.subs||[]).includes(pid)}
function coverUrl(pack){return "/api/packcover?pack="+encodeURIComponent(pack)+"&v="+state.coverV}
function emojiTitle(s){return (s.label||s.code)+":"+s.code+"（右键收藏）"}
function clickBuiltin(code){          // 内置 emoji：空输入直接发，否则插入短代码
  const t=$("#text");if(!t.value.trim())sendSticker(code);else{t.value+=":"+code+":";t.focus()}}
function clickCustom(code){const t=$("#text");t.value+="[: "+code+":]".replace(" ","");t.focus()}
function addBuiltin(b,s,fav){        // 渲染一个内置 emoji 按钮
  b.innerHTML="<span>"+esc(s.emoji)+"</span>";
  b.title=(fav?"⭐ ":"")+emojiTitle(s);
  if(fav)b.className="fav-ged";
  b.onclick=()=>clickBuiltin(s.code);
  b.oncontextmenu=ev=>{ev.preventDefault();stickerMenu(ev,s.code)};}
function buildEmoji(){
  const box=$("#emoji");box.innerHTML="";
  const nav=document.createElement("div");nav.id="epacks";box.appendChild(nav);
  const grid=document.createElement("div");grid.id="egrid";box.appendChild(grid);
  const shop=document.createElement("div");shop.id="eshop";shop.style.display=state.shopOpen?"":"none";
  box.appendChild(shop);
  const groups=customPackGroups();
  if(!state.curPack||(state.curPack.indexOf("p:")===0&&!groups[state.curPack.slice(2)]))state.curPack="";
  if(state.curPack.indexOf("s:")===0&&!state.shopPacks)state.curPack="";
  // ---- 导航条 ----
  const tab=(key,html,extra)=>{
    const t=document.createElement("span");t.className="pkt"+(state.curPack===key?" on":"");
    t.innerHTML=html;t.onclick=()=>{state.curPack=key;state.shopOpen=false;buildEmoji()};
    if(extra)extra(t);nav.appendChild(t);return t;};
  tab("","<span class='lab'>🕘 最近</span>");
  Object.keys(groups).sort().forEach(p=>{
    const hasCover=state.packMeta[p]&&state.packMeta[p].cover;
    tab("p:"+p,(hasCover?"<img class='pkcv' src='"+coverUrl(p)+"'>":"")+
        "<span class='lab'>"+esc(p)+"</span>",
      t=>{t.oncontextmenu=ev=>{ev.preventDefault();packMenu(ev,p)}});});
  (state.shopPacks||[]).forEach(pk=>{
    const sub=packIsSub(pk.pack_id);
    tab("s:"+pk.pack_id,"<span class='lab'>"+esc(pk.name)+"</span>"+
        (sub?"":"<span class='lk'>🔒</span>"),
      t=>{t.oncontextmenu=ev=>{ev.preventDefault();shopPackMenu(ev,pk)}});});
  const add=document.createElement("span");add.className="pkt pkadd";add.title="贴纸商店（订阅/退订内置包）";
  add.textContent="🛍";add.onclick=()=>{state.shopOpen=!state.shopOpen;openShop()};
  nav.appendChild(add);
  // ---- 视图：商店 / 包内容 ----
  if(state.shopOpen){renderShop(shop);return}
  if(state.curPack.indexOf("s:")===0){
    const pk=(state.shopPacks||[]).find(x=>x.pack_id===state.curPack.slice(2));
    if(pk){const sub=packIsSub(pk.pack_id);
      if(!sub){const tip=document.createElement("div");tip.className="trial";
        tip.innerHTML="试看中 · 未订阅，仅展示前 "+STICKER_TRIAL_MAX+" 条"+
          "<button class='subbtn'>＋ 订阅</button>";
        tip.querySelector(".subbtn").onclick=()=>shopSub(pk.pack_id,true);
        grid.appendChild(tip);}
      (pk.items||[]).slice(0,sub?99:STICKER_TRIAL_MAX).forEach(s=>{
        const b=document.createElement("b");b.title=emojiTitle(s);
        b.textContent=s.emoji;
        if(sub){b.onclick=()=>clickBuiltin(s.code);}
        else{b.className="trialoff";b.onclick=()=>{showStatus("订阅「"+pk.name+"」后可发送");shopSub(pk.pack_id,true)};}
        grid.appendChild(b);});}
    return;
  }
  if(state.curPack.indexOf("p:")===0){
    const p=state.curPack.slice(2);
    (groups[p]||[]).forEach(s=>{
      const b=document.createElement("b");b.title=emojiTitle(s);
      b.innerHTML="<img class='cst' src='/api/sticker/"+encodeURIComponent(s.code)+"'>";
      b.onclick=()=>clickCustom(s.code);
      b.oncontextmenu=ev=>{ev.preventDefault();stickerMenu(ev,s.code)};
      grid.appendChild(b);});
    return;
  }
  // 「最近」：⭐收藏 + 全部自定义贴纸 + 已订阅内置包
  const favs=loadFavEmoji();
  if(favs.length){
    const fw=document.createElement("span");
    fw.innerHTML="<span class='favlab'>⭐收藏</span><span class='favdiv'></span>";
    favs.forEach(code=>{
      const b=document.createElement("b");
      const info=state.stickers[code]||state.customStickers[code];
      if(info){
        if(info.emoji)addBuiltin(b,info,true);
        else{b.className="fav-ged";b.title="⭐ "+emojiTitle(info);
          b.innerHTML="<img class='cst' src='/api/sticker/"+encodeURIComponent(code)+"'>";
          b.onclick=()=>clickCustom(code);}
      }else{b.className="fav-ged";b.textContent=code;b.onclick=()=>clickBuiltin(code);}
      b.oncontextmenu=ev=>{ev.preventDefault();stickerMenu(ev,code)};
      fw.appendChild(b);});
    fw.appendChild(document.createElement("hr"));
    grid.appendChild(fw);
  }
  Object.values(state.stickers).forEach(s=>{       // 内置（仅已订阅包）
    const pid=builtinPackOf(s.code);
    if(pid&&!packIsSub(pid))return;
    const b=document.createElement("b");grid.appendChild(b);addBuiltin(b,s,false);});
  Object.values(state.customStickers).forEach(s=>{
    const b=document.createElement("b");b.title=emojiTitle(s);
    b.innerHTML="<img class='cst' src='/api/sticker/"+encodeURIComponent(s.code)+"'>";
    b.onclick=()=>clickCustom(s.code);
    b.oncontextmenu=ev=>{ev.preventDefault();stickerMenu(ev,s.code)};
    grid.appendChild(b);});
}
function builtinPackOf(code){                          // code → 所属内置包 pack_id
  for(const pk of (state.shopPacks||[]))
    if((pk.items||[]).some(x=>x.code===code))return pk.pack_id;
  return "";
}
function renderShop(box){
  box.innerHTML="";
  if(!state.shopPacks){box.innerHTML="<div class='trial'>正在加载商店…</div>";return}
  state.shopPacks.forEach(pk=>{
    const sub=packIsSub(pk.pack_id);
    const row=document.createElement("div");row.className="sp";
    row.innerHTML="<span class='nm'>"+esc(pk.name)+"</span>"+
      "<span class='em'>"+(pk.items||[]).map(x=>esc(x.emoji)).join("")+"</span>"+
      "<button class='"+(sub?"on":"")+"'>"+(sub?"已订阅 · 退订":"＋ 订阅")+"</button>";
    row.querySelector("button").onclick=()=>shopSub(pk.pack_id,!sub);
    box.appendChild(row);});
}
function openShop(){                       // 打开商店视图时按需拉目录（首次）
  if(!state.shopPacks)shopPost({op:"list"});
}
function shopPost(body){
  body.token = state.token;                 // 只进 POST 体，不进 URL（P0 验收）
  return fetch("/api/shop",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)}).then(r=>r.json())
    .then(d=>{if(!d.ok)showStatus(d.error||"操作失败");return d}).catch(()=>null);
}
function shopSub(pack_id,on){
  shopPost({op:"sub",pack_id:pack_id,on:on})
    .then(d=>{if(d&&d.ok)showStatus(on?"已订阅表情包":"已退订表情包")});
}
function packPost(body,okMsg){
  body.token = state.token;                 // 只进 POST 体，不进 URL（P0 验收）
  return fetch("/api/pack",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)}).then(r=>r.json())
    .then(d=>{showStatus(d.ok?(okMsg||"已更新"):(d.error||"操作失败"));return d}).catch(()=>null);
}
function reorderSticker(code,dir){
  packPost({op:"reorder",code:code,dir:dir},"顺序已更新");
}
function renamePack(pack){
  const n=window.prompt("重命名贴纸包（1~16 位中英文/数字/空格/_-）",pack);
  if(n==null)return;const v=n.trim();
  if(!v||v===pack)return;
  if(!/^[\w\u4e00-\u9fa5 \-]{1,16}$/.test(v)){showStatus("包名仅支持中英文/数字/空格/_-（≤16字）");return}
  packPost({op:"rename",pack:pack,new:v},"包已重命名");
}
function delPack(pack){
  if(!window.confirm("删除贴纸包「"+pack+"」？包内贴纸将一并删除。"))return;
  packPost({op:"del",pack:pack},"包已删除");
}
function clearPackCover(pack){packPost({op:"cover_del",pack:pack},"已恢复默认封面")}
function pickPackCover(pack){
  const f=$("#fpackcover");f.value="";
  f.onchange=()=>{const file=f.files&&f.files[0];if(!file)return;
    const rd=new FileReader();
    rd.onload=()=>{
      const b64=String(rd.result).split(",")[1]||"";
      const ext=(file.name.split(".").pop()||"png").toLowerCase();
      packPost({op:"cover_set",pack:pack,img:{ext:ext,data:b64}},"封面已更新");};
    rd.onerror=()=>showStatus("读取图片失败");
    rd.readAsDataURL(file);};
  f.click();
}
// ---- 右键上下文菜单（自定义包 / 内置包 / 单条贴纸）----
function ctxMenu(x,y,items){
  closeCtx();
  const m=document.createElement("div");m.id="ctxmenu";
  items.forEach(it=>{
    if(it==="-"){const hr=document.createElement("div");hr.className="hr";m.appendChild(hr);return}
    const d=document.createElement("div");d.className="mi";d.textContent=it[0];
    d.onclick=ev=>{ev.stopPropagation();closeCtx();it[1]()};
    m.appendChild(d);});
  document.body.appendChild(m);
  m.style.left=Math.min(x,window.innerWidth-m.offsetWidth-8)+"px";
  m.style.top=Math.min(y,window.innerHeight-m.offsetHeight-8)+"px";
}
function closeCtx(){const m=document.getElementById("ctxmenu");if(m)m.remove()}
document.addEventListener("click",closeCtx);
function packMenu(ev,pack){
  const hasCover=state.packMeta[pack]&&state.packMeta[pack].cover;
  ctxMenu(ev.clientX,ev.clientY,[
    ["✏️ 重命名",()=>renamePack(pack)],
    ["🖼 设置/更换封面",()=>pickPackCover(pack)],
    ...(hasCover?[["♻️ 清除封面",()=>clearPackCover(pack)]]:[]),
    "-",
    ["🗑 删除贴纸包",()=>delPack(pack)]]);
}
function shopPackMenu(ev,pk){
  const sub=packIsSub(pk.pack_id);
  ctxMenu(ev.clientX,ev.clientY,[
    [sub?"退订该包":"订阅该包",()=>shopSub(pk.pack_id,!sub)],
    ["🛍 打开商店",()=>{state.shopOpen=true;openShop();buildEmoji()}]]);
}
function stickerMenu(ev,code){
  const info=state.customStickers[code];
  const fav=loadFavEmoji().includes(code);
  const items=[[fav?"⭐ 取消收藏":"⭐ 收藏",()=>toggleFavEmoji(code)]];
  if(info){                        // 自定义贴纸：包内排序
    items.push("-",
      ["⇧ 上移",()=>reorderSticker(code,"up")],
      ["⇩ 下移",()=>reorderSticker(code,"down")],
      ["⤒ 置顶",()=>reorderSticker(code,"top")],
      ["⤓ 置底",()=>reorderSticker(code,"bottom")]);
  }
  ctxMenu(ev.clientX,ev.clientY,items);
}
function sendSticker(code){
  if(channelRO()){showStatus("当前频道只读");return;}
  fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,channel:state.cur.type,to:state.cur.type==="public"?undefined:(state.cur.uid||state.cur.gid),sticker:code})})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"发送失败")});
}
function send(){
  if(channelRO()){showStatus("当前频道只读");return;}
  const owner={...state.cur},key=convKey(),token = state.token,original=$("#text").value;
  const version=(state.draftVersions||{})[key]||0;
  const t=$("#text").value.trim();
  if(!t)return;
  if(state.editSeq!=null){                         // R55-3：编辑态 → 走 /api/edit
    const seq=state.editSeq;
    fetch("/api/edit",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({token:state.token,seq:seq,text:t,rich:richSegs(t)})})
      .then(r=>r.json()).then(d=>{
        if(d.ok){if(state.token===token&&convKey()===key&&state.editSeq===seq&&$("#text").value===original){$("#text").value="";growTextArea();cancelEdit();pushDraft();}}
        else showStatus(d.error||"编辑失败")});
    return;
  }
  const body={token:state.token,channel:state.cur.type,text:t,rich:richSegs(t)};
  if($("#silent").checked)body.silent=true;      // R26C 静默发送
  const dsel=$("#disguise");if(dsel&&dsel.value)body.disguise=dsel.value;   // R70E 消息伪装
  if(state.burnMode)body.burn=true;              // R14 阅后即焚发送
  if(state.reply)body.reply=state.reply;         // R41G：附带引用快照
  if(state.cur.type!=="public")body.to=state.cur.uid||state.cur.gid;
  fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{if(d.ok){
      if(state.token!==token)return;
      if(((state.draftVersions||{})[key]||0)!==version)return;
      state.drafts[key]="";
      writeDraft(owner,"",token);
      if(convKey()===key&&state.editSeq==null&&$("#text").value===original){
        clearTimeout(pushDraft.t);
        $("#text").value="";growTextArea();cancelReply();
      }
    }else{showStatus(d.error||"发送失败，文本已保留可重发")}})
    .catch(()=>{showStatus("⚠ 发送失败，文本已保留，点击发送即可重发");});   // R60：网络断连 → 保留草稿供重发
}
// ---- R23 网页端图片/文件 ----
function fmtSize(n){n=+n||0;if(n<1024)return n+"B";if(n<1048576)return (n/1024).toFixed(1)+"KB";return (n/1048576).toFixed(1)+"MB";}
function uploadSend(file,kind){
  if(channelRO()){showStatus("当前频道只读");return;}
  const owner={...state.cur},token = state.token;
  const rd=new FileReader();
  rd.onload=()=>{
    if(state.token!==token)return;
    const b64=String(rd.result).split(",")[1]||"";
    fetch("/api/upload",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({token:state.token,name:file.name,kind:kind,data:b64})})
      .then(r=>r.json()).then(d=>{
        if(!d.ok){showStatus(d.error||"上传失败");return}
        if(state.token===token)sendFile(d.file,owner,token);})
      .catch(()=>showStatus("上传失败，请重新选择文件"));
  };
  rd.onerror=()=>showStatus("读取文件失败");
  rd.readAsDataURL(file);
}
function sendFile(f,owner={...state.cur},token = state.token){
  if(state.token!==token)return;
  const body={token:token,channel:owner.type,file:f};
  if(owner.type!=="public")body.to=owner.uid||owner.gid;
  fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"发送失败")})
    .catch(()=>showStatus("文件消息发送失败，请重试"));
}
// ---- R51 网页端：定时发送（服务器托管）+ 撤回（scope） ----
function delMsg(seq,scope){
  fetch("/api/del",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,seq:seq,scope:scope||"self"})})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"撤回失败")});
}
// ---- R60 web 消息多选：批量删除 / 合并转发 ----
function selSet(){if(!state.selSet)state.selSet=new Set();return state.selSet;}
function selBoxes(){
  const s=selSet(),out=[];
  document.querySelectorAll("#msgs .msg").forEach(n=>{if(n.dataset.seq&&s.has(+n.dataset.seq))out.push(n);});
  return out;
}
function toggleSel(box){
  const s=selSet(),seq=+box.dataset.seq||0;if(!seq)return;
  if(s.has(seq)){s.delete(seq);box.classList.remove("sel");}
  else{s.add(seq);box.classList.add("sel");}
  renderSelBar();
}
function clearSel(){const s=selSet();s.clear();document.querySelectorAll("#msgs .msg.sel").forEach(n=>n.classList.remove("sel"));renderSelBar();}
function selAll(){
  const s=selSet();
  document.querySelectorAll("#msgs .msg").forEach(n=>{const q=+n.dataset.seq||0;if(q){s.add(q);n.classList.add("sel");}});
  renderSelBar();
}
function renderSelBar(){
  let bar=document.getElementById("selbar");
  if(!state.selSet||state.selSet.size===0){
    if(bar){bar.style.display="none";}
    return;
  }
  if(!bar){
    bar=document.createElement("div");bar.id="selbar";
    bar.innerHTML="<span id='selcnt'></span><button id='selAllBtn'>全选</button><button id='selFwd'>↪ 转发</button><button id='selDel' class='delbtn'>🗑 删除</button><button id='selCancel'>取消</button>";
    document.body.appendChild(bar);
    $("#selAllBtn").onclick=()=>selAll();
    $("#selFwd").onclick=()=>selForward();
    $("#selDel").onclick=()=>selDelete();
    $("#selCancel").onclick=()=>clearSel();
  }
  bar.style.display="flex";
  $("#selcnt").textContent="已选 "+state.selSet.size+" 条　";
}
function selDelete(){
  const boxes=selBoxes();if(!boxes.length)return;
  const mine=boxes.filter(n=>+n.dataset.own===1);
  const others=boxes.filter(n=>+n.dataset.own!==1);
  if(!confirm("确认删除选中的 "+boxes.length+" 条消息？"+((state.is_admin||state.cur.type==="private")&&others.length?"\n（含 "+others.length+" 条他人消息，将按权限撤回）":"")))return;
  const seqs=[...selSet()];
  seqs.forEach(seq=>{
    const row=boxes.find(n=>+n.dataset.seq===seq);
    const me=row?(row.dataset.own==="1"):true;
    const scope=(me?"self":(state.is_admin?((state.cur.type==="group")?"both":"both"):(state.cur.type==="private"?"both":"self")));
    delMsg(seq,scope);
  });
  clearSel();
}
function selForward(){
  const boxes=selBoxes();
  const items=[];
  boxes.forEach(b=>{
    const ra=b.__raw||{};
    const t=(ra.text||"").trim();
    if(t){items.push({nick:ra.nick||"?",text:t,seq:ra.seq||0,ts:Date.now()/1000|0});}
  });
  if(items.length===0){showStatus("选中的都是图片/文件，暂不支持转发");return;}
  fwdPickDialog(items);
}
function fwdPickDialog(items){
  let d=document.getElementById("fwddlg");if(d)d.remove();
  d=document.createElement("div");d.id="fwddlg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:14px;width:min(320px,90vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:4px'>↪ 合并转发 "+items.length+" 条消息</div>"
    +"<div style='font-size:11px;color:var(--dim);margin-bottom:8px'>选择目标会话（公共频道 / 好友 / 群）</div>"
    +"<div id='fwdtargets' style='max-height:240px;overflow:auto'></div>"
    +"<div style='margin-top:10px;text-align:right'><button id='fwdClose'>取消</button></div>";
  d.appendChild(card);
  d.onclick=e=>{if(e.target===d)d.remove()};
  document.body.appendChild(d);
  $("#fwdClose").onclick=()=>d.remove();
  const box=$("#fwdtargets");
  function row(label,fn){
    const r=document.createElement("div");
    r.style.cssText="display:flex;align-items:center;gap:6px;padding:6px 8px;border-radius:8px;cursor:pointer";
    r.onmouseenter=()=>{r.style.background="rgba(255,138,92,.08)"};
    r.onmouseleave=()=>{r.style.background="transparent"};
    r.innerHTML="<span style='flex:1'>"+label+"</span>";
    r.onclick=()=>{d.remove();sendMerged(items,fn);};
    box.appendChild(r);
  }
  row("💬 公共频道",{type:"public"});
  (state.convos||[]).forEach(c=>{
    const u=(state.roster||[]).find(x=>x.uid===c.uid);
    row("👤 "+esc(u?u.nick:c.nick||("用户"+c.uid)),{type:"private",uid:c.uid});
  });
  (state.serverGroups.length?state.serverGroups:state.groups||[]).forEach(g=>row("👥 "+esc(g.name||("群"+g.gid)),{type:"group",gid:g.gid}));
}
function sendMerged(items,target){
  const seqs=items.map(it=>+it.seq||0).filter(s=>s>0);
  if(seqs.length===0){showStatus("无法合并转发：缺少源消息序号");return;}
  const body={token:state.token,channel:target.type,text:"",fwd_seqs:seqs};
  const cur=state.cur||{};
  body.fwd_from={type:cur.type||"public"};
  if(cur.type==="private"&&cur.uid!=null)body.fwd_from.uid=cur.uid;
  if(cur.type==="group"&&cur.gid!=null)body.fwd_from.gid=cur.gid;
  if(target.type==="private")body.to=target.uid;
  if(target.type==="group")body.to=target.gid;
  fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"转发失败");else{showStatus("✅ 已转发 "+seqs.length+" 条消息");clearSel();}});
}
function adminOp(op,uid,on){
  const body={token:state.token,op:op};
  if(uid!=null)body.uid=uid;
  if(on!=null)body.on=!!on;
  fetch("/api/admin",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{if(!d.ok)showStatus(d.error||"操作失败")});
}
function onCleared(d){
  if(d.all){                                     // 清空全部：重载当前会话历史
    $("#msgs").innerHTML="";
    if(state.cur.type==="public"||state.cur.uid||state.cur.gid)loadHistory(state.cur);
    addSys("🧹 管理员已清空全部聊天记录");
  }else if(d.uid!=null){
    const u=(state.roster||[]).find(x=>x.uid===d.uid)||{};
    if(state.cur.uid===d.uid||state.cur.type==="public"){ // 命中当前会话 → 重载
      $("#msgs").innerHTML="";
      loadHistory(state.cur);
    }
    addSys("🧹 管理员已清空用户 "+(u.nick||d.uid)+" 的全部消息");
  }
}
function adminPanel(){
  let d=document.getElementById("admldg");
  if(d){d.remove();return}
  d=document.createElement("div");d.id="admldg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:14px;width:min(340px,90vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:4px;color:#b71c1c'>🧹 管理员面板</div>"
    +"<div style='font-size:11px;color:var(--dim);margin-bottom:10px'>以下操作对全员生效，不可恢复，请谨慎使用</div>"
    +"<button id='admClear' style='width:100%;background:#fdecea;color:#b71c1c;border:1px solid #f5c6c2;margin-bottom:8px'>清空全部聊天记录（全员）</button>"
    +"<div style='display:flex;gap:6px;margin-bottom:8px'>"
    +"  <button id='admGroups' style='flex:1'>👥 群管理</button>"
    +"  <button id='admAudit' style='flex:1'>📋 审计日志</button>"
    +"</div>"
    +"<div style='font-size:12px;color:var(--dim);margin-bottom:4px'>在线用户</div>"
    +"<div style='display:flex;gap:4px;margin-bottom:4px'>"
    +"  <input id='admNick' placeholder='昵称/uid' value='' style='flex:1;padding:2px 4px'>"
    +"  <button id='admKickNick'>踢下线</button>"
    +"</div>"
    +"<div id='admList' style='max-height:200px;overflow:auto'></div>"
    +"<div style='margin-top:10px;text-align:right'><button id='admClose'>关闭</button></div>";
  d.appendChild(card);
  d.onclick=e=>{if(e.target===d)d.remove()};
  document.body.appendChild(d);
  $("#admClear").onclick=()=>{if(confirm("确认清空全部聊天记录？全员本地历史将同步删除，不可恢复。")){adminOp("clear_all");showStatus("✅ 已提交：清空全部聊天记录")}};
  $("#admGroups").onclick=()=>{d.remove();adminGroupsPanel()};
  $("#admAudit").onclick=()=>{d.remove();auditPanel()};
  $("#admKickNick").onclick=()=>{const t=$("#admNick").value.trim();if(!t){showStatus("请输入昵称/uid");return}adminOp("kick",t);showStatus("✅ 已提交：踢 @"+t);$("#admNick").value=""};
  $("#admNick").onkeydown=e=>{if(e.key==="Enter")$("#admKickNick").onclick()};
  $("#admClose").onclick=()=>d.remove();
  function loadAdminUsers(){
  fetch("/api/admin",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,op:"users"})})
    .then(r=>r.json()).then(d=>{
      if(d.ok&&Array.isArray(d.users))state.admin_users=d.users;
      if(document.getElementById("admldg"))renderAdm();
    });
}
const renderAdm=()=>{
    const box=$("#admList");box.innerHTML="";
    const list=(state.admin_users||state.roster||[]).slice()
      .sort((a,b)=>(a.nick||"").localeCompare(b.nick||""));
    list.forEach(u=>{
      const inv=!!u.invisible;
      // roster 条目天生在线；admin_users 用 online 字段区分在线/离线
      const online=u.hasOwnProperty("online")?!!u.online:true;
      const row=document.createElement("div");
      row.style.cssText="display:flex;align-items:center;gap:6px;padding:3px 0;border-bottom:1px dashed var(--line,#eee)";
      row.innerHTML="<span style='flex:1'>"
        +(inv?"👻 ":"")
        +"<span style='color:"+(online?"#2e7d32":"#999")+"'>"+(online?"●":"○")+"</span> "
        +esc(u.nick||"用户"+u.uid)
        +(inv?" <span style='color:#8e24aa;font-size:11px'>隐身</span>":"")
        +(online?"":" <span style='color:#bbb;font-size:11px'>离线</span>")
        +"</span>"
        +"<button class='ghost' style='font-size:11px' onclick='grpUserInfo("+u.uid+")'>资料</button>"
        +(inv?"<button class='ghost' style='font-size:11px' onclick='adminOp(\"force_invis\","+u.uid+",false)'>显身</button>"
             :"<button class='ghost' style='font-size:11px' onclick='adminOp(\"force_invis\","+u.uid+",true)'>隐身</button>")
        +(online?"<button class='ghost' style='font-size:11px' onclick='adminOp(\"kick\","+u.uid+")'>踢下线</button>":"")
        +"<button class='ghost' style='font-size:11px' onclick='adminOp(\"clear_uid\","+u.uid+")'>清空其消息</button>";
      box.appendChild(row);
    });
};
  renderAdm();loadAdminUsers();
  const timer=setInterval(()=>{if(document.getElementById("admldg")){renderAdm();loadAdminUsers()}else clearInterval(timer)},5000);
}
// ---- R56 网页端：系统管理员群管理：目录+增删成员+解散 ----
let _grpData=[],_grpSelG=-1,_grpSelM=-1;
function grpReq(op,gid,uid,cb){
  const body={token:state.token,op:op,gid:gid};
  if(uid!=null)body.uid=uid;
  fetch("/api/admin",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)})
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"操作失败");return}
      if(cb)cb();
    });
}
function loadGrpData(cb){
  fetch("/api/admin",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,op:"groups"})})
    .then(r=>r.json()).then(d=>{_grpData=d.groups||[];if(cb)cb();});
}
function adminGroupsPanel(){
  let d=document.getElementById("grpdlg");
  if(d){d.remove();return}
  d=document.createElement("div");d.id="grpdlg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;z-index:100";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:14px;width:min(760px,94vw);height:min(560px,88vh);display:flex;flex-direction:column";
  card.innerHTML=
    "<div style='font-weight:600;color:#b71c1c'>👥 群管理 · 系统管理员</div>"
    +"<div style='font-size:11px;color:var(--dim);margin-bottom:8px'>选中群查看成员；可增删成员或直接解散群</div>"
    +"<div style='display:flex;flex:1;gap:10px;min-height:0'>"
    +"  <div style='flex:1;display:flex;flex-direction:column;min-width:0'>"
    +"    <div style='font-size:12px;color:var(--dim);margin-bottom:4px'>群聊</div>"
    +"    <div id='gpList' style='flex:1;overflow:auto;border:1px solid var(--line,#eee);border-radius:8px'></div>"
    +"  </div>"
    +"  <div style='flex:1;display:flex;flex-direction:column;min-width:0'>"
    +"    <div style='font-size:12px;color:var(--dim);margin-bottom:4px'>成员（选中成员可移除）</div>"
    +"    <div id='gpMem' style='flex:1;overflow:auto;border:1px solid var(--line,#eee);border-radius:8px'></div>"
    +"  </div>"
    +"</div>"
    +"<div style='margin-top:10px;display:flex;gap:6px;align-items:center;flex-wrap:wrap'>"
    +"  <div style='font-size:11px;color:var(--dim)'>在线</div>"
    +"  <select id='gpAddSel' style='flex:1;min-width:120px;max-width:190px'></select>"
    +"  <button id='gpAdd'>➕ 加</button>"
    +"  <input id='gpNick' placeholder='昵称/uid（可加离线）' value='' style='flex:1;min-width:120px;padding:2px 4px'>"
    +"  <button id='gpAddNick'>⌨ 昵称加</button>"
    +"  <button id='gpRemove'>➖ 移除</button>"
    +"  <button id='gpDissolve' style='background:#fdecea;color:#b71c1c;border:1px solid #f5c6c2'>💣 解散</button>"
    +"  <button id='gpClose'>关闭</button>"
    +"</div>";
  d.appendChild(card);
  d.onclick=e=>{if(e.target===d){d.remove();_grpData=[]}};
  document.body.appendChild(d);
  $("#gpClose").onclick=()=>d.remove();
  $("#gpAdd").onclick=()=>{
    const g=_grpData[_grpSelG];const v=parseInt($("#gpAddSel").value);
    if(!g||isNaN(v)){showStatus("请先选择群与候选成员");return}
    grpReq("group_add",g.gid,v,()=>{showStatus("✅ 已加入成员");reloadGrp()});
  };
  $("#gpAddNick").onclick=()=>{
    const g=_grpData[_grpSelG];const t=$("#gpNick").value.trim();
    if(!g){showStatus("请先选择一个群");return}
    if(!t){showStatus("请输入昵称或uid");return}
    grpReq("group_add_nick",g.gid,t,()=>{showStatus("✅ 已加入（含离线用户）");$("#gpNick").value="";reloadGrp()});
  };
  $("#gpNick").onkeydown=e=>{if(e.key==="Enter")$("#gpAddNick").onclick()};
  $("#gpRemove").onclick=()=>{
    const g=_grpData[_grpSelG];
    if(!g||_grpSelM==null){showStatus("请先选择群和要移除的成员");return}
    const m=g.members[_grpSelM];if(!m)return;
    if(m.uid===g.owner){showStatus("⚠ 不能移除群主，请先解散群");return}
    grpReq("group_remove",g.gid,m.uid,()=>{showStatus("✅ 已移除成员");reloadGrp()});
  };
  $("#gpDissolve").onclick=()=>{
    const g=_grpData[_grpSelG];if(!g){showStatus("请先选择一个群");return}
    if(g.public){showStatus("⚠ 公共频道为系统频道，不能解散");return}
    if(confirm("确认解散群「"+g.name+"」？将移除全部成员且不可恢复。"))
      grpReq("group_dissolve",g.gid,null,()=>{showStatus("✅ 已解散该群");reloadGrp()});
  };
  const reloadGrp=()=>loadGrpData(()=>{_grpSelG=-1;_grpSelM=-1;renderGrp();renderMem();renderAddSel()});
  loadGrpData(()=>{_grpSelG=-1;_grpSelM=-1;renderGrp();renderMem();renderAddSel()});
}
function renderGrp(){
  const box=$("#gpList");box.innerHTML="";
  _grpData.forEach((g,i)=>{
    const r=document.createElement("div");
    r.style.cssText="padding:7px 9px;border-bottom:1px dashed var(--line,#eee);cursor:pointer;display:flex;justify-content:space-between;"+(i===_grpSelG?"background:#e8f1fd":"");
    r.innerHTML="<span>"+esc(g.name)+"</span><span style='color:#888'>"+g.member_count+"/"+(g.member_max!==undefined?g.member_max:"?")+"</span>";
    r.onclick=()=>{_grpSelG=i;_grpSelM=-1;renderGrp();renderMem();renderAddSel()};
    box.appendChild(r);
  });
}
function renderMem(){
  const box=$("#gpMem");box.innerHTML="";
  const g=_grpData[_grpSelG];
  if(!g){box.innerHTML="<div style='padding:10px;color:#999;font-size:12px'>← 选择左侧群查看成员</div>";return}
  const mems=(g.members||[]).slice().sort((a,b)=>(a.nick||"").localeCompare(b.nick||""));
  mems.forEach((m,i)=>{
    const r=document.createElement("div");
    const tag=(m.uid===g.owner?"👑":(((g.admins||[]).indexOf(m.uid)>=0)?"🛡":""));
    r.style.cssText="padding:6px 9px;border-bottom:1px dashed var(--line,#eee);cursor:pointer;display:flex;align-items:center;gap:6px;"+(i===_grpSelM?"background:#e8f1fd":"");
    const span=document.createElement("span");span.style.cssText="flex:1";
    span.innerHTML=tag+(m.invisible?"👻 ":"")+esc(m.nick||("用户"+m.uid))+" <span style='color:#888'>#"+m.uid+"</span>"
      +(m.invisible?" <span style='color:#8e24aa;font-size:11px'>隐身</span>":"");
    const bt=document.createElement("button");
    bt.className="ghost";bt.style.cssText="font-size:11px";
    bt.textContent="🔍 所属群";
    bt.onclick=ev=>{ev.stopPropagation();grpUserInfo(m.uid)};
    r.appendChild(span);r.appendChild(bt);
    r.onclick=()=>{_grpSelM=i;renderMem()};
    box.appendChild(r);
  });
}
function grpUserInfo(uid){
  fetch("/api/admin",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,op:"user_groups",uid:uid})})
    .then(r=>r.json()).then(d=>{
      if(!d.ok){showStatus(d.error||"查询失败");return}
      const g=d.groups||[];
      const lines=["昵称: "+(d.nick||d.uid)+"  #"+d.uid,
             "状态: "+(d.online?"● 在线":"○ 离线")+(d.invisible?"  👻 隐身":"")];
      lines.push("","所属群("+g.length+"):");
      if(g.length)lines.push(...g.map(x=>"["+x.gid+"] "+x.name+" · "+(x.role==="owner"?"👑群主":x.role==="admin"?"🛡管理":"成员")));
      else lines.push("（未加入任何群）");
      alert(lines.join("\r\n"));
    });
}
function renderAddSel(){
  const sel=$("#gpAddSel");if(!sel)return;
  sel.innerHTML="";
  const g=_grpData[_grpSelG];
  if(!g){sel.innerHTML="<option>先选择群</option>";return}
  const inIds={};(g.members||[]).forEach(m=>inIds[m.uid]=1);
  const cands=(state.roster||[]).filter(u=>!inIds[u.uid]).sort((a,b)=>(a.nick||"").localeCompare(b.nick||""));
  if(cands.length===0){sel.innerHTML="<option>无候选用户</option>";return}
  cands.forEach(u=>{const o=document.createElement("option");o.value=u.uid;o.textContent=esc(u.nick||("用户"+u.uid))+"  #"+u.uid;sel.appendChild(o);});
}
// ---- 网页端：管理员操作审计日志展示 ----
const _ADM_ACT={"admin_kick":"踢下线","admin_clear_all":"清空全部记录",
  "admin_clear_uid":"清空用户消息","admin_group_add":"群加成员",
  "admin_group_remove":"群撤成员","admin_group_dissolve":"解散群",
  "admin_user_get":"查看用户资料","admin_force_invis":"管理员强制显身/隐身"};
function auditPanel(){
  fetch("/api/admin",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,op:"audit"})})
    .then(r=>r.json()).then(d=>{
      const rows=d.rows||[];
      let dl=document.getElementById("audldg");
      if(dl)dl.remove();
      dl=document.createElement("div");dl.id="audldg";
      dl.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;z-index:100";
      const card=document.createElement("div");
      card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:14px;width:min(480px,92vw);max-height:78vh;display:flex;flex-direction:column";
      card.innerHTML="<div style='font-weight:600;color:#b71c1c'>📋 审计日志 · 管理员操作</div>"
        +"<div style='font-size:11px;color:var(--dim);margin-bottom:6px'>今日共 "+rows.length+" 条（管理员在校操作）</div>"
        +"<div id='audBody' style='flex:1;overflow:auto'></div>"
        +"<div style='margin-top:8px;text-align:right'><button id='audClose'>关闭</button></div>";
      dl.appendChild(card);dl.onclick=e=>{if(e.target===dl)dl.remove()};
      document.body.appendChild(dl);
      $("#audClose").onclick=()=>dl.remove();
      const body=$("#audBody");
      if(!rows.length){body.innerHTML="<div style='color:#999;font-size:12px;padding:8px'>暂无管理员操作记录</div>";return}
      rows.reverse().forEach(r=>{
        const action=_ADM_ACT[r.type]||r.type;
        const who=(r.uid==null?"?":("@"+r.uid));
        const what=r.target!=null?(r.target_nick!=null?("@ "+(r.target_nick||r.target)+" #"+r.target):("#"+r.target)):"";
        const gid=r.gid!=null?("群#"+r.gid):"";
        const line=document.createElement("div");
        line.style.cssText="padding:6px 2px;border-bottom:1px dashed var(--line,#eee);font-size:12px";
        line.innerHTML="<b>"+esc(action)+"</b> "+esc(who+" "+what+" "+gid)
          +"<div style='color:var(--dim);font-size:11px'>"+esc(r.time||"")+"</div>";
        body.appendChild(line);
      });
    });
}
function schedPanel(){
  let d=document.getElementById("scheddlg");
  if(d){d.remove();return}
  d=document.createElement("div");d.id="scheddlg";
  d.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;z-index:99";
  const card=document.createElement("div");
  card.style.cssText="background:var(--side,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:14px;width:min(340px,90vw)";
  card.innerHTML="<div style='font-weight:600;margin-bottom:8px'>⏰ 定时发送（服务器托管）</div>"
    +"<div id='schedList'></div>"
    +"<div style='margin-top:10px;display:flex;align-items:center;gap:6px'>"
    +"<input id='schedMin' type='number' min='1' max='120' value='1' style='width:58px'>"
    +"<span>分钟后发送输入框内容</span><button id='schedAdd'>定时</button></div>"
    +"<div style='margin-top:10px;text-align:right'><button id='schedClose'>关闭</button></div>";
  d.appendChild(card);
  d.onclick=e=>{if(e.target===d)d.remove()};
  document.body.appendChild(d);
  renderSchedList();
  $("#schedClose").onclick=()=>d.remove();
  $("#schedAdd").onclick=()=>{
    const mins=Math.max(1,parseInt($("#schedMin").value)||1);
    const t=$("#text").value.trim();
    if(!t){showStatus("先把要定时发送的内容打好");return}
    const body={token:state.token,action:"set",channel:state.cur.type,text:t,minutes:mins};
    if(state.cur.type!=="public")body.to=state.cur.uid||state.cur.gid;
    fetch("/api/sched",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
      .then(r=>r.json()).then(r=>{
        if(!r.ok){showStatus(r.error||"定时失败");return}
        $("#text").value="";
        showStatus("✅ 已定时（服务器托管，离线也会到点发出）");
        refreshSched();});
  };
}
function renderSchedList(){
  const box=$("#schedList");if(!box)return;
  box.innerHTML="";
  const list=(state.scheds||[]).slice().sort((a,b)=>a.fire_at-b.fire_at);
  if(!list.length){box.innerHTML="<div style='color:var(--dim)'>暂无待发定时消息</div>";return}
  list.forEach(r=>{
    const remain=Math.max(0,Math.floor(r.fire_at-Date.now()/1000));
    const mm=String(Math.floor(remain/60));const ss=String(remain%60).padStart(2,"0");
    const row=document.createElement("div");
    row.style.cssText="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:3px 0";
    row.innerHTML="<span>["+new Date(r.fire_at*1000).toTimeString().slice(0,5)+"] 剩"+mm+"分"+ss+"秒 "
      +esc(String(r.text||"").slice(0,18))+"</span>";
    const c=document.createElement("button");c.textContent="取消";
    c.onclick=()=>{
      fetch("/api/sched",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({token:state.token,action:"cancel",rid:r.rid})})
        .then(r=>r.json()).then(r=>{if(!r.ok)showStatus(r.error||"取消失败")});
    };
    row.appendChild(c);
    box.appendChild(row);
  });
}
function refreshSched(){
  fetch("/api/sched",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({token:state.token,action:"list"})})
    .then(r=>r.json()).then(r=>{if(r.ok){state.scheds=r.scheds||[];renderSchedList();}});
}
$("#btnImg").onclick=()=>$("#fimg").click();
$("#btnFile").onclick=()=>$("#ffile").click();
$("#fimg").onchange=e=>{const f=e.target.files[0];if(f)uploadSend(f,"image");e.target.value="";};
$("#ffile").onchange=e=>{const f=e.target.files[0];if(f)uploadSend(f,"file");e.target.value="";};
document.getElementById("mpfile").onchange=e=>{const n=e.target.files.length;document.getElementById("mping").textContent=n?("📷 已选 "+n+" 张图"):"";};
// ---- R67 手机端：会话列表抽屉（窄屏 #side 转 fixed + 遮罩） ----
function sideScrim(){let s=$("#scrim");if(!s){s=document.createElement("div");s.id="scrim";
  s.onclick=closeSide;document.body.appendChild(s);}return s;}
function toggleSide(){const open=$("#side").classList.toggle("open");
  sideScrim().classList.toggle("on",open);}
function closeSide(){$("#side").classList.remove("open");const s=$("#scrim");if(s)s.classList.remove("on");}
function openStream(){
  if(!state.token)return;
  if(state.esRetry){clearTimeout(state.esRetry);state.esRetry=null;}
  if(state.es)state.es.close();
  function mpMTime(ts){const d=new Date(ts*1000);const n=Date.now();const s=(n-ts*1000)/1000;if(s<60)return"刚刚";if(s<3600)return Math.floor(s/60)+"分钟前";if(s<86400)return Math.floor(s/3600)+"小时前";if(s<86400*3)return Math.floor(s/86400)+"天前";const p=x=>String(x).padStart(2,"0");return(d.getMonth()+1)+"月"+p(d.getDate()+"")+"日"}
  const mfx=(a,b)=>{const s=(b.toString().charCodeAt(0)||0)%a.length;return a[s]};     // 头像色板
  const mpAL="#07c160,#ff8a5c,#5aa9e6,#c77bec,#f5a623,#e8635a,#3ba676,#9b6bd8".split(",");
  const mavColor=u=>{try{return mpAL[Math.abs(Number(u))%mpAL.length]}catch(e){return mpAL[0]}};
  function mpgrid(fns){
    const n=fns.length;if(!n)return"";
    const cls=n===1?"mpc-grid row1":(n===2||n===4?"mpc-grid row2":"mpc-grid");
    return "<div class='"+cls+"'>"+fns.map(f=>"<img src='/api/moment_img/"+encodeURIComponent(f)+"' loading='lazy' onclick='window.open(this.src)'></img>").join("")+"</div>";
  }
  window.closeMoments=function(){state.mpanelOpen=false;document.getElementById("mpanel").style.display="none";uxSelectNavigation('chat')};
  function updateMomDot(){                         // R68 朋友圈互动红点
    const e=document.getElementById("momDot");if(!e)return;
    if(state.momUnread>0){e.textContent=state.momUnread>99?"99+":state.momUnread;e.style.display="inline-block";}
    else{e.style.display="none";}}
  window.momBump=function(d){                      // R68：窗口未开时他人新动态/新赞/新评 → 未读+1
    const p=d.post;if(!p)return;
    const pid=p.pid||d.pid,likes=new Set(p.likes||[]),n=(p.comments||[]).length;
    const prev=state.momSig[pid];let other=false;
    if(d.t==="moment_new")other=(p.uid!==state.uid);
    else if(prev){
      const al=[...likes].filter(u=>!prev.likes.has(u));
      const ac=(p.comments||[]).slice(prev.n);
      other=al.some(u=>u!==state.uid)||ac.some(c=>c&&c.uid!==state.uid);}
    state.momSig[pid]={likes,n};
    if(other&&!state.mpanelOpen){state.momUnread+=1;updateMomDot();}};
  window.momentLike=function(pid,on){fetch("/api/moment_like",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token:state.token,pid,on})}).then(()=>window.fetchMoments())}
  window.momentComment=function(pid){
    const inp=document.getElementById("mc-"+pid);if(!inp)return;
    const t=(inp.value||"").trim();if(!t)return;
    fetch("/api/moment_comment",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token:state.token,pid,text:t})}).then(()=>window.fetchMoments())}
  window.momentDel=function(pid){if(confirm("确定删除这条动态？"))fetch("/api/moment_del",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token:state.token,pid})}).then(()=>window.fetchMoments())}
  window.openMoments=function(){
    uxSelectNavigation('moments');
    state.mpanelOpen=true;document.getElementById("mpanel").style.display="block";
    const me=document.getElementById("mcovMe");
    if(me){me.style.background=mavColor(state.uid);me.textContent=(state.nick||"我").charAt(0).toUpperCase();}
    document.getElementById("mcovCap").textContent="生活原本沉闷，但跑起来就有风";
    window.applyCover(null);
    const my=(state.roster||[]).find(u=>u.uid===state.uid)||{};
    document.getElementById("mcovSig").textContent=(my.sign||"点击设置个性签名");
    fetch("/api/mcover?token="+encodeURIComponent(state.token)).then(r=>r.json())
      .then(d=>{if(d.ok)window.applyCover(d.cover)}).catch(()=>{});
    window.fetchMoments()}
  // ---- 封面：预设渐变 / 上传图片 / 恢复默认；右下昵称下方签名可点击编辑 ----
  const COVP=[["#ffd0b0","#ffb98f"],["#cdeedd","#9fdcb8"],["#d7e2ff","#aec6ff"],
              ["#ffd3de","#ffadc4"],["#e7dcff","#cbb6ff"],["#ffe0a8","#ffc47a"]];
  window.applyCover=function(cover){
    const m=document.getElementById("mcover");if(!m)return;
    m.style.backgroundImage="";m.style.backgroundSize="";m.style.backgroundPosition="";
    if(cover&&cover.mode==="img"){
      m.style.backgroundImage="url('/api/mcovimg?token="+encodeURIComponent(state.token)+"&t="+Date.now()+"')";
      m.style.backgroundSize="cover";m.style.backgroundPosition="center";
    }else if(cover&&cover.mode==="preset"){
      const p=COVP[(Number(cover.preset)||0)%COVP.length];
      m.style.background="linear-gradient(135deg,"+p[0]+","+p[1]+")";
    }else{
      m.style.background="radial-gradient(circle at 20% 30%,rgba(255,255,255,.55),transparent 45%),"
        +"radial-gradient(circle at 85% 20%,rgba(181,255,214,.35),transparent 40%),"
        +"linear-gradient(135deg,#a8d8ea 0%,#f4e3c1 55%,#ffd6e0 100%)";
    }
    const cur=cover?cover.mode+(cover.mode==="preset"?("-"+(cover.preset||0)):""):"def";
    const sel=document.getElementById("mcovPrevs");if(sel)sel.dataset.cur=cur;
  };
  window.toggleCovMenu=function(){
    const p=document.getElementById("mcovPrevs");if(!p)return;
    if(p.style.display==="block"){p.style.display="none";return}
    if(!p.dataset.built){
      p.dataset.built="1";
      const row=document.createElement("div");
      COVP.forEach((c,i)=>{
        const d=document.createElement("div");
        d.className="pv";d.style.background="linear-gradient(135deg,"+c[0]+","+c[1]+")";
        d.title="预设封面 "+(i+1);
        d.onclick=()=>{fetch("/api/mcover",{method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({token:state.token,preset:i})}).then(()=>{window.applyCover({mode:"preset",preset:i});p.style.display="none"})};
        row.appendChild(d);});
      p.appendChild(row);
      const up=document.createElement("div");up.className="pvup";up.textContent="📁 上传图片…";
      up.onclick=()=>{document.getElementById("mcovFile").click()};
      p.appendChild(up);
      const def=document.createElement("div");def.className="pvdef";def.textContent="♻️ 恢复默认";
      def.onclick=()=>{fetch("/api/mcover_del",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({token:state.token})}).then(()=>{window.applyCover(null);p.style.display="none"})};
      p.appendChild(def);
      document.getElementById("mcovFile").onchange=e=>{
        const f=e.target.files[0];e.target.value="";
        if(!f)return;
        const rd=new FileReader();
        rd.onload=()=>{const ds=String(rd.result||"").split(",")[1]||"";
          fetch("/api/mcover",{method:"POST",headers:{"Content-Type":"application/json"},
            body:JSON.stringify({token:state.token,img:{ext:(f.name.split(".").pop()||"jpg").toLowerCase(),data:ds}})})
            .then(()=>{window.applyCover({mode:"img"});p.style.display="none"})};
        rd.readAsDataURL(f);};
    }
    p.style.display="block";
    const cur=p.dataset.cur||"def";
    [...p.querySelectorAll(".pv")].forEach((d,i)=>d.classList.toggle("sel",cur==="preset-"+i));
  };
  document.getElementById("mcovSig").onclick=function(){
    const s=document.getElementById("mcovSig");
    const inp=document.createElement("input");
    const mine=(state.roster||[]).find(u=>u.uid===state.uid)||{};
    inp.value=mine.sign||"";
    inp.maxLength=60;
    inp.style.cssText="position:absolute;right:16px;bottom:32px;width:60%;font-size:11px;border:1px solid #fff;border-radius:8px;padding:2px 6px;background:rgba(255,255,255,.92)";
    s.style.display="none";s.parentNode.appendChild(inp);inp.focus();
    const done=()=>{const v=inp.value.trim();
      s.parentNode.removeChild(inp);s.style.display="";
      if(v)fetch("/api/profile",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({token:state.token,sign:v})}).then(()=>{s.textContent=v});
      else s.textContent="点击设置个性签名";};
    inp.onblur=done;
    inp.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();done()}if(e.key==="Escape"){inp.blur()}};
  };
  window.fetchMoments=function(){
    fetch("/api/moments").then(r=>r.json()).then(d=>{if(!d.ok)return;state.moments=d.posts||[];
      state.momSig={};(d.posts||[]).forEach(p=>{state.momSig[p.pid]={likes:new Set(p.likes||[]),n:(p.comments||[]).length};});
      state.momUnread=0;updateMomDot();window.renderMoments()});}
  window.renderMoments=function(){
    const box=document.getElementById("mfeed");if(!box)return;
    const own=u=>u===state.uid;
    if(!(state.moments||[]).length){box.innerHTML="<div class='mpc-empty'>还没有动态，来发第一条吧 📸</div>";return;}
    box.innerHTML=(state.moments).map(p=>{
      const liked=(p.likes||[]).includes(state.uid);
      const lk=(p.likes||[]).length;
      const lks=lk?("<div class='mpc-like'>👍 "+lk+"<span class='lk'> 人觉得很赞</span></div>"):"";
      const cmts=(p.comments||[]).map(c=>{
        const mine=(c.uid===state.uid);
        const r="<span class='"+(mine?"cmine":"cwho")+"'>"+esc(c.nick||"用户")+"</span>："+esc(c.text);
        return "<div class='mpc-cmt' onclick='mcb("+p.pid+")'>"+r+"</div>";
      }).join("");
      const hasSoc=(lks||cmts);
      return "<div class='mpc'>"+
        "<div class='mpc-hd'>"+
          "<div class='mpc-av' style='background:"+mavColor(p.uid)+"'>"+(p.nick||"?").charAt(0).toUpperCase()+"</div>"+
          "<div class='mpc-me'>"+
            "<div class='mpc-nm'>"+esc(p.nick||"用户")+"</div>"+
            "<div class='mpc-tm'>"+mpMTime(p.ts)+"</div>"+
          "</div>"+
          (own(p.uid)?"<div class='mpc-del'><button onclick='momentDel("+p.pid+")' title='删除'>🗑</button></div>":"")+
        "</div>"+
        (p.text?"<div class='mpc-tx'>"+fmtText(p.text)+"</div>":"")+
        mpgrid(p.images||[])+
        "<div class='mpc-act'>"+
          "<a onclick='event.stopPropagation();momentLike("+p.pid+","+(!liked)+")'>"+(liked?"👍 已赞":"👍 赞")+"</a>"+
          "<a onclick='event.stopPropagation();mcb("+p.pid+")'>💬 评论</a>"+
          "<span class='sp'></span><span class='acnt'>"+mpMTime(p.ts)+"</span>"+
        "</div>"+
        (hasSoc?"<div class='mpc-soc'>"+(lks?"<div class='mpc-like'>"+lks+"</div>":"")+(cmts?"<div class='mpc-cmt-list'>"+cmts+"</div>":"")+"</div>":"")+
        "<div class='mpc-write'><input id='mc-"+p.pid+"' placeholder='评论…' onkeydown='if(event.key===\"Enter\")momentComment("+p.pid+")'/><button onclick='momentComment("+p.pid+")'>发表</button></div>"+
      "</div>";
    }).join("");
  }
  window.mcb=function(pid){const el=document.getElementById("mc-"+pid);if(el){el.focus();el.scrollIntoView({behavior:"smooth",block:"center"})}}
  window.publishMoment=function(){
    const text=document.getElementById("mptext").value.trim();
    const files=document.getElementById("mpfile").files||[];
    const done=imgs=>{
      const body={token:state.token,text,images:imgs};
      const mt="本次共 "+imgs.length+" 张图";
      document.getElementById("mping").textContent=mt+"，发布中…";
      fetch("/api/moment",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
        .then(r=>r.json()).then(d=>{
          if(d&&d.ok){document.getElementById("mptext").value="";document.getElementById("mpfile").value="";document.getElementById("mping").textContent="✅ 发布成功";window.fetchMoments();}
          else{document.getElementById("mping").textContent="❌ 发布失败："+((d&&d.err)||"未知错误");}
        }).catch(()=>{document.getElementById("mping").textContent="❌ 网络错误，发布失败"});
    };
    if(!text&&files.length===0)return;
    document.getElementById("mping").textContent="上传中…";
    const imgs=[];let left=files.length;
    const read=idx=>{
      if(idx>=files.length){done(imgs);return}
      const fr=new FileReader();
      fr.onload=e=>{const ext=(files[idx].name.split(".").pop()||"jpg").toLowerCase();imgs.push({ext,base64:e.target.result.split(",")[1]});read(idx+1)};
      fr.readAsDataURL(files[idx]);
    };
    if(files.length===0)done(imgs);else read(0);
  }
  const es=new EventSource("/api/events");
  state.es=es;
  let checkingAuth=false;
  es.onmessage=e=>{
    if(state.es!==es||!state.token)return;
    let d;try{d=JSON.parse(e.data)}catch(err){return}
    if(d.t==="chat"||d.t==="poll"){
      if(d.channel==="private")bumpConvo(d);      // R22：维护最近私聊 + 未读
      if(matchActive(d))addMsg(d,d.uid===state.uid);
      else if(d.uid!==state.uid){showNotification(d);playSound();}   // R55-1：非当前会话 → 浏览器通知+提示音
      updateTitle();                               // R55-1：标题未读计数
      renderRead();
    }
    else if(d.t==="poll_state"){updatePoll(d)}    // R26A：票数权威更新
    else if(d.t==="reaction"){updateReactions(d)}  // R27：表情回应实时更新
    else if(d.t==="nudge"){                        // R67 拍一拍：当前会话插轻量行，否则提醒
      const tn=(d.target===state.uid)?"你":(String(d.target_nick||"ta"));
      const txt=(d.nick||"有人")+" 拍了拍 "+tn;
      if(matchActive(d))addNudge(txt);
      else if(d.uid!==state.uid){showNotification({nick:d.nick,text:(d.target===state.uid?"拍了拍你":"拍了拍 "+tn),uid:d.uid});playSound();}
    }
    else if(d.t==="shake"){                        // R68 窗口抖动：当前会话插轻量行+抖窗，否则提醒
      const txt=(d.nick||"有人")+" 向你发送了窗口抖动";
      if(matchActive(d)){addShake(txt);shakeWindow();}
      else if(d.uid!==state.uid){showNotification({nick:d.nick,text:"向你发送了窗口抖动",uid:d.uid});playSound();shakeWindow();}
    }
    else if(d.t==="preview"){updatePreview(d)}    // R26D：链接预览补发
    else if(d.t==="read"){
      const k=d.key||convKey();(state.reads[k]=state.reads[k]||{})[d.uid]=d.seq;
      renderRead();}
    else if(d.t==="edit"){updateMsg(d)}
    else if(d.t==="del"){eraseMsg(d)}
    else if(d.t==="roster"){state.roster=d.online;updateRosterAll();}
    else if(d.t==="status_ack"){                       // R68：在线状态回帧 → 本人名单点色即时校准
      const me=(state.roster||[]).find(u=>u.uid===state.uid);
      if(me)me.status=d.status;
      state.myStatus=d.status;renderRoster();}
    else if(d.t==="remark_ack"){                       // R69C9：备注名回帧 → 本地缓存 + 列表/标题刷新
      const ruid=+d.uid,rem=String(d.remark||"").trim();
      if(rem)state.remarkCache[ruid]=rem;else delete state.remarkCache[ruid];
      [state.roster,state.known].forEach(arr=>{const u=(arr||[]).find(x=>x.uid===ruid);if(u)u.remark=rem;});
      updateRosterAll();renderConvos();
      if(state.cur.type==="private"&&state.cur.uid===ruid)$("#headTitle").textContent=channelName();
      showStatus(rem?("备注名已更新为「"+rem+"」"):"备注名已清除");}
    else if(d.t==="block_list"){                       // R50：屏蔽名单同步 → 标记刷新
      state.blocked=d.blocked||[];
      renderConvos();renderRoster();renderHeadActions();}
    else if(d.t==="sched_list"){                       // R51：定时消息权威列表同步
      state.scheds=d.items||[];
      renderSchedList();}
    else if(d.t==="group_list"){syncGroups(d.groups||[]);renderRoster();applyRO();}
    else if(d.t==="group_state"){addSys(d.text||"群信息已更新");syncGroupProfile(d);refreshPanel();}   // R9H：同步 about/avatar
    else if(d.t==="group_avatar_data"){syncGroupProfile(d);}   // R9H：群头像回帧 → 上传者立即刷新
    else if(d.t==="group_invite"){showInviteCode(d.code);}   // R28：邀请码回帧（单播）
    else if(d.t==="sticker_list"){                            // R30C：贴纸清单实时刷新
      state.stickers={};(d.stickers||[]).forEach(s=>state.stickers[s.code]=s);
      state.customStickers={};(d.custom_stickers||[]).forEach(s=>state.customStickers[s.code]=s);
      state.packMeta=d.sticker_pack_meta||{};state.coverV++;   // R65：包封面元数据 + 换缓存戳
      buildEmoji();}
    else if(d.t==="sticker_shop_list"){                       // R65：商店目录回帧
      state.shopPacks=d.packs||[];state.subs=d.subs||[];buildEmoji();}
    else if(d.t==="sticker_sub"){                             // R65：订阅变更回帧
      state.subs=d.subs||[];buildEmoji();}
    else if(d.t==="game_list"){                            // R49：大厅实时刷新
      state.gmeta={};(d.games||[]).forEach(g=>state.gmeta[g.name]=g);
      state.grooms=d.rooms||[];renderGames();
      if(state.globbyOpen)renderLobby();}
    else if(d.t==="game_state"){                           // R49：房间状态推送
      if(d.nicks)state.gnicks=Object.assign({},state.gnicks,d.nicks);
      const inR=d.room&&((d.room.players||[]).includes(state.uid)
        ||(d.room.spectators||[]).includes(state.uid));
      if(state.groom===d.room_id&&!inR){
        state.gleft[d.room_id]=true;hideGamePanel();return;}
      if(inR&&state.gleft[d.room_id])return;
      if(!state.groom&&inR)openGamePanel(d.room_id);       // 建房/加入自动开面板
      if(state.groom===d.room_id){
        const previous=state.gst&&state.gst.room;
        if(d.room.game==="spy"&&SpyWeb.stalePublic(state.gst,d))return;
        if(!previous||previous.round!==d.room.round||d.room.status==="created"){
          if(typeof RailTable!=='undefined')RailTable.reset();
          state.gpriv=null;state.glog=[];}
        if(d.room.game==="spy"&&!SpyWeb.validPrivate(d,state.gpriv))state.gpriv=null;
        if(d.room.status!=="playing"&&!(d.room.game==="matchpairs"&&d.room.status==="ended"))state.gpriv=null;
        state.gst=d;(d.events||[]).forEach(e=>state.glog.push(e));
        if(state.glog.length>200)state.glog=state.glog.slice(-200);
        renderGamePanel();}}
    else if(d.t==="game_private"){                         // R49：私密投递（手牌/词面）
      if(state.groom===d.room_id&&state.gst&&state.gst.room
          &&state.gst.room.status==="playing"){
        if((state.gst.room.game==="spy"||d.state?.game==="spy")
            &&(state.gst.room.game!=="spy"||!SpyWeb.validPrivate(state.gst,d.state)))return;
        state.gpriv=d.state;renderGamePanel();}}
    else if(d.t==="fish_board"){                           // R70H：排行榜实时刷新（广播/单播同形）
      if(d.game){state.fish=Object.assign({},state.fish||{});state.fish[d.game]=d.entries||[];}
      if(state.fishOpen)window.fishRender();}
    else if(d.t==="error"){
      if(d.code==="game" && d.request_id)KaituoTable.reject(d.request_id);
      if(d.code==="kicked")leaveLogin();
      showStatus(d.text||d.code||"操作失败");
    }
    else if(d.t==="cleared"){onCleared(d)}        // R53：管理员清理广播 → 清空本地界面
    else if(d.t==="system"){addSys(d.text)}
    else if(d.t==="task_state"){                                  // R69B6/B7 群任务清单
      state.tasks=d.tasks||[];
      if(d.text)addSys("🧾 "+d.text);
      if(state.taskGid===d.gid)renderTasks();}
    else if(d.t==="welcome"){/* 登录响应已含初始状态 */}
    else if(d.t==="moment_new"||d.t==="moment_update"){          // 朋友圈：新动态/点赞评论
      window.momBump(d);                                         // R68：未读数红点
      if(state.mpanelOpen)window.fetchMoments()}
    else if(d.t==="moment_cover"){                                // 朋友圈：我的封面变更 → 立即重绘
      if(state.mpanelOpen&&d.uid===state.uid)window.applyCover(d.cover||null)}
  };
  es.onerror=()=>{
    if(state.es!==es||!state.token)return;
    if(checkingAuth||state.esRetry)return;
    checkingAuth=true;
    const currentToken=state.token;
    const retry=()=>{
      checkingAuth=false;
      if(state.es!==es||state.token!==currentToken||!currentToken)return;
      if(state.esRetry)return;
      state.esRetry=setTimeout(()=>{
        state.esRetry=null;
        if(state.es===es&&state.token===currentToken)openStream();
      },2000);
    };
    fetch("/api/whoami").then(response=>{
      if(state.es!==es||state.token!==currentToken||!currentToken)return;
      if(response.status===401){leaveLogin();showStatus("登录已失效，请重新登录");return;}
      retry();
    }).catch(retry);
  };
}
$("#btnLogin").onclick=login;
$("#nick").addEventListener("keydown",e=>{if(e.key==="Enter")login()});
// ---- R__ web 吸底/跳底接线 + textarea 自动增高（autogrow，对等 TG/微信）----
state.atBottom=true;
$("#msgs").addEventListener("scroll",()=>applyMsgScroll());
// R69C10 用户资料卡：点消息头像打开（自己 → 个人资料）
$("#msgs").addEventListener("click",ev=>{
  const a=ev.target.closest(".msgav");
  if(!a)return;
  const u=+a.dataset.uid||0;
  if(!u)return;
  ev.stopPropagation();userCard(u);
});
$("#jumpBottom").addEventListener("click",jumpToLatest);
function growTextArea(){
  const t=$("#text");
  if(state.editSeq==null&&!t.value){t.style.height="";return;}   // 空内容→回默认高
  t.style.height="42px";
  t.style.height=Math.min(160,t.scrollHeight)+"px";}
$("#text").addEventListener("input",growTextArea);
$("#text").addEventListener("keydown",e=>{if(e.key==="Escape")growTextArea();});   // 取消编辑态后回缩
$("#text").addEventListener("keydown",e=>{
  if(state.atOpen){                                  // R67 @选择器：接管方向键/Enter/Tab/Esc
    e.preventDefault();e.stopImmediatePropagation();
    if(e.key==="ArrowDown")state.atIdx=(state.atIdx+1)%state.atCands.length;
    else if(e.key==="ArrowUp")state.atIdx=(state.atIdx-1+state.atCands.length)%state.atCands.length;
    else if(e.key==="Enter"||e.key==="Tab"){atPickPick(state.atCands[state.atIdx]);}
    else if(e.key==="Escape")atPickHide();
    atPickMark();return;}
  if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}else if(e.key==="Escape"&&state.editSeq!=null){cancelEdit()}});
$("#text").addEventListener("input",pushDraft);   // R29B：输入防抖推草稿
// ---- R67 网页端 @成员选择器：@ 前缀 → 群成员/在线好友候选浮层（与桌面 _ac_candidates 语义对齐） ----
function atPrefix(){const t=$("#text"),s=t.selectionStart;const at=t.value.lastIndexOf("@",s-1);
  if(at<0)return null;const after=t.value.slice(at+1,s);
  if(!after||/\s/.test(after))return null;return {at,prefix:after};}
function atCandidates(prefix){
  const seen=new Set(),out=[],low=prefix.toLowerCase();
  if(state.cur.type==="group"){(state.gmembers[state.cur.gid]||[]).forEach(m=>{
    const n=String(m.nick||"").trim();if(n&&n!==state.nick&&n.toLowerCase().startsWith(low)&&!seen.has(n)){seen.add(n);out.push(n);}});}
  (state.roster||[]).forEach(u=>{const n=String(u.nick||"").trim();
    if(u.uid!==state.uid&&n&&n.toLowerCase().startsWith(low)&&!seen.has(n)){seen.add(n);out.push(n);}});
  return out;}
function atPickShow(){const p=atPrefix();if(!p)return atPickHide();
  const c=atCandidates(p.prefix);if(!c.length)return atPickHide();
  state.atCands=c;state.atIdx=0;
  let box=$("#atpick");if(!box){box=document.createElement("div");box.id="atpick";$("#input").appendChild(box);}
  box.innerHTML="<div class='h'>@ 成员（群成员优先，含离线）</div>"+c.map((n,i)=>"<b data-i='"+i+"' onclick='atPickChoose(this)'>"+esc(n)+"</b>").join("");
  box.style.display="block";state.atOpen=true;atPickMark();}
function atPickHide(){state.atOpen=false;const b=$("#atpick");if(b)b.style.display="none";}
function atPickMark(){const bs=document.querySelectorAll("#atpick b");bs.forEach((b,i)=>b.className=(i===state.atIdx?"on":""));}
function atPickPick(n){if(!n)return;const t=$("#text"),p=atPrefix();if(!p)return;
  const s=t.selectionStart;t.value=t.value.slice(0,p.at)+"@"+n+" "+t.value.slice(s);
  t.focus();const pos=p.at+1+n.length+1;try{t.setSelectionRange(pos,pos)}catch(e){}
  atPickHide();growTextArea();}
function atPickChoose(el){atPickPick(state.atCands[+el.dataset.i]);}
$("#text").addEventListener("input",()=>{if(atPrefix())atPickShow();else atPickHide();});
$("#btnSend").onclick=send;
$("#btnPoll").onclick=sendPoll;
$("#btnSched").onclick=schedPanel;                  // R51：定时发送面板
$("#btnBurn").onclick=toggleBurn;                   // R14：阅后即焚开关
function toggleBurn(){                              // 🔥 开/关阅后即焚发送（active 高亮提示）
  state.burnMode=!state.burnMode;
  const b=$("#btnBurn");b.title=(state.burnMode?"阅后即焚已开启（再次点击关闭）":"阅后即焚（全体读完自动删除）");
  b.style.boxShadow=state.burnMode?"0 0 8px 2px rgba(255,138,92,.7)":"none";
  b.style.color=state.burnMode?"#ff5544":"";
  showStatus(state.burnMode?"🔥 阅后即焚已开启：下一条消息全体读完即自动删除":"阅后即焚已关闭");
}
// ---- R26B 频道只读：频道（广播群）内非创建者禁言输入/操作 ----
function curChannelGroup(){                        // R71：当前会话若为频道，返回群对象（非群/非频道 → null）
  const c=state.cur;
  if(c.type!=="group")return null;
  return (state.serverGroups.length?state.serverGroups:state.groups||[]).find(x=>x.gid===c.gid)||null;}
function curIsChannel(){const g=curChannelGroup();return !!g&&g.kind==="channel";}
function channelRO(){
  if(state.cur.type!=="group")return false;
  if(state.groupAccessPending===state.cur.gid||!state.meIn[state.cur.gid])return true;
  const g=curChannelGroup();
  return !!g&&g.kind==="channel"&&g.owner!==state.uid;}
function applyRO(){
  const ro=channelRO();
  const text=$("#text"),inp=$("#input");
  const dis=[text,$("#btnSend"),$("#btnImg"),$("#btnFile"),$("#btnPoll"),$("#btnSched"),$("#btnBurn")];
  dis.forEach(el=>{if(el)el.disabled=ro});
  text.placeholder=state.cur.type==="group"&&state.groupAccessPending===state.cur.gid?"正在确认群成员身份…":
    ro?"当前群聊只读或不可用":"输入消息，Enter 发送，:smile: 表情";
  inp.dataset.ro=ro?"1":"";}

// ==================== R49 网页端桌游 ====================
// 数据通路：REST /api/game → hub.dispatch GAME 帧 → 服务器经 SSE 推回
// game_list（房间清单）/ game_state（房间快照+events+nicks）/ game_private（手牌/词面）。
state.gmeta={};state.grooms=[];state.groom=null;state.gst=null;state.gpriv=null;state.gleft={};
state.gnicks={};state.glog=[];state.globbyOpen=false;
const GALLERY=JSON.parse("@@UX_GALLERY@@");
state.fish={};state.fishOpen=false;state.fishGame="";   // R70H 摸鱼排行榜缓存
// E1：47 款游戏统一矢量图标（单源 ui_design.GAME_ICONS → SVG），大厅房间行复用。
// 与 GART（渐变封面美术）正交：GICON 只做单色轮廓小图标，颜色随 currentColor。
// 占位符包在 JSON.parse("…") 里：模板未替换时也是合法 JS（语法探针 ux_visual_chat_probe.cjs 会整段 eval）。
const GICONSVG=JSON.parse("@@UX_GAME_ICONS@@");
function gIcon(name,size){const s=GICONSVG[name]||GICONSVG.__fallback;if(!s)return "";const n=size||18;
  return s.replace('width="18"','width="'+n+'"').replace('height="18"','height="'+n+'"');}
// E2/E3：角色卡 + 资源图标（单源 ui_design.ROLE_ICONS / RESOURCE_ICONS → SVG）。
const ROLEICONSVG=JSON.parse("@@UX_ROLE_ICONS@@");
function rIcon(name,size){const s=ROLEICONSVG[name]||ROLEICONSVG.__fallback;if(!s)return "";const n=size||18;
  return s.replace('width="18"','width="'+n+'"').replace('height="18"','height="'+n+'"').replace('<svg ','<svg style="vertical-align:-3px" ');}
const RESICONSVG=JSON.parse("@@UX_RESOURCE_ICONS@@");
function resIcon(name,size){const s=RESICONSVG[name]||RESICONSVG.__fallback;if(!s)return "";const n=size||18;
  return s.replace('width="18"','width="'+n+'"').replace('height="18"','height="'+n+'"').replace('<svg ','<svg style="vertical-align:-3px" ');}
// C · 同源桌游位图子集（_art_boardgame.ASSETS → data-URI，网页端对局绘制复用）。
const BG=JSON.parse("@@UX_BG_ASSETS@@");
// C · 位图背景助手：命中子集键返回内联 style 片段（居中铺满、去描边），未命中返回 ""（调用方回退原绘制）。
function bgImg(key,extra){const u=BG[key];return u?("background:url("+u+") center/100% 100% no-repeat;border:none;"+(extra||"")):"";}
// C · 启动：有花砖底纹则将 --azulejo 注入根元素并挂 body.hasBgArt；无 DOM/无资产则静默跳过。
(function(){try{if(typeof document==="undefined"||!document.body)return;
  if(BG["azulejo"]){document.documentElement.style.setProperty("--azulejo","url('"+BG["azulejo"]+"')");document.body.classList.add("hasBgArt");}}catch(e){}})();
// 角色编码：隐藏身份游戏 private() 载荷 → ROLE_ICONS 键（与桌面端 client_gameui._ROLE_KEY 对齐）。
const ROLENUM={werewolf:{0:"villager",1:"werewolf",2:"seer",3:"witch",4:"hunter"},
  onewolf:{0:"villager",1:"werewolf",2:"seer",3:"robber",4:"insomniac"},
  avalon:{0:"loyal",1:"merlin",2:"assassin",3:"mordred"}};
const COCMAP={det:"detective",doc:"doctor",rep:"reporter",nat:"naturalist",occ:"occultist",arc:"archaeologist"};
function roleIcon(g,pv){                 // 无法识别时返回 ""（不绘制，保持与桌面端一致）
  if(g==="liar")return rIcon("liar",16);
  if(!pv)return "";
  let k="";
  if(ROLENUM[g])k=ROLENUM[g][pv.role]||"";
  else if(g==="spy")k=pv.role==="spy"?"spy":"civilian";
  else if(g==="coc")k=COCMAP[(pv.card||{}).id]||"";
  return k?rIcon(k,16):"";}
// ---- R59 SVG 游戏美术系统：每款一个渐变底色 + 专属图形，内联 data-URI（不依赖静态路由）----
// GART[name] = [起色, 止色, 48×48 内图形 SVG]
const GART={
  guess_number:["#5b8def","#3b6fd4",'<circle cx="24" cy="19" r="12" fill="rgba(255,255,255,.22)"/><text x="24" y="34" font-size="26" fill="#fff" font-weight="800" text-anchor="middle" font-family="Segoe UI,Arial">?</text>'],
  gomoku:["#b07c45","#8a5a2b",'<g stroke="rgba(255,255,255,.35)" stroke-width="1"><path d="M6 24h36M24 6v36M14 14h20M14 34h20"/></g><circle cx="18" cy="20" r="6" fill="#fff"/><circle cx="18" cy="20" r="6" fill="none" stroke="#000" stroke-width="2"/><circle cx="30" cy="28" r="6" fill="#111"/>'],
  rps:["#e2634b","#c24a33",'<text x="13" y="27" font-size="22">✊</text><text x="31" y="27" font-size="22">✋</text>'],
  spy:["#7b5fb0","#5d4592",'<circle cx="20" cy="20" r="11" fill="none" stroke="#fff" stroke-width="4"/><path d="M28 28 L37 37" stroke="#fff" stroke-width="6" stroke-linecap="round"/>'],
  uno:["#e4483c","#c2362c",'<rect x="8" y="14" width="24" height="16" rx="3" fill="#fff" transform="rotate(-12 20 22)"/><rect x="16" y="18" width="24" height="16" rx="3" fill="#fff" transform="rotate(8 28 26)"/><circle cx="28" cy="26" r="6" fill="#e8b93c"/>'],
  blackjack:["#2f6f4f","#1f5236",'<rect x="12" y="10" width="24" height="30" rx="3" fill="#fff"/><g fill="#222"><path d="M24 16c-4 4-5 8 0 11 5-3 4-7 0-11z"/><circle cx="24" cy="27" r="3.4"/></g>'],
  drawguess:["#e08ac0","#c265a4",'<circle cx="24" cy="24" r="15" fill="#fff"/><circle cx="16" cy="18" r="4" fill="#e4483c"/><circle cx="26" cy="14" r="4" fill="#f0c14b"/><circle cx="33" cy="22" r="4" fill="#3ba55d"/><circle cx="31" cy="31" r="4" fill="#4a7de0"/>'],
  connect4:["#3f6fe0","#2955b8",'<g><circle cx="16" cy="14" r="6.5" fill="#fff"/><circle cx="30" cy="14" r="6.5" fill="#fff"/><circle cx="16" cy="28" r="6.5" fill="#e05555"/><circle cx="30" cy="28" r="6.5" fill="#e05555"/><circle cx="23" cy="34" r="5" fill="#ffd54f"/></g>'],
  othello:["#3a3d42","#23262b",'<circle cx="24" cy="24" r="17" fill="#fff"/><circle cx="24" cy="24" r="12" fill="#000"/><circle cx="24" cy="24" r="6" fill="#fff"/>'],
  calc24:["#e0a13c","#c38427",'<rect x="10" y="10" width="28" height="28" rx="5" fill="rgba(255,255,255,.22)"/><text x="24" y="33" font-size="24" fill="#fff" font-weight="800" text-anchor="middle" font-family="monospace">24</text>'],
  matchpairs:["#37a25f","#21804a",'<g><rect x="10" y="16" width="18" height="24" rx="3" fill="#fff"/><rect x="20" y="12" width="18" height="24" rx="3" fill="#eaf6ef" stroke="#37a25f"/><circle cx="19" cy="22" r="4" fill="#e4483c"/><circle cx="29" cy="22" r="4" fill="#3f6fe0"/></g>'],
  betrayal:["#5a3f78","#3e2a56",'<path d="M10 26 L24 12 L38 26 V36 H10 Z" fill="#fff" opacity=".9"/><path d="M14 36 V28 h6 v8z M28 24 v12 h8 V24 l-4-5z" fill="#3e2a56"/><rect x="20" y="30" width="8" height="6" fill="#f0c14b"/>'],
  kaituo:["#c98a3d","#a96a28",'<polygon points="24,7 39,15 39,33 24,41 9,33 9,15" fill="#fff" opacity=".9"/><polygon points="24,11 36,17 36,31 24,37 12,31 12,17" fill="#e8b93c"/><text x="24" y="27" font-size="13" fill="#6b4a1b" font-weight="700" text-anchor="middle">5</text>'],
  lingdi:["#4f7a54","#37603c",'<rect x="10" y="20" width="28" height="16" rx="2" fill="#fff" opacity=".92"/><path d="M14 20 v-4 a10 10 0 0 1 20 0 v4" fill="none" stroke="#e05555" stroke-width="3"/><circle cx="24" cy="20" r="3.4" fill="#3f6fe0"/><rect x="16" y="26" width="5" height="10" fill="#8a5a2b"/><rect x="27" y="26" width="5" height="10" fill="#8a5a2b"/>'],
  tielu:["#3d5a86","#2c4366",'<g stroke="#fff" stroke-width="4" stroke-linecap="round"><path d="M8 16h32M8 30h32"/></g><rect x="18" y="20" width="12" height="8" rx="2" fill="#efca63"/><g stroke="#fff" stroke-width="1.4" opacity=".7"><path d="M10 14V18M16 14V18M22 14V18M26 30v4M32 30v4M38 30v4"/></g>'],
  gongfang:["#8a6f4a","#6a5336",'<circle cx="16" cy="19" r="7" fill="#fff"/><path d="M24 34 H42 V28 C36 28 26 26 24 20 Z" fill="#fff" opacity=".9"/><rect x="20" y="34" width="24" height="5" rx="2" fill="#d7c9a8"/><path d="M10 34v4h28v-4z" fill="#fff"/>'],
  chengzhu:["#7f5b3f","#5f422c",'<g><rect x="8" y="16" width="20" height="13" rx="2" fill="#e8b93c"/><rect x="20" y="16" width="20" height="13" rx="2" fill="#3ba55d"/><rect x="13" y="21" width="4" height="4" fill="#fff" opacity=".85"/><rect x="25" y="21" width="4" height="4" fill="#fff" opacity=".85"/><rect x="32" y="21" width="4" height="4" fill="#3f6fe0"/></g><g fill="#fff"><circle cx="11" cy="37" r="3"/><circle cx="25" cy="37" r="3"/><circle cx="37" cy="36" r="3"/></g>'],
  gemcity:["#8a5fbf","#6a45a0",'<g stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M24 6 L29 9 L27 15 L21 15 L19 9 Z" fill="#fff" opacity=".9" stroke="none"/><path d="M10 26 L18 22 L24 28" fill="none"/><circle cx="30" cy="30" r="5" fill="#fff" opacity=".85"/><circle cx="24" cy="36" r="3.4" fill="#efca63"/></g>'],
  siji:["#3f8f6a","#2a6b4d",'<path d="M24 8 L28 12 L26 15 L24 13 L22 15 L20 12 Z" fill="#efca63"/><circle cx="17" cy="17" r="4" fill="#fff" opacity=".9"/><circle cx="31" cy="19" r="3" fill="#fff" opacity=".8"/><path d="M14 30 Q24 20 34 30 Q24 34 14 30 Z" fill="#fff" opacity=".85"/><g fill="#e05555"><circle cx="19" cy="28" r="1.6"/><circle cx="24" cy="29" r="1.6"/><circle cx="29" cy="28" r="1.6"/></g>'],
  bolan:["#5b6ca8","#42528a",'<path d="M24 6 L42 18 V42 H6 V18 Z" fill="#fff" opacity=".9"/><path d="M24 14 L36 22 V38 H12 V22 Z" fill="#e8b93c"/><circle cx="24" cy="28" r="3" fill="#1f2a52"/><text x="24" y="25" font-size="4" fill="#333" text-anchor="middle">🗳</text>'],
  azul:["#e05555","#c2362c",'<g fill="rgba(255,255,255,.92)"><rect x="7" y="12" width="12" height="12" rx="2"/><rect x="22" y="12" width="12" height="12" rx="2"/><rect x="13" y="26" width="12" height="12" rx="2"/><rect x="28" y="28" width="9" height="9" rx="2" fill="#e8b93c"/><rect x="12" y="12" width="12" height="12" rx="2" fill="none" stroke="#7a1f18" stroke-width="1.4" transform="rotate(6 18 18)"/><rect x="22" y="12" width="12" height="12" rx="2" fill="none" stroke="#7a1f18" stroke-width="1.4"/></g><circle cx="24" cy="24" r="3" fill="#fff" stroke="#7a1f18" stroke-width="1.2"/>'],
  rummikub:["#3f8f6a","#2a6b4d",'<g stroke="#fff" stroke-width="3" stroke-linecap="round"><path d="M10 18h20"/><path d="M16 24h22"/><path d="M10 30h16"/></g><rect x="14" y="12" width="20" height="24" rx="3" fill="rgba(255,255,255,.22)" stroke="#fff" stroke-width="2"/>'],
  yahtzee:["#e0a13c","#c38427",'<g fill="#fff"><rect x="8" y="14" width="13" height="13" rx="3" transform="rotate(-18 14 20)"/><rect x="19" y="8" width="13" height="13" rx="3"/><rect x="30" y="22" width="13" height="13" rx="3" transform="rotate(20 36 28)"/><rect x="14" y="20" width="11" height="11" rx="3"/><circle cx="38" cy="36" r="4.4" fill="#e05555" opacity=".9"/></g>'],
  nimmt:["#8a5a2b","#6a4121",'<g fill="#fff"><path d="M14 11 L34 11 L30 15 L18 15 Z"/><rect x="12" y="15" width="24" height="4" rx="2"/><rect x="17" y="19" width="14" height="16" rx="2"/><circle cx="17" cy="27" r="1.3" fill="#8a6f4a"/><circle cx="27" cy="27" r="1.3" fill="#8a6f4a"/><path d="M16 12 V6 a2 2 0 0 1 4 0 M22 12 V6 a2 2 0 0 1 4 0 M28 12 V6 a2 2 0 0 1 4 0" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/></g>'],
  davinci:["#5b6ca8","#42528a",'<g fill="#fff"><rect x="10" y="10" width="10" height="30" rx="2"/><rect x="22" y="10" width="10" height="30" rx="2"/><rect x="34" y="10" width="8" height="30" rx="2" fill="rgba(255,255,255,.55)"/></g><g fill="#42528a"><rect x="13" y="17" width="4" height="5" rx="1"/><rect x="25" y="17" width="4" height="5" rx="1"/><circle cx="38" cy="15" r="2"/></g>'],
  kalah:["#8a5fbf","#6a45a0",'<g fill="#fff"><circle cx="12" cy="14" r="6.5"/><circle cx="24" cy="14" r="6.5"/><circle cx="36" cy="14" r="6.5"/><circle cx="9" cy="30" r="6.5" opacity=".85"/><circle cx="21" cy="30" r="6.5"/><circle cx="33" cy="30" r="6.5"/><circle cx="42" cy="22" r="9" fill="#e8b93c"/><circle cx="42" cy="22" r="3.4" fill="#6a45a0"/></g>'],
  lovelove:["#e08ac0","#c265a4",'<path d="M24 36 L12 22 a8.5 9 0 0 1 12-6.6 a8.5 9 0 0 1 12 6.6 Z" fill="#fff"/><path d="M24 36 L12 22 a8.5 9 0 0 1 12-6.6 a8.5 9 0 0 1 12 6.6 Z" fill="none" stroke="#fff" stroke-width="2"/><text x="24" y="29" font-size="13" fill="#b04d9b" font-weight="800" text-anchor="middle">8</text>'],
  halloween:["#e05555","#c2362c",'<g fill="#fff"><circle cx="12" cy="20" r="4"/><circle cx="22" cy="20" r="4"/><circle cx="14" cy="30" r="4" opacity=".85"/><circle cx="24" cy="33" r="4"/><circle cx="34" cy="24" r="4" opacity=".9"/></g><rect x="7" y="8" width="22" height="7" rx="3" fill="#e8b93c"/><path d="M40 34 a9 9 0 0 1 -9 6 h2 a7 7 0 0 0 7 -6z" fill="#e8b93c"/>'],
  tictactoe:["#3f6fe0","#2955b8",'<g stroke="rgba(255,255,255,.4)" stroke-width="2"><path d="M16 8h16M16 40h16M8 16v16M40 16v16"/></g><circle cx="19" cy="19" r="6" fill="none" stroke="#fff" stroke-width="3"/><path d="M29 29 l12 12M41 29 L29 41" stroke="#efca63" stroke-width="3.4" stroke-linecap="round"/>'],
  halma:["#4f7a54","#37603c",'<path d="M24 8 L40 18 V38 L24 44 L8 38 V18 Z" fill="none" stroke="#fff" stroke-width="2.6"/><circle cx="24" cy="16" r="4.2" fill="#efca63" stroke="#fff" stroke-width="1.2"/><circle cx="35" cy="26" r="4.2" fill="#e05555" stroke="#fff" stroke-width="1.2"/><circle cx="24" cy="36" r="4.2" fill="#3ba55d" stroke="#fff" stroke-width="1.2"/><circle cx="13" cy="32" r="4.2" fill="#fff" stroke="#fff" stroke-width="1.2"/>'],
  checkers:["#8a5a2b","#6a4121",'<rect x="8" y="8" width="32" height="32" rx="4" fill="rgba(255,255,255,.16)"/><g stroke="#fff" stroke-width="1.4" opacity=".55"><path d="M8 24h32M24 8v32"/></g><circle cx="20" cy="20" r="6.5" fill="#111" stroke="#fff" stroke-width="1.6"/><circle cx="28" cy="28" r="6.5" fill="#e05555" stroke="#fff" stroke-width="1.6"/>'],
  blokus:["#37a25f","#21804a",'<g fill="rgba(255,255,255,.25)" stroke="#fff" stroke-width="1.6"><rect x="7" y="9" width="13" height="13" rx="2"/><rect x="13" y="22" width="13" height="13" rx="2"/><rect x="26" y="13" width="13" height="13" rx="2"/><rect x="26" y="27" width="13" height="13" rx="2" fill="#efca63"/></g>'],
  ludo:["#e0a13c","#c38427",'<g stroke="#fff" stroke-width="1.8"><circle cx="24" cy="13" r="6.4" fill="#e05555"/><circle cx="34" cy="27" r="6.4" fill="#3f6fe0"/><circle cx="15" cy="27" r="6.4" fill="#3ba55d"/><path d="M19 40 a6.4 6.4 0 0 1 10 0z" fill="#e8b93c" stroke="none"/></g>'],
  onewolf:["#4a3b6b","#32264d",'<path d="M8 16 L15 30 L9 38 L20 32 L24 41 L28 32 L39 38 L33 30 L40 16 Z" fill="#fff" opacity=".9"/><circle cx="17" cy="25" r="2.6" fill="#32264d"/><circle cx="31" cy="25" r="2.6" fill="#32264d"/><path d="M13 33 q11 7 22 0" fill="none" stroke="#32264d" stroke-width="2" stroke-linecap="round"/><circle cx="24" cy="12" r="6" fill="#e8b93c"/>'],
  werewolf:["#5a2d3a","#3c1826",'<path d="M6 12 L12 30 L6 40 L20 33 L24 44 L28 33 L42 40 L36 30 L42 12 Z" fill="none" stroke="#fff" stroke-width="3"/><path d="M6 12 L12 30 L20 33 L24 44 L28 33 L36 30 L42 12 L42 12 Z" fill="#fff" opacity=".15"/><circle cx="17" cy="24" r="3" fill="#e05555"/><circle cx="31" cy="24" r="3" fill="#e05555"/><path d="M19 32 q5 4 10 0" fill="none" stroke="#3c1826" stroke-width="2.2" stroke-linecap="round"/>'],
  avalon:["#4f7a9e","#355c7d",'<path d="M24 8 L42 18 V34 L24 44 L6 34 V18 Z" fill="none" stroke="#fff" stroke-width="3"/><path d="M24 8 L42 18 V34 L24 44 L6 34 V18 Z" fill="#fff" opacity=".18"/><circle cx="24" cy="25" r="7" fill="#e8b93c" stroke="#fff" stroke-width="2"/><path d="M24 19 l4 11 h-8 z" fill="#355c7d"/>'],
  liar:["#c9853e","#8a5a2b",'<circle cx="24" cy="24" r="15" fill="rgba(255,255,255,.2)"/><text x="24" y="31" font-size="22" fill="#fff" font-weight="800" text-anchor="middle" font-family="Segoe UI,Arial">?</text><path d="M12 34 h24" stroke="#5a3a1a" stroke-width="3" stroke-linecap="round"/>'],
  ninja:["#33415a","#1d2736",'<g stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round"><path d="M24 42 V20 M24 28 L12 18 M24 28 L36 18 M24 20 l6 8 M24 20 l-6 8"/></g><circle cx="24" cy="20" r="4.5" fill="none" stroke="#efca63" stroke-width="2.4"/><path d="M18 14 a6 6 0 0 1 12 0" fill="#efca63" stroke="none" opacity=".7"/>'],
  coc:["#1f5236","#123022",'<g fill="none" stroke="#fff" stroke-linecap="round"><path d="M12 18 L20 26 L32 14 M16 34 h20 M14 30 q6 5 12 0 M26 10 a4 4 0 0 1 0 8 a4 4 0 0 1 0 -8" stroke-width="2.4"/></g><circle cx="24" cy="24" r="12" fill="none" stroke="#efca63" stroke-width="1.6" stroke-dasharray="2 3"/><circle cx="38" cy="35" r="2.6" fill="#efca63"/>'],
};
// The room icon is read at 20 px. Use distinct silhouettes even when the gallery is absent.
Object.assign(GART,{
  xiangqi:["#bd5634","#852b1c",'<circle cx="24" cy="24" r="17" fill="#ffe3ad"/><text x="24" y="33" font-family="serif" font-weight="bold" font-size="23" text-anchor="middle" fill="#8d2015">帥</text>'],
  chess:["#526578","#23344b",'<path d="M13 35q1-9 10-14l-8 3-6-5L23 9l3-5 3 6q12 3 9 25M11 37h28v4H11z" fill="#fff1d0"/><circle cx="22" cy="15" r="2" fill="#283542"/>'],
  go:["#c69757","#986838",'<path d="M15 5v38M32 5v38M5 15h38M5 32h38" stroke="#57391c" stroke-width="2"/><circle cx="15" cy="15" r="9" fill="#191b22"/><circle cx="32" cy="32" r="9" fill="#fff8df"/>'],
  shogi:["#704325","#46291e",'<path d="M9 39l3-26 12-7 12 7 3 26z" fill="#ffdb9a"/><text x="24" y="33" font-family="serif" font-size="21" font-weight="bold" fill="#44251c" text-anchor="middle">王</text>'],
  junqi:["#397266","#23483f",'<path d="M13 40V8" stroke="#fff6ce" stroke-width="4"/><path d="M15 10h23l-6 8 6 8H15" fill="#f06a4e"/><path d="M23 12l2 4 5 1-4 3 1 4-4-2-4 2 1-4-4-3 5-1z" fill="#ffdc81"/>'],
  dou:["#ca7746","#9b4325",'<g fill="#fff3c7"><ellipse cx="10" cy="19" rx="4" ry="5"/><ellipse cx="19" cy="12" rx="4" ry="6"/><ellipse cx="29" cy="12" rx="4" ry="6"/><ellipse cx="38" cy="19" rx="4" ry="5"/><path d="M12 30q12-21 24 0 6 13-12 8-18 5-12-8"/></g>'],
  balatro:["#844a98","#412257",'<path d="M8 17l9 5 7-13 7 13 9-5-5 16H13z" fill="#ffdb80"/><path d="M24 9v24H13L8 17l9 5z" fill="#ffc0b9"/><g fill="#fff"><path d="M14 35h20v4H14z"/><circle cx="8" cy="16" r="3"/><circle cx="24" cy="9" r="3"/><circle cx="40" cy="16" r="3"/></g>']
});
GART.go_solo=GART.go;
GART.balatro_solo=GART.balatro;
GART.gomoku_solo=GART.gomoku;
GART.tile2048=["#d99448","#a86831",'<rect x="7" y="7" width="34" height="34" rx="6" fill="#f5e9d0"/><text x="24" y="29" font-size="14" fill="#805021" font-weight="800" text-anchor="middle" font-family="Segoe UI,Arial">2048</text>'];
function gArt(name,size){
  const a=GART[name]||GART.guess_number,s=size||48;
  const svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+s+'" height="'+s+'" viewBox="0 0 48 48">'
    +'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    +'<stop offset="0" stop-color="'+a[0]+'"/><stop offset="1" stop-color="'+a[1]+'"/>'
    +'</linearGradient></defs>'
    +'<rect width="48" height="48" rx="10" fill="url(#g)"/>'+a[2]+'</svg>';
  return "data:image/svg+xml;utf8,"+encodeURIComponent(svg);
}
function gImg(name,size){
  const i=document.createElement("img");i.src=gArt(name,size);
  i.width=size;i.height=size;i.alt="";
  i.style.cssText="border-radius:10px;display:inline-block;vertical-align:middle;flex:0 0 auto;box-shadow:var(--shadow-sm)";
  return i;
}
function gTitle(gname,txt){                 // 对局内标题条：渐变底 + 游戏图标 + 文案
  const a=GART[gname];
  const d=document.createElement("div");
  d.style.cssText="display:flex;align-items:center;gap:8px;border-radius:10px;padding:8px 12px;margin-bottom:8px;color:#fff;background:linear-gradient(135deg,"+(a?a[0]:"#888")+","+(a?a[1]:"#666")+")";
  d.appendChild(gImg(gname,24));
  const t=document.createElement("span");t.style.cssText="font-weight:700;font-size:14px";t.textContent=txt;
  d.appendChild(t);return d;
}
const UNO_COLOR_CN={red:"红",yellow:"黄",green:"绿",blue:"蓝"};
// ---- R__D6 卡面构造：mkCard 生成 DOM，vcardHTML 复用为 HTML 串（与桌面画师同源配色）----
function mkCard(o){
  o=o||{};
  const el=document.createElement("span");
  el.className="vcard"+(o.cls?" "+o.cls:"");
  if(o.style)el.style.cssText=o.style;
  if(o.title)el.title=o.title;
  if(o.cor!=null){const c=document.createElement("span");c.className="cor";c.textContent=o.cor;el.appendChild(c);}
  if(o.sym!=null){const s=document.createElement("span");s.className="sym";s.textContent=o.sym;el.appendChild(s);}
  if(o.sub!=null){const b=document.createElement("span");b.className="sub";b.textContent=o.sub;el.appendChild(b);}
  if(typeof o.click==="function"){          // 可操作卡面：补齐按钮语义与键盘激活（Enter/Space）
    el.setAttribute("role","button");
    el.setAttribute("tabindex","0");
    el.onclick=o.click;
    el.onkeydown=e=>{if(e.key==="Enter"||e.key===" "||e.key==="Spacebar"){e.preventDefault();o.click();}};
  }
  return el;
}
function vcardHTML(o){return mkCard(o).outerHTML}
const UNO_CLS={红:"c0",黄:"c1",绿:"c2",蓝:"c3"};
function unoParts(cs){
  cs=String(cs||"");
  if(cs.indexOf("万能")===0)return {cls:"cw",sym:(cs==="万能+4"?"+4":"变"),cor:"W",wild:true,title:cs};
  const cc=cs.slice(0,1);return {cls:UNO_CLS[cc]||"c0",sym:cs.slice(1)||cc,cor:cc,wild:false,title:cs};
}
function unoCardHTML(cs){const p=unoParts(cs);return vcardHTML({cls:"uno "+p.cls,sym:p.sym,cor:p.cor,title:p.title})}
function pokerCard(cs){
  cs=String(cs||"");if(!cs)return "";
  const suit=cs.slice(-1),rank=cs.slice(0,-1);
  const red=(suit==="♥"||suit==="♦");
  return vcardHTML({cls:"sm "+(red?"red":"blk"),cor:rank,sym:suit,title:cs});
}
function gnick(u){if(u===-1)return "电脑";
  if(state.gnicks[u])return state.gnicks[u];
  const r=(state.roster||[]).find(x=>x.uid===u);return r?(r.nick||("玩家"+u)):("玩家"+u)}
function scoreHTML(sc){return "🏆 "+Object.entries(sc||{}).map(([u,v])=>esc(gnick(+u))+" "+v).join("　")}
function gameAPI(op,extra,quiet){
  const b=Object.assign({token:state.token,op:op},extra||{});
  const rid=extra&&extra.room_id,reentry=(op==="join"||op==="spectate")&&rid;
  const wasLeft=reentry&&state.gleft[rid];
  if(reentry)delete state.gleft[rid];       // SSE 状态可能先于 HTTP 回应到达。
  const restore=()=>{if(wasLeft&&state.token===b.token
      &&!(state.gst&&state.gst.room&&state.gst.room.room_id===rid
        &&((state.gst.room.players||[]).includes(state.uid)
          ||(state.gst.room.spectators||[]).includes(state.uid))))state.gleft[rid]=true;};
  return fetch("/api/game",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(b)}).then(r=>r.json())
    .then(d=>{if(!d.ok){restore();if(!quiet)showStatus(d.error||"操作失败");}return d})
    .catch(e=>{restore();throw e});}
function renderGames(){                        // 侧栏房间速览
  const box=$("#games");if(!box)return;box.innerHTML="";
  if(!(state.grooms||[]).length){
    box.innerHTML="<div class='item' style='color:var(--dim)'>暂无房间，点「桌游大厅」开局</div>";return}
  state.grooms.forEach(r=>{
    const m=state.gmeta[r.game]||{};
    const st={created:"等待",playing:"对局中",ended:"已结束"}[r.status]||r.status;
    const rn=(m.label||r.game)+((r.options&&r.options.size)?"·"+r.options.size+"路":"");
    const d=document.createElement("div");d.className="item";
    d.innerHTML="🎮 "+esc(rn)+"（"+esc(r.room_id)+"）"
      +"<span style='color:var(--dim);font-size:10px'> "+st+" "+(r.players||[]).length+"人</span>";
    const inR=(r.players||[]).includes(state.uid)||(r.spectators||[]).includes(state.uid);
    d.onclick=()=>{if(!inR&&r.status==="created")gameAPI("join",{room_id:r.room_id});
      openGamePanel(r.room_id)};
    box.appendChild(d);});
}
// A browser-wide appearance preference. It never changes room creation or game state.
const GAME_APPEARANCE_KEY = "fish.game.appearance";
function gameAppearance(){
  return document.body.dataset.gameAppearance==="anime"?"anime":"plain";
}
function setGameAppearance(mode){
  const next=mode==="anime"?"anime":"plain";
  document.body.dataset.gameAppearance=next;
  try{localStorage.setItem(GAME_APPEARANCE_KEY,next);}catch(e){}
  document.querySelectorAll("[data-game-appearance-choice]").forEach(b=>
    b.setAttribute("aria-pressed",String(b.dataset.gameAppearanceChoice===next)));
  if($("#glGames"))renderLobby();
}
try{setGameAppearance(localStorage.getItem(GAME_APPEARANCE_KEY));}
catch(e){setGameAppearance("plain");}
// ---- 大厅 ----
// Small still lifes for the shelves, in the same 2:1 frame as the painted covers.
// All paths and text come from the fixed motifs below, never from room or user data.
function lobbyMiniature(name,mode){
  const comic=mode==="anime",solo=name.endsWith("_solo");
  const [ink,red,jade,gold,blue,paper,wood]=comic?
    ["#25203f","#f24167","#148a83","#ffce50","#5442ab","#fffdf0","#eba6af"]:
    ["#26394a","#bd4739","#176557","#f2b859","#3069a1","#fff8e5","#eac186"];
  const shape=(d,c,stroke="none",w=2)=>`<path d="${d}" fill="${c}" stroke="${stroke}" stroke-width="${w}"/>`;
  const line=(d,c=ink,w=2)=>shape(d,"none",c,w);
  const dot=(x,y,r,c)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
  const rect=(x,y,w,h,c,r=4)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}"/>`;
  const group=(x,y,a,art)=>`<g transform="translate(${x} ${y}) rotate(${a})">${art}</g>`;
  const label=(x,y,t,c,s)=>`<text x="${x}" y="${y}" fill="${c}" font-size="${s}" font-weight="900" text-anchor="middle" font-family="Arial,sans-serif">${t}</text>`;
  const stamp=(x,y,a,t,c,bg=paper)=>group(x,y,a,rect(-18,-24,36,53,"#13273744")+rect(-18,-27,36,53,bg)+
    label(0,7,t,c,t.length>2?16:22)+dot(-12,-20,2,c)+dot(12,19,2,c));
  const coin=(x,y,r,c)=>dot(x,y+3,r,"#1b262e55")+dot(x,y,r,c)+dot(x-r*.33,y-r*.35,r*.22,"#ffffff4d");
  const fan=(a,b,c)=>stamp(58,48,-19,a,red)+stamp(90,40,-2,b,ink)+stamp(122,47,16,c,jade);
  const rays=()=>Array.from({length:12},(_,i)=>group(90,45,i*30,shape("M0 -18L-6 -115H9Z","#ffffff2e"))).join("");
  const crown=shape("M-19 -10L-9 -3L0 -16L9 -3L19 -10L14 10H-14Z",gold,ink)+line("M-12 6h24",paper,3);
  let bg="#bcd8ce",art="";
  // A miniature of the actual playing pieces in the themed rooms.
  if(comic){
    const sparkle=shape("M0 -9L2 -2L8 0L2 2L0 9L-2 2L-8 0L-2 -2Z",paper);
    const star=shape("M0 -10L3 -3L10 -3L5 2L6 9L0 6L-6 9L-5 2L-10 -3L-3 -3Z",gold,"#fff2bf",1.5);
    const moon=shape("M4 -9A10 10 0 1 0 9 5A9 9 0 0 1 4 -9Z",gold);
    const aqua="#80f6f2",pink="#f85e9e";
    switch(name){
      case "onewolf":{
        bg="#3b2b67";
        const back=rect(-23,-31,46,62,gold,5)+rect(-21,-29,42,58,blue,4)+moon;
        art=group(54,47,-17,back)+group(127,47,16,back)+
          group(90,45,7,shape("M-28 0Q-34 -15 -30 -32Q-18 -30 -9 -19Q0 -22 9 -19Q18 -31 30 -32Q34 -15 28 0Q36 21 0 33Q-36 21 -28 0Z",paper,aqua,3)+
            shape("M-25 -25L-15 -16L-23 -10ZM25 -25L15 -16L23 -10ZM0 -16L6 -8L0 0L-6 -8Z",pink)+
            shape("M-24 -3Q-11 -1 -7 7Q-20 10 -24 -3M24 -3Q11 -1 7 7Q20 10 24 -3M-5 14Q0 10 5 14L0 19Z",ink)+
            line("M-21 12L-15 11M-18 17L-13 15M21 12L15 11M18 17L13 15",pink,2.5))+
          group(20,18,0,sparkle)+group(161,66,0,sparkle);
        break;
      }
      case "werewolf":
        bg="#241938";
        art=dot(90,42,39,"#b62c5f")+shape("M59 24Q76 25 84 37Q67 39 59 24M121 24Q104 25 96 37Q113 39 121 24",gold)+
          shape("M0 77L20 17L33 57L43 38L63 70L82 53L96 66L109 49L121 63L137 25L151 49L160 19L180 76V90H0Z","#50326b")+
          rect(0,72,180,18,ink,0)+
          group(51,51,-12,shape("M-9 -26H9V-18H6V-10A20 20 0 1 1 -6 -10V-18H-9Z","#20796e",aqua,3)+
            line("M-8 8H8M0 0V16",paper,4)+line("M-6 -20H6",gold,4))+
          group(127,51,12,shape("M-9 -26H9V-18H6V-10L23 20L20 25H-20L-23 20L-6 -10V-18H-9Z","#8647ae","#f5b1ff",3)+
            line("M-6 5L6 17M6 5L-6 17",paper,4)+line("M-6 -20H6",gold,4));
        break;
      case "tictactoe":{
        bg="#533569";
        const wand=line("M0 -24V29","#ffe077",9)+line("M0 -24V29",pink,4)+
          group(0,-29,0,star+dot(0,0,3,pink))+group(0,29,0,sparkle);
        art=shape("M0 0H108L70 90H0Z","#aa4385")+line("M108 0L70 90M0 19H180M0 70H180","#ffe7c940",4)+
          group(48,47,-6,group(0,0,-45,wand)+group(0,0,45,wand)+shape("M-8 0L0 -8L8 0L0 8Z",paper,pink))+
          dot(128,49,29,"#fff3a3")+dot(128,49,26,"#59cfeb")+dot(128,49,18,bg)+
          line("M107 45Q110 34 119 30M141 66L146 62",paper,3)+
          shape("M128 26Q101 -2 107 31L128 25Q154 38 149 10Z","#6796fa",paper)+group(128,18,0,moon)+
          group(153,53,0,sparkle)+group(15,48,0,sparkle);
        break;
      }
      case "halma":{
        bg="#282057";
        art=dot(87,46,60,"#413981")+line("M90 -4L119 85L40 26H140L61 85Z","#8872bf")+
          line("M8 76Q75 18 156 14T64 75Q-11 96 8 76Z","#dbb6ff",1.5);
        const gems=[[26,45,"#b55a0c","#ffa928",sparkle],[69,30,"#ad2068","#ff628d",star],
          [112,60,"#333095","#719dff",moon],[151,38,"#097781","#24ceb1",sparkle]];
        for(const [x,y,shade,tone,mark] of gems)art+=group(x,y,0,dot(0,4,20,ink)+dot(0,0,20,"#ffdf96")+
          dot(0,0,18,shade)+dot(1,3,15,tone)+line("M-13 -6Q-10 -12 -4 -13M8 12L11 9",paper,3)+mark);
        break;
      }
      case "checkers":{
        bg="#ffebcd";
        const board=Array.from({length:6},(_,i)=>rect(i*44-28,0,22,22,jade,0)+rect(i*44-6,22,22,22,jade,0)).join("");
        art=group(-8,0,-10,board+group(0,44,0,board)+group(0,88,0,board));
        const disc=c=>dot(0,4,32,ink)+dot(0,0,32,gold)+dot(0,0,30,c)+
          '<circle r="26" fill="none" stroke="#ffe8ad" stroke-width="2" stroke-dasharray="2 4"/>';
        art+=group(55,42,-10,disc("#c02542")+shape("M-21 -19L-5 -12H5L21 -19L19 4Q15 12 0 20Q-15 12 -19 4Z",paper)+
          shape("M-16 -4Q-5 -4 -4 6Q-13 5 -16 -4M16 -4Q5 -4 4 6Q13 5 16 -4M0 -11L4 -5L0 0L-4 -5Z",red)+dot(0,10,3,ink))+
          group(125,47,9,disc(ink)+shape("M-18 -18L-6 -10H6L18 -18V-3Q25 17 0 17Q-25 17 -18 -3Z",ink,paper)+
          line("M-19 6l-5 -1M19 6l5 -1M-18 10l-5 1M18 10l5 1",paper)+
          shape("M-14 -2Q-5 -4 -4 5Q-12 6 -14 -2M14 -2Q5 -4 4 5Q12 6 14 -2M-3 8H3L0 12Z",gold));
        break;
      }
      case "xiangqi":{
        bg="#332450";
        art=shape("M0 47L31 18L49 38L62 28L107 68L156 12L180 30V90H0Z","#655898")+
          shape("M0 56Q42 38 93 54T180 52V90H0Z","#386493")+
          line("M0 66H83M31 78H67M126 64H180M100 73H151","#719cca",2)+
          dot(146,17,14,"#ffe9b9");
        for(const [x,y,a,t,shade,tone] of [[56,39,-11,"将","#17316f","#318eac"],[119,50,8,"帅","#a30e43","#f4446b"]]){
          art+=group(x,y,a,shape("M0 -32L22 -23L32 0L22 23L0 32L-22 23L-32 0L-22 -23Z",shade,gold,3)+
            shape("M-29 0L-21 -21L0 -30L21 -21Z",tone)+label(0,11,t,"#fff2bb",31)+
            shape("M-5 -26L0 -31L5 -26L0 -21Z",paper,gold));
        }
        break;
      }
      case "chess":
        bg="#203067";
        art=shape("M0 0H104L73 90H0Z","#8b3071")+line("M104 0L73 90",paper,3)+
          shape("M34 69L42 47L35 42L24 19L44 30L55 7L67 30L86 19L76 42L69 47L77 69Z","#321d47",pink,3)+
          line("M42 45H69M36 67H74",gold,3)+shape("M55 29L60 35L55 41L50 35Z",gold)+
          shape("M97 69L119 43L106 49L92 37L110 22L106 8L124 16L132 5L140 19L156 23L149 33L161 41L148 45L153 69Z",paper,aqua,3)+
          shape("M114 28L124 26L116 33ZM129 23L148 28L140 35L150 41L138 43L146 65L134 66L123 46L134 39L124 35Z",ink)+
          line("M29 70H80",pink,5)+line("M95 70H155",aqua,5)+rect(0,76,180,14,ink,0)+
          [0,40,80,120,160].map(x=>rect(x,76,20,14,paper,0)).join("");
        break;
      case "go":case "go_solo":{
        const stone=(x,y,b)=>group(x,y,0,dot(0,3,15,ink)+dot(0,0,15,b?aqua:"#ffe3a0")+
          dot(0,0,13,b?"#292253":paper)+(b?shape("M3 -9A9 9 0 1 0 9 3A8 8 0 0 1 3 -9Z",aqua):
            shape("M0 -10L3 -3L10 0L3 3L0 10L-3 3L-10 0L-3 -3Z","#c13d74")));
        bg=solo?"#185578":"#483886";
        if(solo){
          art=line("M106 0V90M148 0V90M82 24H180M82 65H180","#5aa1c9")+
            stone(106,24,true)+stone(148,24,false)+stone(148,65,true)+stone(106,65,false)+
            line("M47 26L41 13",aqua,4)+dot(41,11,6,gold)+rect(5,38,84,22,pink,9)+
            rect(12,24,70,52,paper,17)+rect(17,29,60,39,ink,15)+
            line("M29 47l5 -5l5 5M56 47l5 -5l5 5M43 54q4 5 8 0",aqua,3)+line("M24 54l6 1M65 55l6 -1",pink,3);
        }else{
          art=dot(132,25,20,"#ffe4ae")+dot(138,20,18,bg)+
            shape("M0 57L38 10L71 42L95 23L143 65L180 41V90H0Z","#8772bd")+
            shape("M0 75L34 52L52 64L112 35L128 48L165 31L180 48V90H0Z","#2d2562")+
            line("M21 23H159M0 57H180M21 23V90M55 23V90M89 23V90M123 23V90M157 23V90","#bda9df",1)+
            stone(55,23,true)+stone(89,23,false)+stone(21,57,true)+stone(55,57,false)+stone(89,57,false)+stone(123,57,true);
        }
        break;
      }
      case "shogi":{
        bg="#74447e";
        art=dot(88,54,54,"#ffa5a2")+shape("M0 73Q42 61 76 36L97 36Q134 68 180 74V90H0Z","#41255b")+
          shape("M54 52L76 36H97L116 54L94 46L83 55L74 46Z",paper)+
          line("M0 70H23M4 61H47M147 25H180M157 34H180","#ffeca7",3);
        for(const [x,y,a,t,face,c,m] of [[53,50,-12,"玉","#bdfafa","#342054",moon],[125,42,12,"飛","#ffd7ee","#791348",star]]){
          art+=group(x,y,a,shape("M0 -34L22 -24L28 28H-28L-22 -24Z",face,gold,3)+
            line("M-23 21L-17 -19L-10 -23M23 21L17 -19L10 -23",c)+label(0,15,t,c,29)+
            '<g transform="translate(0 -23) scale(.6)">'+m+'</g>');
        }
        break;
      }
    }
  }
  const custom=art!=="";
  if(!custom)switch(name.replace(/_solo$/,"")){
    case "tile2048":
      bg="#f4d3a1";
      art=[[-16,"2",paper],[-5,"4",gold],[10,"8",red]].map(([angle,n,c],i)=>
        group(50+40*i,50-6*i,angle,rect(-22,-18,44,45,"#7d4828")+rect(-22,-22,44,44,c,6)+label(0,11,n,i===2?paper:ink,32))).join("");break;
    case "go":case "gomoku":{
      const go=name==="go"||name==="go_solo";
      bg=go?"#955b39":"#995b31";
      let board=rect(-14,-24,208,141,wood);
      for(let x=0;x<=180;x+=18)board+=line("M"+x+" -24v146","#946238",1);
      for(let y=-9;y<=99;y+=18)board+=line("M-14 "+y+"h209","#946238",1);
      const stones=go?[[2,1],[3,2],[4,2],[5,1],[6,1],[6,2],[5,3],[4,3],[3,3],[2,2],[7,2],[7,3]]:
        [[3,2],[4,2],[5,2],[6,2],[7,2],[4,1],[5,3],[6,3],[3,1]];
      stones.forEach(([x,y],i)=>board+=coin(x*18,y*18+9,8,i<(go?6:5)?ink:paper));
      art=group(0,solo?12:-12,solo?-8:8,board);
      if(solo)art+=group(151,64,0,rect(-16,-13,32,26,ink,9)+dot(-6,0,3,paper)+dot(6,0,3,paper)+line("M0 -13v-7",ink)+dot(0,-20,4,red));
      break;
    }
    case "tielu":
      bg="#98c5cb";
      art=shape("M0 52L34 15L72 43L119 8L180 47V90H0Z","#6c9692")+
        shape("M0 60L66 27L124 47L147 26L180 44V90H0Z","#386159")+
        rect(0,68,180,22,"#254853",0)+line("M0 71h180",gold,3)+
        rect(17,40,54,22,red,2)+rect(16,37,56,5,ink)+rect(21,43,46,8,paper,1)+
        line("M31 42v10M44 42v10M56 42v10",red,3)+rect(76,27,29,36,red)+rect(72,23,37,6,ink)+
        rect(82,32,16,13,paper,2)+rect(106,39,42,24,ink)+rect(127,27,9,14,ink)+rect(124,24,15,5,ink)+
        dot(148,44,4,gold)+dot(126,16,5,paper)+dot(116,10,8,paper)+dot(101,5,10,paper)+
        [26,60,90,118,138].map(x=>coin(x,63,x===90?10:6,ink)+dot(x,63,3,gold)).join("");break;
    case "azul":
      bg="#8db7b3";
      art=[blue,red,jade].map((c,i)=>{
        let tile=rect(-24,-20,48,48,"#234b50")+rect(-24,-24,48,48,paper)+rect(-21,-21,42,42,c,2);
        for(let j=0;j<4;j++)tile+=group(0,0,90*j,shape(i===1?"M0 0Q-13 -13 0 -19Q13 -13 0 0":"M0 0Q3 -18 18 -18Q18 -3 0 0",paper));
        return group(41+49*i,i===1?37:49,i===1?-7:10,tile+dot(0,0,6,gold));
      }).join("");break;
    case "gemcity":
      bg="#375864";
      art=[69,62,55].map(y=>group(131,y,0,rect(-20,-6,40,11,"#a56d39")+
        '<ellipse rx="20" ry="7" cy="-5" fill="#f3c465" stroke="#ffe5a3" stroke-width="2"/>')).join("")+
        shape("M26 34L48 13H95L116 34L71 78Z","#187564",paper)+
        shape("M26 34L48 13H95L116 34Z","#7ad6ad")+
        shape("M55 34L71 13L87 34L71 78Z","#37b593")+
        line("M26 34H116M48 13L71 78L95 13M55 34L71 13L87 34",paper)+
        shape("M128 24L132 11L136 24L147 28L136 32L132 43L128 32L117 28Z",paper);break;
    case "guess_number":bg="#a8c6db";art=fan("1","?","100");break;
    case "calc24":bg="#eacc98";art=stamp(45,49,-19,"6",jade)+stamp(75,40,-7,"×",ink)+stamp(105,41,6,"4",blue)+stamp(135,49,19,"24",paper,red);break;
    case "uno":bg="#d3d8bd";art=stamp(58,47,-20,"5",paper,red)+stamp(90,40,-2,"5",paper,jade)+stamp(122,46,16,"+2",paper,blue);break;
    case "blackjack":bg="#39766e";art=stamp(68,44,-15,"A",ink)+stamp(106,43,12,"K",red)+coin(137,64,12,gold)+dot(137,64,8,red);break;
    case "matchpairs":bg="#9bc5cd";art=stamp(67,45,-14,"7",ink)+stamp(111,44,12,"7",red);break;
    case "rummikub":bg="#345168";art=stamp(58,45,-6,"7",red)+stamp(94,44,0,"8",red)+stamp(130,45,6,"9",red)+rect(24,70,132,8,wood);break;
    case "davinci":bg="#94afba";art=stamp(58,47,-15,"3",paper,ink)+stamp(90,41,-2,"?",ink)+stamp(122,47,15,"7",paper,ink);break;
    case "siji":bg="#aec5ae";art=fan("春","夏","秋");break;
    case "liar":bg="#784739";art=stamp(60,45,-14,"Q",red)+stamp(90,40,1,"Q",ink)+stamp(120,46,11,"?",paper,jade);break;
    case "balatro":
      bg=solo?"#774c65":"#57737f";
      art=solo?stamp(90,45,-9,"★",paper,red)+coin(55,59,13,blue)+coin(125,48,13,gold)+label(125,55,"×",ink,20):
        stamp(58,49,-17,"J",ink)+stamp(90,42,6,"★",paper,red)+stamp(122,51,17,"J",jade);
      art+=group(90,19,-5,crown);break;
    case "coc":
      bg="#405a5d";art=shape("M54 39L90 7L126 39L90 82Z",jade,paper)+
        line("M54 39L90 61L126 39L90 28ZM90 7V28M90 61V82",paper)+label(90,49,"00",paper,15);break;
    case "spy":
      bg="#aca2c4";
      art=stamp(65,46,-13,"?",red)+dot(105,37,22,ink)+dot(105,37,17,paper)+
        line("M121 53l22 22",ink,10)+line("M97 39q-1 -8 9 -10","#93bdb8",5)+dot(105,37,5,ink);break;
    case "tictactoe":
      bg="#354b58";art=line("M72 7v76M108 7v76M35 32h110M35 58h110",paper,3);
      for(let i=0;i<3;i++)art+=group(54+i*36,19+26*i,0,line("M-8 -8L8 8M8 -8L-8 8",gold,4));
      art+=dot(90,19,10,paper)+dot(90,19,6,bg)+dot(54,45,10,paper)+dot(54,45,6,bg);break;
    case "connect4":case "othello":case "checkers":{
      const four=name==="connect4",flip=name==="othello";
      bg=four?blue:flip?jade:"#784739";
      let board="";
      for(let i=0;i<40;i++){
        const x=i%8,y=Math.floor(i/8),dx=12+x*22,dy=1+y*22;
        if(four){board+=dot(dx,dy,9.5,"#183451");if(y>2||i===17||i===19||i===13||i===20||i===12||i===21)board+=coin(dx,dy,9,(x+y)%3?red:gold);}
        else if(flip){board+=rect(dx-10,dy-10,20,20,"#32866e",0);if(x>=2&&x<=5&&y>=1&&y<=3)board+=coin(dx,dy,9,(x+y)%3?paper:ink);}
        else if((x+y)%2)board+=rect(dx-11,dy-11,22,22,wood,0);
        else if(y!==2||x===4)board+=coin(dx,dy,10,y<2?ink:red)+dot(dx,dy,7,y<2?"#415570":"#d96955");
      }
      art=group(0,0,0,board);break;
    }
    case "xiangqi":
      bg=wood;art=line("M0 24h180M0 69h180M24 0v90M66 0v90M114 0v90M156 0v90","#9f6c40");
      for(const [x,y,a,t,c] of [[61,39,-12,"車",ink],[112,50,11,"馬",red]])art+=group(x,y,a,coin(0,0,26,"#9e5c2e")+dot(0,0,25,paper)+dot(0,0,22,c)+dot(0,0,20,paper)+label(0,10,t,c,27));
      break;
    case "shogi":case "junqi":{
      const shogi=name==="shogi";bg=shogi?"#d9a366":"#426b57";
      for(const [x,y,a,t,c] of [[61,42,-10,shogi?"王":"司令",ink],[115,49,12,shogi?"歩":"军旗",red]])art+=group(x,y,a,
        shape(shogi?"M-23 25L-19 -20L0 -28L19 -20L23 25Z":"M-22 -26H22V25H-22Z",paper,"#895c37")+(shogi?label(0,10,t,c,28):label(0,-4,t[0],c,19)+label(0,17,t[1],c,19)));
      break;
    }
    case "chess":
      bg="#82a1b7";art=shape("M0 65H180V90H0Z",ink)+[10,70,130].map(x=>rect(x,65,30,25,paper,0)).join("")+
        shape("M41 70H86L81 61H77L70 35L78 21H48L56 35L49 61H45Z",paper,ink)+line("M63 6v15M56 12h14",ink,4)+
        shape("M91 70L99 61Q97 52 117 41L106 40L94 47L89 36L108 18L107 8L122 16Q140 25 132 62L139 70Z",ink)+dot(109,28,2.6,paper);break;
    case "kalah":bg="#cd905b";art=rect(5,7,170,77,"#93502f",18);
      for(let i=0;i<12;i++){
        const x=31+24*(i%6),y=i<6?29:61;
        art+=dot(x,y,11,"#522e24")+coin(x-3,y-3,4,gold)+coin(x+4,y,4,i%2?jade:paper);
      }break;
    case "halma":
      bg="#347b80";art=shape("M90 4L124 65H56Z",paper)+shape("M90 86L56 25H124Z",paper);
      for(let i=0;i<6;i++)art+=group(90,45,i*60,coin(0,-31,7,[red,gold,jade,blue,red,gold][i])+coin(-5,-20,5,ink)+coin(5,-20,5,ink));
      break;
    case "blokus":
      bg="#c4d4cf";art=group(8,-6,-2,[[3,2,0],[2,2,0],[2,1,0],[2,3,0],[4,1,0],[5,1,0],[5,4,1],[5,3,1],[5,2,1],[4,3,1],[6,2,2],[7,2,2],[7,3,2],[7,1,2]].map(([x,y,i])=>
        rect(x*17,y*17+3,16,16,ink,2)+rect(x*17,y*17,16,16,[red,blue,gold][i],2)).join(""));break;
    case "ludo":bg="#a3c9dc";
      art=line("M7 69Q90 104 96 25",paper,3)+group(100,40,43,shape("M0 -40Q6 -38 6 -11L36 9V16L5 8L4 23L14 30V35L0 32L-14 35V30L-4 23L-5 8L-36 16V9L-6 -11Q-6 -38 0 -40Z",red,paper,3)+line("M-3 -19h6",ink,4));break;
    case "rps":
      bg="#7cad9b";
        art=group(43,49,-9,shape("M-22 10L-16 -13L5 -24L22 -6L18 17L-6 21Z",ink)+shape("M-16 -13L5 -24L22 -6L-2 1Z","#586b78"))+
          group(91,42,8,dot(-11,18,10,red)+dot(11,18,10,red)+dot(-11,18,5,bg)+dot(11,18,5,bg)+line("M-8 12L14 -23M8 12L-14 -23",paper,5)+dot(0,0,4,ink))+
          group(137,43,16,rect(-18,-24,36,51,paper)+line("M-10 -10h20M-10 -1h20M-10 8h10",blue));
      break;
    case "yahtzee":
      bg="#7cad9b";
      for(let i=0;i<3;i++)art+=group(48+i*42,i===1?34:51,i===1?12:-11,rect(-19,-16,38,39,"#bdaf94",7)+rect(-19,-19,38,38,paper,7)+[[0,0],[-10,-10],[10,10],[10,-10],[-10,10]].slice(0,1+i*2).map(([x,y])=>dot(x,y,i?3.7:6,i?ink:red)).join(""));
      break;
    case "lovelove":
      bg="#cf9c91";art=group(90,45,-9,rect(-42,-27,84,55,paper)+line("M-42 -23L0 6L42 -23","#b37a59")+coin(0,4,13,red)+label(0,10,"♥",paper,16));break;
    case "halloween":
      bg="#b9d59b";art=shape("M54 54Q56 25 84 25H96Q125 25 126 54Z",gold,ink)+line("M90 25V14M83 14h14",ink,5)+rect(48,56,84,10,ink)+dot(51,60,13,red)+dot(130,58,14,red)+line("M129 46q3 -10 12 -8M51 48q-2 -8 -9 -7",jade,5);break;
    case "drawguess":
      bg="#ebc291";art=group(79,45,-9,rect(-44,-32,88,64,paper)+dot(-20,-12,9,gold)+shape("M-40 20L-4 -4L6 4L22 -10L38 20Z",jade))+
        group(119,45,33,rect(-6,-37,12,62,red)+shape("M-6 25L0 40L6 25Z",wood)+dot(0,38,2,ink));break;
    case "betrayal":
      bg="#57516c";
        art=dot(118,31,27,paper)+shape("M0 81L57 68V37L48 42L76 14L94 34V18H112V46H123V74L180 85V90H0Z",ink)+rect(72,44,10,14,gold,1)+rect(99,52,9,10,gold,1);break;
    case "onewolf":
      bg="#3c516a";
      art=dot(120,36,30,paper)+dot(106,25,27,bg)+
        shape("M38 88L51 70L47 72L57 54L52 55L57 44L47 22L69 34L75 31L95 16L102 21L97 31L82 38L102 39L94 46L79 51L91 66L85 65L101 88Z",ink)+
        shape("M52 27L68 37L60 38ZM65 43L75 38L72 43Z",gold)+
        shape("M80 51L66 60L76 59L71 72L85 66L94 84L80 53",paper)+
        line("M108 18l3 -5M113 23l7 -2",gold,2.5)+dot(96,21,4,"#101623");break;
    case "werewolf":
      bg="#462d45";
      art=dot(90,45,41,"#d95443")+
        shape("M0 88L15 22L27 54L36 37L49 72L64 55L80 66L94 48L101 56V41H109V63L118 70L134 53L142 60L157 29L180 85V90H0Z",ink)+
        rect(91,65,7,9,gold,1)+rect(61,69,6,7,gold,1)+rect(130,71,6,6,gold,1)+
        shape("M51 23Q75 27 83 39Q61 42 51 23M129 23Q105 27 97 39Q119 42 129 23",ink)+
        line("M63 32l9 3M117 32l-9 3",gold,3);break;
    case "dou":{
      bg="#9abf96";
      art=shape("M0 33Q30 22 61 35T121 35T180 35V59Q151 49 121 59T61 59T0 59Z","#4a8c9e")+
        line("M0 42l14 -3M157 44l17 -4M19 52l14 -3M140 55l12 -2",paper)+
        [63,117].map(x=>dot(x,24,12,ink)+dot(x,24,8,wood)).join("")+
        rect(56,16,68,60,gold,25)+shape("M56 38L72 42L56 46ZM124 38L108 42L124 46ZM83 16H97L90 34Z",ink)+
        dot(77,47,4,ink)+dot(103,47,4,ink)+dot(82,62,13,paper)+dot(98,62,13,paper)+
        shape("M82 55L90 63L98 55Z",ink)+line("M71 59L48 54M71 64L49 68M109 59L132 54M109 64L131 68",ink);
      break;
    }
    case "nimmt":
      bg="#84b6a9";
      art=shape("M76 38Q45 37 43 11Q33 53 72 55M104 38Q135 37 137 11Q147 53 108 55",paper)+
        shape("M58 20L79 29H101L122 20L118 50L90 79L62 50Z","#904e2c",ink)+
        line("M72 43l9 4M108 43l-9 4",paper,4)+shape("M75 54L90 74L105 54Z",paper)+dot(90,60,4,ink);break;
    case "chengzhu":
      bg="#98bdcd";art=dot(126,23,14,paper)+shape("M0 52Q50 31 109 69Q138 42 180 38V90H0Z",jade)+
        shape("M44 68V31H56V40H67V31H76V56H104V20H113V29H124V20H135V68Z",paper)+
        shape("M82 68V49H74L90 30L106 49H98V68Z",red)+rect(52,47,8,13,ink,1)+rect(111,38,8,13,ink,1)+
        group(90,20,0,crown);break;
    case "kaituo":
        bg="#618e96";
        art=[jade,gold,"#b75e3d"].map((c,i)=>group(44+i*46,i===1?34:58,0,
          shape("M-27 0L-14 -23H14L27 0L14 23H-14Z",c,paper)+dot(0,0,13,paper)+label(0,6,[5,8,6][i],ink,17))).join("");
      break;
    case "lingdi":
        bg="#92b48b";
        art=group(46,48,-12,rect(-28,-28,56,56,jade)+line("M-28 -6Q6 -6 0 28",wood,8))+
          group(120,42,12,rect(-28,-28,56,56,jade)+line("M0 -28V28",wood,8))+
          group(95,50,0,dot(0,-16,10,red)+shape("M-24 0Q0 -24 24 0L15 6L20 23H7L0 12L-8 23H-20L-14 6Z",red));
      break;
    case "gongfang":
      bg="#98bdcd";art=group(90,46,28,rect(-6,-21,12,59,"#80482f")+rect(-32,-27,64,23,ink)+rect(-23,-23,39,4,"#75919b"))+coin(46,63,12,gold)+coin(135,40,11,gold);
      break;
    case "bolan":
      bg="#98bdcd";art=group(90,50,0,rect(-39,-15,78,40,red)+rect(-39,-18,78,15,paper)+line("M-24 -10h48",ink,4)+group(-2,-28,9,rect(-16,-12,32,31,paper)+line("M-8 0l6 6L9 -6",jade,4)));
      break;
    case "avalon":
      bg="#98bdcd";art=group(90,47,-4,shape("M-29 -27Q0 -42 29 -27V-5Q29 21 0 33Q-29 21 -29 -5Z",blue,paper,3)+crown);
      break;
    case "ninja":
      bg="#81859c";art=group(90,46,-15,[0,90,180,270].map(a=>group(0,0,a,shape("M-17 0Q-2 -17 0 -38L17 0Z",ink))).join("")+dot(0,0,10,paper)+dot(0,0,6,bg));break;
    default:art=stamp(90,45,-10,"?",ink);
  }
  const layer=comic&&!custom?rays():"";
  if(comic&&!custom){
    const night=["avalon","coc","ninja","balatro_solo"].includes(name);
    const board=name==="gomoku";
    const flash=night?line("M0 12L59 0M0 74L40 90M180 17L142 0M150 90L180 77",gold,3):
      board?[[-2,24],[18,14],[152,71],[173,64]].map(([x,y],i)=>group(x,y,i*32,
        shape("M0 0Q-5 -15 12 -13L9 -10L14 -11Q13 1 0 0","#ffd8ec","#bf4a7f",1))).join(""):
      shape("M7 65L11 53L15 65L26 69L15 72L11 84L7 72L-5 69ZM155 19L160 4L165 19L180 24L165 29L160 44L155 29L140 24Z",gold,ink,2.5);
    art='<g transform="rotate(-7 90 45) translate(-7 -3) scale(1.08)">'+art+'</g>'+
      shape("M0 3L53 0L0 9ZM0 12L38 9L0 16ZM180 79L112 90H180ZM180 72L148 79L180 77Z",ink)+flash;
  }
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 90" width="360" height="180" stroke-linejoin="round" stroke-linecap="round">
    <rect width="180" height="90" fill="${bg}"/>${layer}${art}</svg>`;
  return "data:image/svg+xml;utf8,"+encodeURIComponent(svg);
}

function gameLobby(){
  uxSelectNavigation('game');
  state.globbyOpen=true;
  state.glQuery=state.glQuery||"";state.glPlayers=state.glPlayers||"";
  let m=$("#globby");if(m)m.remove();
  m=document.createElement("div");m.id="globby";
  m.setAttribute("role","dialog");m.setAttribute("aria-labelledby","glTitle");m.setAttribute("aria-modal","true");
  const c=document.createElement("div");c.className="gl-shell";
  c.innerHTML="<div class='gl-header'>"
    +"<h2 class='gl-title' id='glTitle'><svg aria-hidden='true' width='27' height='27' viewBox='0 0 30 30'>"
    +"<g transform='rotate(-12 15 15)'><rect x='3' y='3' width='24' height='24' rx='6' fill='currentColor'/>"
    +"<path d='M9 9h.1M15 15h.1M21 21h.1M9 21h.1M21 9h.1' stroke='var(--gl-card)' stroke-width='4' stroke-linecap='round'/></g></svg>桌游大厅</h2>"
    +"<span class='gl-memory'>本浏览器记住外观选择</span>"
    +"<div class='game-appearance' role='group' aria-label='全局桌游外观'>"
    +"<button class='gbtn' type='button' data-game-appearance-choice='plain'>普通入口</button>"
    +"<button class='gbtn' type='button' data-game-appearance-choice='anime'>二次元入口</button></div>"
    +"<button class='gl-close' type='button' onclick='closeLobby()' title='关闭' aria-label='关闭桌游大厅'>"
    +"<svg width='20' height='20' viewBox='0 0 20 20' aria-hidden='true'><path d='M4 4L16 16M4 16L16 4' stroke='currentColor' stroke-width='2' stroke-linecap='round'/></svg></button></div>"
    +"<div class='gl-filters'><label><svg aria-hidden='true' viewBox='0 0 20 20' width='18' height='18' fill='none' stroke='currentColor' stroke-width='2'>"
    +"<circle cx='8' cy='8' r='6'/><path d='M13 13l5 5'/></svg>"
    +"<input id='glQuery' type='search' aria-label='名称/ID' placeholder='游戏名称或 ID'></label>"
    +"<label><span>人数</span><input id='glPlayers' type='number' min='1' step='1' placeholder='不限'></label>"
    +"<button id='glClear' class='gbtn' type='button'>清空筛选</button></div>"
    +"<div class='gl-summary'><span id='glCount' aria-live='polite'></span><span id='glRoomCount' aria-live='polite'></span></div>"
    +"<div id='glRooms' role='region' aria-label='全部房间'></div><div id='glGames' role='region' aria-label='游戏列表'></div>";
  m.appendChild(c);document.body.appendChild(m);
  for(const b of c.querySelectorAll("[data-game-appearance-choice]")){
    b.setAttribute("aria-pressed",String(b.dataset.gameAppearanceChoice===gameAppearance()));
    b.onclick=()=>setGameAppearance(b.dataset.gameAppearanceChoice);
  }
  const query=$("#glQuery"),players=$("#glPlayers");
  query.value=state.glQuery;players.value=state.glPlayers;
  query.oninput=()=>{state.glQuery=query.value;renderLobby();$("#glGames").scrollTop=0};
  players.oninput=()=>{state.glPlayers=players.value;renderLobby();$("#glGames").scrollTop=0};
  $("#glClear").onclick=()=>{state.glQuery="";state.glPlayers="";
    query.value="";players.value="";renderLobby();$("#glGames").scrollTop=0;query.focus()};
  m.onclick=e=>{if(e.target===m)closeLobby()};
  m.onkeydown=e=>{
    if(e.isComposing)return;
    if(e.key==="Escape"&&(e.target!==query||!query.value)){e.preventDefault();closeLobby();}
    if(e.key!=="Tab")return;
    const items=c.querySelectorAll("button:enabled,input:enabled,select:enabled");
    const first=items[0],last=items[items.length-1];
    if(e.shiftKey&&e.target===first){e.preventDefault();last.focus()}
    else if(!e.shiftKey&&e.target===last){e.preventDefault();first.focus()}
  };
  c.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
  fetch("/api/game_list").then(r=>r.json()).then(d=>{
    if(d.ok){state.gmeta={};(d.games||[]).forEach(g=>state.gmeta[g.name]=g);
      state.grooms=d.rooms||[];renderLobby();renderGames();}}).catch(()=>{});
  renderLobby();
}
function closeLobby(){state.globbyOpen=false;const m=$("#globby");if(m)m.remove();uxSelectNavigation(state.groom?'game':'chat')}
function renderLobby(){
  const gb=$("#glGames");if(!gb)return;
  gb.innerHTML="";
  const grid=document.createElement("div");
  grid.className="gl-grid";
  const query=(state.glQuery||"").trim().toLowerCase(),rawPlayers=(state.glPlayers||"").trim();
  const players=rawPlayers?Number(rawPlayers):null;
  const gallery=typeof GALLERY==="object"?GALLERY:{covers:{},featured:[]};
  const games=Object.entries(state.gmeta).filter(([name,g])=>
    (!query||name.toLowerCase().includes(query)||(g.label||name).toLowerCase().includes(query))&&
    (players===null||(/^\d+$/.test(rawPlayers)&&players>=1&&players>=g.min&&(!g.max||players<=g.max))));
  const ranks=new Map((gallery.featured||[]).map((name,index)=>[name,index]));
  games.sort((a,b)=>(ranks.has(a[0])?ranks.get(a[0]):ranks.size)-(ranks.has(b[0])?ranks.get(b[0]):ranks.size));
  $("#glCount").textContent="桌游 "+games.length+" / "+Object.keys(state.gmeta).length+" 款";
  if(!games.length){const empty=document.createElement("div");
    empty.textContent=Object.keys(state.gmeta).length?"没有符合条件的桌游，请修改条件或点击「清空筛选」":"正在获取桌游列表…";
    empty.className="gl-empty";gb.appendChild(empty);}
  const mode=gameAppearance();
  // Room updates and filter changes reuse the same two finite sets of thumbnails.
  const miniatures=lobbyMiniature.cache||(lobbyMiniature.cache=new Map());
  const scenes={gemcity:"gemcity-night-market-cover",calc24:"calc24-club",connect4:"connect4-matsuri",othello:"othello-printmaker",
    matchpairs:"matchpairs-rooftops",davinci:"davinci-bureau",halloween:"halloween-ring",
    yahtzee:"yahtzee-lab",uno:"uno-manga-club",kaituo:"kaituo-merchant",drawguess:"drawguess-inkrush",
    spy:"spy-seat-2",liar:"liar-watch",blackjack:"blackjack-scarlet-duel",nimmt:"nimmt-stall",
    blokus:"blokus-artisans",ludo:"ludo-aviators"};
  games.forEach(([name,g])=>{
    const c=document.createElement("div");c.className="gcard";c.dataset.game=name;
    // The two gomoku entries share a painting. Reserve it for the featured practice table.
    const imageURL=mode==="anime"&&name!=="gomoku"?
      (scenes[name]?"/game-art/"+scenes[name]+".webp":(gallery.covers||{})[name]||""):"";
    const key=mode+":"+name;
    if(!miniatures.has(key))miniatures.set(key,lobbyMiniature(name,mode));
    const seats=g.min===g.max?g.min+" 人":!g.max?g.min+" 人起":g.min+"–"+g.max+" 人";
    c.innerHTML="<div class='gallery-cover'>"
      +(imageURL?"<img data-gallery-cover src='"+esc(imageURL)+"' loading='lazy' decoding='async' alt=''>":"")
      +"<img class='gallery-fallback' "+(imageURL?"hidden ":"")+"src='"+miniatures.get(key)+"' alt=''></div>"
      +"<div class='gl-caption'><b>"+esc(g.label||name)+"</b><span>"+esc(seats)+"</span></div>"
      +"<span class='gl-desc'>"+esc(g.desc||"")+"</span>";
    if(imageURL){const image=c.querySelector('[data-gallery-cover]');
      image.onerror=()=>{image.hidden=true;c.querySelector('.gallery-fallback').hidden=false;};}
    let optSel=null;                                  // 围棋等：创建前选棋盘路数
    const sizes=(g.options&&g.options.size)||[];
    if(sizes.length>1){
      optSel=document.createElement("select");
      optSel.setAttribute("aria-label",(g.label||name)+"棋盘路数");
      const def=(g.default_options&&g.default_options.size)||sizes[sizes.length-1];
      sizes.forEach(n=>{const o=document.createElement("option");o.value=n;o.textContent=n+" 路";
        if(n===def)o.selected=true;optSel.appendChild(o);});
      c.appendChild(optSel);
    }
    const b=document.createElement("button");b.className="gbtn go";b.textContent="创建房间";
    b.onclick=()=>{const payload={game:name};
      if(optSel)payload.options={size:parseInt(optSel.value,10)};
      gameAPI("create",payload);closeLobby()};
    c.appendChild(b);grid.appendChild(c);});
  gb.appendChild(grid);
  const rb=$("#glRooms");rb.innerHTML="";
  const roomCount=(state.grooms||[]).length;
  $("#glRoomCount").textContent=roomCount?"全部房间 "+roomCount+(roomCount>2?" · 上下滚动":""):"暂无房间";
  if(!roomCount)return;
  state.grooms.forEach(r=>{
    const m=state.gmeta[r.game]||{};
    const inR=(r.players||[]).includes(state.uid)||(r.spectators||[]).includes(state.uid);
    const rn=(m.label||r.game)+((r.options&&r.options.size)?"·"+r.options.size+"路":"");
    const full=r.status==="created"&&m.max>0&&(r.players||[]).length>=m.max;
    const st=inR?((r.spectators||[]).includes(state.uid)?"你在观战":"你已入座"):
      full?"已满座 · 等待开局":({created:"等待开局 · "+(r.players||[]).length+" 人",
      playing:"对局中 · 观战 "+(r.spectators||[]).length+" 人",ended:"已结束"}[r.status]||r.status);
    const row=document.createElement("div");
    row.innerHTML="<span class='gl-room-name'>"+gIcon(r.game,18)
      +"<b>"+esc(rn)+"</b><span class='gl-room-id'>（"+esc(r.room_id)+"）</span></span>"
      +"<span class='gl-room-status'>"+esc(st)+"</span>";
    const b=document.createElement("button");b.className="gbtn";
    const canJoin=r.status==="created"&&!full;
    b.textContent=inR?"进入":canJoin?"加入":"观战";
    b.onclick=()=>{if(!inR)gameAPI(canJoin?"join":"spectate",{room_id:r.room_id});
      closeLobby();openGamePanel(r.room_id)};
    row.appendChild(b);rb.appendChild(row);});
}
// ---- 房间面板 ----
function openGamePanel(rid){uxSelectNavigation('game');
  const isNew=state.groom!==rid;
  state.groom=rid;if(isNew){state.glog=[]}
  if(isNew)gameAPI("sync",{room_id:rid},true);   // R49：重进/刷新后补拉一次状态
  let p=$("#gpanel");if(p)p.remove();
  p=document.createElement("div");p.id="gpanel";
  const c=document.createElement("div");c.className="card";
  if(state.gfull)c.classList.add("full");       // 保持上次的放大状态
  c.innerHTML="<div id='ghead'></div><div id='gmain'></div>"
    +"<div id='gpriv' style='display:none'></div><div id='glog'></div>";
  p.appendChild(c);document.body.appendChild(p);
  p.onclick=e=>{if(e.target===p)hideGamePanel()};
  renderGamePanel();
}
function hideGamePanel(){if(typeof RailTable!=='undefined')RailTable.reset();uxSelectNavigation('chat');state.groom=null;state.gst=null;state.gpriv=null;state.glog=[];
  const p=$("#gpanel");if(p)p.remove()}
function gHeadBtn(txt,fn){const b=document.createElement("button");b.className="gbtn";b.textContent=txt;b.onclick=fn;return b}
function gWindowButton(button,action,label,description){
  button.className="g-window-button";button.type="button";button.dataset.windowAction=action;
  button.title=description;button.setAttribute("aria-label",description);
  const icon=document.createElement("span");icon.className="g-window-icon "+action;
  icon.setAttribute("aria-hidden","true");
  const caption=document.createElement("span");caption.className="g-window-caption";caption.textContent=label;
  button.replaceChildren(icon,caption);
  return button;
}
function gBtn(txt,act,dis){const b=document.createElement("button");b.className="gbtn";b.textContent=txt;
  if(dis||!state.gst||!state.gst.room||state.gst.room.status!=="playing")b.disabled=true;
  else b.onclick=()=>gameAPI("action",{room_id:state.groom,action:act});return b}
function gLog(line){const box=$("#glog");if(!box)return;
  const d=document.createElement("div");d.className="glogl";d.textContent=line;
  box.appendChild(d);box.scrollTop=box.scrollHeight}
function gCommonBar(box,s){        // A6 通用动作条：认输/悔棋/求和（仅代理棋类有 s.common）
  const c=s&&s.common,players=state.gst?.room?.players||[];
  if(!c||c.ended||state.gst?.room?.status!=="playing"||!players.includes(state.uid))return;
  const bar=document.createElement("div");bar.className="gsec g-match-actions";
  bar.setAttribute("role","group");bar.setAttribute("aria-label","对局协商");
  const me=state.uid;
  const resign=gBtn("认输",{op:"resign"});resign.classList.add("g-resign");bar.appendChild(resign);
  if(c.can_undo)bar.appendChild(gBtn("↶ 悔棋",{op:"undo"}));
  if(players.length===2&&c.draw_offer==null)bar.appendChild(gBtn("求和",{op:"draw"}));
  else if(players.length===2&&c.draw_offer!==me){bar.appendChild(gBtn("✓ 同意和棋",{op:"draw_accept"}));
    bar.appendChild(gBtn("× 拒绝和棋",{op:"draw_reject"}))}
  if(players.length===2&&c.draw_offer!=null){
    const tip=document.createElement("span");
    tip.style.cssText="font-size:12px;color:var(--dim);align-self:center";
    tip.textContent=(c.draw_offer===me?"已向对手提议和棋…":"对手提议和棋，请回应");
    bar.appendChild(tip);}
  box.appendChild(bar)}
function renderWaitingTable(main,room,meta){
  const players=room.players||[],minimum=meta.min||2;
  const needed=Math.max(0,minimum-players.length),owner=room.owner_uid===state.uid;
  const table=document.createElement("section");table.className="g-wait";
  table.setAttribute("aria-label","开局准备");
  const top=document.createElement("div");top.className="g-ticket-top";
  const status=document.createElement("b");status.setAttribute("role","status");
  const watching=(room.spectators||[]).includes(state.uid);
  status.textContent=watching?"观战席 · 等待开局":needed?"还差 "+needed+" 人开局":owner?"已就位，随时开局":"等待房主开始";
  const count=document.createElement("small");
  count.textContent="已入座 "+players.length+" 人 · "+(meta.max===minimum?minimum+" 人局":"至少 "+minimum+" 人");
  top.append(status,count);
  const seats=document.createElement("ol");seats.className="g-seats";
  for(const [index,uid] of players.entries()){
    const seat=document.createElement("li");seat.className="g-place";
    const chip=document.createElement("i");chip.textContent=String(index+1).padStart(2,"0");
    const name=document.createElement("span");name.textContent=gnick(uid);
    const labels=[uid===room.owner_uid?"房主":"",uid===state.uid?"我":""].filter(Boolean);
    if(labels.length){const label=document.createElement("small");label.textContent=labels.join(" · ");name.append(label)}
    seat.append(chip,name);seats.append(seat);
  }
  if(needed){
    const free=document.createElement("li");free.className="g-place empty";
    free.innerHTML="<i aria-hidden='true'>···</i> 等待入座";seats.append(free);
  }
  table.append(top,seats);
  if(minimum>1){
    const note=document.createElement("div");note.className="g-invite";
    note.textContent="桌游大厅 · 房间 "+room.room_id+"　"+(meta.max&&players.length>=meta.max?"已满座，可观战":"开局前可加入，开局后可观战");
    table.append(note);
  }
  main.replaceChildren(table);
}
function renderGamePanel(){
  const p=$("#gpanel");if(!p||!state.groom)return;
  const head=$("#ghead");head.innerHTML="";
  const st=state.gst,room=st?st.room:null;
  const gname=room?room.game:"";
  const spySyncing=gname==="spy"&&room.room_id!==state.groom;
  p.classList.toggle("spy-room",gname==="spy");
  p.classList.toggle("fish-deck-room",gname==="gemcity");
  const meta=state.gmeta[gname]||{};
  const title=document.createElement("span");title.className="g-room-title";
  if(room&&!spySyncing){title.appendChild(gImg(gname,20));}
  const roomSz=(room&&room.options&&room.options.size)?"·"+room.options.size+"路":"";
  const roomLabel=document.createElement("span");roomLabel.className="g-room-label";
  roomLabel.textContent=spySyncing?"正在同步牌桌…":room?((meta.label||gname)+roomSz+" · "+room.room_id+" · "
    +(room.status==="playing"&&(room.spectators||[]).includes(state.uid)?"观战中":
      {created:"等待中",playing:"对局中",ended:"已结束"}[room.status]||room.status)):"正在同步房间…";
  if(room?.status==="ended"){
    roomLabel.setAttribute("role","status");
    const event=state.glog?.at(-1);
    if(event)roomLabel.setAttribute("aria-label",roomLabel.textContent+" · "+event);
  }
  title.title=roomLabel.textContent;title.appendChild(roomLabel);
  head.appendChild(title);
  const controls=document.createElement("div");controls.className="g-window-actions";
  controls.setAttribute("role","group");controls.setAttribute("aria-label","对局窗口操作");
  if(room&&!spySyncing){
    if(room.status==="created"&&room.owner_uid===state.uid){
      const start=gname==="spy"?SpyWeb.headerButton(st,"start","▶ 开始对局")
        :gHeadBtn("▶ 开始对局",()=>gameAPI("start",{room_id:room.room_id}));
      const needed=(meta.min??(gname==="spy"?4:0))-(room.players||[]).length;
      if(needed>0){start.disabled=true;start.title="还差 "+needed+" 人开局"}
      head.appendChild(start);
    }
    const leave=gname==="spy"?SpyWeb.headerButton(st,"leave","离开")
      :gHeadBtn("离开",()=>gameAPI("leave",{room_id:room.room_id},true));
    controls.appendChild(gWindowButton(leave,"leave","离开","离开房间"));
  }
  const resize=state.gfull?"restore":"expand";
  const resizeLabel=state.gfull?"还原":"放大";
  controls.appendChild(gWindowButton(gHeadBtn(resizeLabel,()=>{
    state.gfull=!state.gfull;
    const card=document.querySelector("#gpanel .card");
    if(card)card.classList.toggle("full",!!state.gfull);
    renderGamePanel();
    head.querySelector('[data-window-action="'+(state.gfull?"restore":"expand")+'"]')?.focus();
  }),resize,resizeLabel,resizeLabel+"对局窗口"));
  controls.appendChild(gWindowButton(gHeadBtn("关闭",hideGamePanel),"close","关闭","关闭窗口（留在房间）"));
  head.appendChild(controls);
  const gomokuRoom=gname==="gomoku" || gname==="gomoku_solo";
  const lb=$("#glog");
  if(gomokuRoom) updateGomokuRail(lb,st);
  else {lb.innerHTML="";(state.glog||[]).forEach(gLog);}
  const main=$("#gmain"),priv=$("#gpriv");
  if(gname==="liar" && st.state && (room.status==="playing"||room.status==="ended")){
    priv.style.display="none";priv.replaceChildren();main.inert=false;
    GRENDER.liar(main,st.state);return;
  }
  if(gname==="spy"){
    priv.style.display="none";priv.replaceChildren();main.inert=false;
    SpyWeb.render(main,st);
    return;
  }
  const discRenderer=GRENDER[gname];
  if(discRenderer?.discTable && st?.state && (room.status==="playing"||room.status==="ended")){
    priv.style.display="none";priv.replaceChildren();main.inert=false;
    discRenderer(main,st.state);return;
  }
  main.innerHTML="";priv.style.display="none";priv.innerHTML="";
  if(!room)return;
  main.inert=room.status==="ended";
  if(room.status!=="playing"&&room.status!=="ended"){
    if(room.status==="created")renderWaitingTable(main,room,meta);
    else main.textContent="🏁 本局结束，3 秒后自动回到房间";
    return;}
  const s=st.state;
  if(!s){main.textContent="等待状态…";return}
  const fn=GRENDER[gname];
  if(fn)fn(main,s);else main.textContent="暂不支持的游戏渲染";
  if(!gomokuRoom)gCommonBar(main,s);
  if(room.status==="ended"){
    main.querySelectorAll("button,input,select").forEach(e=>e.disabled=true);
    if(gomokuRoom)return;  // The result and reset notice are in the board and its journal.
    const note=document.createElement("div");note.className="gsec";
    note.textContent=gname==="tielu"?"🏁 本局结束，保留结算 30 秒后回到房间":"🏁 本局结束，3 秒后自动回到房间";main.prepend(note);return;}
  const pv=(gname==="tielu"||gname==="gemcity"||gname==="lovelove"||gname==="betrayal"||gname==="drawguess"||gname==="balatro"||gname==="uno"||gname==="matchpairs")?null:state.gpriv;if(pv){
    const bits=[];
    if(pv.hand)bits.push("🂠 你的手牌："+(Array.isArray(pv.hand)
      ?pv.hand.join(" ")
      :Object.keys(pv.hand).map(k=>k+"×"+pv.hand[k]).join(" ")));
    if(pv.hint)bits.push(esc(pv.hint));
    if(pv.stats&&gname==="betrayal"){
      bits.push("💪 力量"+pv.stats.might+"　🏃 速度"+pv.stats.speed
        +"　🧠 理智"+pv.stats.sanity+"　📚 知识"+pv.stats.knowledge);
      bits.push("🎒 道具："+(((pv.items||[]).join("、"))||"无")+"　📍 "+esc(pv.room||"")
        +"("+pv.pos+")　阵营："+(pv.side==="traitor"?"叛徒":"幸存者"));}
    if(pv.card&&gname==="coc"){      // COC：自己的调查员卡（属性+技能）
      const c=pv.card,a=c.attrs||{},sg=c.sig||{};
      bits.push(roleIcon("coc",pv)+" 你："+c.emoji+c.name);
      bits.push("属性："+Object.keys(a).map(k=>k+a[k]).join(" "));
      bits.push("技能："+Object.keys(sg).map(k=>k+sg[k]).join(" "));}
    if(bits.length){priv.innerHTML=bits.join("<br>");priv.style.display=""}}
}
// ---- 合法落点（state.gpriv.legal 由服务器按玩家下发）----
const LEGAL_HINT="inset 0 0 0 3px rgba(46,139,87,.85)";
function gLegal(){
  const pv=state.gpriv;
  return (pv&&Array.isArray(pv.legal))?pv.legal:[];
}
function gLegalTos(fx,fy){
  const out=[];
  for(const m of gLegal()){
    if(m&&Array.isArray(m.from)&&Array.isArray(m.to)
      &&m.from[0]===fx&&m.from[1]===fy)out.push(m.to);
  }
  return out;
}
// ---- 各游戏渲染器（s = game_state.state）----
/*@@DISC_JS@@*/
/*@@CONNECT4_JS@@*/
/*@@GOMOKU_ART@@*/
/*@@CARD_TABLE_JS@@*/
/*@@LIAR_JS@@*/
/*@@SPY_WEB_JS@@*/
/*@@ARCADE_ORCHARD_JS@@*/
/*@@ARCADE_YACHT_JS@@*/
/*@@OTHELLO_JS@@*/
/*@@ARCADE_ATELIER_JS@@*/
/*@@ARCADE_MATH_JS@@*/
/*@@ARCADE_NUMBER_JS@@*/
const MANOR_ATLASES=JSON.parse("@@MANOR_ATLASES@@");
const RAIL_TICKET_COUNT=0;  /* 构建期替换为真实票证数量，占位保持 JS 可解析 */
/*@@DAVINCI_JS@@*/
/*@@RAIL_JS@@*/
/*@@NIMMT_JS@@*/
/*@@KAITUO_JS@@*/
/*@@MANOR_JS@@*/
const GRENDER={
  guess_number(box,s){NumberTable.render(box,s);},
  gomoku_solo: renderGomoku,
  gomoku: renderGomoku,
  connect4: renderConnect4,
  othello: renderOthello,
  rps(box,s){
    const hands=GALLERY.rpsHands, room=state.gst.room, uid=state.uid;
    const submitted=s.submitted||[], players=s.players||[];
    const section=document.createElement("section");
    section.className="rps-table";
    const header=document.createElement("header");
    header.textContent="第 "+(s.round+1)+" 轮 · 已出拳 "+submitted.length+"/"+players.length;
    section.appendChild(header);
    const note=document.createElement("p");
    const pending=()=>state.rpsPending?.snapshot===s&&state.rpsPending.uid===uid&&state.rpsPending.room===room.room_id;
    note.textContent=submitted.includes(uid)||pending()?"已出拳，等待其他玩家":players.includes(uid)?"点一张牌出拳":"观战中";
    section.appendChild(note);
    const cards=document.createElement("div");cards.className="rps-cards";section.appendChild(cards);
    const allowed=()=>state.groom===room.room_id&&state.uid===uid&&state.gst?.state===s
      &&state.gst?.room?.status==="playing"&&s.status==="collecting"&&players.includes(uid)
      &&!submitted.includes(uid)&&!pending();
    hands.forEach(([label,sign,color],choice)=>{
      const card=document.createElement("button");card.type="button";card.className="rps-card";
      card.dataset.choice=String(choice);card.style.setProperty("--hand-color",color);
      const image=document.createElement("span");image.className="rps-face";image.setAttribute("aria-hidden","true");
      image.style.backgroundPosition=(choice*50)+"% center";card.appendChild(image);
      const name=document.createElement("strong");name.textContent=sign+" "+label;card.appendChild(name);
      card.disabled=!allowed();card.onclick=()=>{
        if(card.disabled||!allowed())return;
        const ticket={snapshot:s,uid,room:room.room_id};state.rpsPending=ticket;
        note.textContent="已出拳，等待其他玩家";
        cards.querySelectorAll("button").forEach(button=>button.disabled=true);
        const retry=()=>{
          if(state.rpsPending!==ticket)return;
          state.rpsPending=null;
          if(allowed())renderGamePanel();
        };
        gameAPI("action",{room_id:room.room_id,action:{choice,round:s.round}})
          .then(reply=>{if(!reply?.ok)retry();},retry);
      };cards.appendChild(card);
    });
    const scores=document.createElement("p");scores.innerHTML=scoreHTML(s.scores);section.appendChild(scores);
    if((s.matches||[]).length||(s.byes||[]).length){
      const last=document.createElement("h4");last.textContent="上轮战报 · 第 "+s.round+" 轮";section.appendChild(last);
      const hand=value=>hands[value]?.[0]||"未出拳";
      (s.matches||[]).forEach(match=>{
        const line=document.createElement("div");line.className="glogl";
        line.textContent=gnick(match.a)+" "+hand(match.ca)+" · "+gnick(match.b)+" "+hand(match.cb)
          +(match.winner==null||match.winner===-1?" → 平局":" → "+gnick(match.winner)+" 胜");
        section.appendChild(line);
      });
      if((s.byes||[]).length){
        const line=document.createElement("div");line.textContent=s.byes.map(gnick).join("、")+" 轮空";section.appendChild(line);
      }
    }
    box.appendChild(section);
  },
  onewolf(box,s){
    const me=state.uid, pv=state.gpriv;
    const ph={night:"🌙 夜晚行动",vote:"🗳️ 投票处决",result:"🏁 揭晓"}[s.phase]||s.phase;
    const d=document.createElement("div");d.style.cssText="padding:4px";
    const bits=[];
    if(pv&&pv.name){
      bits.push(roleIcon("onewolf",pv)+" 你的身份："+pv.name+(pv.origin&&pv.origin!==pv.name?"（初始："+pv.origin+"）":""));
      if(pv.role===1)bits.push("🐺 狼队友："+((pv.teammates||[]).map(gnick).join("、")||"仅你一人"));
      if(pv.seer_view)bits.push("🔮 看到 "+gnick(pv.seer_view.uid)+" 是 "+pv.seer_view.name);
      if(pv.seer_center)bits.push("🔮 中心两张："+pv.seer_center.role_a+" / "+pv.seer_center.role_b);
      if(pv.robbed_role)bits.push("🗡️ 换牌后你的身份："+pv.robbed_role);
    }
    d.innerHTML="<div class='gsec'>阶段："+ph+" · "+s.players.length+" 人</div>"
      +(bits.length?"<div style='margin:6px 0'>"+bits.join("<br>")+"</div>":"");
    box.appendChild(d);
    const acting=()=>pv&&!!pv.can_act;
    if(s.phase==="night"&&acting()&&pv.role===2){          // 预言家
      const w=document.createElement("div");w.className="gsec";w.textContent="🔮 预言家：偷看一人或中心两张";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      s.players.forEach(u=>{if(u!==me)bar.appendChild(gBtn("看 "+gnick(u),{op:"peek",look_one:u}))});
      box.appendChild(bar);
      const cb=document.createElement("div");cb.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0;align-items:center";
      cb.appendChild(document.createTextNode("🔮 看中心两张："));
      const SA=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px;border:1px solid var(--line,#ddd)"});
      const SB=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px;border:1px solid var(--line,#ddd)"});
      [0,1,2].forEach(i=>{const o1=document.createElement("option");o1.value=i;o1.textContent=i+1;
        const o2=document.createElement("option");o2.value=i;o2.textContent=i+1;SA.appendChild(o1);SB.appendChild(o2);});
      const cok=document.createElement("button");cok.className="gbtn";cok.textContent="查看";
      cok.onclick=()=>{const a=parseInt(SA.value,10),b=parseInt(SB.value,10);
        if(a===b){gLog("❌ 请选择两张不同的中央牌");return}
        gameAPI("action",{room_id:state.groom,action:{op:"peek",look_center:[a,b]}});};
      cb.append(SA,SB,cok);box.appendChild(cb);}
    if(s.phase==="night"&&acting()&&pv.role===3){          // 强盗
      const w=document.createElement("div");w.className="gsec";w.textContent="🗡️ 强盗：与一位玩家交换身份";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      s.players.forEach(u=>{if(u!==me)bar.appendChild(gBtn("换 "+gnick(u),{op:"swap",rob:u}))});
      box.appendChild(bar);}
    if(s.phase==="vote"&&(s.players||[]).includes(me)&&!(s.voted||[]).includes(me)){
      const w=document.createElement("div");w.className="gsec";
      w.textContent="⚖️ 投票处决（已投 "+(s.voted||[]).length+" 人）";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      s.players.forEach(u=>{if(u!==me)bar.appendChild(gBtn("处决 "+gnick(u),{op:"vote",target:u}))});
      box.appendChild(bar);}
    if(s.dead&&s.dead.length){
      const t=document.createElement("div");t.style.cssText="margin-top:6px;font-weight:700";
      t.textContent="⚖️ 被处决："+s.dead.map(gnick).join("、");box.appendChild(t);}
    if(s.phase==="result"){
      const r=document.createElement("div");r.style.cssText="margin-top:6px";
      r.innerHTML="<div class='gsec'>身份揭晓</div>"+s.players.map(u=>
        esc(gnick(u))+"："+(s.reveal?s.reveal[u]:"?")).join("<br>");box.appendChild(r);
      const w=document.createElement("div");w.style.cssText="margin-top:8px;font-weight:800;font-size:15px";
      w.textContent=s.winner?"🎉 好人获胜！":"🐺 狼人获胜！";box.appendChild(w);}
  },
  werewolf(box,s){
    const me=state.uid, pv=state.gpriv;
    const phm={night_seer:"🔮 预言家验人",night_wolf:"🐺 狼人刀人",night_witch:"🧪 女巫用药",
      shoot:"🏹 猎人开枪",day:"☀️ 白天投票",done:"🏁 已结束"};
    const ph=phm[s.phase]||s.phase;
    const d=document.createElement("div");d.style.cssText="padding:4px";
    const alive=s.alive||[], voted=s.voted||[];
    const bits=[];
    if(pv&&pv.name){
      bits.push(roleIcon("werewolf",pv)+" 你的身份："+pv.name+(pv.role===1&&pv.teammates&&pv.teammates.length
        ?"　🐺队友："+pv.teammates.map(gnick).join("、"):""));
      if(pv.seer_view)bits.push("🔮 查验 "+gnick(pv.seer_view.target)+" 是 "+pv.seer_view.name);
      if(pv.witch_kill)bits.push("🩸 本晚将被刀："+gnick(pv.witch_kill));
      if(pv.saved_by_witch)bits.push("🧪 你被女巫用解药救活了");
    }
    d.innerHTML="<div class='gsec'>第 "+s.night+" 夜 · "+ph+" · 存活 "+alive.length+" 人</div>"
      +(bits.length?"<div style='margin:6px 0'>"+bits.join("<br>")+"</div>":"");
    box.appendChild(d);
    const actneed=()=>pv&&!!pv.can_act;
    const av=alive.filter(u=>u!==me);
    if(actneed()&&s.phase==="night_seer"){            // 预言家
      const w=document.createElement("div");w.className="gsec";w.textContent="🔮 查验一位玩家";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      av.forEach(u=>bar.appendChild(gBtn("验 "+gnick(u),{target:u})));
      box.appendChild(bar);}
    if(actneed()&&s.phase==="night_wolf"){            // 狼人
      const w=document.createElement("div");w.className="gsec";w.textContent="🐺 选择今晚刀杀的玩家";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      av.forEach(u=>bar.appendChild(gBtn("刀 "+gnick(u),{target:u})));
      box.appendChild(bar);}
    if(actneed()&&s.phase==="night_witch"){           // 女巫
      const w=document.createElement("div");w.className="gsec";w.textContent="🧪 是否用解药/毒药";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      bar.appendChild(gBtn("💊 用解药",{op:"save"}));
      av.forEach(u=>bar.appendChild(gBtn("☠️ 毒 "+gnick(u),{op:"poison",target:u})));
      box.appendChild(bar);}
    if(actneed()&&s.phase==="shoot"){                 // 猎人开枪
      const w=document.createElement("div");w.className="gsec";w.textContent="🏹 开枪带走一人";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      av.forEach(u=>bar.appendChild(gBtn("带走 "+gnick(u),{target:u})));
      box.appendChild(bar);}
    if(s.phase==="day"&&alive.includes(me)&&!voted.includes(me)){
      const w=document.createElement("div");w.className="gsec";
      w.textContent="⚖️ 投票放逐（已投 "+voted.length+" 人）";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      av.forEach(u=>bar.appendChild(gBtn("放逐 "+gnick(u),{target:u})));
      bar.appendChild(gBtn("弃票",{op:"pass"}));
      box.appendChild(bar);}
    if(s.lynched){const t=document.createElement("div");t.style.cssText="margin-top:6px;font-weight:700";
      t.textContent="⚖️ 被放逐："+gnick(s.lynched);box.appendChild(t);}
    if(s.done){const t=document.createElement("div");t.style.cssText="margin-top:8px;font-weight:800;font-size:15px";
      t.textContent=s.winner?"🎉 好人获胜！":"🐺 狼人获胜！";box.appendChild(t);}
  },
  avalon(box,s){
    const me=state.uid, member=(s.players||[]).includes(me), pv=member?state.gpriv:null;
    const phm={nominate:"👑 领袖组队",teamvote:"🗳️ 团队投票",quest:"🃏 执行任务",final:"🎯 刺客指认",done:"🏁 已结束"};
    const ph=phm[s.phase]||s.phase;
    const d=document.createElement("div");d.style.cssText="padding:4px";
    const results=(s.results||[]).map(r=>r?"✅":"💥").join("");
    const team=s.team||[], av=(s.players||[]).filter(u=>!team.includes(u));
    const bits=[];
    if(pv&&pv.name){
      bits.push(roleIcon("avalon",pv)+" 你的身份："+esc(pv.name)+(pv.role===1?"（知晓叛军，务必隐藏！）":""));
      if(pv.role===1&&Array.isArray(pv.evil))bits.push("⭐ 梅林所见叛军："+pv.evil.map(u=>esc(gnick(u))).join("、"));
      if((pv.role===2||pv.role===3)&&pv.evil)bits.push("🌑 叛军："+pv.evil.map(u=>esc(gnick(u))).join("、"));
      if(pv.role===2)bits.push("🗡️ 你是刺客：终局指认梅林");
    }
    d.innerHTML="<div class='gsec'>任务 "+s.quest+"/5 · "+ph+" · 需 "+s.need_size+" 人</div>"
      +"<div>结果："+(results||"—")+"</div>"
      +(bits.length?"<div style='margin:6px 0'>"+bits.join("<br>")+"</div>":"")
      +(team.length?"<div>📋 当前团队："+team.map(gnick).join("、")+"</div>":"");
    box.appendChild(d);
    const acting=()=>member&&pv&&!s.done&&(
      (s.phase==="nominate"&&s.leader===me)||
      (s.phase==="teamvote"&&!(s.voted||[]).includes(me))||
      (s.phase==="quest"&&team.includes(me)&&!(s.quest_done||[]).includes(me))||
      (s.phase==="final"&&pv.role===2&&pv.guess_required===true));
    let sent=false;
    const send=action=>{if(sent||!acting()||state.uid!==me||state.gpriv!==pv||!state.gst||state.gst.state!==s||state.gst.room.game!=="avalon"||state.gst.room.status!=="playing")return;
      sent=true;const request=gameAPI("action",{room_id:state.groom,action});
      if(request&&typeof request.then==="function")request.then(result=>{if(result&&result.ok===false)sent=false;},()=>{sent=false;});};
    const avButton=(text,action)=>{const b=gBtn(text,action);b.onclick=()=>send(action);return b;};
    if(acting()&&s.phase==="nominate"){              // 领袖提团队
      const w=document.createElement("div");w.className="gsec";
      w.textContent="选择 "+s.need_size+" 名成员组成任务团队";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      (s.players||[]).forEach(u=>{
        const b=gBtn("选 "+gnick(u),{});b.dataset.u=u;
        b.onclick=()=>{if(!acting())return;sel[b.dataset.u]=!sel[b.dataset.u]; b.textContent=(sel[b.dataset.u]?"✅ ":"选 ")+gnick(u); };
        bar.appendChild(b);});
      const sel={};
      const ok=document.createElement("button");ok.className="gbtn";ok.textContent="确定组队";
      ok.style.cssText="margin:4px 6px 0 auto;display:block";
      ok.onclick=()=>{const t=Object.keys(sel).filter(u=>sel[u]).map(Number);
        if(t.length===s.need_size)send({team:t});
        else showStatus("需选 "+s.need_size+" 人");};
      bar.appendChild(ok);box.appendChild(bar);}
    if(acting()&&s.phase==="teamvote"){               // 赞同/反对
      const w=document.createElement("div");w.className="gsec";
      w.textContent="该团队是否通过？（已投 "+(s.voted||[]).length+" 人）";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;margin:4px 0";
      bar.appendChild(avButton("✅ 通过",{approve:true}));
      bar.appendChild(avButton("❌ 否决",{approve:false}));
      box.appendChild(bar);}
    if(acting()&&s.phase==="quest"){                  // 任务成功/失败
      const w=document.createElement("div");w.className="gsec";w.textContent="秘密执行任务（秘密）";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;margin:4px 0";
      bar.appendChild(avButton("✅ 成功",{success:true}));
      if(pv&&(pv.role===2||pv.role===3))bar.appendChild(avButton("💥 失败",{success:false}));
      box.appendChild(bar);}
    if(member&&pv&&pv.role===2&&pv.guess_required===true&&s.phase==="final"&&!s.done){
      const w=document.createElement("div");w.className="gsec";w.textContent="🎯 谁是梅林？指认一人";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      (s.players||[]).forEach(u=>{if(u!==me)bar.appendChild(avButton("指认 "+gnick(u),{op:"guess",target:u}));});
      box.appendChild(bar);}
    if(s.leader&&s.phase!=="final"){const t=document.createElement("div");t.style.cssText="margin-top:6px;color:var(--dim);font-size:12px";
      t.textContent="👑 当前领袖："+gnick(s.leader);box.appendChild(t);}
    if(s.done){const t2=document.createElement("div");t2.style.cssText="margin-top:8px;font-weight:800;font-size:15px";
      t2.textContent=s.winner?"🎉 好人（梅林阵营）获胜！":"🗡️ 坏人阵营获胜！";box.appendChild(t2);}
  },
  liar(box,s){ LiarTavern.render(box,state.gst); },
  ninja(box,s){
    const me=state.uid, pv=state.gpriv;
    const alive=s.alive||[], hp=s.hp||{};
    const hpv=u=>hp[u]!==undefined?hp[u]:(hp[""+u]!==undefined?hp[""+u]:0);
    const d=document.createElement("div");d.style.cssText="padding:4px";
    d.innerHTML="<div class='gsec'>🥷 忍者之夜 · 第 "+s.round+" 回合 · "+
      (s.phase==="pick"?"暗选行动中":"结算中")+"</div>"
      +"<div>存活："+alive.map(u=>esc(gnick(u))+"("+hpv(u)+"血)").join("　")+"</div>";
    box.appendChild(d);
    if(pv&&pv.hp!==undefined){const t=document.createElement("div");t.className="gsec";
      t.textContent="你的生命："+pv.hp+" / "+((pv.hp>1)?"🟢 状态良好":"🔴 濒危");box.appendChild(t);}
    const meAlive=alive.includes(me), submitted=(s.picked||[]).includes(me);
    if(s.phase==="pick"&&meAlive&&!submitted){
      const w=document.createElement("div");w.className="gsec";w.textContent="选择你的行动（保密）：";box.appendChild(w);
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:4px 0";
      // 攻击：选目标
      const a=document.createElement("button");a.className="gbtn";a.textContent="🗡️ 攻击";
      a.onclick=()=>{ // 展示目标选择
        const tb=document.createElement("div");tb.className="gsec";tb.textContent="选择攻击目标";
        alive.forEach(u=>{if(u!==me){const b=gBtn("攻 "+gnick(u),{op:"move",move:"attack",target:u});
          tb.appendChild(b);}});
        box.appendChild(tb);};
      bar.appendChild(a);
      bar.appendChild(gBtn("🛡️ 防御",{op:"move",move:"guard"}));
      box.appendChild(bar);}
    if(s.phase==="resolve"&&(s.last||[]).length){
      const r=document.createElement("div");r.className="gsec";
      r.innerHTML="<div style='font-weight:700'>⚡ 结算</div>"+(s.last||[]).map(l=>"<div>"+esc(l)+"</div>").join("");
      box.appendChild(r);
      if(!s.done)box.appendChild(gBtn("👉 进入下一回合",{op:"next"}));}
    if(s.done){const t=document.createElement("div");t.style.cssText="margin-top:8px;font-weight:800;font-size:15px";
      t.textContent="🏆 "+esc(gnick(s.winner))+" 是最后存活的忍者！";box.appendChild(t);}
  },
  uno(box,s){/*@@CARDS_UNO@@*/},
  blackjack(box,s){/*@@CARDS_BLACKJACK@@*/},
  calc24(box,s){MathTable.render(box,s);},
  matchpairs(box,s){/*@@CARDS_MATCHPAIRS@@*/},
  betrayal(box,s){ ManorWeb.paint(box,s); },
  drawguess(box,s){AtelierTable.render(box,s);},
  kaituo(box,s){ KaituoTable.paint(box,s); },
  lingdi(box,s){
    box.appendChild(gTitle("lingdi","领地 · 拼贴得分"));
    const FCOL={c:"#c05550",r:"#a8a48f",f:"#7fb069"};
    const FC={c:"城",r:"路",f:"场"};
    const OPP={N:"S",S:"N",E:"W",W:"E"};
    const PAL=["#e0535a","#4a7de0","#37a25f","#e0a13c","#9a6fd0","#26c6b0"];
    const my=state.uid,size=(+s.size)||9,board=s.board||{},players=s.players||[];
    const pcol=u=>{const i=players.indexOf(u);return PAL[(i<0?u:i)%PAL.length]};
    if(state.ldrot==null)state.ldrot=0;
    state.ldrot=((state.ldrot%4)+4)%4;
    if(state.ldmeeple==null)state.ldmeeple=false;
    const rot=state.ldrot;
    const rotE=k=>{let e=Object.assign({},(s.current&&s.current.edges)||{});
      for(let i=0;i<k;i++)e={N:e.W,E:e.N,S:e.E,W:e.S};return e;};
    const cur=s.current?rotE(rot):null;
    const myTurn=s.winner_uid==null&&s.turn_uid===my&&players.includes(my);
    const ldLegal=(r,c,k)=>{
      if(!(r>=0&&r<size&&c>=0&&c<size))return false;
      if(board[r+","+c])return false;
      if(!s.current)return false;
      if(!Object.keys(board).length)return true;
      const e=rotE(k);let near=false;
      for(const d of ["N","E","S","W"]){
        const dr=d==="N"?-1:d==="S"?1:0,dc=d==="W"?-1:d==="E"?1:0;
        const nb=board[(r+dr)+","+(c+dc)];
        if(!nb)continue;near=true;
        if(!nb.edges||nb.edges[OPP[d]]!==e[d])return false;}
      return near;};
    const addAct=(r,c)=>{
      const act={op:"place",r:r,c:c,rot:rot};
      if(state.ldmeeple&&((s.meeples&&s.meeples[my])||0)>0)act.meeple="self";
      gameAPI("action",{room_id:state.groom,action:act});};
    const info=document.createElement("div");
    info.style.cssText="font-size:11px;color:var(--dim);margin-bottom:4px";
    info.innerHTML="回合 → "+(s.turn_uid==null?"—":esc(gnick(s.turn_uid)))
      +"　剩余牌 "+s.deck_left+"　"+scoreHTML(s.score)
      +"<br>你的米宝："+((s.meeples&&s.meeples[my])||0);
    box.appendChild(info);
    // 9x9 固定网格：空格可见，已放板块显示四边地条与米宝
    const CS=34,GAP=2,grid=document.createElement("div");
    grid.className="ldgrid";
    grid.style.cssText="display:grid;grid-template-columns:repeat("+size+","+CS+"px);gap:"
      +GAP+"px;justify-content:center;margin:6px auto";
    const cells=[];
    for(let r=0;r<size;r++)for(let c=0;c<size;c++){
      const t=board[r+","+c],el=document.createElement("div");
      el.dataset.ldr=r;el.dataset.ldc=c;
      el.style.cssText="position:relative;width:"+CS+"px;height:"+CS+"px;box-sizing:border-box;border-radius:3px;border:1px solid "
        +(t?"#b7ad96":"rgba(255,255,255,.10)")+";background:"+(t?"#efe9dc":"#222b22");
      if(t){
        const e=t.edges||{};
        [["N","top:1px;left:9%;width:82%;height:5px"],
         ["E","top:9%;right:1px;width:5px;height:82%"],
         ["S","bottom:1px;left:9%;width:82%;height:5px"],
         ["W","top:9%;left:1px;width:5px;height:82%"]].forEach(pair=>{
          if(!e[pair[0]])return;
          const b=document.createElement("div");
          b.style.cssText="position:absolute;"+pair[1]+";background:"
            +(FCOL[e[pair[0]]]||"#999")+";border-radius:2px";
          el.appendChild(b);});
        if(t.owner!=null){
          const o=document.createElement("div");
          o.style.cssText="position:absolute;left:50%;top:50%;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;border:1px solid #fff;background:"
            +pcol(t.owner);
          el.appendChild(o);}}
      if(myTurn&&!t&&ldLegal(r,c,rot))el.style.cursor="pointer";
      if(myTurn&&!t)el.onclick=()=>{if(ldLegal(r,c,rot))addAct(r,c);};
      grid.appendChild(el);cells.push(el);}
    box.appendChild(grid);
    // 当前板块 3x3 预览 + 旋转/米宝开关 + 拖拽投放
    const ctl=document.createElement("div");
    ctl.style.cssText="display:flex;gap:10px;align-items:center;justify-content:center;margin:2px 0 6px;flex-wrap:wrap";
    const pv=document.createElement("div");
    pv.style.cssText="display:grid;grid-template-columns:repeat(3,18px);grid-template-rows:repeat(3,18px);gap:1px;background:#20301f;padding:2px;border-radius:6px";
    const pvEdge=(e)=>{
      const d=document.createElement("div");
      d.style.cssText="width:18px;height:18px;border-radius:3px;background:"
        +(e?(FCOL[e]||"#999"):"#2c3b2c")+";color:#fff;font-size:9px;display:flex;align-items:center;justify-content:center";
      if(e)d.textContent=FC[e]||"";
      return d;};
    const pvMap=cur?{"0,1":cur.N,"1,0":cur.W,"1,2":cur.E,"2,1":cur.S}:{};
    for(let i=0;i<3;i++)for(let j=0;j<3;j++){
      if(i===1&&j===1){
        const d=document.createElement("div");
        d.style.cssText="width:18px;height:18px;border-radius:3px;background:#efe9dc";
        pv.appendChild(d);}
      else pv.appendChild(pvEdge(pvMap[i+","+j]));}
    const rb=document.createElement("button");rb.className="gbtn";rb.textContent="⟳ 旋转";
    rb.onclick=()=>{state.ldrot=(rot+1)%4;renderGamePanel();};
    const mb=document.createElement("button");mb.className="gbtn";
    mb.textContent="🧑‍🌾 米宝："+(state.ldmeeple?"开":"关");
    if(state.ldmeeple)mb.style.cssText="background:#37a25f;color:#fff;border-color:#37a25f";
    mb.onclick=()=>{state.ldmeeple=!state.ldmeeple;renderGamePanel();};
    ctl.append(pv,rb,mb);box.appendChild(ctl);
    const clearHint=()=>{cells.forEach(el=>{el.style.boxShadow="";});};
    const showHint=()=>{cells.forEach(el=>{
      el.style.boxShadow=ldLegal(+el.dataset.ldr,+el.dataset.ldc,rot)
        ?"inset 0 0 0 2px rgba(80,200,120,.6)":"";});};
    const startDrag=ev=>{
      if(!myTurn||!cur)return;
      ev.preventDefault();
      const g=document.createElement("div");
      g.style.cssText="position:fixed;z-index:9999;pointer-events:none;width:"+CS+"px;height:"+CS+"px;border-radius:3px;border:2px solid rgba(80,200,120,.9);background:rgba(239,233,220,.75)";
      [["top:0;left:10%;width:80%;height:5px",cur.N],["right:0;top:10%;width:5px;height:80%",cur.E],
       ["bottom:0;left:10%;width:80%;height:5px",cur.S],["left:0;top:10%;width:5px;height:80%",cur.W]]
        .forEach(pair=>{if(!pair[1])return;
          const b=document.createElement("div");
          b.style.cssText="position:absolute;"+pair[0]+";background:"+(FCOL[pair[1]]||"#999");
          g.appendChild(b);});
      document.body.appendChild(g);
      const mv=e=>{g.style.left=(e.clientX+10)+"px";g.style.top=(e.clientY+10)+"px";};
      mv(ev);showHint();
      const up=e=>{
        document.removeEventListener("pointermove",mv);
        document.removeEventListener("pointerup",up);
        if(g.parentNode)g.parentNode.removeChild(g);
        let hit=null;
        try{hit=document.elementFromPoint(e.clientX,e.clientY);}catch(_){}
        const ce=hit&&hit.closest?hit.closest("[data-ldr]"):null;
        clearHint();
        if(ce){
          const r=+ce.dataset.ldr,c=+ce.dataset.ldc;
          if(ldLegal(r,c,rot)){addAct(r,c);return;}}
        renderGamePanel();};
      document.addEventListener("pointermove",mv);
      document.addEventListener("pointerup",up);};
    if(myTurn&&cur){pv.style.cursor="grab";pv.addEventListener("pointerdown",startDrag);}
    if(s.turn_uid===state.uid){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center";
      const I=(ph)=>Object.assign(document.createElement("input"),{type:"number",placeholder:ph,
        style:"width:52px;border:1px solid var(--line,#ddd);border-radius:8px;padding:4px"}),
        r=I("行"),c=I("列"),
        b=document.createElement("button");b.className="gbtn go";b.textContent="🏗 放置";
      const mt=Object.assign(document.createElement("input"),{placeholder:"米宝:空/self/行,列",
        style:"width:120px;border:1px solid var(--line,#ddd);border-radius:8px;padding:4px"});
      b.onclick=()=>{const act={op:"place",r:r.value,c:c.value};const mv=(mt.value||"").trim().toLowerCase();
        if(mv==="self"){act.meeple="self"}
        else if(mv){const p=mv.replace(/\s+/g,"").split(",");
          if(p.length!==2||isNaN(parseInt(p[0],10))||isNaN(parseInt(p[1],10))){gLog("❌ 米宝坐标格式应为 行,列 或 self");return}
          act.meeple=p[0]+","+p[1];}
        gameAPI("action",{room_id:state.groom,action:act});};
      [r,c,mt,b].forEach(x=>bar.appendChild(x));bar.appendChild(gBtn("⏭ 跳过",{op:"pass"}));
      box.appendChild(bar);}
  },
  tielu(box,s){ RailTable.paint(box,s); },
  gongfang(box,s){
    box.appendChild(gTitle("gongfang","工坊 · 工人放置"));
    const d=document.createElement("div");
    d.innerHTML="<div style='font-size:11px;color:var(--dim)'>第 "+s.round+"/"+s.rounds+" 轮 · 回合 → "
      +esc(gnick(s.turn_uid))+"　"+scoreHTML(s.score)+"</div>"
      +"<div class='gsec'>你的空闲工人："+(s.workers-(s.placed[state.uid]||0))+"</div>"
      +"<div style='display:grid;grid-template-columns:repeat(4,minmax(60px,1fr));gap:4px'>"
      +(s.spots||[]).map(sp=>{const free=sp.owner==null;
        return "<div style='border:1px solid var(--line,#ddd)"
          +(free?"":";background:var(--line,#eee)")+";border-radius:6px;padding:5px;text-align:center'>"
          +"工位"+sp.id+"<br><b>"+sp.pts+"</b> 分<br>"
          +(free?"<span style='color:var(--dim)'>空闲</span>":esc(gnick(sp.owner)))+"</div>";}).join("")+"</div>";
    box.appendChild(d);
    if(s.turn_uid===state.uid){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center";
      const free=(s.spots||[]).filter(sp=>sp.owner==null);
      bar.appendChild(document.createTextNode("选工位："));
      const S=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px;border:1px solid var(--line,#ddd)"});
      free.forEach(sp=>{const o=document.createElement("option");o.value=sp.id;
        o.textContent="工位"+sp.id+"(+"+sp.pts+")";S.appendChild(o)});
      const b=document.createElement("button");b.className="gbtn go";b.textContent="👷 工作";
      b.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"work",id:S.value}});
      bar.append(S,b);bar.appendChild(gBtn("⏭ 过牌",{op:"pass"}));box.appendChild(bar);}
  },
  chengzhu(box,s){
    box.appendChild(gTitle("chengzhu","我是城主 · 领地扩"));
    const T_CN={fd:"田",fo:"林",mo:"山",wa:"水",gr:"牧"};
    const T_COL={fd:"#e8d48f",fo:"#3ba55d",mo:"#9aa0a6",wa:"#4a7de0",gr:"#a8d695"};
    // E3：地形/皇冠图标描边色（市场行在深浅两种主题下都要可辨识）。
    const T_IC={fd:"#c9a227",fo:"#2f8a48",mo:"#7a8087",wa:"#3a6fcf",gr:"#5faa3a"};
    const tI=(t)=>T_IC[t]?"<span style='color:"+T_IC[t]+"'>"+resIcon(t,13)+"</span>":"";
    const crI=(n)=>n?"<span style='color:#7c4a1f'>"+resIcon("crown",12)+"</span>"+n:"";
    const my=state.uid,players=s.players||[],market=s.market||[];
    const myTurn=s.winner_uid==null&&s.picker_uid===my&&players.includes(my);
    if(state.czrot==null)state.czrot=0;
    state.czrot=state.czrot?1:0;
    if(!myTurn){state.czsel=null;state.czrot=0;}   // 换手/观战后丢弃残留选择
    if(state.czsel!=null&&(state.czsel<0||state.czsel>=market.length))state.czsel=null;
    const rot=state.czrot,sel=(state.czsel==null?null:state.czsel);
    const grd=s.grid[my]||{};
    // JS 镜像引擎放置规则：两半在界内且未占用；首块任放；否则至少一半同地型相邻。
    const czLegal=(uid,dom,r,c,k)=>{
      if(!(dom>=0&&dom<market.length))return false;
      const dm=market[dom];if(!dm)return false;
      const g2=s.grid[uid]||{},dr=k===1?1:0,dc=k===1?0:1;
      const hs=[[r,c],[r+dr,c+dc]];
      for(const h of hs){
        if(!(h[0]>=0&&h[0]<s.size&&h[1]>=0&&h[1]<s.size))return false;
        if(g2[h[0]+","+h[1]])return false;}
      const placed=(s.placed&&s.placed[uid])||0;
      if(!placed)return true;
      const terr=[(dm.A||{}).terr,(dm.B||{}).terr];
      for(let i=0;i<2;i++){
        const q=[[hs[i][0]-1,hs[i][1]],[hs[i][0]+1,hs[i][1]],
                 [hs[i][0],hs[i][1]-1],[hs[i][0],hs[i][1]+1]];
        for(const nb of q){const cell=g2[nb[0]+","+nb[1]];
          if(cell&&cell.terr===terr[i])return true;}}
      return false;};
    const place=(i,r,c,k)=>gameAPI("action",{room_id:state.groom,
      action:{op:"place",dom:i,x:r,y:c,rot:k}});   // x=行(r)、y=列(c)
    const info=document.createElement("div");
    info.style.cssText="font-size:11px;color:var(--dim)";
    info.innerHTML="本轮挑选 → "+esc(gnick(s.picker_uid))
      +"　剩余 "+s.piles+"　"+scoreHTML(s.score);
    box.appendChild(info);
    const gsec=document.createElement("div");
    gsec.className="gsec";gsec.textContent="我的领地（点格或拖入放置）";
    box.appendChild(gsec);
    const grid=document.createElement("div");
    grid.style.cssText="display:grid;grid-template-columns:repeat("+s.size+",minmax(26px,1fr));gap:1px;margin:6px 0";
    const cells=[];
    for(let r=0;r<s.size;r++)for(let c=0;c<s.size;c++){
      const cell=grd[r+","+c],el=document.createElement("div");
      el.dataset.czr=r;el.dataset.czc=c;
      el.style.cssText="height:26px;box-sizing:border-box;border-radius:2px;border:1px solid rgba(0,0,0,.06);background:"
        +(cell?(T_COL[cell.terr]||"#ccc"):"rgba(0,0,0,.04)")
        +";color:#333;font-size:10px;display:flex;align-items:center;justify-content:center";
      if(cell)el.innerHTML=crI(cell.crown);
      if(myTurn)el.onclick=()=>{if(sel!=null&&czLegal(my,sel,r,c,rot))place(sel,r,c,rot);};
      grid.appendChild(el);cells.push(el);}
    box.appendChild(grid);
    const ctl=document.createElement("div");
    ctl.style.cssText="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:2px 0 6px";
    const rb=document.createElement("button");rb.className="gbtn";
    rb.textContent="⟳ 旋转："+(rot?"竖":"横");
    if(myTurn)rb.onclick=()=>{state.czrot=rot?0:1;renderGamePanel();};
    const hint=document.createElement("span");
    hint.style.cssText="font-size:11px;color:var(--dim)";
    hint.textContent=sel==null?"先点/拖市场板块"
      :("已选第 "+sel+" 块（"+(rot?"竖":"横")+"）· 点合法格或拖到领地");
    ctl.append(rb,hint);box.appendChild(ctl);
    const clearHint=()=>{cells.forEach(el=>{el.style.boxShadow="";});};
    const showHint=(i)=>{cells.forEach(el=>{
      el.style.boxShadow=czLegal(my,i,+el.dataset.czr,+el.dataset.czc,rot)
        ?"inset 0 0 0 2px rgba(80,200,120,.6)":"";});};
    const startDrag=(ev,i)=>{
      if(!myTurn||!market[i])return;
      ev.preventDefault();
      state.czsel=i;
      const A=market[i].A||{},B=market[i].B||{};
      const g=document.createElement("div");
      g.style.cssText="position:fixed;z-index:9999;pointer-events:none;display:flex;flex-direction:"
        +(rot?"column":"row")+";gap:2px;opacity:.85";
      [A,B].forEach(h=>{
        const hc=document.createElement("div");
        hc.style.cssText="width:34px;height:34px;border-radius:3px;border:2px solid rgba(80,200,120,.9);background:"
          +(T_COL[h.terr]||"#ccc")+";color:#333;font-size:10px;display:flex;align-items:center;justify-content:center";
        hc.innerHTML=crI(h.crown);g.appendChild(hc);});
      document.body.appendChild(g);
      const mv=e=>{g.style.left=(e.clientX+10)+"px";g.style.top=(e.clientY+10)+"px";};
      mv(ev);showHint(i);
      const up=e=>{
        document.removeEventListener("pointermove",mv);
        document.removeEventListener("pointerup",up);
        if(g.parentNode)g.parentNode.removeChild(g);
        clearHint();
        let hit=null;
        try{hit=document.elementFromPoint(e.clientX,e.clientY);}catch(_){}
        const ce=hit&&hit.closest?hit.closest("[data-czr]"):null;
        if(ce){
          const r=+ce.dataset.czr,c=+ce.dataset.czc;
          if(czLegal(my,i,r,c,rot)){place(i,r,c,rot);return;}}
        renderGamePanel();};
      document.addEventListener("pointermove",mv);
      document.addEventListener("pointerup",up);};
    const mt=document.createElement("div");
    mt.className="gsec";mt.textContent="市场（点选或拖到领地）";
    box.appendChild(mt);
    const mk=document.createElement("div");
    mk.style.cssText="display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 8px";
    market.forEach((m,i)=>{
      const A=m.A||{},B=m.B||{};
      const el=document.createElement("div");
      el.dataset.czm=i;
      el.style.cssText="display:flex;flex-direction:"+(rot?"column":"row")+";gap:2px;padding:3px;border-radius:8px;border:2px solid "
        +(sel===i?"#e8b93c":"var(--line,#ddd)")+";background:"
        +(sel===i?"rgba(232,185,60,.18)":"transparent")
        +";cursor:"+(myTurn?"grab":"default");
      [A,B].forEach(h=>{
        const hc=document.createElement("div");
        hc.style.cssText="width:34px;height:34px;border-radius:3px;background:"
          +(T_COL[h.terr]||"#ccc")+";color:#333;font-size:10px;display:flex;align-items:center;justify-content:center";
        hc.innerHTML=crI(h.crown);el.appendChild(hc);});
      const lb=document.createElement("div");
      lb.style.cssText="font-size:10px;color:var(--dim);text-align:center";
      lb.textContent="["+i+"] "+tI(A.terr)+(T_CN[A.terr]||"")+"+"+tI(B.terr)+(T_CN[B.terr]||"");
      el.appendChild(lb);
      if(myTurn){
        el.onclick=()=>{state.czsel=i;renderGamePanel();};
        el.addEventListener("pointerdown",(ev)=>startDrag(ev,i));}
      mk.appendChild(el);});
    box.appendChild(mk);
    if(s.picker_uid===state.uid){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center";
      const I=(ph)=>Object.assign(document.createElement("input"),{type:"number",placeholder:ph,
        style:"width:50px;border:1px solid var(--line,#ddd);border-radius:8px;padding:4px"});
      const di=I("板号"),x=I("x 0~4"),y=I("y 0~4");
      const S=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px;border:1px solid var(--line,#ddd)"});
      [["0","向右"],["1","向下"]].forEach(k=>{const o=document.createElement("option");o.value=k[0];o.textContent=k[1];S.appendChild(o)});
      const b=document.createElement("button");b.className="gbtn go";b.textContent="🏰 放置";
      b.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"pick",dom:di.value,x:x.value,y:y.value,rot:S.value}});
      bar.append(di,x,y,S,b);box.appendChild(bar);
      box.appendChild(gBtn("⏭ 跳过",{op:"pass"}));}
  },
  gemcity(box,s){CardTableWeb.gemcity(box,s);},
  siji(box,s){
    box.appendChild(gTitle("siji","四季物语 · 引擎构筑"));
    const d=document.createElement("div");
    // E3：四季物语 资源图标描边色（深浅主题通用；水晶取蓝色，金币/胜利点取金色）。
    const SJ_IC={crystal:"#4a9fc4",apple:"#c9962a",vt:"#c9962a"};
    const sjI=(k,sz)=>SJ_IC[k]?"<span style='color:"+SJ_IC[k]+"'>"+resIcon(k,sz||13)+"</span>":"";
    const myHand=(state.gpriv&&state.gpriv.hand)||[];
    const myTurn=s.turn_uid===state.uid&&s.winner_uid==null;
    const chip="display:inline-block;margin:2px 6px 2px 0;padding:3px 8px;border-radius:8px;background:rgba(127,127,127,.12);border:1px solid var(--line,#cbb)";
    const hand=myHand.map((c,i)=>"<span data-sjhand='"+i+"' style='"+chip+(myTurn?";cursor:pointer":"")+"'>["+i+"] "+esc(c.name)+"(需"+c.cost+sjI("crystal",12)+"产"+c.out+")</span>").join("")||"（空）";
    const eng=(s.engine[state.uid]||[]).map((c,i)=>{
      const on=myTurn&&!c.played;
      return "<span "+(on?"data-sjeng='"+i+"' ":"")+"style='"+chip+";border-color:"+(on?"#6fbf7f":"var(--line,#888)")+(c.played?";color:var(--dim)":"")+(on?";cursor:pointer":"")+"'>["+i+"] "+esc(c.name)+(c.played?"（已激活）":"")+"</span>";
    }).join("")||"（空）";
    d.innerHTML="<div style='font-size:11px;color:var(--dim)'>第 "+s.season+"/"+s.seasons+" 季 · 剩"+s.turns_left+" 动 · 回合 → "
      +esc(gnick(s.turn_uid))+"　"+scoreHTML(s.vp)+"</div>"
      +"<div style='font-size:12px'>"+sjI("crystal",15)+" 水晶 "+s.crystal[state.uid]+"　"+sjI("apple",15)+" 金币 "+s.gold[state.uid]
      +"　"+sjI("vt",14)+" 胜利点 "+s.vp[state.uid]+"</div>"
      +"<div class='gsec'>手牌</div><div style='font-size:12px'>"+hand+"</div>"
      +"<div class='gsec'>我的引擎</div><div style='font-size:12px'>"+eng+"</div>";
    box.appendChild(d);
    if(myTurn){
      d.querySelectorAll("[data-sjhand]").forEach(el=>{
        el.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"play",idx:parseInt(el.getAttribute("data-sjhand"),10)}});});
      d.querySelectorAll("[data-sjeng]").forEach(el=>{
        el.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"activate",idx:parseInt(el.getAttribute("data-sjeng"),10)}});});
    }
    if(s.turn_uid===state.uid){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center";
      bar.appendChild(document.createTextNode("出牌 "));
      const S=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px"});
      for(let i=0;i<(s.hand[state.uid]||[]).length;i++){const o=document.createElement("option");o.value=i;o.textContent=(s.hand[state.uid])[i].name;S.appendChild(o)}
      const b=document.createElement("button");b.className="gbtn go";b.textContent="🎴 打出";
      b.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"play",idx:S.value}});
      bar.append(S,b);box.appendChild(bar);
      const bar2=document.createElement("div");bar2.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;align-items:center";
      bar2.appendChild(document.createTextNode("激活 "));
      const S2=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px"});
      for(let i=0;i<(s.engine[state.uid]||[]).length;i++){const o=document.createElement("option");o.value=i;o.textContent=(s.engine[state.uid])[i].name;S2.appendChild(o)}
      const b2=document.createElement("button");b2.className="gbtn";b2.textContent="⚙️ 激活";
      b2.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"activate",idx:S2.value}});
      bar2.append(S2,b2);box.appendChild(bar2);
      const s3=document.createElement("div");s3.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px";
      s3.appendChild(gBtn("👑 3金换1分",{op:"convert"}));box.appendChild(s3);}
  },
  bolan(box,s){
    box.appendChild(gTitle("bolan","波兰大选 · 区域控制"));
    const d=document.createElement("div");
    d.innerHTML="<div style='font-size:11px;color:var(--dim)'>回合 → "+esc(gnick(s.turn_uid))
      +"　影响力："+Object.entries(s.influence).map(([u,v])=>esc(gnick(+u))+"×"+v).join(" ")+"　"+scoreHTML(s.score)+"</div>"
      +"<div class='gsec'>第 "+s.election_round+" 轮选举</div>"
      +Object.entries(s.board).map(([r,counts])=>{
        const rows=Object.entries(counts).filter(e=>e[1]>0).map(([u,v])=>esc(gnick(+u))+"×"+v).join("　");
        return "<div style='font-size:12px;padding:2px 0'>"+(s.regions[r]||("区"+r))+"："
          +(rows||"<span style='color:var(--dim)'>无人</span>")+"</div>";}).join("");
    box.appendChild(d);
    if(s.turn_uid===state.uid){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center";
      bar.appendChild(document.createTextNode("投放选区 "));
      const S=Object.assign(document.createElement("select"),{style:"border-radius:8px;padding:4px"});
      for(let i=0;i<5;i++){const o=document.createElement("option");o.value=i;o.textContent=s.regions[i];S.appendChild(o)}
      const place=document.createElement("button");place.className="gbtn go";place.textContent="🗳 投放";
      place.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"place",r:parseInt(S.value,10)}});
      const dev=document.createElement("button");dev.className="gbtn";dev.textContent="🔥 弃2枚翻倍";
      dev.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"devote",r:parseInt(S.value,10)}});
      bar.append(S,place,dev);box.appendChild(bar);}
  },
  rummikub(box,s){
    box.appendChild(gTitle("rummikub","拉密 · 出牌"));
    const CC={红:"r",黄:"y",蓝:"b",黑:"k"};
    const tile=t=>"<span class='vtile "+(CC[t.c]||"w")+"' title='"+esc(t.c+t.n)+"'>"+t.n+"</span>";
    function rClass(row){
      if(row.length<3)return null;
      const uniqN=new Set(row.map(t=>t.n)),uniqC=new Set(row.map(t=>t.c));
      if(uniqN.size===1){if(row.length>4||uniqC.size!==row.length)return null;return ["group",row[0].n]}
      if(uniqC.size===1){const v=row.map(t=>t.n).sort((a,b)=>a-b);
        for(let i=1;i<v.length;i++)if(v[i]!==v[i-1]+1)return null;
        return ["run",row[0].c,v[0],v.length]}
      return null;
    }
    const d=document.createElement("div");
    d.innerHTML="<div style='font-size:11px;color:var(--dim)'>回合 → "+esc(gnick(s.turn_uid))
      +"　🂡袋剩 "+s.bag+"</div>"
      +"<div class='gsec'>桌面</div>"
      +((s.table||[]).map(function(row,i){
        const k=rClass(row);let hot="";
        if(k&&k[0]==="run")hot=k[1]+k[2]+"-"+(k[2]+k[3]-1);
        if(k&&k[0]==="group")hot="同"+k[1]+"异色";
        return "<div style='font-size:11px;padding:2px 0'>["+(i+1)+"] <span title='"
          +esc(hot)+"'>"+row.map(tile).join(" ")+"</span></div>";}).join("")||"<span style='color:var(--dim)'>（空）</span>");
    box.appendChild(d);
    const p=state.gpriv;
    if(p&&(p.staged||[]).length){
      const sd=document.createElement("div");sd.style.cssText="margin-top:4px;font-size:12px";
      sd.innerHTML="<div class='gsec'>首任暂存 "+(p.staged_pts||0)+"/30（回合结束不足将收回）</div>"
        +p.staged.map(g=>g.map(tile).join(" ")).join("　|　");
      box.appendChild(sd);}
    if(p&&p.hand){
      const w=document.createElement("div");w.style.cssText="margin-top:4px;font-size:12px";
      w.innerHTML="<div class='gsec'>我的手牌</div>"+p.hand.map(tile).join("　")
        +"　<small style='color:var(--dim)'>（id："+p.hand.map(t=>t.id).join(",")+"）</small>";
      box.appendChild(w);}
    if(s.turn_uid!==state.uid)return;
    const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center";
    const I=(ph,w)=>Object.assign(document.createElement("input"),{placeholder:ph,style:"width:"+(w||"160px")+"px;border:1px solid var(--line,#ddd);border-radius:8px;padding:4px"});
    const ids=I("牌id，用空格分隔"),row=I("接续行号(0起)",70);
    const bm=document.createElement("button");bm.className="gbtn go";bm.textContent="🎴 组新组";
    bm.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"meld",tiles:ids.value.trim().split(/\\s+/).map(Number)}});
    const be=document.createElement("button");be.className="gbtn";be.textContent="🔧 接续";
    be.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"extend",row:row.value,tiles:ids.value.trim().split(/\\s+/).map(Number)}});
    bar.append(ids,bm,row,be,gBtn("✅ 结束回合",{op:"done"}));box.appendChild(bar);
  },
  yahtzee(box,s){YachtTable.render(box,s);},
  nimmt(box,s){NimmtTable.render(box,s);},
  davinci(box,s){DaVinciTable.render(box,s);},
  kalah(box,s){
    box.appendChild(gTitle("kalah","非洲播棋 · 多子者胜"));
    const c=s.cells||[],A=s.p0,B=s.p1,st=s.stores||{};
    const chip=n=>n?"<b>"+n+"</b>":"<span style='color:var(--dim)'>·</span>";
    const rid=state.groom;
    const canPlay=(index,owner)=>s.status==="playing"&&s.turn===state.uid
      &&owner===state.uid&&Number(c[index])>0;
    const pit=(index,owner,local)=>{
      const b=document.createElement("button");b.className="gbtn";
      b.style.minWidth="28px";b.style.padding="7px 2px";
      b.textContent=local+"号 · "+c[index];
      b.title=(owner===state.uid?"己方":gnick(owner))+"第"+local+"号洞";
      b.disabled=!canPlay(index,owner);
      b.onclick=()=>{
        const live=state.gst;
        if(b.disabled||!canPlay(index,owner)||state.groom!==rid||!live
          ||live.state!==s||!live.room||live.room.room_id!==rid
          ||live.room.status!=="playing")return;
        gameAPI("action",{room_id:rid,action:{hole:index+1}});
      };
      return b;
    };
    const w=document.createElement("div");w.style.cssText="font-size:12px";
    const top=document.createElement("div");top.style.cssText="display:flex;align-items:stretch";
    const storeB=document.createElement("div");storeB.style.cssText="align-self:center;border:1px solid var(--line,#ddd);border-radius:10px;padding:6px;text-align:center";
    storeB.innerHTML=chip(st[B]||0)+"<div style='font-size:9px;color:var(--dim)'>"+esc(gnick(B))+"</div>";
    top.appendChild(storeB);
    const upper=document.createElement("div");upper.style.cssText="flex:1";
    // Top B runs global13..8 / local6..1; callbacks keep the original index.
    c.slice(8,14).reverse().forEach((n,j)=>upper.appendChild(pit(13-j,B,6-j)));
    top.appendChild(upper);
    w.appendChild(top);
    const bot=document.createElement("div");bot.style.cssText="display:flex;align-items:stretch";
    const holes=document.createElement("div");holes.style.cssText="flex:1";
    c.slice(0,6).forEach((n,i)=>holes.appendChild(pit(i,A,i+1)));
    bot.appendChild(holes);
    const storeA=document.createElement("div");storeA.style.cssText="align-self:center;border:1px solid var(--line,#ddd);border-radius:10px;padding:6px;text-align:center";
    storeA.innerHTML=chip(st[A]||0)+"<div style='font-size:9px'>"+esc(gnick(A))+"</div>";
    bot.appendChild(storeA);
    w.appendChild(bot);
    const hint=document.createElement("div");hint.style.cssText="margin-top:4px;color:var(--dim)";
    hint.textContent=s.status==="ended"?"本局已结束":
      (state.uid!==A&&state.uid!==B?"观战中 · 轮到 "+gnick(s.turn):
       s.turn===state.uid?"选择己方 1～6 号洞播子（轮到你）":"等待 "+gnick(s.turn)+" 播子");
    w.appendChild(hint);
    box.appendChild(w);
  },
  lovelove(box,s){ CardTableWeb.lovelove(box,s); },
  halloween(box,s){OrchardTable.render(box,s);},
  tictactoe(box,s){
    const anime=gameAppearance()==="anime",room=state.gst.room;
    const over=room.status==="ended"||s.winner_uid!=null||s.draw||s.common?.ended;
    const side=s.players.indexOf(over?s.winner_uid:s.turn_uid)+1;
    const symbols=["空位","叉","圈"];
    // The same two silhouettes identify the current player and the placed pieces.
    function piece(v){
      const shape=v===1?'<path d="M24 24 76 76M76 24 24 76"/>':'<circle cx="50" cy="50" r="32"/>';
      let art;
      if(!anime){
        const [edge,body,light]=v===1?["#10534f","#25807a","#60b5a4"]:["#903c30","#cd543c","#ff9b70"];
        art='<g transform="translate(0 3)" stroke="'+edge+'" stroke-width="18">'+shape+'</g>'
          +'<g stroke="'+body+'" stroke-width="16">'+shape+'</g><g transform="translate(-2 -3)" stroke="'+light+'" stroke-width="5">'+shape+'</g>';
      }else if(v===1){
        const wand='<path d="M22 22 79 79" stroke="#ffce78" stroke-width="12"/><path d="M22 22 79 79" stroke="#f4629e" stroke-width="6"/>'
          +'<path fill="#ffea83" stroke="#cb5a72" stroke-width="2" d="M22 3 28 15 41 17 31 27 34 41 22 34 10 41 13 27 3 17 16 15Z"/>'
          +'<circle cx="22" cy="22" r="6" fill="#ff80b8"/><path fill="#fffed3" d="M79 66 84 77 94 81 83 86 79 96 74 85 64 81 74 76Z"/>';
        art=wand+'<g transform="translate(100 0) scale(-1 1)">'+wand+'</g><path fill="#fff4fb" stroke="#ed679a" stroke-width="3" d="M50 35 63 50 50 65 37 50Z"/>';
      }else{
        art='<circle cx="50" cy="54" r="31" stroke="#fff1ba" stroke-width="16"/><circle cx="50" cy="54" r="31" stroke="#63d9e8" stroke-width="11"/>'
          +'<path stroke="#d6ffff" stroke-width="4" d="M22 52Q24 34 43 28M76 65 73 70"/>'
          +'<path fill="#79baf4" stroke="#ffe5a1" stroke-width="3" d="M50 23Q13 -8 28 33L50 25Q87 42 73 6Z"/>'
          +'<path fill="#ffcd58" d="M59 6A14 14 0 1 0 67 24A13 13 0 0 1 59 6Z"/>'
          +'<path fill="#fffed1" d="M78 44 82 54 92 58 82 62 78 72 74 62 64 58 74 54Z"/>';
      }
      return '<svg viewBox="0 0 100 100" aria-hidden="true" fill="none" stroke-linecap="round" stroke-linejoin="round">'+art+'</svg>';
    }
    const table=document.createElement("section");table.className="ttt-table";
    const info=document.createElement("div");info.className="ttt-turn";info.setAttribute("role","status");
    if(side)info.innerHTML=piece(side);
    info.append(over?(side?gnick(s.winner_uid)+" 获胜":"平局"):
      (s.turn_uid===state.uid?"轮到你":"轮到 "+gnick(s.turn_uid))+" · 执"+symbols[side]);
    const grid=document.createElement("div");grid.className="ttt-grid";
    const legal=new Set(gLegal().map(m=>m.y*3+m.x));
    const board=s.board.flat(),wins=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]]
      .filter(line=>s.winner_uid!=null&&line.every(i=>board[i]===side));
    board.forEach((v,i)=>{
      const x=i%3,y=Math.floor(i/3),win=wins.some(line=>line.includes(i));
      const c=document.createElement("button");c.type="button";c.className="ttt-cell"+(win?" won":"");
      c.setAttribute("aria-label","第"+(y+1)+"行第"+(x+1)+"列，"+symbols[v]+(win?"，三连":""));
      if(v)c.innerHTML=piece(v);
      c.disabled=!!(over||v||s.turn_uid!==state.uid||!legal.has(i));
      c.onclick=()=>{
        if(!c.disabled&&state.groom===room.room_id&&state.gst?.state===s&&state.uid===s.turn_uid)
          gameAPI("action",{room_id:room.room_id,action:{x,y}});
      };
      grid.appendChild(c);
    });
    for(const [a,,b] of wins){
      const center=i=>(i%3*2+1)+" "+(Math.floor(i/3)*2+1);
      grid.insertAdjacentHTML("beforeend",'<svg class="ttt-line" aria-hidden="true" viewBox="0 0 6 6"><path d="M'+center(a)+'L'+center(b)+'" stroke="#fff9bc" stroke-linecap="round" stroke-width=".09"/></svg>');
    }
    table.append(info,grid);box.append(table);
  },
  halma(box,s){
    /*@@HALMA_RENDER@@*/
  },
  checkers(box,s){
    /*@@CHECKERS_RENDER@@*/
  },
  blokus(box,s){BoardsBlokus.paint(box,s);},
  ludo(box,s){BoardsLudo.paint(box,s);},
  // ---- W4 重型棋类：通用"选中→目标"落子 ----
  _move_click(box,s,rows,cols,col_bg,getText,onMove){
    const info=document.createElement("div");info.style.cssText="text-align:center;margin-bottom:6px;font-size:13px";
    info.innerHTML=(s.winner_uid!=null?"🏆 "+esc(gnick(s.winner_uid))+" 获胜"
      :"轮到 "+esc(gnick(s.turn_uid))+(s.turn_uid===state.uid?"（你）":""));
    box.appendChild(info);
    const grid=document.createElement("div");
    grid.style.cssText="display:grid;grid-template-columns:repeat("+cols+",34px);gap:1px;justify-content:center;margin:0 auto";
    const sel=state.gsel;
    const tos=sel?new Set(gLegalTos(sel[0],sel[1]).map(t=>t[0]+","+t[1])):null;
    const drop=state.gdrop;
    const drops=drop!=null?new Set(gLegal().filter(m=>m&&m.drop===drop).map(m=>m.x+","+m.y)):null;
    for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
      const code=s.board[y][x];
      const c=document.createElement("div");c.className="gcell";
      c.style.cssText="min-height:34px;display:flex;align-items:center;justify-content:center";
      if(col_bg)c.style.background=col_bg(y,x,code)||"#e6d3b0";
      c.innerHTML=(code!==null&&code!==0&&getText)?getText(code,y,x):"";
      c.style.fontSize="19px";
      if(sel&&sel[0]===x&&sel[1]===y)c.style.outline="2px solid #e33";
      else if((tos&&tos.has(x+","+y))||(drops&&drops.has(x+","+y)))c.style.boxShadow=LEGAL_HINT;
      const clickable=(s.winner_uid==null&&s.turn_uid===state.uid);
      c.onclick=()=>{if(!clickable){showStatus("还没轮到你");return;} onMove(x,y,code);};
      grid.appendChild(c);
    }
    box.appendChild(grid);
  },
  // 走子类通用逻辑：sideOf(code)∈{0,1}；tt.move / tt.drop
  _clickMove(s,sideOf,tt){
    const mySide = (s.players[0]===state.uid)?0:1;
    return function(x,y,code){
      if(state.gdrop!=null){
        gameAPI("action",{room_id:state.groom,action:{op:"drop",t:state.gdrop,x:x,y:y}});
        state.gdrop=null;state.gsel=null;renderGamePanel();return;
      }
      if(!state.gsel && code && sideOf(code)===mySide){
        state.gsel=[x,y];renderGamePanel();return;
      }
      if(state.gsel){
        const [fx,fy]=state.gsel;
        gameAPI("action",{room_id:state.groom,action:{fx:fx,fy:fy,tx:x,ty:y}});
        state.gsel=null;renderGamePanel();return;
      }
      showStatus("先点选己方棋子");
    };
  },
  xiangqi(box,s){
    const name={1:"帅",2:"仕",3:"相",4:"马",5:"车",6:"炮",7:"兵",
                11:"将",12:"士",13:"象",14:"马",15:"车",16:"炮",17:"卒"};
    const color=(code)=>code<=10?"#c22828":"#111";
    const sideOf=(code)=>code<=10?0:1;
    const onMove=GRENDER._clickMove(s,sideOf,null);
    GRENDER._move_click(box,s,10,9,(y,x)=>((y+x)%2?"#f4e8cf":"#e6d3b0"),
      code=>`<span style="color:${color(code)}">${name[code]}</span>`,onMove);
  },
  chess(box,s){
    const sym={1:"♔",2:"♕",3:"♖",4:"♗",5:"♘",6:"♙",11:"♚",12:"♛",13:"♜",14:"♝",15:"♞",16:"♟"};
    const sideOf=(code)=>code<=6?0:1;
    const onMove=GRENDER._clickMove(s,sideOf,null);
    GRENDER._move_click(box,s,8,8,(y,x)=>((y+x)%2?"#eee":"#aaa"),
      code=>sym[code],onMove);
  },
  go(box,s){
    const n=s.size||19;
    const cell=26, pad=8, W=n*cell+pad*2;
    const sc=s.scores||{};
    const sb=sc[1]!=null?sc[1]:(sc["1"]||0), sw=sc[2]!=null?sc[2]:(sc["2"]||0);
    const info=document.createElement("div");info.style.cssText="text-align:center;margin-bottom:4px;font-size:13px";
    info.innerHTML=(s.winner_uid!=null?"🏆 "+esc(gnick(s.winner_uid))+" 胜"
      :(s.over?"终局　":"轮到 "+esc(gnick(s.turn_uid))+(s.turn_uid===state.uid?"（你）":""))
      +`　⚫ ${sb} ⚪ ${sw}`);
    box.appendChild(info);
    const cv=document.createElement("canvas");cv.width=W;cv.height=W;
    cv.style.cssText="display:block;margin:0 auto;background:#d9a45b;border-radius:6px;cursor:pointer";
    box.appendChild(cv);
    const ctx=cv.getContext("2d");
    ctx.strokeStyle="#333";ctx.lineWidth=1;
    ctx.strokeRect(pad-0.5,pad-0.5,(n-1)*cell+1,(n-1)*cell+1);
    for(let i=1;i<n-1;i++){
      ctx.beginPath();ctx.moveTo(pad+i*cell,pad);ctx.lineTo(pad+i*cell,W-pad);ctx.stroke();
      ctx.beginPath();ctx.moveTo(pad,pad+i*cell);ctx.lineTo(W-pad,pad+i*cell);ctx.stroke();
    }
    for(let y=0;y<n;y++)for(let x=0;x<n;x++){
      const v=s.board[y][x];if(!v)continue;
      ctx.beginPath();ctx.arc(pad+x*cell,pad+y*cell,cell*0.42,0,2*Math.PI);
      ctx.fillStyle=v===1?"#111":"#fff";ctx.fill();ctx.stroke();
    }
    if(s.last_move){ctx.beginPath();
      ctx.arc(pad+s.last_move[0]*cell,pad+s.last_move[1]*cell,3,0,2*Math.PI);
      ctx.fillStyle="#e22";ctx.fill();}
    if(!s.over&&s.winner_uid==null)
      cv.onclick=e=>{const r=cv.getBoundingClientRect();
        const x=Math.round((e.clientX-r.left-pad)/cell),y=Math.round((e.clientY-r.top-pad)/cell);
        if(x<0||y<0||x>=n||y>=n)return;
        gameAPI("action",{room_id:state.groom,action:{x:x,y:y}});};
    const bar=document.createElement("div");bar.style.cssText="display:flex;gap:6px;justify-content:center;margin-top:10px";
    if(!s.over&&s.winner_uid==null)bar.appendChild(gBtn("👋 过",()=>gameAPI("action",{room_id:state.groom,action:{pass:true}})));
    box.appendChild(bar);
  },
  go_solo(box,s){ GRENDER.go(box,s); },
  shogi(box,s){
    const sym={1:"玉",2:"飛",3:"角",4:"金",5:"銀",6:"桂",7:"香",8:"歩",9:"龍",10:"馬",
               11:"玉",12:"飛",13:"角",14:"金",15:"銀",16:"桂",17:"香",18:"歩",19:"龍",20:"馬"};
    const color=(code)=>code<=10?"#111":"#c22";
    const sideOf=(code)=>code<=10?0:1;
    const mySide=(s.players[0]===state.uid)?0:1;
    const onMove=(x,y,code)=>{
      if(state.gdrop!=null){
        gameAPI("action",{room_id:state.groom,action:{op:"drop",t:state.gdrop,x:x,y:y}});
        state.gdrop=null;state.gsel=null;renderGamePanel();return;
      }
      if(!state.gsel && code && sideOf(code)===mySide){
        state.gsel=[x,y];renderGamePanel();return;
      }
      if(state.gsel){
        const [fx,fy]=state.gsel;
        gameAPI("action",{room_id:state.groom,action:{fx:fx,fy:fy,tx:x,ty:y}});
        state.gsel=null;renderGamePanel();return;
      }
      showStatus("先点选己方棋子");
    };
    GRENDER._move_click(box,s,9,9,(y,x)=>((y+x)%2?"#f1f1f1":"#ddd"),
      code=>`<span style="color:${color(code)};font-weight:bold">${sym[code]}</span>`,onMove);
    if(s.hand&&s.winner_uid==null){
      const my_hand=s.hand[String(mySide)]||[];
      if(my_hand.length){
        const z=document.createElement("div");z.style.cssText="margin-top:8px;text-align:center";
        z.innerHTML="<b style='font-size:13px'>你的持子：</b> ";
        my_hand.forEach(t=>{
          const b=document.createElement("button");b.className="gbtn"+(state.gdrop===t?" go":"");
          b.textContent=sym[t];
          b.onclick=()=>{state.gdrop=t;state.gsel=null;renderGamePanel();};
          z.appendChild(b);
        });
        box.appendChild(z);
      }
    }
  },
  junqi(box,s){
    const name = {0:"🚩",1:"💣",2:"💥",3:"🔧",4:"排",5:"连",6:"营",7:"团",8:"旅",9:"师",10:"军",11:"司"};
    const rankOf = code=>code>=40?(code-40):(code-10);
    const sideOf = code=>code>=40?1:0;
    const mySide=(s.players[0]===state.uid)?0:1;
    const onMove=(x,y,code)=>{
      if(!state.gsel && code && sideOf(code)===mySide){
        if(rankOf(code)<=1)return;                 // 军旗/地雷不能动
        state.gsel=[x,y];renderGamePanel();return;
      }
      if(state.gsel){
        const [fx,fy]=state.gsel;
        gameAPI("action",{room_id:state.groom,action:{fx:fx,fy:fy,tx:x,ty:y}});
        state.gsel=null;renderGamePanel();return;
      }
      showStatus("先点选己方可移动棋子");
    };
    GRENDER._move_click(box,s,10,5,(y,x)=>y<5?"#e8f0ff":"#ffe8e8",
      code=>name[rankOf(code)],onMove);
  },
  dou(box,s){
    const emoj={1:"🐭",2:"🐱",3:"🐶",4:"🐺",5:"🐆",6:"🐅",7:"🦁",8:"🐘"};
    const sideOf = code=>code>8?1:0;
    const animalOf = code=>code>8?(code-10):code;
    const mySide=(s.players[0]===state.uid)?0:1;
    const onMove=(x,y,code)=>{
      if(!state.gsel && code && sideOf(code)===mySide){
        state.gsel=[x,y];renderGamePanel();return;
      }
      if(state.gsel){
        const [fx,fy]=state.gsel;
        gameAPI("action",{room_id:state.groom,action:{fx:fx,fy:fy,tx:x,ty:y}});
        state.gsel=null;renderGamePanel();return;
      }
      showStatus("先点选己方动物");
    };
    GRENDER._move_click(box,s,s.rows,s.cols,(y,x)=>s.water[y][x]?"#7ec8f7":"#dfb87c",
      code=>emoj[animalOf(code)],onMove);
  },
  coc(box,s){
    // 阶段 1：setup 选卡
    if(s.phase==="setup"){
      const pv=state.gpriv||{};
      const deck=pv.deck||[];
      const picked=s.picked||{};
      const remaining=(s.players||[]).length-Object.keys(picked).length;
      const t=document.createElement("div");t.style.cssText="text-align:center;padding:6px";
      t.innerHTML="<div class='gsec'>🔰 选择调查员 · KP："+esc(gnick(s.kp_uid))
        +"　<span style='color:var(--dim)'>剩余 "+remaining+" 人未选</span></div>";
      box.appendChild(t);
      const grid=document.createElement("div");
      grid.style.cssText="display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:8px 0";
      deck.forEach(c=>{
        const cid=c.id;if(picked[cid])return;   // 已被他人选走，不显示
        const el=document.createElement("div");el.className="gcard";
        el.innerHTML="<div style='height:40px;border-radius:8px;margin:-8px -8px 6px;display:flex;align-items:center;justify-content:center;gap:4px;background:linear-gradient(135deg,#1f5236,#123022);font-size:20px'>"
          +"<span style='color:#bfe3c6'>"+roleIcon("coc",{card:{id:cid}})+"</span>"+c.emoji+"</div>"
          +"<b>"+esc(c.name)+"</b><span style='color:var(--dim);font-size:11px'>"+esc(c.desc||"")+"</span>";
        const b=document.createElement("button");b.className="gbtn go";b.textContent="选这张卡";
        b.onclick=()=>{gameAPI("action",{room_id:state.groom,action:{op:"choose_card",card_id:cid}});renderGamePanel()};
        el.appendChild(b);grid.appendChild(el);});
      if(!deck.length)grid.innerHTML="<div style='color:var(--dim)'>没有可选调查员（可能都已选）</div>";
      box.appendChild(grid);
      if(s.kp_uid===state.uid){
        const bar=document.createElement("div");bar.style.cssText="margin:8px 0;text-align:center";
        const b=document.createElement("button");b.className="gbtn go";b.textContent="🎭 开始调查";
        b.onclick=()=>{gameAPI("action",{room_id:state.groom,action:{op:"begin"}});renderGamePanel()};
        bar.appendChild(b);box.appendChild(bar);}
      if(remaining>0){const w=document.createElement("div");w.style.cssText="color:var(--dim);font-size:12px;text-align:center";
        w.textContent="等待全部玩家选卡后由 KP 开始…";box.appendChild(w);}
      return;
    }
    // 阶段 2：play 自由剧情
    const isKP=s.kp_uid===state.uid;
    const kb=document.createElement("div");
    kb.style.cssText="border-radius:10px;padding:8px 12px;margin-bottom:8px;color:#fff;background:linear-gradient(135deg,#1f5236,#123022)";
    kb.innerHTML="🕰️ KP："+esc(gnick(s.kp_uid))+(isKP?"（你）":"");
    box.appendChild(kb);
    if(s.scene){
      const sc=document.createElement("div");sc.style.cssText="margin:6px 0;padding:8px;border:1px solid var(--line,#eee);border-radius:8px;background:rgba(0,0,0,.03)";
      sc.innerHTML="🗒️ <b>场景</b>："+esc(s.scene);box.appendChild(sc);}
    const logs=document.createElement("div");logs.style.cssText="margin:6px 0;font-size:12px;max-height:140px;overflow:auto";
    logs.innerHTML="<span class='gsec'>剧情/检定记录</span>"+((s.logs||[]).slice(-12).map(l=>"<div class='glogl'>"+esc(l)+"</div>").join("")||"<div style='color:var(--dim)'>暂无记录</div>");
    box.appendChild(logs);
    const bar=document.createElement("div");bar.style.cssText="margin:8px 0;display:flex;flex-wrap:wrap;gap:6px";
    const inp=document.createElement("input");inp.placeholder="输入技能名（如 侦查）";
    inp.style.cssText="flex:1;min-width:130px;border:1px solid var(--line,#ddd);border-radius:8px;padding:5px 8px";
    const go=document.createElement("button");go.className="gbtn go";go.textContent="🎲 检定";
    go.onclick=()=>{const v=inp.value.trim();if(!v){showStatus("请输入技能名");return}
      gameAPI("action",{room_id:state.groom,action:{op:"check",skill:v}});inp.value="";};
    bar.append(inp,go);
    box.appendChild(bar);
    if(isKP){
      const sb=document.createElement("div");sb.style.cssText="margin:6px 0;display:flex;gap:6px";
      const si=document.createElement("input");si.placeholder="输入新场景文案";
      si.style.cssText="flex:1;min-width:140px;border:1px solid var(--line,#ddd);border-radius:8px;padding:5px 8px";
      const sbg=document.createElement("button");sbg.className="gbtn";sbg.textContent="🗒️ 更新场景";
      sbg.onclick=()=>{const v=si.value.trim();if(!v){showStatus("场景不能为空");return}
        gameAPI("action",{room_id:state.groom,action:{op:"set_scene",scene:v}});si.value="";};
      sb.append(si,sbg);box.appendChild(sb);
      const eb=document.createElement("button");eb.className="gbtn";eb.textContent="🏁 结束调查";
      eb.onclick=()=>{gameAPI("action",{room_id:state.groom,action:{op:"end"}});renderGamePanel()};
      box.appendChild(eb);
    }
  },
  balatro(box,s){
    // 小丑牌 Balatro · Web 端主游戏区渲染（暗红绒布牌桌 + 复古街机画风）
    const me=state.uid, num=u=>+u;
    const g=(u,k,d)=>{const x=s[k];if(x==null)return d;return x[u]!=null?x[u]:x[""+u];};
    const n=u=>esc(gnick(num(u)));
    const SU={h:"♥",s:"♠",d:"♦",c:"♣"};
    const RANK={T:"10"};
    const isRed=c=>c.s==="h"||c.s==="d";
    const rk=c=>RANK[c.c]||c.c;
    const jd={pair:["对子王","含对子得分×2"],flush:["同花狂热","同花得分×3"],straight:["顺子推进","顺子得分×3"],sf:["同花顺神","同花顺得分×5"],four:["四条杀神","四条得分×4"],full:["葫芦压阵","葫芦得分×3"],heart:["红心暖手","有♥时 +30"],spade:["黑桃猎手","有♠时 +20"]};
    if(!document.getElementById("bzstyle")){
      const st=document.createElement("style");st.id="bzstyle";
      st.textContent=`.bz{padding:10px;border-radius:14px;background:radial-gradient(120% 90% at 18% 0%,rgba(255,42,157,.16),transparent 50%),radial-gradient(120% 90% at 85% 100%,rgba(24,217,200,.15),transparent 50%),radial-gradient(70% 60% at 50% 45%,rgba(143,91,255,.12),transparent 60%),linear-gradient(160deg,#241448,#150a30,#0a0516);color:#f3e6c8;box-shadow:inset 0 0 90px rgba(0,0,0,.5),0 0 0 1px #18d9c8,0 0 22px rgba(24,217,200,.25),0 0 0 2px rgba(255,42,157,.35),var(--shadow-lg);font-family:system-ui,-apple-system,sans-serif}
.bcc{position:relative;width:50px;height:72px;background:linear-gradient(180deg,#fffdf6,#f2ead6);border-radius:6px;box-shadow:0 2px 5px rgba(0,0,0,.45),inset 0 0 0 1px #e8dcbc;display:inline-block;vertical-align:top;user-select:none;margin:0 1px}
.bcc .bct{position:absolute;top:3px;left:5px;font-size:12px;font-weight:800;line-height:1;text-align:center}
.bcc .bcm{position:absolute;left:0;right:0;top:34%;text-align:center;font-size:26px}
.bcc .bcbr{position:absolute;bottom:3px;right:5px;font-size:12px;font-weight:800;line-height:1;text-align:center;transform:rotate(180deg)}
.bch{cursor:pointer;transition:transform .12s cubic-bezier(.2,1.4,.4,1),box-shadow .12s ease}
.bch:hover{transform:translateY(-8px);box-shadow:0 12px 18px rgba(0,0,0,.5)}
.bch.on{outline:3px solid #ffd977;transform:translateY(-5px)}
.bslot{width:56px;height:80px;border:2px dashed rgba(255,217,119,.55);border-radius:8px;background:rgba(0,0,0,.16);display:inline-block;margin:2px 3px;vertical-align:top;text-align:center;color:#ffd977;font-size:24px;line-height:80px;box-shadow:inset 0 0 12px rgba(255,217,119,.12)}
.bslot.fill{border-style:solid;border-color:#ffd977;background:linear-gradient(180deg,rgba(255,217,119,.18),transparent);line-height:normal;padding-top:3px;box-shadow:inset 0 0 14px rgba(255,217,119,.22)}
.bslot .bcc{width:48px;height:68px;box-shadow:0 0 0 2px #ffd977,0 3px 8px rgba(0,0,0,.5)}
.bjs{width:118px;height:64px;border-radius:9px;background:linear-gradient(150deg,#3d116d,#180a33);border:2px solid #c9a227;color:#ffe9a8;display:inline-flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;box-shadow:0 2px 8px rgba(0,0,0,.5),0 0 16px rgba(143,91,255,.30),0 0 0 1px rgba(255,255,255,.07);padding:3px 4px;text-align:center;transition:transform .15s ease,box-shadow .2s ease,border-color .2s ease}
.bjs:hover{transform:translateY(-2px);border-color:#ffd977;box-shadow:0 0 14px 3px rgba(255,217,119,.6),0 0 0 2px #ffd977,0 6px 14px rgba(0,0,0,.55)}
.bfloat{position:absolute;left:50%;top:24px;transform:translateX(-50%);font-size:22px;font-weight:800;color:#ffd977;text-shadow:0 0 10px rgba(255,217,119,.9),0 2px 0 rgba(0,0,0,.5);pointer-events:none;white-space:nowrap;z-index:9;animation:bfloat .7s cubic-bezier(.17,.84,.44,1) forwards}
@keyframes bfloat{0%{opacity:0;transform:translateX(-50%) translateY(8px) scale(.9)}14%{opacity:1;transform:translateX(-50%) translateY(0) scale(1.06)}100%{opacity:0;transform:translateX(-50%) translateY(-46px) scale(1)}}
.bdat{border:2px solid rgba(255,217,119,.45);border-radius:12px;padding:8px 10px;background:rgba(0,0,0,.28);display:inline-block;text-align:center}
.bgold{color:#ffd977}`;
      document.head.appendChild(st);
    }
    const myTurn=(s.turn!=null)&&num(s.turn)===num(me);
    const pv=state.gpriv||{};
    const myHand=pv.hand||[];
    const selSet={};(pv.sel||[]).forEach(id=>selSet[id]=true);
    const mySelC=(pv.sel||[]).map(id=>myHand.find(c=>c.id===id)).filter(Boolean);
    function makeCard(c,onClick,on){
      const el=document.createElement("div");
      el.className="bcc"+((onClick?" bch":"")+(on?" on":""));
      el.style.color=isRed(c)?"#c92a2a":"#1f1f24";
      el.innerHTML="<span class='bct'>"+rk(c)+"<br>"+SU[c.s]+"</span>"
        +"<span class='bcm'>"+SU[c.s]+"</span>"
        +"<span class='bcbr'>"+rk(c)+SU[c.s]+"</span>";
      if(onClick)el.onclick=onClick;
      return el;
    }
    const root=document.createElement("div");root.className="bz";
    // 顶部：盲注金边条
    const top=document.createElement("div");
    top.style.cssText="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:7px 12px;background:linear-gradient(135deg,#8a6a1c,#55420f);border:1px solid #e3c15c;border-radius:10px;box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 2px 8px rgba(0,0,0,.4)";
    top.innerHTML="<span style='font-weight:800;color:#1c1506;letter-spacing:1px'>BLIND <span style='font-size:16px'>"+s.blind+"</span> <span style='font-size:10px;opacity:.7'>· ROUND</span></span>"
      +"<span class='bgold' style='font-size:12px'>▶ 轮到 "+(s.turn==null?"—":(num(s.turn)===num(me)?"你":n(s.turn)))+"</span>";
    root.appendChild(top);
    // 玩家信息条
    const pb=document.createElement("div");pb.style.cssText="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px";
    (s.players||[]).forEach(u=>{
      const isT=num(u)===num(s.turn), isMe=num(u)===num(me), dead=!(s.alive||[]).includes(num(u));
      const c=document.createElement("div");
      c.style.cssText="flex:1;min-width:118px;padding:6px 8px;border-radius:8px;background:rgba(0,0,0,.3);border:1px solid rgba(255,255,255,.14)"+(isT?";border-color:#ffd977;box-shadow:0 0 0 1px #ffd977":"");
      c.innerHTML="<div style='display:flex;justify-content:space-between;align-items:center'>"
        +"<b style='font-size:12px'>"+n(u)+(isMe?"（你）":"")+"</b>"
        +"<span class='bgold' style='font-size:11px'>"+g(u,"score",0)+" 筹码</span></div>"
        +"<div style='margin-top:3px;font-size:11px'>🩸"+g(u,"hp",0)
        +(g(u,"cleared",false)?" ✨已过":"")
        +(dead?" ☠️":(isT?" ⏳":""))
        +"　🂠"+g(u,"hand_size",0)+"张　◆"+g(u,"sel_size",0)+"</div>";
      pb.appendChild(c);});
    root.appendChild(pb);
    // 出战区（5 槽位），显示自己已选牌
    const area=document.createElement("div");area.style.cssText="margin-top:10px;text-align:center;position:relative";
    area.innerHTML="<div class='bdat'><div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:4px'>PLAY · 出战区 "+(mySelC.length)+"/5</div>"
      +[0,1,2,3,4].map(i=>{
        const c=mySelC[i];
        if(c){const el=document.createElement("span");el.className="bslot fill";el.appendChild(makeCard(c));return el.outerHTML;}
        return "<span class='bslot'>"+(i+1)+"</span>";}).join("")+"</div>";
    root.appendChild(area);
    // 结算加分 → 出战区上飘（CSS animation；balatroLastScore 为前端状态）
    const ms0=g(me,"score",0);
    if(state.balatroLastScore==null)state.balatroLastScore=ms0;
    const dS=ms0-state.balatroLastScore;state.balatroLastScore=ms0;
    if(dS>0){
      const f=document.createElement("div");f.className="bfloat";
      f.textContent="+"+dS;
      area.appendChild(f);
      setTimeout(()=>{try{f.remove();}catch(e){}},760);
    }
    // 手牌（私有），仅在轮到自己时可交互
    if(pv.hand){
      const hw=document.createElement("div");hw.style.cssText="margin-top:10px;text-align:center";
      hw.innerHTML="<div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:4px'>YOUR HAND · 你的手牌</div>";
      const row=document.createElement("div");row.style.cssText="display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-end";
      pv.hand.forEach(c=>{
        const on=!!selSet[c.id];
        const wrap=document.createElement("span");wrap.style.cssText="display:inline-flex;flex-direction:column;align-items:center;margin:0 1px";
        const el=makeCard(c,myTurn?(()=>{gameAPI("action",{room_id:state.groom,action:on?{op:"unselect",cid:c.id}:{op:"select",cid:c.id}})}):null,on);
        wrap.appendChild(el);
        if(myTurn){
          const db=document.createElement("button");db.className="gbtn";
          db.style.cssText="font-size:10px;line-height:1;padding:2px 6px;margin-top:3px";
          db.textContent="🗑 弃牌";
          db.disabled=on;
          db.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"discard",cid:c.id}});
          wrap.appendChild(db);}
        row.appendChild(wrap);});
      hw.appendChild(row);root.appendChild(hw);
    } else {
      const w=document.createElement("div");w.style.cssText="margin-top:10px;text-align:center;color:#d9c6a5;font-size:12px";
      w.textContent="🂠 手牌："+g(me,"hand_size",0)+" 张";root.appendChild(w);}
    // 操作条
    if(myTurn){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:8px;justify-content:center;margin:12px 0 2px;flex-wrap:wrap";
      const play=document.createElement("button");
      play.style.cssText="padding:7px 18px;border:none;border-radius:9px;font-weight:800;font-size:13px;color:#3a2a05;background:linear-gradient(180deg,#ffe9a0,#e6b84f);cursor:pointer;box-shadow:0 2px 8px rgba(230,184,79,.5)";
      play.textContent="🎰 出牌结算";
      play.disabled=(pv.sel||[]).length===0;
      play.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"play"}});
      bar.appendChild(play);
      const tip=document.createElement("span");tip.style.cssText="color:#d9c6a5;font-size:11px;align-self:center";
      tip.textContent="点牌=选入出战区 / 再点=撤回，"+(pv.sel||[]).length+" 张已选中";bar.appendChild(tip);
      root.appendChild(bar);}
    else if(s.turn!=null){
      const w=document.createElement("div");w.style.cssText="margin-top:10px;text-align:center;color:#d9c6a5;font-size:12px";
      w.textContent="⏳ 等待 "+n(s.turn)+" 出牌结算…（其余玩家手牌保密，仅见张数）";root.appendChild(w);}
    // 我的小丑牌
    const jl=s.jokers||{};const myj=jl[""+me]||jl[me]||[];
    if(myj.length){
      const jw=document.createElement("div");jw.style.cssText="margin-top:12px;text-align:center";
      jw.innerHTML="<div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:5px'>🎭 YOUR JOKERS · 小丑特效</div>";
      const jrow=document.createElement("div");jrow.style.cssText="display:flex;flex-wrap:wrap;justify-content:center;gap:6px";
      myj.forEach(id=>{const def=jd[id]||[id,""];
        const j=document.createElement("div");j.className="bjs";
        // 三层：图案层（圆底徽）→ 名字层（金氰字）→ 描述层（小字）
        j.innerHTML="<div style='width:26px;height:26px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#7a44c8,#2a1150);border:1px solid rgba(255,217,119,.6);display:flex;align-items:center;justify-content:center;font-size:15px;line-height:1;flex:none'>🎭</div><b style='font-size:11px;letter-spacing:.5px;line-height:1.15'>"+esc(def[0])+"</b><span style='font-size:8.5px;opacity:.92;line-height:1.15;padding:0 2px'>"+esc(def[1])+"</span>";
        jrow.appendChild(j);});
      jw.appendChild(jrow);root.appendChild(jw);}
    // 胜负
    if(s.done&&s.winner!=null){
      const w=document.createElement("div");w.style.cssText="margin-top:12px;text-align:center;font-weight:800;font-size:16px;color:#ffd977";
      w.textContent="🏆 "+esc(gnick(s.winner))+" 获胜！";root.appendChild(w);}
    box.appendChild(root);
  },
  balatro_solo(box,s){
    // 小丑牌·单人闯关 · Web 端（复用 .bz/.bcc/.bch/.bjs CSS，扩展 金币/卡角标/消耗品/商店）
    const me=state.uid, num=u=>+u;
    const g=(u,k,d)=>{const x=s[k];if(x==null)return d;return x[u]!=null?x[u]:x[""+u];};
    const SU={h:"♥",s:"♠",d:"♦",c:"♣"};
    const RANK={T:"10"};
    const isRed=c=>c.s==="h"||c.s==="d";
    const rk=c=>RANK[c.c]||c.c;
    const jd={pair:["对子王","打出对子时 得分×2"],triple:["三条锋芒","打出三条时 得分×3"],flush:["同花狂热","打出同花时 得分×3"],straight:["顺子推进","打出顺子时 得分×3"],sf:["同花顺神","开出同花顺时 得分×5"],full:["葫芦压阵","开出葫芦时 得分×4"],four:["四条杀神","开出四条时 得分×5"],heart_x:["红心领域","出战含♥时 得分×2"],spade_x:["黑桃锋芒","出战含♠时 得分×2"],diamond_x:["方块棱晶","出战含♦时 得分×2"],club_x:["梅花壁垒","出战含♣时 得分×2"],heart:["红心暖手","有♥时 +30 chips"],spade:["黑桃猎手","有♠时 +20 chips"],pairadd:["对子核心","打出对子时 +30 chips"],flushadd:["同花洪流","打出同花时 +90 chips"],straightadd:["顺子疾风","打出顺子时 +60 chips"],face:["脸牌大王","出战含 J/Q/K 时 得分×3"],xmult:["万乘之灵","所有牌型 得分×1.5"],growth:["枯木逢春","每破一盲注 得分永久×1.1"],discard:["弃牌回收","本盲注每弃一次 +40 chips"],highcard:["白手起家","打出高牌时 +100 chips"],random:["命运骰子","得分随机 ×2~×4"]};
    const JRR={pair:"c",triple:"c",flush:"c",straight:"c",heart_x:"c",spade_x:"c",diamond_x:"c",club_x:"c",heart:"c",spade:"c",pairadd:"c",full:"u",flushadd:"u",straightadd:"u",face:"u",discard:"u",random:"u",sf:"r",four:"r",xmult:"r",growth:"r",highcard:"r"};
    const JRC={c:["白","#c9cfd8","#5a5f6e"],u:["青","#4fc3f7","#1f5a86"],r:["金","#ffd54f","#8a6a1c"]};
    const HCN={sf:"同花顺",four:"四条",full:"葫芦",flush:"同花",straight:"顺子",triple:"三条",two_pair:"两对",pair:"对子",high:"高牌"};
    const ED={foil:["箔","#e6b64c"],holo:["全","#4fc3f7"],poly:["彩","#e06ac8"]};
    const EN={bonus:["宝","#1a5f8a"],mult:["曙","#c98a3d"],face:["节","#8a5fbf"],glass:["琉","#37a25f"],stone:["磐","#5a6a7a"],steel:["钢","#a0a0a0"]};
    const SE={red:["赤","#c0392b"],gold:["金","#e6b64c"],purple:["紫","#8a4fc0"]};
    const CONS={ct_bonus:["宝珠卷","塔罗","enh"],ct_mult:["曙光卷","塔罗","enh"],ct_face:["节庆卷","塔罗","enh"],ct_glass:["琉璃卷","塔罗","enh"],ct_foil:["箔之炼","塔罗","edition"],ct_holo:["全息术","塔罗","edition"],ct_strength:["升阶","塔罗","rank"],cp_pair:["星辉·对子","星球","level"],cp_flush:["星辉·同花","星球","level"],cp_straight:["星辉·顺子","星球","level"],cp_full:["星辉·葫芦","星球","level"],cs_grim:["冥狱","灵体","destroy_joker"],cs_cash:["碎镜","灵体","destroy_cash"],cs_dupe:["双生","灵体","destroy_dupe"]};
    const NEEDS={enh:1,edition:1,rank:1,"destroy_joker":1,"destroy_dupe":1};
    const CCR={塔罗:["#6a4a12","#ffe9b0"],星球:["#165e5a","#a7efe0"],灵体:["#5e1230","#ffc2d1"]};
    if(!document.getElementById("bzstyle")){
      const st=document.createElement("style");st.id="bzstyle";
      st.textContent=`.bz{padding:10px;border-radius:14px;background:radial-gradient(120% 90% at 18% 0%,rgba(255,42,157,.16),transparent 50%),radial-gradient(120% 90% at 85% 100%,rgba(24,217,200,.15),transparent 50%),radial-gradient(70% 60% at 50% 45%,rgba(143,91,255,.12),transparent 60%),linear-gradient(160deg,#241448,#150a30,#0a0516);color:#f3e6c8;box-shadow:inset 0 0 90px rgba(0,0,0,.5),0 0 0 1px #18d9c8,0 0 22px rgba(24,217,200,.25),0 0 0 2px rgba(255,42,157,.35),var(--shadow-lg);font-family:system-ui,-apple-system,sans-serif}
.bcc{position:relative;width:50px;height:72px;background:linear-gradient(180deg,#fffdf6,#f2ead6);border-radius:6px;box-shadow:0 2px 5px rgba(0,0,0,.45),inset 0 0 0 1px #e8dcbc;display:inline-block;vertical-align:top;user-select:none;margin:0 1px}
.bcc .bct{position:absolute;top:3px;left:5px;font-size:12px;font-weight:800;line-height:1;text-align:center}
.bcc .bcm{position:absolute;left:0;right:0;top:34%;text-align:center;font-size:26px}
.bcc .bcbr{position:absolute;bottom:3px;right:5px;font-size:12px;font-weight:800;line-height:1;text-align:center;transform:rotate(180deg)}
.bch{cursor:pointer;transition:transform .12s cubic-bezier(.2,1.4,.4,1),box-shadow .12s ease}
.bch:hover{transform:translateY(-8px);box-shadow:0 12px 18px rgba(0,0,0,.5)}
.bch.on{outline:3px solid #ffd977;transform:translateY(-5px)}
.bslot{width:56px;height:80px;border:2px dashed rgba(255,217,119,.55);border-radius:8px;background:rgba(0,0,0,.16);display:inline-block;margin:2px 3px;vertical-align:top;text-align:center;color:#ffd977;font-size:24px;line-height:80px;box-shadow:inset 0 0 12px rgba(255,217,119,.12)}
.bslot.fill{border-style:solid;border-color:#ffd977;background:linear-gradient(180deg,rgba(255,217,119,.18),transparent);line-height:normal;padding-top:3px;box-shadow:inset 0 0 14px rgba(255,217,119,.22)}
.bslot .bcc{width:48px;height:68px;box-shadow:0 0 0 2px #ffd977,0 3px 8px rgba(0,0,0,.5)}
.bjs{width:118px;height:64px;border-radius:9px;background:linear-gradient(150deg,#3d116d,#180a33);border:2px solid #c9a227;color:#ffe9a8;display:inline-flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;box-shadow:0 2px 8px rgba(0,0,0,.5),0 0 16px rgba(143,91,255,.30),0 0 0 1px rgba(255,255,255,.07);padding:3px 4px;text-align:center;transition:transform .15s ease,box-shadow .2s ease,border-color .2s ease}
.bjs:hover{transform:translateY(-2px);border-color:#ffd977;box-shadow:0 0 14px 3px rgba(255,217,119,.6),0 0 0 2px #ffd977,0 6px 14px rgba(0,0,0,.55)}
.bfloat{position:absolute;left:50%;top:24px;transform:translateX(-50%);font-size:22px;font-weight:800;color:#ffd977;text-shadow:0 0 10px rgba(255,217,119,.9),0 2px 0 rgba(0,0,0,.5);pointer-events:none;white-space:nowrap;z-index:9;animation:bfloat .7s cubic-bezier(.17,.84,.44,1) forwards}
@keyframes bfloat{0%{opacity:0;transform:translateX(-50%) translateY(8px) scale(.9)}14%{opacity:1;transform:translateX(-50%) translateY(0) scale(1.06)}100%{opacity:0;transform:translateX(-50%) translateY(-46px) scale(1)}}
.bdat{border:2px solid rgba(255,217,119,.45);border-radius:12px;padding:8px 10px;background:rgba(0,0,0,.28);display:inline-block;text-align:center}
.bgold{color:#ffd977}
.b-badge{position:absolute;font-size:8px;font-weight:800;line-height:12px;padding:0 2px;border-radius:4px;text-align:center;border:1px solid}
.b-edit{top:2px;right:2px;background:rgba(42,31,14,.9);color:#ffd75e;border-color:#e6b64c}
.b-enh{left:2px;bottom:2px;background:#1a5f8a;color:#fff;border-color:#7fd1ff;width:13px;height:13px;line-height:12px;padding:0}
.b-seal{right:2px;bottom:2px;background:#5e1230;color:#ffc2d1;border-color:#ff6f91}
.bcons{display:inline-block;min-width:64px;padding:4px 6px;border-radius:8px;border:1px solid #e6b64c;color:#ffe9b0;text-align:center;cursor:pointer;user-select:none;margin:0 3px;transition:box-shadow .12s}
.bcons:hover{box-shadow:0 0 10px 2px rgba(255,217,119,.4)}
.bcons.on{outline:2px solid #ffd977;box-shadow:0 0 10px 2px rgba(255,217,119,.6)}
.bshop{border:2px solid #e3c15c;border-radius:14px;margin-top:12px;padding:10px;background:linear-gradient(180deg,rgba(60,15,20,.8),rgba(20,8,24,.85));box-shadow:inset 0 0 40px rgba(0,0,0,.4)}
.bitem{display:flex;align-items:center;justify-content:space-between;border-radius:8px;padding:7px 10px;margin:6px 0;background:rgba(0,0,0,.28);cursor:pointer;border:1px solid rgba(255,255,255,.12);transition:box-shadow .12s}
.bitem:hover{box-shadow:0 0 8px 1px rgba(255,217,119,.35)}
.bitem.sold{opacity:.4;cursor:not-allowed}
.bitem b{font-size:12px}
.bitem .pr{color:#ffd977;font-size:11px;white-space:nowrap}`;
      document.head.appendChild(st);
    }
    const pv=state.gpriv||{};
    const myHand=pv.hand||[];
    const selSet={};(pv.sel||[]).forEach(id=>selSet[id]=true);
    const mySelC=(pv.sel||[]).map(id=>myHand.find(c=>c.id===id)).filter(Boolean);
    function makeCard(c,onClick,on){
      const el=document.createElement("div");
      el.className="bcc"+((onClick?" bch":"")+(on?" on":""));
      el.style.color=isRed(c)?"#c92a2a":"#1f1f24";
      let badges="";
      if(c.edt&&ED[c.edt]){const d=ED[c.edt];badges+="<div class='b-badge b-edit' style='color:"+d[1]+";border-color:"+d[1]+"'>"+d[0]+"</div>";}
      if(c.enh&&EN[c.enh]){const d=EN[c.enh];badges+="<div class='b-badge b-enh' style='color:"+d[1]+";border-color:"+d[1]+"'>"+d[0]+"</div>";}
      if(c.seal&&SE[c.seal]){const d=SE[c.seal];badges+="<div class='b-badge b-seal' style='color:"+d[1]+";border-color:"+d[1]+"'>"+d[0]+"</div>";}
      el.innerHTML="<span class='bct'>"+rk(c)+"<br>"+SU[c.s]+"</span>"
        +"<span class='bcm'>"+SU[c.s]+"</span>"
        +"<span class='bcbr'>"+rk(c)+SU[c.s]+"</span>"
        +badges;
      if(c.edt&&ED[c.edt]){ // 全息/箔饰/多彩 → 卡牌霓虹发光
        const ec=ED[c.edt][1];
        el.style.boxShadow="0 0 10px 1px "+ec+", 0 0 0 2px "+ec+", 0 3px 8px rgba(0,0,0,.5)";
      }
      if(onClick)el.onclick=onClick;
      return el;
    }
    const root=document.createElement("div");root.className="bz";
    const done=!!s.done, winner=s.winner;
    const blind=s.blind||1, tgt=s.blind_target||0, lives=s.lives||0;
    const hu=s.hands_used||0, hm=s.hands_max||4;
    const cur=g(me,"score",0)||0;
    const hearts=("❤").repeat(Math.max(0,lives))+("🖤").repeat(Math.max(0,3-lives));
    // 顶部：盲注金边条（加【桥/层/Ante】＋店铺阶段）
    const top=document.createElement("div");
    top.style.cssText="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:7px 12px;background:linear-gradient(135deg,#8a6a1c,#55420f);border:1px solid #e3c15c;border-radius:10px;box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 2px 8px rgba(0,0,0,.4)";
    const tTitle=done&&winner!=null?"🏆 第 "+blind+" 桥 · 全部通关夺冠！"
      :done?"💀 第 "+blind+" 桥 · 生命归零，本局结束"
      :"第 "+blind+"/"+(s.max_blind||18)+" 桥 · "+esc(s.blind_layer||"")+" · Ante "+(s.blind_ante||1);
    top.innerHTML="<span style='font-weight:800;color:#1c1506;letter-spacing:1px'>第 <span style='font-size:16px'>"+blind+"/"+(s.max_blind||18)+"</span> 桥</span>"
      +"<span class='bgold' style='font-size:12px'>"+tTitle+"</span>";
    root.appendChild(top);
    // 单人信息条：❤命数 / 💰金币 / 出牌手数 / 目标进度（＋店铺标签）
    if(!done){
      const pb=document.createElement("div");
      pb.style.cssText="display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;margin-top:8px;padding:6px 10px;border-radius:8px;background:rgba(0,0,0,.3);border:1px solid rgba(255,255,255,.14)";
      pb.innerHTML="<span style='font-size:12px'>"+hearts+"</span>"
        +"<span style='font-size:12px;color:#ffd977'>💰 "+s.dollars+" 金币</span>"
        +"<span style='font-size:12px;color:#d9c6a5'>🂠 已出 "+hu+"/"+hm+" 手</span>"
        +"<span style='font-size:12px'>🎯 目标 "+tgt+" · 累计 <b class='bgold'>"+cur+"</b></span>"
        +(s.passed?"<span style='font-size:11px;color:#7ee081'>✅已达标</span>":"")
        +(s.shop_phase?"<span style='font-size:11px;color:#ffd977'>🛒 商店中</span>":"");
      root.appendChild(pb);
      // 已升级牌型
      const hl=s.hand_level||{};
      if(Object.keys(hl).length){
        const hw2=document.createElement("div");
        hw2.style.cssText="margin-top:6px;text-align:center;color:#7ee081;font-size:11px";
        hw2.textContent="✨ 已升级牌型  "+Object.keys(hl).map(k=>"「"+(HCN[k]||k)+"」Lv"+hl[k]).join(" · ");
        root.appendChild(hw2);
      }
      // Boss 盲注 → 红色警告条（Boss 名 + debuff）
      if(s.is_boss){
        const bb=document.createElement("div");
        bb.style.cssText="display:flex;align-items:center;justify-content:center;gap:6px;margin-top:6px;padding:5px 10px;border-radius:8px;background:rgba(120,20,20,.55);border:1px solid #ff6b6b;color:#ffb3b3;font-weight:700;font-size:12px;text-shadow:0 1px 0 rgba(0,0,0,.4)";
        bb.innerHTML="⚠ BOSS·"+esc(s.boss_name||"未知Boss")+"　<span style='color:#ffd0d0'>"+esc(s.boss_debuff||"")+"</span>";
        root.appendChild(bb);
      }
      // 商店面板（shop_phase 时弹出）
      if(s.shop_phase&&s.shop){
        const sp=document.createElement("div");sp.className="bshop";
        const sh=s.shop;
        const head=document.createElement("div");
        head.style.cssText="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap";
        head.innerHTML="<b style='font-size:15px;color:#ffd977'>🛒 商　店</b><span style='color:#ffe9b0;font-size:12px'>💰 "+s.dollars+" 金币</span>";
        const rbtn=document.createElement("button");rbtn.className="gbtn";
        rbtn.textContent="刷新 ⟳ "+sh.reroll_cost+" 💰";
        rbtn.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"reroll"}});
        head.appendChild(rbtn);sp.appendChild(head);
        const col=document.createElement("div");
        col.style.cssText="display:flex;gap:10px;flex-wrap:wrap";
        const jc=document.createElement("div");jc.style.cssText="flex:1;min-width:150px";
        jc.innerHTML="<div style='color:#ffd977;font-size:12px;font-weight:800;margin-bottom:2px'>🎭 Joker 商品</div>";
        (sh.jokers||[]).forEach((it,idx)=>{
          const rr=JRC[JRR[it.id]||"c"]||JRC.c;
          const itel=document.createElement("div");itel.className="bitem"+(it.sold?" sold":"");
          itel.style.borderColor=it.sold?"#555":rr[1];
          itel.innerHTML="<b style='color:"+(it.sold?"#888":"#ffe9b0")+"'>"+esc(it._nm||it.id)+"</b>"
            +"<span class='pr'>"+(it.sold?"已购":("💲"+it.price+" 💰"))+"</span>";
          if(!it.sold)itel.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"buy",what:"joker",idx:idx}});
          jc.appendChild(itel);
        });
        col.appendChild(jc);
        const cc2=document.createElement("div");cc2.style.cssText="flex:1;min-width:150px";
        cc2.innerHTML="<div style='color:#ffd977;font-size:12px;font-weight:800;margin-bottom:2px'>🧪 消耗品</div>";
        (sh.cons||[]).forEach((it,idx)=>{
          const cui=CCR[it.cat]||["#3a3a3a","#e0e0e0"];
          const itel=document.createElement("div");itel.className="bitem"+(it.sold?" sold":"");
          itel.style.borderColor=it.sold?"#555":"#e6b64c";
          itel.innerHTML="<b style='color:"+(it.sold?"#888":cui[1])+"'>"+esc(it._nm||it.id)+"</b>"
            +"<span class='pr'>"+(it.sold?"已购":("💲"+it.price+" 💰"))+"</span>";
          if(!it.sold)itel.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"buy",what:"cons",idx:idx}});
          cc2.appendChild(itel);
        });
        col.appendChild(cc2);sp.appendChild(col);
        const cont=document.createElement("button");cont.className="gbtn";
        cont.style.cssText="display:block;margin:10px auto 2px;padding:8px 22px;font-size:13px;font-weight:800;background:linear-gradient(180deg,#b0f0a0,#6fd97e);color:#0c3014;border:none;border-radius:9px;cursor:pointer";
        cont.textContent="继续 ▶ 下一盲注";
        cont.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"next"}});
        sp.appendChild(cont);
        root.appendChild(sp);
      }
    }
    // 出战区（5 槽位）
    const area=document.createElement("div");area.style.cssText="margin-top:10px;text-align:center;position:relative";
    area.innerHTML="<div class='bdat'><div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:4px'>PLAY · 出战区 "+(mySelC.length)+"/5</div>"
      +[0,1,2,3,4].map(i=>{
        const c=mySelC[i];
        if(c){const el=document.createElement("span");el.className="bslot fill";el.appendChild(makeCard(c));return el.outerHTML;}
        return "<span class='bslot'>"+(i+1)+"</span>";}).join("")+"</div>";
    root.appendChild(area);
    // 结算加分上飘
    const ms0=g(me,"score",0);
    if(state.balatroLastScore==null)state.balatroLastScore=ms0;
    const dS=ms0-state.balatroLastScore;state.balatroLastScore=ms0;
    if(dS>0){
      const f=document.createElement("div");f.className="bfloat";
      f.textContent="+"+dS;
      area.appendChild(f);
      setTimeout(()=>{try{f.remove();}catch(e){}},760);
    }
    // 手牌（单人总是可交互；待选消耗品时点牌=应用到目标）
    if(pv.hand){
      const hw=document.createElement("div");hw.style.cssText="margin-top:10px;text-align:center";
      hw.innerHTML="<div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:4px'>YOUR HAND · 你的手牌</div>";
      const row=document.createElement("div");row.style.cssText="display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-end";
      pv.hand.forEach(c=>{
        const on=!!selSet[c.id];
        const wrap=document.createElement("span");wrap.style.cssText="display:inline-flex;flex-direction:column;align-items:center;margin:0 1px";
        const el=makeCard(c,!done?(()=>{
          if(state.bSoloUse){
            const su=state.bSoloUse;state.bSoloUse=null;
            gameAPI("action",{room_id:state.groom,action:{op:"use",slot:su.slot,cid:c.id}});return;
          }
          gameAPI("action",{room_id:state.groom,action:on?{op:"unselect",cid:c.id}:{op:"select",cid:c.id}});
        }):null,on);
        if(state.bSoloUse)el.style.outline="2px dashed #7ee081";
        wrap.appendChild(el);
        if(!done){
          const db=document.createElement("button");db.className="gbtn";
          db.style.cssText="font-size:10px;line-height:1;padding:2px 6px;margin-top:3px";
          db.textContent="🗑 弃牌";
          db.disabled=on;
          db.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"discard",cid:c.id}});
          wrap.appendChild(db);}
        row.appendChild(wrap);});
      hw.appendChild(row);root.appendChild(hw);
      // 消耗品槽（非商店阶段）
      if(!s.shop_phase&&(pv.cons||[]).length){
        const cw=document.createElement("div");cw.style.cssText="margin-top:8px;text-align:center";
        cw.innerHTML="<div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:4px'>🧪 消耗品槽</div>";
        const ccrow=document.createElement("div");ccrow.style.cssText="display:flex;flex-wrap:wrap;justify-content:center;align-items:center";
        (pv.cons||[]).forEach((cid,slot)=>{
          const d=CONS[cid]||[cid,"消耗",""];
          const cui=CCR[d[1]]||["#3a3a3a","#e0e0e0"];
          const el=document.createElement("div");
          const onc=state.bSoloUse&&state.bSoloUse.slot===slot;
          el.className="bcons"+(onc?" on":"");
          el.style.background=cui[0];el.style.color=cui[1];
          el.innerHTML="<div style='font-size:8px;opacity:.85'>"+d[1]+"</div><b style='font-size:11px'>"+d[0]+"</b>";
          el.onclick=()=>{
            if(onc){state.bSoloUse=null;return;}
            if(NEEDS[d[2]]){state.bSoloUse={slot};}
            else{gameAPI("action",{room_id:state.groom,action:{op:"use",slot:slot,cid:null}});}
          };
          ccrow.appendChild(el);
        });
        cw.appendChild(ccrow);root.appendChild(cw);
        if(state.bSoloUse){
          const h=document.createElement("div");
          h.style.cssText="margin-top:4px;text-align:center;color:#7ee081;font-size:11px";
          h.textContent="✨ 已选消耗品 → 点一张手牌使用（再点消耗品取消）";root.appendChild(h);
        }
      }
    } else {
      const w=document.createElement("div");w.style.cssText="margin-top:10px;text-align:center;color:#d9c6a5;font-size:12px";
      w.textContent="🂠 手牌："+g(me,"hand_size",0)+" 张";root.appendChild(w);}
    // 操作条（未结束时总是可操作，含逛店/继续）
    if(!done){
      const bar=document.createElement("div");bar.style.cssText="display:flex;gap:8px;justify-content:center;margin:12px 0 2px;flex-wrap:wrap";
      const play=document.createElement("button");
      play.style.cssText="padding:7px 18px;border:none;border-radius:9px;font-weight:800;font-size:13px;color:#3a2a05;background:linear-gradient(180deg,#ffe9a0,#e6b84f);cursor:pointer;box-shadow:0 2px 8px rgba(230,184,79,.5)";
      play.textContent="🎰 出牌结算";
      play.disabled=(pv.sel||[]).length===0;
      play.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"play"}});
      bar.appendChild(play);
      const shop=document.createElement("button");
      shop.textContent="🛒 逛店";
      shop.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"shop"}});
      bar.appendChild(shop);
      const nx=document.createElement("button");
      nx.textContent="▶ 继续";
      nx.onclick=()=>gameAPI("action",{room_id:state.groom,action:{op:"next"}});
      bar.appendChild(nx);
      const tip=document.createElement("span");tip.style.cssText="color:#d9c6a5;font-size:11px;align-self:center";
      tip.textContent="点牌=选入出战区 / 再点=撤回，"+(pv.sel||[]).length+" 张已选中";bar.appendChild(tip);
      root.appendChild(bar);}
    // 我的小丑牌
    const jl=s.jokers||{};const myj=jl[""+me]||jl[me]||[];
    if(myj.length){
      const jw=document.createElement("div");jw.style.cssText="margin-top:12px;text-align:center";
      jw.innerHTML="<div class='bgold' style='font-size:11px;letter-spacing:2px;margin-bottom:5px'>🎭 YOUR JOKERS · 小丑特效</div>";
      const jrow=document.createElement("div");jrow.style.cssText="display:flex;flex-wrap:wrap;justify-content:center;gap:6px";
      myj.forEach(id=>{const def=jd[id]||[id,""];
        const rr=JRC[JRR[id]||"c"]||JRC.c;
        const j=document.createElement("div");j.className="bjs";
        j.style.borderColor=rr[1];j.style.boxShadow="0 2px 8px rgba(0,0,0,.5), 0 0 0 1px "+rr[2];
        j.innerHTML="<div style='position:relative;font-size:8px;font-weight:800;color:#fff;background:"+rr[2]+";border:1px solid "+rr[1]+";border-radius:6px;padding:0 4px;line-height:12px;margin-bottom:1px'>"+rr[0]+"</div><div style='width:24px;height:24px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#7a44c8,#2a1150);border:1px solid "+rr[1]+";display:flex;align-items:center;justify-content:center;font-size:14px;line-height:1;flex:none'>🎭</div><b style='font-size:11px;letter-spacing:.5px;line-height:1.15'>"+esc(def[0])+"</b><span style='font-size:8px;opacity:.92;line-height:1.12;padding:0 2px'>"+esc(def[1])+"</span>";
        jrow.appendChild(j);});
      jw.appendChild(jrow);root.appendChild(jw);}
    // 胜负
    if(done&&winner!=null){
      const w=document.createElement("div");w.style.cssText="margin-top:12px;text-align:center;font-weight:800;font-size:16px;color:#ffd977";
      w.textContent="🏆 通关全部盲注！";root.appendChild(w);}
    else if(done){
      const w=document.createElement("div");w.style.cssText="margin-top:12px;text-align:center;font-weight:800;font-size:16px;color:#e0a0a0";
      w.textContent="💀 生命归零，本局结束";root.appendChild(w);}
    box.appendChild(root);
  },
};
/*@@UX_GAME_RENDERERS@@*/
</script>
</body>
</html>
"""


class _LoginGuard:
    """web 登录失败限速（P0）：同 IP 连续失败 ≥max_fails 次后指数退避锁定。

    内存态（重启即清），按 hub 挂载（每 Hub 实例独立，测试互不污染）。
    """

    def __init__(self, max_fails: int = 5, base: float = 2.0, cap: float = 900.0):
        self._max = max_fails
        self._base = base
        self._cap = cap
        self._rec = {}                     # ip -> [fails, locked_until]

    def check(self, ip: str) -> float:
        """返回剩余锁定秒数；0 = 放行"""
        rec = self._rec.get(ip)
        if not rec:
            return 0.0
        wait = rec[1] - time.time()
        return max(0.0, wait)

    def fail(self, ip: str) -> float:
        """记一次失败；达到阈值返回本次施加的锁定时长"""
        rec = self._rec.setdefault(ip, [0, 0.0])
        rec[0] += 1
        if rec[0] < self._max:
            return 0.0
        lock = min(self._base * (2 ** min(rec[0] - self._max, 20)), self._cap)
        rec[1] = time.time() + lock
        return lock

    def success(self, ip: str) -> None:
        self._rec.pop(ip, None)

    def _gc(self, limit: int = 4096) -> None:
        """条目过多时清掉已过期记录（防长期运行内存缓慢增长）"""
        if len(self._rec) <= limit:
            return
        now = time.time()
        for k in [k for k, v in self._rec.items() if v[1] < now]:
            self._rec.pop(k, None)


class _Handler(BaseHTTPRequestHandler):
    hub = None                       # 由 web.serve 注入
    protocol_version = "HTTP/1.1"

    def handle(self):
        """Keep idle HTTP/1.1 readers cancellable, including buffered pipelines.

        Windows socket.makefile readers can remain blocked after another
        thread shuts down the socket. Wait before starting the next request;
        the existing parser/body handling and buffering stay unchanged.
        """
        self.close_connection = False
        try:
            while not self.close_connection and self._service_available():
                timeout = self.connection.gettimeout()
                try:
                    self.connection.setblocking(False)
                    try:
                        buffered = bool(self.rfile.peek(1))
                    except (BlockingIOError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                        buffered = False
                finally:
                    self.connection.settimeout(timeout)
                readable = buffered
                if not readable:
                    ready, _, _ = select.select([self.connection], [], [], 0.2)
                    readable = bool(ready)
                if readable and self._service_available():
                    self.handle_one_request()
        except (OSError, ValueError):
            pass
        finally:
            self.close_connection = True

    def _service_available(self):
        stop = getattr(getattr(self, 'server', None), '_hub_stop', None)
        check = getattr(self.hub, '_service_available', None)
        return not (stop is not None and stop.is_set()) and (check is None or check())

    def _reject_stopping(self):
        if self._service_available():
            return False
        self.close_connection = True
        self._json(503, {'ok': False, 'error': '服务器正在停止或存储状态未确认'})
        return True

    def log_message(self, *args):
        pass

    def end_headers(self):                       # Web 安全头统一附加（覆盖全部响应路径）
        for k, v in _SEC_HEADERS:
            self.send_header(k, v)
        super().end_headers()

    def send_error(self, code, message=None, explain=None):   # 兜底统一为 JSON
        try:
            self.send_response(code)
            body = json.dumps({"ok": False, "error": message or "error"},
                              ensure_ascii=False).encode("utf-8")
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:            # 客户端已断开属常态；非 ConnectionError 需可见
            if not isinstance(e, (BrokenPipeError, ConnectionResetError)):
                print(f"[web] 写错误响应失败 code={code}: {e!r}", file=sys.stderr)

    # ---------- 工具 ----------
    def _json(self, code: int, obj: dict, set_cookie: str | None = None) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if set_cookie:
            self.send_header("Set-Cookie", set_cookie)
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self, *, strict=False) -> dict:
        try:
            if strict and (self.headers.get('Transfer-Encoding')
                           or len(self.headers.get_all('Content-Length', [])) > 1):
                self.close_connection = True
                raise credential_mod.CredentialError('invalid_json')
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0 or length > 1 << 20:
                if strict:
                    self.close_connection = True
                    raise credential_mod.CredentialError('invalid_json')
                return {}
            raw = self.rfile.read(length)
            if strict:
                value = credential_mod.strict_json(raw.decode('utf-8') or '{}')
                if len(raw) != length or not isinstance(value, dict):
                    raise credential_mod.CredentialError('invalid_json')
                return value
            return json.loads(raw.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            if strict:
                raise credential_mod.CredentialError('invalid_json') from None
            return {}

    def _read_raw(self, limit: int) -> bytes:
        """读取原始 body（upload 用：base64 图片/文件可达数 MB，_read_json 不适用）。"""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            return b""
        if length <= 0 or length > limit:
            return b""
        return self.rfile.read(length)

    def _query(self) -> dict:
        return {k: v[0] for k, v in urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query).items()}

    def _cookie_token(self) -> str:
        """登录态 Cookie（HttpOnly，P0：token 不走 URL）"""
        raw = self.headers.get("Cookie") or ""
        try:
            return SimpleCookie(raw)[COOKIE_NAME].value
        except (CookieError, KeyError, TypeError, ValueError):
            return ""

    def _tok_any(self, d: dict) -> str:
        """鉴权 token 统一入口：Cookie 优先；body/query token 为旧客户端兼容回退"""
        return self._cookie_token() or str(d.get("token") or "")

    def _is_tls(self) -> bool:
        return isinstance(getattr(self, "connection", None), ssl.SSLSocket)

    def _guard(self) -> _LoginGuard:
        g = getattr(self.hub, "_web_login_guard", None)
        if g is None:
            g = _LoginGuard()
            self.hub._web_login_guard = g
        return g

    def _session(self, body: dict) -> "Session | None":
        return self.hub.session_by_token(self._tok_any(body))

    @staticmethod
    def _credential_status(reason):
        if reason == 'credential_pending':
            return 202
        if reason == 'credential_upgrade_required':
            return 426
        if reason == 'context_required':
            return 428
        if reason in ('context_changed', 'credential_conflict', 'request_parameter_conflict',
                      'credential_already_bound',
                      'claim_required', 'auth_context_changed'):
            return 409
        if reason in ('session_inactive', 'unauthorized'):
            return 401
        if reason in ('service_unavailable', 'credential_store_unavailable',
                      'credential_unknown', 'credential_write_failed', 'credential_store_busy',
                      'credential_capacity', 'credential_authority_unverified',
                      'credential_candidate_invalid', 'login_not_attached'):
            return 503
        if reason in ('invalid_password', 'old_password_invalid', 'credential_not_set',
                      'credential_admin_managed', 'retired', 'reserved_identity'):
            return 403
        return 400

    def _credential_error_response(self, reason, *, text=None, credential=None):
        payload = {'ok': False, 'error': text or str(credential_mod.AuthFailure(reason)),
                   'reason': reason}
        if credential is not None:
            payload['credential'] = credential.payload(server_epoch=self.hub._server_epoch)
        self._json(self._credential_status(reason), payload)

    def _credential_session(self, data):
        """Credential routes never use a body token to override any mt_token Cookie."""
        raw_cookie = self.headers.get('Cookie') or ''
        cookie_present = re.search(r'(?:^|;)\s*' + re.escape(COOKIE_NAME) + r'\s*=', raw_cookie) is not None
        token = self._cookie_token() if cookie_present else data.get('token', '')
        if not isinstance(token, str):
            token = ''
        sess = self.hub.session_by_token(token)
        if sess is None:
            self._credential_error_response('unauthorized')
            return None
        try:
            headers = self.headers.get_all('X-Moyu-Context', [])
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query, keep_blank_values=True)
            values = query.get('moyu_ctx', [])
            if len(headers) > 1 or len(values) > 1:
                raise credential_mod.CredentialError('context_invalid')
            supplied = [credential_mod.WebContext.decode(raw) for raw in headers + values]
            if not supplied:
                raise credential_mod.CredentialError('context_required')
            if any(item != supplied[0] for item in supplied[1:]):
                raise credential_mod.CredentialError('context_invalid')
            context = supplied[0]
            if context != self.hub.web_auth_context(sess):
                raise credential_mod.CredentialError('context_changed')
        except credential_mod.CredentialError as exc:
            self._credential_error_response(exc.reason)
            return None
        return sess, context, token

    def _credential_response(self, payload, *, query=False):
        status, reason = payload.get('status'), payload.get('reason')
        code = (200 if status == 'confirmed' or (query and reason == 'operation_unavailable')
                else 202 if status == 'pending' else self._credential_status(reason))
        response = {'ok': status == 'confirmed', **payload}
        if status != 'confirmed':
            response['error'] = ('凭据操作仍在处理中' if status == 'pending'
                                 else str(credential_mod.AuthFailure(reason)))
        self._json(code, response)

    def _same_origin(self) -> bool:
        """退出 POST 若带 Origin，必须与当前请求 Host/协议同源。"""
        raw = self.headers.get("Origin")
        if raw is None:
            return True                         # 兼容无 Origin 的程序化客户端
        origin = raw.strip()
        if not origin or origin.lower() == "null":
            return False
        try:
            parsed = urllib.parse.urlsplit(origin)
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                return False
            if parsed.username is not None or parsed.password is not None:
                return False
            if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
                return False
            expected_scheme = "https" if self._is_tls() else "http"
            if parsed.scheme != expected_scheme:
                return False
            host = (self.headers.get("Host") or "").strip()
            if not host:
                return False
            request_host = urllib.parse.urlsplit(f"{expected_scheme}://{host}")
            if not request_host.hostname:
                return False
            origin_port = parsed.port or (443 if parsed.scheme == "https" else 80)
            request_port = request_host.port or (443 if expected_scheme == "https" else 80)
            return (parsed.hostname.rstrip(".").lower()
                    == request_host.hostname.rstrip(".").lower()
                    and origin_port == request_port)
        except (TypeError, ValueError):
            return False

    def _clear_login_cookie(self) -> str:
        cookie = (f"{COOKIE_NAME}=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")
        if self._is_tls():
            cookie += "; Secure"
        return cookie

    def _logout(self, body: dict):
        if not self._same_origin():
            self._json(403, {"ok": False, "error": "退出请求来源不合法"})
            return
        sess = self._session(body)
        clear_cookie = self._clear_login_cookie()
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"},
                       set_cookie=clear_cookie)
            return
        self.hub.unregister(sess, "web_logout")
        self._json(200, {"ok": True}, set_cookie=clear_cookie)

    # ---------- 路由 ----------
    def do_GET(self):
        if self._reject_stopping():
            return
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            data = _SERVED_PAGE()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")   # R41G：页面随服务器更新，禁浏览器陈旧缓存
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif path.startswith("/game-art/"):
            from boardgames.gallery import read_resource
            try:
                data, mime = read_resource(path[len("/game-art/"):])
            except (OSError, ValueError):
                self._json(404, {"ok": False, "error": "not found"})
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=3600")
            self.end_headers()
            self.wfile.write(data)
        elif path == "/api/events":
            self._events(self._tok_any(self._query()))
        elif path == "/api/whoami":
            self._whoami()                   # R47-A2：Cookie 会话恢复
        elif path == "/api/meta":
            self._meta()                     # R48：登录页探测站点口令开关
        elif path == "/api/credential_result":
            self._credential_get()
        elif path == "/api/game_list":
            self._game_list()                # R49：大厅初始快照（游戏元数据+房间）
        elif path == "/api/fish_board":
            self._fish_board(self._query())  # R70H：摸鱼排行榜只读快照
        elif path == "/api/history":
            self._history(self._query())
        elif path == "/api/export":
            self._export(self._query())                 # R63：会话导出（下载 .txt）
        elif path == "/api/group_detail":
            self._group_detail(self._query())
        elif path == "/api/convos":
            self._convos(self._query())
        elif path == "/api/resource_result":
            self._resource_result(self._query())
        elif path == "/api/file":
            self._file(self._query())
        elif path == "/api/room":
            self._room_api(self._query())               # R72：语音房只读名册
        elif path == "/api/vmemo":
            self._vmemo_api(self._query())              # R72：视频留言首帧/原始
        elif path == "/api/avatar":
            self._avatar_get(self._query())          # R52：网页端头像直出
            return
        elif path == "/api/group_avatar":
            self._group_avatar_get(self._query())    # R9H：网页端群头像直出
            return
        elif path == "/api/moments":
            self._moments()                          # 朋友圈：全量时间轴
        elif path == "/api/mcover":
            self._mcover_get(self._query())          # 朋友圈：我的封面元数据
            return
        elif path == "/api/mcovimg":
            self._mcovimg(self._query())             # 朋友圈：封面图片直出
            return
        elif path == "/api/packcover":
            self._pack_cover_img(self._query())      # R65：自定义贴纸包封面直出
            return
        else:
            m = re.fullmatch(r"/api/moment_img/([A-Za-z0-9_\.-]+)", path)
            if m:                                    # 朋友圈动态图片直出
                self._moment_img(m.group(1))
                return
            m2 = re.fullmatch(r"/api/sticker/([A-Za-z0-9_]{1,24})", path)
            if m2:                                   # R30C：自定义贴纸图片直出
                self._sticker_image(m2.group(1))
                return
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if self._reject_stopping():
            return
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/upload":
            self._upload()
            return
        try:
            body = self._read_json(strict=path in ('/api/login', '/api/passwd'))
        except credential_mod.CredentialError as exc:
            self._credential_error_response(exc.reason)
            return
        if path == "/api/login":
            self._login(body)
        elif path == "/api/logout":
            self._logout(body)
        elif path == "/api/block":
            self._block(body)                # R50：网页端屏蔽/解除
        elif path == "/api/nudge":
            self._nudge(body)                # R67：网页端拍一拍
        elif path == "/api/shake":
            self._shake(body)                # R68：网页端窗口抖动
        elif path == "/api/passwd":
            self._passwd(body)               # R47-B：昵称密码管理
        elif path == "/api/send":
            self._send(body)
        elif path == "/api/poll":
            self._poll(body)
        elif path == "/api/reaction":
            self._reaction(body)
        elif path == "/api/draft":
            self._draft(body)               # R29B：草稿同步
        elif path == "/api/group":
            self._group(body)
        elif path == "/api/read":
            self._read(body)
        elif path == "/api/read_detail":
            self._read_detail(body)         # R33③：已读详情
        elif path == "/api/readers":
            self._msg_readers(body)         # C9②：群@已读 by N 逐人统计
        elif path == "/api/thread":
            self._thread(body)              # R34：话题回复拉取
        elif path == "/api/sched":
            self._sched(body)               # R51：网页端定时消息
        elif path == "/api/del":
            self._del(body)                 # R51：网页端撤回（scope=self/both）
        elif path == "/api/edit":
            self._edit(body)                # R55-3：网页端编辑消息
        elif path == "/api/avatar":
            self._avatar_post(body)          # R52：网页端头像上传/删除
        elif path == "/api/profile":
            self._profile(body)              # R52：网页端个性签名
        elif path == "/api/admin":
            self._admin(body)                # R53：网页端管理员（踢人/清空）
        elif path == "/api/invis":
            self._invis(body)                # R56：网页端隐身上线开关（GET 查 / POST 设）
        elif path == "/api/status":
            self._status(body)               # R68：网页端在线状态（GET 查 / POST 设）
        elif path == "/api/remark":
            self._remark(body)               # R69C9：好友备注名（GET 列 / POST 设）
        elif path == "/api/game":
            self._game(body)                # R49：网页端桌游操作（REST→GAME 帧）
        elif path == "/api/moment":
            self._moment_post(body)          # 朋友圈：发布图文动态
        elif path == "/api/moment_like":
            self._moment_like_post(body)     # 朋友圈：点赞/取消
        elif path == "/api/moment_comment":
            self._moment_comment_post(body)  # 朋友圈：评论
        elif path == "/api/moment_del":
            self._moment_del_post(body)      # 朋友圈：删除自己的动态
        elif path == "/api/mcover":
            self._mcover_post(body)          # 朋友圈：设置封面（预设/上传）
        elif path == "/api/mcover_del":
            self._mcover_del_post(body)      # 朋友圈：恢复默认封面
        elif path == "/api/shop":
            self._shop_post(body)            # R65：贴纸商店（拉目录/订阅）
        elif path == "/api/pack":
            self._pack_post(body)            # R65：自定义贴纸包管理（改名/删包/封面/排序）
        else:
            self._json(404, {"ok": False, "error": "not found"})

    # ---------- 接口 ----------
    def _login(self, body: dict):
        ip = self.client_address[0]
        guard = self._guard()
        guard._gc()
        wait = guard.check(ip)
        if wait > 0:                        # P0：锁定期内直接拒绝，不给爆破口令的机会
            self.hub.audit.log(type="web_login_limited", ip=ip,
                               retry_after=round(wait, 1))
            self._json(429, {"ok": False,
                             "error": f"登录尝试过于频繁，请 {int(wait) + 1} 秒后再试"})
            return
        if not self._same_origin():
            self._json(403, {"ok": False, "reason": "forbidden", "error": "请求来源不允许"})
            return
        try:
            intent = credential_mod.LoginIntent.parse(body)
            site_password = body.get('password', '')
            if not isinstance(site_password, str):
                raise credential_mod.CredentialError('invalid_password_fields')
            if self.hub._web_password and not hmac.compare_digest(
                    site_password.encode('utf-8'), str(self.hub._web_password).encode('utf-8')):
                guard.fail(ip)
                self.hub.audit.log(type='web_login_failed', ip=ip, reason='password')
                self._json(403, {'ok': False, 'reason': 'site_password_invalid', 'error': '口令错误'})
                return
            if intent.version == 1:
                if not self.hub._web_password and site_password:
                    raise credential_mod.CredentialError('unexpected_site_password')
                nick_pwd = body.get('nick_pwd', '')
            else:
                nick_pwd = body.get('nick_pwd', '') if self.hub._web_password else site_password
            if not isinstance(nick_pwd, str):
                raise credential_mod.CredentialError('invalid_password_fields')
        except (credential_mod.CredentialError, UnicodeError) as exc:
            self._credential_error_response(getattr(exc, 'reason', 'invalid_password_fields'))
            return
        sess, token = self.hub.login_web(body.get('nick', ''), self.client_address[0],
                                         nick_pwd, auth_header=body)
        if not sess:
            guard.fail(ip)
            self.hub.audit.log(type='web_login_failed', ip=ip, reason='nick')
            self._credential_error_response(getattr(token, 'reason', 'invalid_password'),
                                            text=str(token), credential=getattr(token, 'credential', None))
            return
        try:
            metadata = self.hub.auth_capabilities()
        except credential_mod.CredentialError as exc:
            self.hub.unregister(sess, 'login_metadata_failed')
            credential = (None if getattr(sess, '_claim_replay', False)
                          else getattr(sess, '_login_credential', None))
            if credential is not None:
                credential = replace(credential, login_status='not_attached')
            self._credential_error_response(exc.reason,
                                            credential=credential)
            return
        guard.success(ip)
        cookie = (f"{COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Strict"
                  + ("; Secure" if self._is_tls() else ""))
        self._json(200, {"ok": True, "uid": sess.uid, "nick": sess.nick,
                         "auth": metadata, "session_binding_id": sess.session_binding_id,
                         **({"credential": sess._login_credential.payload(server_epoch=self.hub._server_epoch)}
                            if getattr(sess, '_login_credential', None) is not None else {}),
                         "is_admin": sess.is_admin,             # R53：管理员标识
                         "token": token, "roster": self.hub._roster(),
                         "known": self.hub._known_list(sess.uid),   # R63：已知用户（含离线 last_online）
                         "groups": self.hub._group_list(sess.uid),   # R54：按查看者过滤
                         "bots": [{"uid": b.uid, "nick": b.nick, "desc": b.desc}
                                  for b in _bots.BOTS],     # R46：网页端机器人入口
                         "convos": self.hub._convo_list(sess.uid),
                         "stickers": self.hub.stickers,
                         "custom_stickers": self.hub._custom_list(),  # R30C
                         "sticker_pack_meta": self.hub._pack_meta_payload(),  # R65：包封面元数据
                         "sticker_subs": self.hub._sticker_subs_for(sess.uid),  # R65：贴纸订阅
                         "history": self.hub.bus.history("all"),
                         "drafts": self.hub._drafts_for(sess.uid),
                         "blocked": sorted(self.hub._blocked(sess.uid)),  # R50
                         "scheds": self.hub._sched_payload(sess.uid)},    # R51：待发定时消息
                   set_cookie=cookie)

    def _meta(self):
        """R48：登录页探测——站点口令是否启用，决定表单拆双密码框（无需鉴权）。"""
        try:
            metadata = self.hub.auth_capabilities()
        except credential_mod.CredentialError as exc:
            self._credential_error_response(exc.reason)
            return
        self._json(200, {"ok": True, "site_pwd": bool(self.hub._web_password), "auth": metadata})

    def _game_list(self):
        """R49：大厅初始快照——游戏元数据 + 房间列表（与 TCP game_list 帧同构）。"""
        sess = self._session({})
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        payload = self.hub._game_list_payload()
        payload["ok"] = True
        self._json(200, payload)

    def _fish_board(self, d: dict):
        """R70H：摸鱼排行榜只读快照（与 TCP fish_board 帧同构；网页端不上报积分）。"""
        sess = self._session(d)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        game = str(d.get("game") or "").strip()
        enabled = bool(self.hub.cfg.fish_board_enabled)
        if not game or not enabled:          # 开关关闭 / 未指定游戏：回空榜，不泄露数据
            self._json(200, {"ok": True, "game": game, "entries": [],
                             "enabled": enabled})
            return
        payload = self.hub._fish_board_payload(game)
        payload["ok"] = True
        payload["enabled"] = True
        self._json(200, payload)

    def _game(self, body: dict):
        """R49：网页端桌游——REST 映射 GAME_* 帧（结果经 SSE 异步回推）。

        body: {op: create|join|spectate|leave|start|action,
               room_id?, game?, action?}"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        op = str(body.get("op") or "")
        mapping = {
            "create": (MsgType.GAME_CREATE, "game"),
            "join": (MsgType.GAME_JOIN, "room_id"),
            "spectate": (MsgType.GAME_SPECTATE, "room_id"),
            "leave": (MsgType.GAME_LEAVE, "room_id"),
            "start": (MsgType.GAME_START, "room_id"),
            "action": (MsgType.GAME_ACTION, "room_id"),
            "sync": (MsgType.GAME_SYNC, "room_id"),
        }
        if op not in mapping:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        t, key = mapping[op]
        header = {"t": t.value}
        if key == "game":
            header["game"] = str(body.get("game") or "")[:24]
            opts = body.get("options")
            if isinstance(opts, dict):
                header["options"] = opts
        if key == "room_id":
            header["room_id"] = str(body.get("room_id") or "")[:16]
        if op == "action":
            action = body.get("action")
            if not isinstance(action, dict):
                self._json(400, {"ok": False, "error": "动作格式错误"})
                return
            header["action"] = action
        matchpairs = None
        spy_request = op == "action" and "spy_context" in header["action"]
        accepted = False
        if spy_request:
            with self.hub.rooms.lock:
                room = self.hub.rooms.room_for(header["room_id"])
                spy_room = room is not None and room.game_name == "spy"
            if not spy_room:
                self._json(409, {"ok": False, "refresh": True, "error": "牌桌已变化，请重新选择"})
                return
        if op == "action" and "index" in header["action"]:
            with self.hub.rooms.lock:
                room = self.hub.rooms.room_for(header["room_id"])
                if room is not None and room.game_name == "matchpairs" and sess.uid in room.players:
                    matchpairs = room.gs
            action = header["action"]
            if matchpairs is not None and (action.get("round_key") != matchpairs.round_key
                                           or action.get("seq") != matchpairs.seq):
                self._json(409, {"ok": False, "refresh": True, "error": "牌面已变化，请重新选择"})
                return
        if matchpairs is not None or spy_request:
            def acknowledge():
                nonlocal accepted
                accepted = True

            header["_on_game_action_accepted"] = acknowledge
        self.hub.dispatch(sess, header)
        if matchpairs is not None and not accepted:
            self._json(409, {"ok": False, "refresh": True, "error": "抽牌未完成，请重新选择"})
            return
        if spy_request and not accepted:
            self._json(409, {"ok": False, "refresh": True, "error": "这一轮已变化或行动无效，请重试"})
            return
        self._json(200, {"ok": True})

    def _whoami(self):
        """R47-A2：Cookie 会话恢复——页面加载探活，命中返回登录同款数据包。"""
        tok = self._tok_any(self._query())
        sess = self.hub.session_by_token(tok)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        try:
            metadata = self.hub.auth_capabilities()
        except credential_mod.CredentialError as exc:
            self._credential_error_response(exc.reason)
            return
        sess.touch()
        self._json(200, {"ok": True, "uid": sess.uid, "nick": sess.nick,
                         "auth": metadata, "session_binding_id": sess.session_binding_id,
                         "is_admin": sess.is_admin,             # R53：管理员标识
                         "token": tok, "roster": self.hub._roster(),
                         "known": self.hub._known_list(sess.uid),   # R63：已知用户（含离线 last_online）
                         "groups": self.hub._group_list(sess.uid),   # R54：按查看者过滤
                         "bots": [{"uid": b.uid, "nick": b.nick, "desc": b.desc}
                                  for b in _bots.BOTS],
                         "convos": self.hub._convo_list(sess.uid),
                         "stickers": self.hub.stickers,
                         "custom_stickers": self.hub._custom_list(),
                         "sticker_pack_meta": self.hub._pack_meta_payload(),   # R65：包封面元数据
                         "sticker_subs": self.hub._sticker_subs_for(sess.uid),  # R65：贴纸订阅
                         "history": self.hub.bus.history("all"),
                         "drafts": self.hub._drafts_for(sess.uid),
                         "blocked": sorted(self.hub._blocked(sess.uid))})  # R50

    def _passwd(self, body: dict):
        if not self._same_origin():
            self._json(403, {'ok': False, 'reason': 'forbidden', 'error': '请求来源不允许'})
            return
        # Report upgrade before requiring a context unknown to old pages. They
        # retain ordinary authenticated browsing but cannot use the old writer.
        try:
            credential_mod.UpdateRequest.parse(body, password_max=64)
        except credential_mod.CredentialError as exc:
            self._credential_error_response(exc.reason)
            return
        binding = self._credential_session(body)
        if binding is None:
            return
        sess, context, token = binding
        result = self.hub.credential_update(sess, body, context=context, token=token)
        self._credential_response(result)

    def _credential_get(self):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query, keep_blank_values=True)
        if any(len(values) != 1 for values in query.values()):
            self._credential_error_response('invalid_credential_request')
            return
        data = {key: values[0] for key, values in query.items()}
        # HTTP query values are strings; only the exact wire literal "1" is
        # translated. All other values remain invalid, not int-coerced.
        if data.get('credential_v') == '1':
            data['credential_v'] = 1
        try:
            credential_mod.QueryRequest.parse(data)
        except credential_mod.CredentialError as exc:
            self._credential_error_response(exc.reason)
            return
        binding = self._credential_session(data)
        if binding is None:
            return
        sess, context, token = binding
        self._credential_response(self.hub.credential_query(
            sess, data, context=context, token=token), query=True)

    def _block(self, body: dict):
        """R50：网页端屏蔽/解除（复用 BLOCK_SET 帧，服务器权威持久化）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        op = body.get("op")
        if op == "block":
            header = {"t": MsgType.BLOCK_SET.value, "on": True}
        elif op == "unblock":
            header = {"t": MsgType.BLOCK_SET.value, "on": False}
        else:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        try:
            header["target"] = int(body.get("uid"))
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "缺少目标用户"})
            return
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    # ---------- R52 头像与个人资料（昵称=登录标识不可改） ----------
    def _avatar_get(self, q: dict):
        """GET /api/avatar?uid=：直出头像图片字节（鉴权走 Cookie/token；无头像 404）。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            uid = int(q.get("uid") or 0)
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "参数错误"})
            return
        ext = self.hub._avatar_known(uid)
        path = self.hub._avatar_file(uid, ext) if ext else ""
        data = None
        if path:
            try:
                with open(path, "rb") as f:
                    data = f.read()
            except OSError as e:            # 读失败不能与「无头像」混同 → 落 stderr 可排障
                print(f"[web] 读取头像文件失败 {path}: {e!r}", file=sys.stderr)
                data = None
        if data is None:
            self._json(404, {"ok": False, "error": "无头像"})
            return
        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "gif": "image/gif", "webp": "image/webp",
                 "bmp": "image/bmp"}.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=60")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _group_avatar_get(self, q: dict):
        """R9H：GET /api/group_avatar?gid=：直出群头像图片字节（鉴权走 Cookie/token；无头像 404）。
        群头像 ext 存于后端 groups[gid]["avatar"]，图片字节落盘 avatar_dir/g<gid>.<ext>，
        与用户头像 _avatar_get 同法直接读盘。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            gid = int(q.get("gid") or 0)
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "参数错误"})
            return
        g = self.hub.groups.get(gid)
        ext = g.get("avatar", "") if g else ""
        path = self.hub._group_avatar_file(gid, ext) if ext else ""
        data = None
        if path:
            try:
                with open(path, "rb") as f:
                    data = f.read()
            except OSError as e:            # 读失败不能与「无群头像」混同 → 落 stderr 可排障
                print(f"[web] 读取群头像文件失败 {path}: {e!r}", file=sys.stderr)
                data = None
        if data is None:
            self._json(404, {"ok": False, "error": "无群头像"})
            return
        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "gif": "image/gif", "webp": "image/webp",
                 "bmp": "image/bmp"}.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=60")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ---------- 朋友圈（图文动态；与 TCP 端同 Hub 状态） ----------
    def _moments(self):
        """GET /api/moments：全量时间轴（pid 倒序），鉴权走 Cookie。"""
        sess = self.hub.session_by_token(self._tok_any(self._query()))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        posts = sorted((dict(p) for p in self.hub.moments.values()),
                       key=lambda p: p.get("pid", 0), reverse=True)
        self._json(200, {"ok": True, "posts": posts})

    def _moment_img(self, fn):
        """GET /api/moment_img/{fn}：已登录用户读取现存动态引用的图片。"""
        sess = self._session(self._query())
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        base = os.path.basename(fn)
        if base != fn or "." not in base:
            self._json(400, {"ok": False, "error": "非法文件名"})
            return
        if not self.hub._moment_image_active(base):
            self._json(404, {"ok": False, "error": "图片不存在"})
            return
        path = os.path.join(self.hub.moment_dir, base)
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            self._json(404, {"ok": False, "error": "图片不存在"})
            return
        ext = base.rsplit(".", 1)[-1].lower()
        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "gif": "image/gif", "webp": "image/webp",
                 "bmp": "image/bmp"}.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("Vary", "Cookie")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ----- 朋友圈封面（每人一个：预设渐变 / 上传图片） -----
    def _mcover_get(self, q: dict):
        sess = self._session(q)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        cover = self.hub.moment_covers.get(sess.uid)
        self._json(200, {"ok": True, "cover": cover})

    def _mcovimg(self, q: dict):
        """GET /api/mcovimg：我的封面图片直出（仅 covers 目录）。"""
        sess = self._session(q)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        meta = self.hub.moment_covers.get(sess.uid)
        if not meta or meta.get("mode") != "img":
            self._json(404, {"ok": False, "error": "无自定义封面"})
            return
        path = os.path.join(self.hub.cover_dir, f"{sess.uid}.jpg")
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            self._json(404, {"ok": False, "error": "封面不存在"})
            return
        ext = (meta.get("ext") or "jpg").lower()
        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "gif": "image/gif", "webp": "image/webp",
                 "bmp": "image/bmp"}.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=3600")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _mcover_post(self, body: dict):
        """POST /api/mcover：{preset:n} 或 {img:{ext,data(base64)}}。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        if "preset" in body:
            try:
                n = int(body.get("preset"))
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "非法预设封面"})
                return
            if not 0 <= n < self.hub._COVER_PRESETS:
                self._json(400, {"ok": False, "error": "预设封面序号越界"})
                return
            self.hub.dispatch(sess,
                              {"t": MsgType.MOMENT_COVER_SET.value,
                               "preset": n})
            self._json(200, {"ok": True})
            return
        img = body.get("img") or {}
        ext = str(img.get("ext") or "").lower().strip(". ")
        try:
            blob = base64.b64decode(str(img.get("data") or ""))
        except Exception:
            self._json(400, {"ok": False, "error": "封面图片解码失败"})
            return
        if not blob or ext not in self.hub._COVER_EXTS:
            self._json(400, {"ok": False, "error": "封面图片为空或格式不支持"})
            return
        if len(blob) > self.hub._COVER_MAX:
            self._json(400, {"ok": False, "error": "封面图片不能超过 2MB"})
            return
        self.hub.dispatch(sess, {"t": MsgType.MOMENT_COVER_SET.value,
                                 "ext": ext}, blob)
        self._json(200, {"ok": True})

    def _mcover_del_post(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        self.hub.dispatch(sess, {"t": MsgType.MOMENT_COVER_DEL.value})
        self._json(200, {"ok": True})

    def _moment_post(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        text = str(body.get("text") or "").strip()
        imgs = [x for x in (body.get("images") or []) if isinstance(x, dict)][:9]
        parts, exts = [], []
        for it in imgs:
            ext = str(it.get("ext") or "jpg").lower().strip(". ")
            if "." in ext:
                ext = ext.rsplit(".", 1)[-1]
            try:
                data = __import__("base64").b64decode(it.get("base64") or it.get("b64") or "")
            except Exception:
                data = b""
            if data:
                parts.append(data)
                exts.append(ext or "jpg")
        bodyb = b"".join(len(p).to_bytes(4, "big") + p for p in parts)
        header = {"t": MsgType.MOMENT_PUBLISH.value, "text": text}
        if exts:
            header["exts"] = exts
        self.hub.dispatch(sess, header, bodyb)
        self._json(200, {"ok": True})

    def _moment_like_post(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        self.hub.dispatch(sess, {"t": MsgType.MOMENT_LIKE.value,
                                 "pid": int(body.get("pid") or 0),
                                 "on": bool(body.get("on"))})
        self._json(200, {"ok": True})

    def _moment_comment_post(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        self.hub.dispatch(sess, {"t": MsgType.MOMENT_COMMENT.value,
                                 "pid": int(body.get("pid") or 0),
                                 "text": str(body.get("text") or "")})
        self._json(200, {"ok": True})

    def _moment_del_post(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        self.hub.dispatch(sess, {"t": MsgType.MOMENT_DEL.value,
                                 "pid": int(body.get("pid") or 0)})
        self._json(200, {"ok": True})

    def _avatar_post(self, body: dict):
        """POST /api/avatar：{op: set|del, ext?, data?(base64)} → 复用 AVATAR_SET/DEL 帧。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        op = body.get("op")
        if op == "del":
            self.hub.dispatch(sess, {"t": MsgType.AVATAR_DEL.value})
            self._json(200, {"ok": True})
            return
        if op != "set":
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        try:
            data = __import__("base64").b64decode(body.get("data") or "", validate=True)
        except Exception:
            self._json(400, {"ok": False, "error": "数据解码失败"})
            return
        ext = str(body.get("ext") or "").lower().lstrip(".")[:8]
        if ext not in self.hub.cfg.avatar_exts:
            self._json(400, {"ok": False, "error": "不支持的图片格式"})
            return
        if not data or len(data) > self.hub.cfg.avatar_max_bytes:
            self._json(400, {"ok": False, "error": "头像为空或超过 1MB 上限"})
            return
        self.hub.dispatch(sess, {"t": MsgType.AVATAR_SET.value, "ext": ext}, data)
        self._json(200, {"ok": True})

    def _profile(self, body: dict):
        """POST /api/profile：{sign} → 设置个性签名（服务器权威广播全员）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        sign = str(body.get("sign") or "").strip()[:self.hub.cfg.sign_max_len]
        self.hub.dispatch(sess, {"t": MsgType.SIGN_SET.value, "sign": sign})
        self._json(200, {"ok": True})

    def _invis(self, body: dict):
        """R56 网页端隐身上线：GET（无 on）查当前状态；POST {on} 切换。
        服务器权威持久；回帧经 SSE 推回 invis_ack。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        if "on" not in body:      # 查询
            known = (self.hub.known.get(sess.uid) or {})
            self._json(200, {"ok": True, "on": bool(known.get("invisible"))})
            return
        on = bool(body.get("on"))
        self.hub.dispatch(sess, {"t": MsgType.INV_SET.value, "on": on})
        self._json(200, {"ok": True, "on": on})

    def _status(self, body: dict):
        """R68 网页端在线状态：GET（无 status）查当前；POST {status} 切换。
        服务器权威持久；回帧经 SSE 推回 status_ack。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        if "status" not in body:      # 查询
            known = (self.hub.known.get(sess.uid) or {})
            self._json(200, {"ok": True,
                             "status": str(known.get("status") or "online")})
            return
        status = str(body.get("status") or "").strip().lower()
        if status not in ("online", "away", "busy"):
            self._json(400, {"ok": False, "error": "状态无效"})
            return
        self.hub.dispatch(sess, {"t": MsgType.STATUS_SET.value, "status": status})
        self._json(200, {"ok": True, "status": status})

    def _remark(self, body: dict):
        """R69C9 网页端好友备注名：GET（无 uid）列本人全部备注；POST {uid,remark} 设置。
        服务器按 owner 持久（remark 空=清除），回帧经 SSE 推回 remark_ack。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        if "uid" not in body:      # 查询：本人视角的备注表 {uid: remark}
            rem = (self.hub.known.get(sess.uid) or {}).get("remarks") or {}
            self._json(200, {"ok": True, "remarks": rem})
            return
        try:
            uid = int(body.get("uid"))
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "uid 无效"})
            return
        remark = str(body.get("remark") or "").strip()[:24]
        self.hub.dispatch(sess, {"t": MsgType.REMARK_SET.value, "uid": uid,
                                 "remark": remark})
        self._json(200, {"ok": True, "uid": uid, "remark": remark})

    def _send(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        header = {"t": "chat", "channel": body.get("channel") or "public",
                  "text": body.get("text") or "", "sticker": body.get("sticker") or ""}
        if isinstance(body.get("rich"), list):      # R59：网页端富文本段
            header["rich"] = body["rich"]
        if isinstance(body.get("forward"), dict) and (
                body["forward"].get("text") or body["forward"].get("nick")):
            fw = {}
            for k in ("nick", "text", "sticker", "seq"):
                if body["forward"].get(k) is not None:
                    fw[k] = body["forward"][k]
            if fw:
                header["forward"] = fw                 # R13 转发快照透传
        # R64 合并转发：只透传「源会话 + 源消息 seq」，条目由服务器按真实历史
        # 聚合生成——浏览器无法伪造合并转发卡（昵称/正文一律取自服务器历史）。
        seqs = body.get("fwd_seqs")
        if isinstance(seqs, list) and seqs:
            safe_seqs = []
            for s in seqs[:30]:
                if isinstance(s, bool):
                    continue
                try:
                    v = int(s)
                except (TypeError, ValueError):
                    continue
                if v > 0:
                    safe_seqs.append(v)
            if safe_seqs:
                header["fwd_seqs"] = safe_seqs
                src = body.get("fwd_from")
                if isinstance(src, dict):
                    safe_src = {}
                    if src.get("type") in ("public", "private", "group"):
                        safe_src["type"] = src["type"]
                    for k in ("uid", "gid"):
                        try:
                            safe_src[k] = int(src[k])
                        except (KeyError, TypeError, ValueError):
                            pass
                    if safe_src:
                        header["fwd_from"] = safe_src
        if body.get("silent"):                      # R26C 静默发送
            header["silent"] = True
        if body.get("disguise"):                    # R70E 消息伪装（白名单风格）
            _dis = str(body["disguise"])
            if _dis in self.cfg.disguise_styles:
                header["disguise"] = _dis
        if body.get("burn"):                        # R14 阅后即焚：全体读完自动删除
            header["burn"] = True
        if body.get("thread_root") is not None:     # R34 群内话题回复
            try:
                header["thread_root"] = int(body["thread_root"])
            except (TypeError, ValueError):
                pass
        reply = body.get("reply")
        if isinstance(reply, dict):                 # R41G 网页端引用回复快照
            safe = {}
            if isinstance(reply.get("nick"), str):
                safe["nick"] = reply["nick"][:64]
            if isinstance(reply.get("text"), str):
                safe["text"] = reply["text"][:200]
            try:
                safe["seq"] = int(reply.get("seq"))
            except (TypeError, ValueError):
                pass
            if safe.get("nick") or safe.get("text"):
                header["reply"] = safe
        if isinstance(body.get("file"), dict):      # R23 图片/文件消息
            header["file"] = body["file"]
        if body.get("to") is not None:
            header["to"] = body["to"]
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _nudge(self, body: dict):
        """R67 网页端拍一拍：转 nudge 帧入 hub.dispatch（校验/限速/广播全在 Hub）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        header = {"t": MsgType.NUDGE.value, "channel": body.get("channel") or "public",
                  "target": body.get("target")}
        if body.get("to") is not None:
            header["to"] = body["to"]
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _shake(self, body: dict):
        """R68 网页端窗口抖动：转 shake 帧入 hub.dispatch（校验/限速/广播全在 Hub）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        header = {"t": MsgType.SHAKE.value, "channel": body.get("channel") or "public"}
        if body.get("to") is not None:
            header["to"] = body["to"]
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _poll(self, body: dict):
        """R26A 网页端投票：action=create 发起 / action=vote 投票（改票）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        action = body.get("action")
        if action == "create":
            header = {"t": MsgType.POLL.value, "channel": body.get("channel") or "public",
                      "question": body.get("question") or "",
                      "options": list(body.get("options") or []),
                      "anonymous": bool(body.get("anonymous")),   # R70C
                      "multi": bool(body.get("multi"))}
            if body.get("quiz"):                                      # R70C：测验
                header["quiz"] = True
                header["correct"] = int(body.get("correct") or 0)
            if body.get("to") is not None:
                header["to"] = body["to"]
        elif action == "vote":
            header = {"t": MsgType.POLL_VOTE.value,
                      "seq": int(body.get("seq") or 0),
                      "option": int(body.get("option") or 0)}
        else:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _reaction(self, body: dict):
        """R27 网页端表情回应：on=true 加回应 / false 摘下（协议复用 REACTION）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        header = {"t": MsgType.REACTION.value,
                  "seq": int(body.get("seq") or 0),
                  "emoji": str(body.get("emoji") or "")[:8],
                  "on": bool(body.get("on", True))}
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _sched(self, body: dict):
        """R51 网页端定时消息：action=set/cancel/list（复用服务器 SCHED 帧，服务器权威）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        action = body.get("action")
        if action == "list":
            self._json(200, {"ok": True,
                             "scheds": self.hub._sched_payload(sess.uid)})
            return
        if action == "set":
            fire_at = 0.0
            try:
                fire_at = float(body.get("fire_at") or 0)
            except (TypeError, ValueError):
                pass
            if not fire_at and body.get("minutes"):
                try:
                    fire_at = time.time() + max(1, int(body["minutes"])) * 60
                except (TypeError, ValueError):
                    pass
            header = {"t": MsgType.SCHED_SET.value,
                      "channel": body.get("channel") or "public",
                      "text": str(body.get("text") or ""),
                      "fire_at": fire_at}
            if body.get("to") is not None:
                header["to"] = body["to"]
        elif action == "cancel":
            header = {"t": MsgType.SCHED_CANCEL.value,
                      "rid": str(body.get("rid") or "")}
        else:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _del(self, body: dict):
        """R51 网页端撤回：scope=self 仅本人；scope=both 私聊双方可删。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            seq = int(body.get("seq") or 0)
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "缺少 seq"})
            return
        header = {"t": MsgType.MSG_DEL.value, "seq": seq,
                  "scope": body.get("scope") or "self"}
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _edit(self, body: dict):
        """R55-3 网页端编辑消息：复用 MSG_EDIT 帧，权限由 hub 校验（仅本人）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            seq = int(body.get("seq") or 0)
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "缺少 seq"})
            return
        text = (body.get("text") or "").strip()
        if not text:
            self._json(400, {"ok": False, "error": "消息不能为空"})
            return
        header = {"t": MsgType.MSG_EDIT.value, "seq": seq, "text": text}
        if isinstance(body.get("rich"), list):      # R59：网页端编辑同步富文本
            header["rich"] = body["rich"]
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _admin(self, body: dict):
        """R53 网页端管理员：op=kick|clear_all|clear_uid。
        复用 ADMIN_KICK / CLEAR_ALL / CLEAR_UID 帧，权限由 hub 校验（仅管理员）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        if not sess.is_admin:
            self._json(403, {"ok": False, "error": "仅管理员可执行"})
            return
        op = body.get("op")
        if op == "groups":
            # 系统管理员：群目录+成员花名册（复用超管 _admin_groups_payload）
            payload = self.hub._admin_groups_payload()
            payload["ok"] = True
            self._json(200, payload)
            return
        if op == "user_groups":
            # 系统管理员：某人信息+所属群（uid/昵称均可）
            payload = self.hub._admin_user_payload(body.get("uid"))
            if payload is None:
                self._json(404, {"ok": False, "error": "目标 uid/昵称 无效"})
                return
            payload["ok"] = True
            self._json(200, payload)
            return
        if op == "audit":
            # 系统管理员：最近管理操作审计（今日已落盘）
            rows = self.hub.audit.recent(
                limit=int(body.get("limit") or 60), type_prefix="admin")
            self._json(200, {"ok": True, "rows": rows})
            return
        if op == "users":
            # R58：系统管理员全量账号（在线/离线都有），供管理面板管理所有账户
            self._json(200, {"ok": True, "users": self.hub._admin_users()})
            return
        if op in ("group_add", "group_remove", "group_dissolve", "group_add_nick"):
            # 系统管理员：群增删成员 / 解散群（add_nick 允许昵称，服务器权威解析）
            try:
                gid = int(body.get("gid") or 0)
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "缺少 gid"})
                return
            sub = {"group_add": "add", "group_remove": "remove",
                   "group_dissolve": "dissolve",
                   "group_add_nick": "add"}[op]
            header = {"t": MsgType.ADMIN_GROUP_SET.value, "op": sub, "gid": gid}
            if sub in ("add", "remove"):
                raw = body.get("uid")
                if op == "group_add_nick":
                    header["uid"] = str(raw or "")   # 可能是昵称，交服务器解析
                else:
                    try:
                        header["uid"] = int(raw or 0)
                    except (TypeError, ValueError):
                        header["uid"] = str(raw or "")  # 容忍昵称
            self.hub.dispatch(sess, header)
            self._json(200, {"ok": True})
            return
        if op == "clear_all":
            header = {"t": MsgType.CLEAR_ALL.value}
        elif op == "clear_uid":
            try:
                header = {"t": MsgType.CLEAR_UID.value,
                          "uid": int(body.get("uid") or 0)}
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "缺少目标用户"})
                return
        elif op == "kick":
            # 支持 uid 或昵称（服务器权威解析；非管理员 → 403）
            header = {"t": MsgType.ADMIN_KICK.value, "uid": body.get("uid")}
        elif op == "force_invis":
            # R56B：强制某用户显身/隐身（uid 或昵称，服务器权威解析）
            try:
                header = {"t": MsgType.ADMIN_INVIS_SET.value,
                          "uid": body.get("uid"), "on": bool(body.get("on"))}
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "缺少目标用户"})
                return
        else:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _read_detail(self, body: dict):
        """R33③ 网页端已读详情：复用 hub._readers_for（含权限校验）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        key = str(body.get("key") or "")
        lst = self.hub._readers_for(key, sess.uid)
        if lst is None:
            self._json(403, {"ok": False, "error": "无权查看该会话已读详情"})
            return
        self._json(200, {"ok": True, "key": key, "readers": lst})

    def _msg_readers(self, body: dict):
        """C9② 群@已读 by N：复用 hub._on_msg_readers 的同源逻辑，HTTP 直连返回。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        key = str(body.get("key") or "")
        try:
            seq = int(body.get("seq") or 0)
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "seq 无效"})
            return
        if not key.startswith("group:"):
            self._json(400, {"ok": False, "error": "仅群会话支持逐人已读统计"})
            return
        try:
            gid = int(key.split(":", 1)[1])
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "key 无效"})
            return
        g = self.hub.groups.get(gid)
        if not g or (sess.uid not in g["members"] and not sess.is_admin):
            self._json(403, {"ok": False, "error": "无权查看该群已读统计"})
            return
        readers = self.hub.reads.get(key) or {}
        members = dict(g["members"])
        read_m, unread_m = [], []
        for u, nick in sorted(members.items()):
            (read_m if readers.get(u, 0) >= seq else unread_m) \
                .append({"uid": u, "nick": nick})
        self._json(200, {"ok": True, "key": key, "seq": seq,
                         "count": len(read_m), "total": len(members),
                         "members": read_m, "unread": unread_m})

    def _thread(self, body: dict):
        """R34 群内话题：拉取某根消息的全部回复（复用 hub._history_key 权限校验）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        channel = body.get("channel") or "public"
        to = body.get("to")
        key = self.hub._history_key(sess, channel, to)
        if key is None:
            self._json(403, {"ok": False, "error": "无权查看该话题"})
            return
        try:
            root = int(body.get("root_seq"))
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "root_seq 无效"})
            return
        msgs = [m for m in self.hub.bus.history(key)
                if m.get("thread_root") == root]
        self._json(200, {"ok": True, "root_seq": root, "msgs": msgs})

    def _draft(self, body: dict):
        """R29B 网页端草稿同步：推给服务器（空文本=清除）；换端登录/重连时登录响应带回。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        header = {"t": MsgType.DRAFT_SET.value, "channel": body.get("channel") or "public",
                  "text": body.get("text") or ""}
        if body.get("to") is not None:
            header["to"] = body["to"]
        self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _history(self, q: dict):
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        channel = q.get("channel") or "public"
        to = q.get("to")
        if to is not None:
            try:
                to = int(to)
            except ValueError:
                to = None
        key = self.hub._history_key(sess, channel, to)
        if key is None:
            self._json(200, {"ok": False, "error": "无权限", "msgs": []})
            return
        self._json(200, {"ok": True, "msgs": self.hub.bus.history(key)})

    def _export(self, q: dict):
        """R63 GET /api/export：会话导出为可读 .txt（时间/昵称/内容，纯文本下载）。
        鉴权同一 /api/history 的 Cookie/？token 通道。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        channel = q.get("channel") or "public"
        to = q.get("to")
        if to is not None:
            try:
                to = int(to)
            except (TypeError, ValueError):
                to = None
        key = self.hub._history_key(sess, channel, to)
        if key is None:
            self._json(200, {"ok": False, "error": "无权限", "msgs": []})
            return
        msgs = self.hub.bus.history(key)
        name = "公共频道" if channel == "public" else \
            (f"私聊{to}" if channel == "private" else f"群{to}")
        lines = ["# 会话导出", "", f"会话：{name}", f"条数：{len(msgs)}",
                 f"导出时间：{time.strftime('%Y-%m-%d %H:%M:%S')}", ""]
        for m in msgs:
            if m.get("deleted"):
                lines.append("- （消息已撤回）")
                continue
            nick = m.get("nick", "?")
            hh = time.strftime("%H:%M", time.localtime(m.get("ts", 0)))
            lines.append(f"- **{nick}** {hh}: {self._export_body(m)}")
        data = ("\n".join(lines) + "\n").encode("utf-8")
        fn = f"chat_{name}-{time.strftime('%Y%m%d-%H%M')}.txt"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Disposition",
                         f"attachment; filename*=UTF-8''{urllib.parse.quote(fn)}")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    @staticmethod
    def _export_body(m: dict) -> str:
        """把单条消息转导出纯文本（富文本转纯文本、贴纸、语音、文件引用）。"""
        parts = []
        text = m.get("text", "")
        r = m.get("rich")
        if isinstance(r, list) and r:
            text = "".join(str(s[0]) if isinstance(s, (list, tuple)) else "" for s in r)
        sticker = m.get("sticker", "")
        if sticker:
            parts.append(sticker)
        if text:
            parts.append(text)
        if m.get("image_path"):
            parts.append(f"[图片] {os.path.basename(m['image_path'])}")
        if m.get("voice"):
            parts.append(f"[语音] {m.get('duration', 0):g} 秒")
        if isinstance(m.get("poll"), dict):
            parts.append(f"[投票] {str(m['poll'].get('question') or '')[:60]}")
        f = m.get("file") if isinstance(m.get("file"), dict) else None
        if f:
            tag = "图片" if f.get("kind") == "image" else "文件"
            parts.append(f"[{tag}] {str(f.get('name') or '')[:24]}")
        if m.get("reply"):
            parts.append(f"(回复 {m['reply'].get('nick', '?')})")
        return " ".join(p for p in parts if p).strip()

    def _convos(self, q: dict):
        """R22 最近私聊会话列表（含未读数）：登录响应也带一份，此接口供刷新。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        self._json(200, {"ok": True, "convos": self.hub._convo_list(sess.uid)})

    # ---------- R23 网页端图片/文件 ----------
    def _upload(self):
        """POST /api/upload：新上传走 RESOURCE body→manifest 发布。"""
        raw = self._read_raw(int(self.hub.cfg.web_file_max * 1.34) + 1024)
        if not raw:     # body 为空或超过上限：_read_raw 直接丢空
            self._json(400, {"ok": False, "error": "请求体为空或过大"})
            return
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            self._json(400, {"ok": False, "error": "非法请求体"})
            return
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        kind = body.get("kind")
        if kind not in ("image", "file"):
            self._json(400, {"ok": False, "error": "未知文件类型"})
            return
        try:
            data = __import__("base64").b64decode(body.get("data") or "", validate=True)
        except Exception:
            self._json(400, {"ok": False, "error": "数据解码失败"})
            return
        if not data or len(data) > self.hub.cfg.web_file_max:
            self._json(400, {"ok": False, "error": "文件为空或超过 20MB 上限"})
            return
        name = str(body.get("name") or "未命名").replace("\\", "/").split("/")[-1][:128]
        if kind == "file" and _IMG_EXT_RE.search(name):
            kind = "image"        # 📎 发的是图片扩展名 → 自动按图片消息内联显示
        op = body.get("resource_operation_id")
        try:
            saved = self.hub._save_web_file(
                name, data, kind, sess=sess,
                resource_operation_id=str(op) if op is not None else None)
        except Exception as exc:
            result = getattr(exc, "result", None)
            code = getattr(exc, "code", "resource_io")
            if code in ("resource_pending", "resource_busy"):
                self._json(202, {"ok": False, "error": code,
                                 "resource": result or {}})
            elif code in ("resource_unknown", "superseded"):
                self._json(409, {"ok": False, "error": code,
                                 "resource": result or {}})
            elif isinstance(exc, (PermissionError, ValueError)) \
                    or code in ("invalid_operation", "unknown_operation",
                                "payload_mismatch"):
                self._json(400, {"ok": False, "error": str(exc)})
            else:
                self._json(500, {"ok": False, "error": code,
                                 "resource": result or {}})
            return
        resource = saved.pop("resource", None)
        payload = {"ok": True, "file": saved}
        if resource:
            payload["resource"] = resource
        self._json(200, payload)

    def _file(self, q: dict):
        """GET /api/file?fid=：下载网页端文件（图片原图 / 附件；鉴权走 Cookie）。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        fid = q.get("fid") or ""
        meta = self.hub._web_file_meta(fid)
        path = self.hub._web_file_path(fid)
        if not meta or not path:
            self._json(404, {"ok": False, "error": "文件不存在"})
            return
        try:
            data = self.hub._web_file_read(sess, fid, meta)
        except OSError:
            self._json(404, {"ok": False, "error": "文件读取失败"})
            return
        except PermissionError:
            self._json(404, {"ok": False, "error": "文件不存在"})
            return
        ext = os.path.splitext(meta.get("name", ""))[1].lower()
        ctype = (_IMG_CTYPES.get(ext) or
                 ("image/png" if meta.get("kind") == "image"
                  else "application/octet-stream"))
        disp = f'attachment; filename="{urllib.parse.quote(meta.get("name", "file"))}"'
        if meta.get("kind") == "image":
            disp = f'inline; filename="{urllib.parse.quote(meta.get("name", "img"))}"'
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", disp)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _resource_result(self, q: dict):
        """GET /api/resource_result：owner 或明确 owner 的认证管理员查询。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        op = q.get("resource_operation_id") or ""
        explicit = q.get("resource_owner_uid")
        owner = None
        if explicit is not None:
            try:
                owner = int(explicit)
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "resource_owner_uid 无效"})
                return
            if not sess.is_admin:
                self._json(403, {"ok": False, "error": "无资源查询权限"})
                return
        try:
            result = self.hub._resource_query(sess, op, explicit_owner=owner)
        except PermissionError:
            self._json(403, {"ok": False, "error": "无资源查询权限"})
            return
        except LookupError:
            self._json(404, {"ok": False, "error": "资源结果不可用"})
            return
        except ValueError:
            self._json(400, {"ok": False, "error": "resource_operation_id 无效"})
            return
        self._json(200, {"ok": True, "resource": result})

    def _room_api(self, q: dict):
        """R72 GET /api/room?room=：语音房只读名册快照（网页端无法加入 UDP mesh）。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        room = (q.get("room") or "").strip()
        if not room:
            self._json(400, {"ok": False, "error": "缺少 room 参数"})
            return
        members = self.hub.voice_rooms.get(room)
        if not members:
            self._json(200, {"ok": True, "room": room, "count": 0,
                             "max": self.hub.cfg.voice_room_max, "members": []})
            return
        out = []
        for uid, d in members.items():
            nick = (self.hub.known.get(uid) or {}).get("nick", f"用户{uid}")
            out.append({"uid": uid, "nick": nick})
        self._json(200, {"ok": True, "room": room, "count": len(out),
                         "max": self.hub.cfg.voice_room_max, "members": out})

    def _vmemo_api(self, q: dict):
        """R72 GET /api/vmemo?seq=N：视频留言首帧 PNG（缩略图）；?raw=1 返回完整 VMA1。"""
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            seq = int(q.get("seq") or 0)
        except (TypeError, ValueError):
            seq = 0
        blob = self.hub._vmemo.get(seq)
        if not blob:
            self._json(404, {"ok": False, "error": "视频留言不存在或已过期"})
            return
        raw = q.get("raw") in ("1", "true", "True")
        if raw:
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(blob)))
            self.end_headers()
            self.wfile.write(blob)
            return
        import vmemo_api
        png = vmemo_api.first_frame_png(blob)
        if not png:
            self._json(500, {"ok": False, "error": "视频留言解码失败"})
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(png)))
        self.end_headers()
        self.wfile.write(png)

    def _sticker_image(self, code: str):
        """R30C GET /api/sticker/<code>：自定义贴纸图片（免 token，便于 <img> 直引；
        本身不涉聊天内容，图片由登录用户主动上传共享）。"""
        import re as _re
        code = _re.fullmatch(r"[A-Za-z0-9_]{1,24}", code or "").group(0) \
            if _re.fullmatch(r"[A-Za-z0-9_]{1,24}", code or "") else ""
        meta = self.hub.custom_stickers.get(code) if code else None
        path = os.path.join(self.hub.sticker_dir,
                            f"{code}.{meta.get('ext')}") if meta else None
        data = None
        if path:
            try:
                with open(path, "rb") as f:
                    data = f.read()
            except OSError as e:            # 读失败不能与「贴纸不存在」混同 → 落 stderr 可排障
                print(f"[web] 读取贴纸文件失败 {path}: {e!r}", file=sys.stderr)
                data = None
        if data is None:
            self._json(404, {"ok": False, "error": "贴纸不存在"})
            return
        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "gif": "image/gif", "webp": "image/webp",
                 "bmp": "image/bmp"}.get(str(meta.get("ext")), "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=300")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ---------- R65 网页端贴纸包深化（导航/封面/商店/包内排序） ----------
    def _pack_cover_img(self, q: dict):
        """GET /api/packcover?pack=：自定义包封面直出（路径由包名 md5 派生，防穿越）。"""
        sess = self._session(q)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        pack = str(q.get("pack") or "").strip()[:16]
        meta = self.hub.pack_meta.get(pack) or {}
        ext = str(meta.get("cover") or "").lower()
        data = None
        if ext:
            try:
                with open(self.hub._pack_cover_path(pack, ext), "rb") as f:
                    data = f.read()
            except OSError as e:            # 读失败不能与「该包暂无封面」混同 → 落 stderr 可排障
                print(f"[web] 读取贴纸包封面失败 {pack}: {e!r}", file=sys.stderr)
                data = None
        if data is None:
            self._json(404, {"ok": False, "error": "该包暂无封面"})
            return
        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "gif": "image/gif", "webp": "image/webp",
                 "bmp": "image/bmp"}.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=300")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _shop_post(self, body: dict):
        """POST /api/shop：{op: list|sub, pack_id?, on?} → 复用 STICKER_SHOP/STICKER_SUB 帧
        （结果经 SSE 异步回推 sticker_shop_list / sticker_sub）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        op = str(body.get("op") or "list")
        if op == "list":
            self.hub.dispatch(sess, {"t": MsgType.STICKER_SHOP.value})
        elif op == "sub":
            self.hub.dispatch(sess, {"t": MsgType.STICKER_SUB.value,
                                     "pack_id": str(body.get("pack_id") or ""),
                                     "on": bool(body.get("on"))})
        else:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        self._json(200, {"ok": True})

    def _pack_post(self, body: dict):
        """POST /api/pack：自定义贴纸包管理，映射 STICKER_PACK_* / STICKER_REORDER 帧。
        body: {op: rename|del|cover_set|cover_del|reorder, ...}（结果经 SSE 回推）。"""
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        op = str(body.get("op") or "")
        pack = str(body.get("pack") or "").strip()[:16]
        if op == "rename":
            self.hub.dispatch(sess, {"t": MsgType.STICKER_PACK_RENAME.value,
                                     "old": pack,
                                     "new": str(body.get("new") or "").strip()[:16]})
        elif op == "del":
            if not pack:
                self._json(400, {"ok": False, "error": "缺少包名"})
                return
            self.hub.dispatch(sess, {"t": MsgType.STICKER_PACK_DEL.value, "pack": pack})
        elif op == "cover_del":
            if not pack:
                self._json(400, {"ok": False, "error": "缺少包名"})
                return
            self.hub.dispatch(sess, {"t": MsgType.STICKER_PACK_COVER.value, "pack": pack})
        elif op == "cover_set":
            img = body.get("img") or {}
            ext = str(img.get("ext") or "").lower().strip(". ")
            try:
                blob = base64.b64decode(str(img.get("data") or ""))
            except Exception:
                blob = b""
            if not pack or not blob or ext not in self.hub._STICKER_EXTS:
                self._json(400, {"ok": False, "error": "封面为空或格式不支持"})
                return
            if len(blob) > self.hub.cfg.sticker_max_bytes:
                self._json(400, {"ok": False,
                                 "error": f"封面超过 {self.hub.cfg.sticker_max_bytes // 1024}KB 上限"})
                return
            self.hub.dispatch(sess, {"t": MsgType.STICKER_PACK_COVER.value,
                                     "pack": pack, "ext": ext}, blob)
        elif op == "reorder":
            self.hub.dispatch(sess, {"t": MsgType.STICKER_REORDER.value,
                                     "code": str(body.get("code") or "").strip(),
                                     "dir": str(body.get("dir") or "").strip().lower()})
        else:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        self._json(200, {"ok": True})

    # ---------- R20 网页端群管理 / 已读 ----------
    _GROUP_ACTIONS = {"create": MsgType.GROUP_CREATE.value, "join": MsgType.GROUP_JOIN.value,
                      "leave": MsgType.GROUP_LEAVE.value, "kick": MsgType.GROUP_KICK.value,
                      "mute": MsgType.GROUP_MUTE.value, "admin": MsgType.GROUP_SET_ADMIN.value,
                      "announce": MsgType.GROUP_ANNOUNCE.value,
                      "ann_mode": MsgType.GROUP_ANN_MODE.value,       # C9①：仅公告说话模式开关
                      "slow": MsgType.GROUP_SLOW.value,              # R70D：群慢速档位
                      "invite": MsgType.GROUP_INVITE_GET.value,      # R28：群主/管理员取邀请码
                      "join_invite": MsgType.GROUP_JOIN_INVITE.value,  # R28：凭邀请码入群
                      "rename": MsgType.GROUP_RENAME.value,            # R28：群改名
                      "about": MsgType.GROUP_ABOUT.value,              # R9H：群简介（改/清）
                      "avatar_set": MsgType.GROUP_AVATAR_SET.value,    # R9H：群头像上传
                      "avatar_del": MsgType.GROUP_AVATAR_DEL.value,    # R9H：群头像清除
                      # R69B6/B7 群待办 / 接龙 / 签到（服务端权威）
                      "task_add": MsgType.TASK_ADD.value,
                      "task_do": MsgType.TASK_DO.value,
                      "task_list": MsgType.TASK_LIST.value,
                      "task_del": MsgType.TASK_DEL.value}

    def _group(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        action = body.get("action")
        t = self._GROUP_ACTIONS.get(action)
        if t is None:
            self._json(400, {"ok": False, "error": "未知操作"})
            return
        sess.touch()
        # 组装帧：各动作共用目标群，target 用于踢/禁言/设管理员；frame_body 承载群头像字节
        frame = {"t": t, "gid": body.get("gid")}
        frame_body = b""
        if action == "create":
            frame["name"] = body.get("name") or ""
            frame["public"] = bool(body.get("public"))   # R54：公开群标记
        elif action == "admin":
            frame["target"] = body.get("target")
            frame["enable"] = bool(body.get("enable", True))
        elif action == "mute":
            frame["target"] = body.get("target")
            frame["duration"] = int(body.get("duration") or 0)
        elif action in ("kick",):
            frame["target"] = body.get("target")
        elif action == "announce":
            frame["text"] = body.get("text") or ""
        elif action == "ann_mode":                 # C9①：仅公告说话模式开关
            frame["on"] = bool(body.get("on"))
        elif action == "slow":                     # R70D：群慢速档位（秒，0=关闭）
            frame["seconds"] = int(body.get("seconds") or 0)
        elif action == "join_invite":
            frame["code"] = body.get("code") or ""
        elif action == "rename":
            frame["name"] = body.get("name") or ""
        elif action == "about":                        # R9H：群简介（空=清除，服务器限长）
            frame["about"] = body.get("text") or ""
        elif action == "avatar_set":                   # R9H：群头像上传（base64 → body 字节）
            try:
                data = base64.b64decode(body.get("data") or "", validate=True)
            except Exception:
                self._json(400, {"ok": False, "error": "数据解码失败"})
                return
            ext = str(body.get("ext") or "").lower().lstrip(".")[:8]
            if ext not in self.hub.cfg.avatar_exts:
                self._json(400, {"ok": False, "error": "不支持的图片格式"})
                return
            if not data or len(data) > self.hub.cfg.avatar_max_bytes:
                self._json(400, {"ok": False, "error": "头像为空或超过 1MB 上限"})
                return
            frame["ext"] = ext
            frame_body = data
        elif action == "task_add":                     # R69B6/B7：发起群任务
            frame["text"] = body.get("text") or ""
            frame["mode"] = body.get("mode") or "todo"    # todo|relay|checkin
        elif action in ("task_do", "task_del"):        # R69B6/B7：参与/关闭
            try:
                frame["tid"] = int(body.get("tid") or 0)
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "任务号非法"})
                return
            if action == "task_do":
                frame["on"] = 1 if body.get("on", True) else 0
        self.hub.dispatch(sess, frame, frame_body)
        # dispatch 把权限/字段错误经 SSE error 事件回给前端展示；HTTP 统一回 ok+最新群列表
        self._json(200, {"ok": True, "groups": self.hub._group_list(sess.uid)})

    def _read(self, body: dict):
        sess = self._session(body)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            seq = int(body.get("seq") or 0)
        except (TypeError, ValueError):
            seq = 0
        if seq > 0:
            header = {"t": MsgType.READ.value, "channel": body.get("channel") or "public",
                      "seq": seq}
            if body.get("to") is not None:
                header["to"] = body["to"]
            self.hub.dispatch(sess, header)
        self._json(200, {"ok": True})

    def _group_detail(self, q: dict):
        sess = self.hub.session_by_token(self._tok_any(q))
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        sess.touch()
        try:
            gid = int(q.get("gid"))
        except (TypeError, ValueError):
            self._json(400, {"ok": False, "error": "gid 不合法"})
            return
        d = self.hub.group_detail(gid, sess.uid)
        if d is None:
            self._json(404, {"ok": False, "error": "群不存在"})
            return
        g = self.hub.groups.get(gid)               # R9H：补群简介/头像 ext（供资料面板与判权）
        if g:
            d["about"] = g.get("about", "")
            d["avatar"] = g.get("avatar", "")
        self._json(200, {"ok": True, **d})

    def _events(self, token: str):
        global _sse_active
        sess = self.hub.session_by_token(token)
        if not sess:
            self._json(401, {"ok": False, "error": "未登录"})
            return
        # SSE 连接上限：防单账号/恶意客户端用无限 EventSource 耗尽线程与队列
        with _sse_lock:
            admitted = int(_sse_active) < _SSE_MAX
            if admitted:
                _sse_active += 1
        if not admitted:
            self._json(503, {"ok": False,
                             "error": "连接数已满，请稍后再试"})
            return
        try:
            self._sse_loop(sess)
        finally:
            with _sse_lock:
                _sse_active -= 1

    def _sse_loop(self, sess):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        q = queue.Queue(maxsize=256)      # R49：连接级队列（fanout），多开/刷新互不抢帧
        sess.send.attach(q)
        last_keep = time.time()
        def active():
            check = getattr(self.hub, '_session_is_active', None)
            return not getattr(sess, 'closed', False) and (check is None or check(sess))
        try:
            while self._service_available() and active():
                try:
                    payload, _body = q.get(timeout=0.5)
                    terminal = (isinstance(payload, dict) and payload.get('t') == MsgType.ERROR.value
                                and payload.get('code') in ('deleted', 'kicked'))
                    if not self._service_available() or (not active() and not terminal):
                        break
                    self.wfile.write(("data: " + json.dumps(payload, ensure_ascii=False)
                                      + "\n\n").encode("utf-8"))
                    self.wfile.flush()
                    if terminal:
                        break
                    if active():
                        sess.touch()
                    last_keep = time.time()
                except queue.Empty:
                    if not self._service_available() or not active():
                        break
                    if time.time() - last_keep >= 15.0:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                        if active():
                            sess.touch()
                        last_keep = time.time()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            sess.send.detach(q)           # R49：断开即注销，防旧连接偷帧
            self.close_connection = True


class _QuietServer(ThreadingHTTPServer):
    """握手失败/对端重置静默化（HTTPS 端口被明文探测属正常噪音，不刷屏）"""

    def process_request(self, request, client_address):
        start = getattr(self.hub, '_start_worker', None)
        if start is None:
            return super().process_request(request, client_address)
        thread = start(self.process_request_thread, args=(request, client_address),
                       name='http-request', connection=request)
        if thread is None:
            self.shutdown_request(request)

    def _available(self):
        stop = getattr(self, '_hub_stop', None)
        check = getattr(self.hub, '_service_available', None)
        return not (stop is not None and stop.is_set()) and (check is None or check())

    def process_request_thread(self, request, client_address):
        """Track raw accept first, then transfer ownership before TLS IO."""
        original = request
        try:
            context = getattr(self, '_tls_context', None)
            if context is not None:
                request = context.wrap_socket(request, server_side=True, do_handshake_on_connect=False)
                replace_connection = getattr(self.hub, '_replace_managed_connection', None)
                if replace_connection is not None and not replace_connection(original, request):
                    return
                original_timeout = request.gettimeout()
                request.setblocking(False)
                deadline = time.monotonic() + max(0.1, float(getattr(self.hub.cfg, 'handshake_timeout', 5)))
                while self._available():
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise TimeoutError('TLS handshake timed out')
                    try:
                        request.do_handshake()
                        break
                    except ssl.SSLWantReadError:
                        select.select([request], [], [], min(left, 0.2))
                    except ssl.SSLWantWriteError:
                        select.select([], [request], [], min(left, 0.2))
                else:
                    return
                request.settimeout(original_timeout)
            if self._available():
                self.finish_request(request, client_address)
        except Exception:
            if self._available():
                self.handle_error(request, client_address)
        finally:
            try:
                self.shutdown_request(request)
            finally:
                forget = getattr(self.hub, '_forget_managed_connection', None)
                if forget is not None:
                    forget(request)
                if request is not original:
                    original.close()

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (ssl.SSLError, ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)


def serve(hub, port: int | None = None, stop: threading.Event | None = None,
          https: bool | None = None):
    """启动网页端 HTTP(S) 服务（异步返回 httpd，供外部 shutdown）。

    https=None 时按 hub.cfg.web_https（缺省 False，供测试/内嵌场景）；
    生产入口 server.serve 显式传 True（环境变量 MOYU_WEB_HTTPS=0 可关）。
    HTTPS 证书由 tls_cert 零依赖自签生成，缓存在 audit_dir 同级的 web_tls/ 下。
    """
    check = getattr(hub, '_service_available', None)
    if check is not None and not check():
        from server_recovery import StoreError
        raise StoreError('service_unavailable')
    port = hub.cfg.web_port if port is None else port
    # Keep each listener bound to its own Hub, including embedded test servers.
    handler_type = type('BoundHandler', (_Handler,), {'hub': hub})
    # REL-01: the web listener follows the same literal IPv4 bind address as
    # the TCP listener.  getattr keeps embedded/legacy test doubles that
    # predate Cfg.bind_host compatible while real Cfg instances always carry
    # the validated value.
    bind_host = getattr(hub.cfg, "bind_host", "0.0.0.0")
    httpd = _QuietServer((bind_host, port), handler_type)
    httpd.hub = hub
    httpd._hub_stop = stop if stop is not None else getattr(hub, '_service_stop', None)
    httpd.daemon_threads = True
    httpd.allow_reuse_address = True
    if https is None:
        https = bool(getattr(hub.cfg, "web_https", False))
    try:
        if https:
            import tls_cert
            tls_dir = os.path.join(
                os.path.dirname(os.path.abspath(hub.cfg.audit_dir)), "web_tls")
            cert, key = tls_cert.ensure_cert(tls_dir)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert, key)
            httpd._tls_context = ctx
        hub.audit.log(type="web_start", port=httpd.server_address[1], https=bool(https))
        start = getattr(hub, '_start_http_listener', None)
        if start is not None:
            start(httpd)
        else:
            threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.1},
                             daemon=True).start()
    except BaseException:
        httpd.server_close()
        raise
    return httpd
