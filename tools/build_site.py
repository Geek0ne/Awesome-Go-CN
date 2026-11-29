#!/usr/bin/env python3
"""从 blocks.json 生成服务端渲染的静态 SEO 站点。

设计目标
--------
1. SEO：每个分类独立 URL，完整 meta / canonical / JSON-LD / sitemap。
2. 可移植：全部站内链接使用**相对路径**，既能跑在 GitHub Pages 的项目子路径
   （/Awesome-Go-CN/）下，也能跑在 EdgeOne 的根路径下。
3. 质感：深/浅双主题、动态光晕背景、滚动渐入、鼠标跟随光晕、数字滚动。

用法：
  python3 tools/build_site.py --site-url https://geek0ne.github.io/Awesome-Go-CN
"""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCKS = ROOT / "blocks.json"
OUT = ROOT / "site"

SKIP_ANCHORS = {"contents", "contribution", "license"}
SKIP_NAMES = {"目录", "贡献指南", "许可证"}

OG_IMAGE = "https://opengraph.githubassets.com/1/Geek0ne/Awesome-Go-CN"
REPO = "https://github.com/Geek0ne/Awesome-Go-CN"
UPSTREAM = "https://github.com/avelino/awesome-go"


# ---------------------------------------------------------------- 文本处理
def esc(s: str) -> str:
    return html.escape(s or "", quote=False)


LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
CODE_RE = re.compile(r"`([^`]+)`")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")


def md_inline(s: str) -> str:
    """转义 HTML 后还原行内 Markdown（链接/代码/粗体）。"""
    s = esc(s)
    s = LINK_RE.sub(r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = CODE_RE.sub(r"<code>\1</code>", s)
    s = BOLD_RE.sub(r"<strong>\1</strong>", s)
    return s


# ---------------------------------------------------------------- 解析结构
def _iter_entries(sec: dict):
    yield from sec["entries"]
    for sub in sec["subs"]:
        yield from sub["entries"]


def count_of(sec: dict) -> int:
    return len(sec["entries"]) + sum(len(s["entries"]) for s in sec["subs"])


def load_sections() -> tuple[list[dict], dict]:
    blocks = json.loads(BLOCKS.read_text(encoding="utf-8"))
    sections: list[dict] = []
    cur_l1 = ""
    cur: dict | None = None
    cur_sub: dict | None = None
    total = 0

    for b in blocks:
        if b["type"] == "heading":
            lv = b.get("level")
            if lv == 1:
                cur_l1 = b["text"]
                cur, cur_sub = None, None
            elif lv == 2:
                if b.get("anchor") in SKIP_ANCHORS or b["text"] in SKIP_NAMES:
                    cur, cur_sub = None, None
                    continue
                cur = {
                    "name": b["text"],
                    "anchor": b.get("anchor") or f"sec{len(sections)}",
                    "group": cur_l1,
                    "subs": [],
                    "entries": [],
                }
                sections.append(cur)
                cur_sub = None
            elif lv == 3 and cur is not None:
                cur_sub = {"name": b["text"], "entries": []}
                cur["subs"].append(cur_sub)
            continue

        if b["type"] != "entry" or cur is None:
            continue
        url = b.get("url", "")
        if not url.startswith("http"):
            continue
        item = {
            "name": b.get("name", "").strip(),
            "url": url,
            "desc": (b.get("desc") or "").strip(),
        }
        if cur_sub is not None:
            cur_sub["entries"].append(item)
        else:
            cur["entries"].append(item)
        total += 1

    stats = {
        "sections": len(sections),
        "entries": total,
        "translated": sum(
            1 for s in sections for e in _iter_entries(s)
            if re.search(r"[\u4e00-\u9fff]", e["desc"])
        ),
        "date": date.today().isoformat(),
    }
    return sections, stats


# ---------------------------------------------------------------- 样式
CSS = r"""
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}

:root{
  --bg:#04090c;
  --bg-2:#071016;
  --panel:rgba(255,255,255,.032);
  --panel-hi:rgba(255,255,255,.062);
  --border:rgba(255,255,255,.075);
  --border-hi:rgba(255,255,255,.16);
  --text:#e9f3f8;
  --text-2:#9db3bf;
  --text-3:#6a8492;
  --accent:#00d2f2;
  --accent-2:#6ee7d7;
  --accent-3:#7aa2ff;
  --glow:rgba(0,200,240,.34);
  --code:rgba(255,255,255,.07);
  --shadow:0 24px 60px -28px rgba(0,0,0,.85);
  --r:14px;
  --ease:cubic-bezier(.22,.68,.24,1);
  --max:1120px;
}
html[data-theme="light"]{
  --bg:#f6fafb;
  --bg-2:#eaf3f6;
  --panel:rgba(255,255,255,.72);
  --panel-hi:#ffffff;
  --border:rgba(10,36,48,.10);
  --border-hi:rgba(10,36,48,.20);
  --text:#0b1a21;
  --text-2:#47626f;
  --text-3:#7b929e;
  --accent:#0090b4;
  --accent-2:#0ba396;
  --accent-3:#3c6ede;
  --glow:rgba(0,144,180,.24);
  --code:rgba(10,36,48,.06);
  --shadow:0 24px 50px -30px rgba(10,40,55,.35);
}

html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{
  background:var(--bg);color:var(--text);line-height:1.68;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
    "Hiragino Sans GB","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;overflow-x:hidden;
  min-height:100vh;
}
a{color:inherit;text-decoration:none}
button{font-family:inherit}
code{
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  background:var(--code);padding:.12em .38em;border-radius:5px;font-size:.88em;
}
::selection{background:var(--glow);color:var(--text)}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:6px}

/* 背景层 */
.aurora,.noise{position:fixed;inset:0;pointer-events:none;z-index:0}
.aurora{
  background:
    radial-gradient(680px circle at 18% 12%,rgba(0,200,240,.16),transparent 62%),
    radial-gradient(760px circle at 84% 4%,rgba(110,231,215,.10),transparent 60%),
    radial-gradient(900px circle at 62% 88%,rgba(122,162,255,.07),transparent 62%);
  filter:blur(10px);
  animation:drift 26s var(--ease) infinite alternate;
}
@keyframes drift{
  from{transform:translate3d(0,0,0) scale(1)}
  to{transform:translate3d(2.5%,-2%,0) scale(1.06)}
}
.noise{
  opacity:.028;z-index:1;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}
html[data-theme="light"] .noise{opacity:.018}

.wrap{max-width:var(--max);margin:0 auto;padding:0 22px}
main,footer{position:relative;z-index:2}

/* 导航 */
.nav{
  position:sticky;top:0;z-index:50;
  border-bottom:1px solid transparent;
  transition:background .35s var(--ease),border-color .35s var(--ease),
    backdrop-filter .35s var(--ease);
}
.nav.scrolled{
  background:color-mix(in srgb,var(--bg) 78%,transparent);
  backdrop-filter:blur(16px) saturate(140%);
  -webkit-backdrop-filter:blur(16px) saturate(140%);
  border-bottom-color:var(--border);
}
@supports not (background:color-mix(in srgb,red,blue)){
  .nav.scrolled{background:rgba(4,9,12,.82)}
  html[data-theme="light"] .nav.scrolled{background:rgba(246,250,251,.85)}
}
.nav-inner{display:flex;align-items:center;gap:22px;height:64px}
.logo{display:flex;align-items:center;gap:11px;font-weight:700;font-size:15px;letter-spacing:-.01em}
.logo-mark{
  width:29px;height:29px;border-radius:9px;display:grid;place-items:center;
  background:linear-gradient(145deg,var(--accent),var(--accent-2));
  color:#03171d;font-family:ui-monospace,monospace;font-weight:800;font-size:15px;
  box-shadow:0 6px 18px -6px var(--glow);
  transition:transform .4s var(--ease);
}
.logo:hover .logo-mark{transform:rotate(-8deg) scale(1.06)}
.logo b{color:var(--accent);font-weight:700}
.links{display:flex;gap:6px;margin-left:auto;font-size:14px}
.links a{
  padding:7px 13px;border-radius:9px;color:var(--text-2);
  transition:color .25s,background .25s;
}
.links a:hover{color:var(--text);background:var(--panel)}
.links a.active{color:var(--text);background:var(--panel-hi)}
.theme{
  width:36px;height:36px;border-radius:10px;border:1px solid var(--border);
  background:var(--panel);color:var(--text-2);cursor:pointer;
  display:grid;place-items:center;transition:.3s var(--ease);
}
.theme:hover{color:var(--accent);border-color:var(--border-hi);transform:translateY(-1px)}
.theme svg{width:16px;height:16px;transition:transform .5s var(--ease)}
.theme:hover svg{transform:rotate(25deg)}

/* Hero */
.hero{padding:clamp(56px,9vw,104px) 0 clamp(44px,6vw,72px);text-align:center;position:relative}
.pill{
  display:inline-flex;align-items:center;gap:9px;
  padding:7px 15px 7px 11px;border-radius:999px;
  border:1px solid var(--border);background:var(--panel);
  font-size:12.8px;color:var(--text-2);letter-spacing:.01em;
  backdrop-filter:blur(8px);
}
.pill .dot{
  width:7px;height:7px;border-radius:50%;background:var(--accent-2);
  box-shadow:0 0 0 0 var(--glow);animation:pulse 2.6s var(--ease) infinite;
}
@keyframes pulse{
  0%{box-shadow:0 0 0 0 var(--glow)}
  60%{box-shadow:0 0 0 9px rgba(0,200,240,0)}
  100%{box-shadow:0 0 0 0 rgba(0,200,240,0)}
}
h1.hero-title{
  margin-top:26px;
  font-size:clamp(34px,6.4vw,66px);
  line-height:1.06;letter-spacing:-.038em;font-weight:800;
}
.grad{
  background:linear-gradient(96deg,var(--accent) 0%,var(--accent-2) 46%,var(--accent-3) 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
  background-size:200% 100%;
  animation:sheen 9s linear infinite;
}
@keyframes sheen{
  0%{background-position:0% 50%}
  100%{background-position:200% 50%}
}
.lead{
  margin:20px auto 0;max-width:720px;color:var(--text-2);
  font-size:clamp(14.5px,1.9vw,17px);line-height:1.75;
}
.lead a{color:var(--accent);border-bottom:1px solid transparent;transition:border-color .25s}
.lead a:hover{border-bottom-color:var(--accent)}

/* 搜索 */
.search{
  margin:34px auto 0;max-width:560px;position:relative;
  display:flex;align-items:center;gap:8px;
  padding:7px 7px 7px 16px;border-radius:14px;
  border:1px solid var(--border);background:var(--panel);
  transition:border-color .3s,box-shadow .35s,background .3s;
  backdrop-filter:blur(10px);
}
.search:focus-within{
  border-color:color-mix(in srgb,var(--accent) 55%,transparent);
  box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 12%,transparent),
             0 18px 44px -22px var(--glow);
  background:var(--panel-hi);
}
.search .ico{width:17px;height:17px;color:var(--text-3);flex:none}
.search input{
  flex:1;min-width:0;border:0;background:transparent;color:var(--text);
  font-size:14.5px;font-family:inherit;padding:8px 0;
}
.search input::placeholder{color:var(--text-3)}
.search input:focus{outline:none}
.search button{
  border:0;border-radius:10px;padding:9px 18px;cursor:pointer;
  background:linear-gradient(140deg,var(--accent),var(--accent-2));
  color:#03191f;font-weight:700;font-size:14px;
  transition:filter .25s,transform .25s var(--ease);
}
.search button:hover{filter:brightness(1.08);transform:translateY(-1px)}
.search button:active{transform:translateY(0) scale(.985)}

/* 统计 */
.stats{
  margin-top:44px;display:grid;
  grid-template-columns:repeat(4,minmax(0,1fr));
  gap:12px;max-width:660px;margin-left:auto;margin-right:auto;
}
.stat{
  padding:16px 10px;border-radius:12px;
  border:1px solid var(--border);background:var(--panel);
  transition:border-color .3s,transform .35s var(--ease),background .3s;
}
.stat:hover{border-color:var(--border-hi);transform:translateY(-2px);background:var(--panel-hi)}
.stat b{
  display:block;font-size:clamp(21px,3vw,27px);font-weight:800;
  letter-spacing:-.03em;line-height:1.2;
  font-variant-numeric:tabular-nums;
  background:linear-gradient(160deg,var(--text),var(--accent) 160%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
}
.stat span{font-size:12px;color:var(--text-3);letter-spacing:.04em}

/* 分区 */
.cats{padding-bottom:56px}
.sec-head{
  display:flex;align-items:baseline;gap:12px;
  margin:clamp(38px,5vw,56px) 0 20px;
}
.sec-head h2{font-size:clamp(18px,2.4vw,21px);letter-spacing:-.02em;font-weight:700}
.sec-head .num{
  font-size:12.5px;color:var(--text-3);
  padding:2px 9px;border-radius:999px;border:1px solid var(--border);
  background:var(--panel);font-variant-numeric:tabular-nums;
}
.sec-head::after{
  content:"";flex:1;height:1px;
  background:linear-gradient(90deg,var(--border),transparent);
}

/* 分类卡片 */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:11px}
.card{
  position:relative;overflow:hidden;isolation:isolate;
  display:flex;align-items:center;gap:10px;
  padding:15px 16px;border-radius:var(--r);
  border:1px solid var(--border);
  background:linear-gradient(170deg,var(--panel-hi),var(--panel));
  transition:transform .4s var(--ease),border-color .3s,box-shadow .4s var(--ease);
  box-shadow:0 1px 0 rgba(255,255,255,.03) inset;
}
html[data-theme="light"] .card{background:linear-gradient(170deg,#fff,var(--panel))}
.card::before{
  content:"";position:absolute;inset:0;z-index:-1;opacity:0;
  background:radial-gradient(220px circle at var(--mx,50%) var(--my,50%),
    color-mix(in srgb,var(--accent) 16%,transparent),transparent 62%);
  transition:opacity .35s;
}
.card:hover{
  transform:translateY(-3px);
  border-color:color-mix(in srgb,var(--accent) 40%,transparent);
  box-shadow:0 18px 40px -22px var(--glow),0 0 0 1px color-mix(in srgb,var(--accent) 9%,transparent) inset;
}
.card:hover::before{opacity:1}
.c-name{
  font-size:14.2px;font-weight:600;letter-spacing:-.01em;
  flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
.c-num{
  font-size:11.5px;color:var(--text-3);font-variant-numeric:tabular-nums;
  padding:1px 7px;border-radius:999px;background:var(--code);
  transition:color .3s,background .3s;
}
.card:hover .c-num{color:var(--accent);background:color-mix(in srgb,var(--accent) 12%,transparent)}
.c-arrow{
  font-size:13px;color:var(--text-3);opacity:0;transform:translateX(-5px);
  transition:.35s var(--ease);
}
.card:hover .c-arrow{opacity:1;transform:none;color:var(--accent)}

/* 分类页 */
.crumb{
  display:flex;align-items:center;gap:8px;flex-wrap:wrap;
  padding:26px 0 0;font-size:12.8px;color:var(--text-3);
}
.crumb a{color:var(--text-3);transition:color .25s}
.crumb a:hover{color:var(--accent)}
.crumb .sep{opacity:.45}
.crumb .cur{color:var(--text-2)}
.page-head{padding:14px 0 6px}
h1.title{
  font-size:clamp(28px,4.6vw,42px);letter-spacing:-.035em;line-height:1.16;
  font-weight:800;
}
h1.title .bar{
  display:block;width:52px;height:3px;margin-top:18px;border-radius:2px;
  background:linear-gradient(90deg,var(--accent),var(--accent-2),transparent);
}
.subtitle{margin-top:16px;color:var(--text-2);font-size:14.6px;max-width:780px;line-height:1.75}
.toolbar{
  margin:22px 0 4px;font-size:12.8px;color:var(--text-3);
  display:flex;align-items:center;gap:10px;
}
.toolbar::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--border),transparent)}

ul.items{list-style:none;margin-top:8px}
ul.items>li{
  position:relative;padding:13px 16px 13px 18px;border-radius:10px;
  border-bottom:1px solid var(--border);
  transition:background .3s var(--ease),transform .3s var(--ease);
}
ul.items>li:last-child{border-bottom:0}
ul.items>li::before{
  content:"";position:absolute;left:2px;top:50%;width:2px;height:0;
  transform:translateY(-50%);border-radius:2px;
  background:linear-gradient(180deg,var(--accent),var(--accent-2));
  transition:height .35s var(--ease);
}
ul.items>li:hover{background:var(--panel);transform:translateX(2px)}
ul.items>li:hover::before{height:58%}
ul.items .name{
  font-weight:700;font-size:14.8px;letter-spacing:-.01em;
  color:var(--text);
  transition:color .25s;
}
ul.items>li:hover .name{color:var(--accent)}
ul.items .desc{color:var(--text-2);font-size:13.6px;margin-top:3px;line-height:1.66}
h3.sub{
  display:flex;align-items:center;gap:10px;
  font-size:14.5px;font-weight:700;color:var(--accent);
  margin:34px 0 4px;letter-spacing:-.01em;
}
h3.sub::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,color-mix(in srgb,var(--accent) 25%,transparent),transparent)}

/* 分页 */
.pager{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:44px 0 16px;font-size:13.8px}
.pager a{
  padding:15px 18px;border-radius:12px;border:1px solid var(--border);
  background:var(--panel);transition:.35s var(--ease);
  display:flex;flex-direction:column;gap:3px;
}
.pager a:hover{
  border-color:color-mix(in srgb,var(--accent) 40%,transparent);
  background:var(--panel-hi);transform:translateY(-2px);
  box-shadow:0 16px 36px -24px var(--glow);
}
.pager small{color:var(--text-3);font-size:11.5px;letter-spacing:.03em}
.pager .next{text-align:right;align-items:flex-end}
.pager a[hidden]{visibility:hidden}

/* 搜索页 */
.result{padding:14px 16px;border-radius:10px;border-bottom:1px solid var(--border);transition:background .3s}
.result:hover{background:var(--panel)}
.result .name{font-weight:650;font-size:14.8px;color:var(--accent)}
.result .meta{color:var(--text-2);font-size:13.2px;margin-top:3px;line-height:1.6}
.empty{color:var(--text-3);padding:48px 0;text-align:center;font-size:14px}
mark{background:color-mix(in srgb,var(--accent) 22%,transparent);color:var(--text);padding:0 2px;border-radius:3px}

/* 回到顶部 */
.to-top{
  position:fixed;right:24px;bottom:24px;z-index:40;
  width:42px;height:42px;border-radius:12px;
  border:1px solid var(--border);background:var(--panel-hi);
  backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);
  color:var(--text-2);cursor:pointer;display:grid;place-items:center;
  opacity:0;transform:translateY(14px) scale(.94);pointer-events:none;
  transition:.4s var(--ease);box-shadow:var(--shadow);
}
.to-top.show{opacity:1;transform:none;pointer-events:auto}
.to-top:hover{color:var(--accent);border-color:var(--border-hi);transform:translateY(-2px)}
.to-top svg{width:17px;height:17px}

/* 页脚 */
footer{
  border-top:1px solid var(--border);margin-top:40px;
  padding:30px 0 46px;color:var(--text-3);font-size:12.8px;
}
.foot-inner{display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px}
.foot-inner a{transition:color .25s}
.foot-inner a:hover{color:var(--accent)}
.foot-inner .sp{flex:1}

/* 入场动画 */
.reveal{opacity:0;transform:translateY(18px);
  transition:opacity .8s var(--ease),transform .8s var(--ease)}
.reveal.in{opacity:1;transform:none}
.grid .card.reveal{transition-delay:calc(var(--i,0) * 22ms)}
/* 无 JS / 爬虫兜底：绝不能让内容因动画而不可见 */
.no-js .reveal{opacity:1!important;transform:none!important}

@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  .reveal{opacity:1!important;transform:none!important;transition:none!important}
  .aurora,.grad,.pill .dot{animation:none!important}
  *{transition-duration:.01ms!important}
}

@media (max-width:680px){
  .links a{padding:7px 9px;font-size:13px}
  .logo-text{display:none}
  .stats{grid-template-columns:repeat(2,1fr);gap:10px}
  .hero{padding-top:44px}
  .grid{grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:9px}
  .card{padding:13px 14px}
  ul.items>li{padding:12px 10px 12px 14px}
  .pager{grid-template-columns:1fr}
  .pager .next{align-items:flex-start;text-align:left}
}
"""

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='16' fill='%2300d2f2'/%3E"
    "%3Ctext x='32' y='45' font-size='36' font-family='monospace' "
    "font-weight='bold' text-anchor='middle' fill='%23041a20'%3EG%3C/text%3E%3C/svg%3E"
)

ICON_SEARCH = ('<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
               'stroke-width="2" stroke-linecap="round" aria-hidden="true">'
               '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.2-3.2"/></svg>')

ICON_SUN = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
            '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2'
            'M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')


# ---------------------------------------------------------------- 页面骨架
def page(*, title: str, desc: str, canonical: str, body: str, base: str = "",
         jsonld: str = "", keywords: str = "", noindex: bool = False,
         active: str = "") -> str:
    robots = ('<meta name="robots" content="noindex,follow">' if noindex
              else '<meta name="robots" content="index,follow,max-image-preview:large">')
    kw = f'<meta name="keywords" content="{esc(keywords)}">' if keywords else ""

    def nav_cls(k: str) -> str:
        return ' class="active"' if k == active else ""

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{kw}
{robots}
<meta name="author" content="Geek0ne">
<meta name="theme-color" content="#04090c">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Awesome Go 中文版">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{OG_IMAGE}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<link rel="icon" href="{FAVICON}">
<link rel="preload" href="{base}assets/style.css" as="style">
<link rel="stylesheet" href="{base}assets/style.css">
<script>
(function(){{var d=document.documentElement;d.classList.remove('no-js');
try{{d.dataset.theme=localStorage.getItem('agc-theme')||'dark';}}catch(e){{}}}})();
</script>
{jsonld}
</head>
<body>
<div class="aurora" aria-hidden="true"></div>
<div class="noise" aria-hidden="true"></div>

<header class="nav" id="nav"><div class="wrap nav-inner">
<a class="logo" href="{base}index.html">
<span class="logo-mark">G</span><span class="logo-text">Awesome Go&nbsp;<b>中文版</b></span>
</a>
<nav class="links">
<a href="{base}index.html"{nav_cls("home")}>分类</a>
<a href="{base}search.html"{nav_cls("search")}>搜索</a>
<a href="{REPO}" target="_blank" rel="noopener">GitHub</a>
</nav>
<button class="theme" id="themeBtn" aria-label="切换深浅色主题">{ICON_SUN}</button>
</div></header>

{body}

<footer><div class="wrap foot-inner">
<span>© {date.today().year} Awesome Go 中文版</span>
<a href="{REPO}" target="_blank" rel="noopener">仓库</a>
<a href="{UPSTREAM}" target="_blank" rel="noopener">上游 awesome-go</a>
<a href="{REPO}/blob/main/LICENSE" target="_blank" rel="noopener">MIT 许可</a>
<span class="sp"></span>
<span>内容译自 avelino/awesome-go，版权归原作者所有</span>
</div></footer>

<button class="to-top" id="toTop" aria-label="回到顶部">
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
 stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m18 15-6-6-6 6"/></svg>
</button>

<script>
(function(){{
  var nav=document.getElementById('nav');
  var toTop=document.getElementById('toTop');
  var onScroll=function(){{
    nav.classList.toggle('scrolled',window.scrollY>8);
    toTop.classList.toggle('show',window.scrollY>700);
  }};
  onScroll();addEventListener('scroll',onScroll,{{passive:true}});
  toTop.addEventListener('click',function(){{scrollTo({{top:0,behavior:'smooth'}});}});

  var btn=document.getElementById('themeBtn');
  btn.addEventListener('click',function(){{
    var cur=document.documentElement.dataset.theme==='light'?'dark':'light';
    document.documentElement.dataset.theme=cur;
    try{{localStorage.setItem('agc-theme',cur);}}catch(e){{}}
  }});

  var io=new IntersectionObserver(function(es){{
    es.forEach(function(e){{if(e.isIntersecting){{e.target.classList.add('in');io.unobserve(e.target);}}}});
  }},{{threshold:.12,rootMargin:'0px 0px -6% 0px'}});
  document.querySelectorAll('.reveal').forEach(function(el){{io.observe(el);}});

  /* 数字滚动：HTML 里已有真实值，JS 可用时才归零重播 */
  var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var nio=new IntersectionObserver(function(es){{
    es.forEach(function(e){{
      if(!e.isIntersecting)return;
      var el=e.target,target=parseInt(el.dataset.count,10)||0,t0=null;
      var step=function(ts){{
        if(!t0)t0=ts;
        var p=Math.min((ts-t0)/1100,1),k=1-Math.pow(1-p,3);
        el.textContent=Math.round(target*k).toLocaleString('en-US');
        if(p<1)requestAnimationFrame(step);
      }};
      requestAnimationFrame(step);nio.unobserve(el);
    }});
  }},{{threshold:.6}});
  var nums=document.querySelectorAll('[data-count]');
  if(reduce){{nums.forEach(function(n){{n.textContent=parseInt(n.dataset.count,10).toLocaleString('en-US');}});}}
  else{{nums.forEach(function(n){{n.textContent='0';nio.observe(n);}});}}

  /* 卡片鼠标跟随光晕 */
  document.addEventListener('mousemove',function(e){{
    var card=e.target.closest('.card');
    if(!card)return;
    var r=card.getBoundingClientRect();
    card.style.setProperty('--mx',(e.clientX-r.left)+'px');
    card.style.setProperty('--my',(e.clientY-r.top)+'px');
  }},{{passive:true}});
}})();
</script>
</body>
</html>"""


def item_li(e: dict, idx: int) -> str:
    d = f'<p class="desc">{md_inline(e["desc"])}</p>' if e["desc"] else ""
    return (f'<li class="reveal" style="--i:{min(idx, 12)}">'
            f'<a class="name" href="{esc(e["url"])}" target="_blank" '
            f'rel="noopener">{esc(e["name"])}</a>{d}</li>')


# ---------------------------------------------------------------- 首页
def build_index(sections: list[dict], stats: dict, site: str) -> str:
    tech = [s for s in sections if s["group"] == "Awesome Go 中文版"]
    res = [s for s in sections if s["group"] != "Awesome Go 中文版"]

    def grid(items, offset=0):
        return '<div class="grid">' + "\n".join(
            f'<a class="card reveal" style="--i:{(i + offset) % 12}" href="c/{s["anchor"]}.html">'
            f'<span class="c-name">{esc(s["name"])}</span>'
            f'<span class="c-num">{count_of(s)}</span>'
            f'<span class="c-arrow" aria-hidden="true">→</span></a>'
            for i, s in enumerate(items)) + "</div>"

    body = f"""<main>
<section class="hero"><div class="wrap">
<div class="pill reveal"><span class="dot"></span>每日自动同步 avelino/awesome-go</div>
<h1 class="hero-title reveal">Awesome Go <span class="grad">中文版</span></h1>
<p class="lead reveal">Go / Golang 生态优秀库、框架与工具的中文索引。全部条目已汉化，链接直达原项目，可作为学习路线与技术选型的参考。</p>
<form class="search reveal" action="search.html" method="get" role="search">
{ICON_SEARCH}
<input type="search" name="q" placeholder="搜索库名或用途，例如 gin、ORM、限流" aria-label="搜索">
<button type="submit">搜索</button>
</form>
<div class="stats reveal">
<div class="stat"><b data-count="{stats['sections']}">{stats['sections']}</b><span>个分类</span></div>
<div class="stat"><b data-count="{stats['entries']}">{stats['entries']:,}</b><span>个条目</span></div>
<div class="stat"><b>100%</b><span>中文描述</span></div>
<div class="stat"><b>每日</b><span>同步上游</span></div>
</div>
</div></section>

<section class="wrap cats">
<div class="sec-head reveal"><h2>技术分类</h2><span class="num">{len(tech)}</span></div>
{grid(tech)}
<div class="sec-head reveal"><h2>社区与资源</h2><span class="num">{len(res)}</span></div>
{grid(res, 6)}
</section>
</main>"""

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Awesome Go 中文版",
        "alternateName": "Awesome Go CN",
        "url": site or "/",
        "description": f"Go 生态 {stats['entries']} 个库、框架与工具的中文索引",
        "inLanguage": "zh-CN",
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{site}/search.html?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }, ensure_ascii=False, indent=1)

    return page(
        title=f"Awesome Go 中文版 - Go / Golang 生态库、框架、工具中文索引（{stats['entries']} 条）",
        desc=(f"Awesome Go 中文版收录 {stats['entries']} 个 Go 库、框架与工具，"
              f"覆盖 {stats['sections']} 个分类，全部附中文说明，每日同步上游 avelino/awesome-go。"),
        keywords="Go,Golang,Go 库,Go 框架,Go 工具,中文,awesome-go,Go 资源,Go 学习",
        canonical=f"{site}/", base="", active="home", body=body,
        jsonld=f'<script type="application/ld+json">\n{jsonld}\n</script>',
    )


# ---------------------------------------------------------------- 分类页
def build_section(sec: dict, idx: int, sections: list[dict], site: str) -> str:
    n = count_of(sec)
    names = [e["name"] for e in list(_iter_entries(sec))[:3]]
    sample = "、".join(names)
    desc = (f"{sec['name']}分类收录 {n} 个条目"
            + (f"，包括 {sample} 等" if sample else "")
            + "。内容来自 awesome-go 上游，已全部汉化并持续同步。")

    parts, i = [], 0
    if sec["entries"]:
        parts.append('<ul class="items">\n'
                     + "\n".join(item_li(e, i + k) for k, e in enumerate(sec["entries"]))
                     + "\n</ul>")
        i += len(sec["entries"])
    for sub in sec["subs"]:
        if not sub["entries"]:
            continue
        parts.append(f'<h3 class="sub reveal">{esc(sub["name"])}</h3>\n'
                     '<ul class="items">\n'
                     + "\n".join(item_li(e, i + k) for k, e in enumerate(sub["entries"]))
                     + "\n</ul>")
        i += len(sub["entries"])

    prev_s = sections[idx - 1] if idx > 0 else None
    next_s = sections[idx + 1] if idx + 1 < len(sections) else None
    pager = '<div class="pager">'
    if prev_s:
        pager += (f'<a href="{prev_s["anchor"]}.html"><small>← 上一分类</small>'
                  f'{esc(prev_s["name"])}</a>')
    else:
        pager += '<a hidden></a>'
    if next_s:
        pager += (f'<a class="next" href="{next_s["anchor"]}.html">'
                  f'<small>下一分类 →</small>{esc(next_s["name"])}</a>')
    pager += "</div>"

    body = f"""<main class="wrap">
<div class="crumb"><a href="../index.html">首页</a><span class="sep">/</span>
<span>{esc(sec["group"])}</span><span class="sep">/</span>
<span class="cur">{esc(sec["name"])}</span></div>
<div class="page-head">
<h1 class="title reveal">{esc(sec["name"])}<span class="bar"></span></h1>
<p class="subtitle reveal">{esc(desc)}</p>
</div>
<div class="toolbar">共 {n} 个条目 · 更新于 {date.today().isoformat()}</div>
{''.join(parts)}
{pager}
</main>"""

    items = list(_iter_entries(sec))
    jsonld_items = [{"@type": "ListItem", "position": i2, "name": e["name"],
                     "url": e["url"]} for i2, e in enumerate(items[:200], 1)]

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "CollectionPage", "name": f"{sec['name']} - Awesome Go 中文版",
             "description": desc, "url": f"{site}/c/{sec['anchor']}.html",
             "inLanguage": "zh-CN",
             "isPartOf": {"@type": "WebSite", "name": "Awesome Go 中文版",
                          "url": site or "/"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页", "item": f"{site}/"},
                {"@type": "ListItem", "position": 2, "name": sec["group"]},
                {"@type": "ListItem", "position": 3, "name": sec["name"],
                 "item": f"{site}/c/{sec['anchor']}.html"}]},
            {"@type": "ItemList", "name": f"{sec['name']} 项目列表",
             "numberOfItems": len(items), "itemListElement": jsonld_items},
        ],
    }, ensure_ascii=False, indent=1)

    return page(
        title=f"{sec['name']} - {n} 个 Go 库与工具 | Awesome Go 中文版",
        desc=desc,
        keywords=f"{sec['name']},Go,{sec['name']}库,Golang,中文,awesome-go",
        canonical=f"{site}/c/{sec['anchor']}.html",
        base="../", active="home", body=body,
        jsonld=f'<script type="application/ld+json">\n{jsonld}\n</script>',
    )


# ---------------------------------------------------------------- 搜索页
SEARCH_BODY = f"""<main class="wrap">
<div class="crumb"><a href="index.html">首页</a><span class="sep">/</span><span class="cur">搜索</span></div>
<div class="page-head">
<h1 class="title">搜索<span class="bar"></span></h1>
<p class="subtitle">在 3214 个条目中检索库名、描述与分类。</p>
</div>
<form class="search" id="sf" role="search" style="margin:26px 0 0;max-width:640px">
{ICON_SEARCH}
<input type="search" id="q" placeholder="例如 gin、ORM、限流、websocket" aria-label="搜索">
<button type="submit">搜索</button>
</form>
<div id="out"><p class="empty">输入关键词开始搜索</p></div>
</main>
<script>
const out=document.getElementById('out'),inp=document.getElementById('q');
let DATA=null;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
function hi(s,q){{s=String(s||'');if(!q)return esc(s);const i=s.toLowerCase().indexOf(q.toLowerCase());
  if(i<0)return esc(s);
  return esc(s.slice(0,i))+'<mark>'+esc(s.slice(i,i+q.length))+'</mark>'+esc(s.slice(i+q.length));}}
function render(q){{
  q=(q||'').trim();
  if(!q){{out.innerHTML='<p class="empty">输入关键词开始搜索</p>';return;}}
  const ql=q.toLowerCase();
  const hits=DATA.filter(d=>(d.n+' '+d.d+' '+d.c).toLowerCase().includes(ql)).slice(0,300);
  if(!hits.length){{out.innerHTML='<p class="empty">没有匹配「'+esc(q)+'」的条目</p>';return;}}
  out.innerHTML='<div class="toolbar">找到 '+hits.length+' 条'+(hits.length>=300?'（仅显示前 300）':'')+'</div>'+
    hits.map(d=>'<div class="result reveal"><a class="name" href="'+d.u+'" target="_blank" rel="noopener">'+
      hi(d.n,q)+'</a><div class="meta">'+hi(d.c,q)+' · '+hi(d.d,q)+'</div></div>').join('');
  requestAnimationFrame(()=>document.querySelectorAll('.result.reveal').forEach(el=>el.classList.add('in')));
}}
fetch('data.json').then(r=>r.json()).then(d=>{{DATA=d;
  const q=new URLSearchParams(location.search).get('q')||'';
  inp.value=q;render(q);}});
document.getElementById('sf').addEventListener('submit',e=>{{
  e.preventDefault();history.replaceState(null,'','?q='+encodeURIComponent(inp.value));render(inp.value);}});
inp.addEventListener('input',e=>render(e.target.value));
</script>"""


# ---------------------------------------------------------------- 404
NOT_FOUND_BODY = """<main class="wrap">
<div class="page-head" style="padding:96px 0 72px;text-align:center">
<h1 class="title" style="font-size:clamp(52px,10vw,96px);letter-spacing:-.05em">
<span class="grad">404</span></h1>
<p class="subtitle" style="margin:14px auto 0;max-width:520px">
这个页面不存在。可能是分类已重命名，或链接输入有误。</p>
<form class="search" action="search.html" method="get" role="search" style="margin:28px auto 0;max-width:460px">
<input type="search" name="q" placeholder="搜索你想找的 Go 库" aria-label="搜索">
<button type="submit">搜索</button>
</form>
<p style="margin-top:26px"><a href="index.html" style="color:var(--accent)">← 返回首页</a></p>
</div>
</main>"""


# ---------------------------------------------------------------- 输出
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-url", default="", help="站点绝对地址，用于 canonical/sitemap")
    args = ap.parse_args()
    site = args.site_url.rstrip("/")

    sections, stats = load_sections()
    if not sections:
        print("❌ blocks.json 中未解析到分类")
        return 1

    if OUT.exists():
        import shutil
        shutil.rmtree(OUT)
    (OUT / "c").mkdir(parents=True)
    (OUT / "assets").mkdir()

    (OUT / "assets" / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "index.html").write_text(build_index(sections, stats, site), encoding="utf-8")

    for i, sec in enumerate(sections):
        (OUT / "c" / f"{sec['anchor']}.html").write_text(
            build_section(sec, i, sections, site), encoding="utf-8")

    (OUT / "search.html").write_text(
        page(title="搜索 - Awesome Go 中文版",
             desc="在 Awesome Go 中文版的 3214 个 Go 库、框架与工具中快速检索。",
             canonical=f"{site}/search.html", base="", active="search",
             body=SEARCH_BODY, noindex=True),
        encoding="utf-8")

    (OUT / "404.html").write_text(
        page(title="页面不存在 - Awesome Go 中文版",
             desc="页面不存在，返回首页浏览 Go 库、框架与工具的中文索引。",
             canonical=f"{site}/404.html", base="", body=NOT_FOUND_BODY, noindex=True),
        encoding="utf-8")

    data = [{"n": e["name"], "u": e["url"], "d": e["desc"], "c": sec["name"]}
            for sec in sections for e in _iter_entries(sec)]
    (OUT / "data.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    urls = [f"{site}/"] + [f"{site}/c/{s['anchor']}.html" for s in sections]
    today = date.today().isoformat()
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        pr = "1.0" if u.rstrip("/") == site.rstrip("/") else "0.8"
        sitemap.append(f"  <url><loc>{esc(u)}</loc><lastmod>{today}</lastmod>"
                       f"<changefreq>daily</changefreq><priority>{pr}</priority></url>")
    sitemap.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")

    robots = ["User-agent: *", "Allow: /", "Disallow: /search.html"]
    if site:
        robots.append(f"\nSitemap: {site}/sitemap.xml")
    (OUT / "robots.txt").write_text("\n".join(robots) + "\n", encoding="utf-8")

    print(f"站点已生成: {OUT}")
    print(f"  分类页   : {len(sections)}")
    print(f"  条目总数 : {stats['entries']}")
    print(f"  含中文   : {stats['translated']}")
    print(f"  data.json: {(OUT / 'data.json').stat().st_size / 1024:.0f} KB")
    print(f"  sitemap  : {len(urls)} 个 URL")
    if not site:
        print("  ⚠️ 未指定 --site-url，canonical/sitemap 为相对路径")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
