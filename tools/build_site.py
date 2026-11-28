#!/usr/bin/env python3
"""从 blocks.json 生成服务端渲染的静态 SEO 站点。

背景：GitHub 仓库页的 README 由 React 异步加载，3214 条中文描述与 3340 个
外链不在初始 HTML 中，爬虫可见度极低。本脚本把同样的数据渲染成纯静态
HTML，每个分类一个独立 URL，附带完整 meta / canonical / JSON-LD / sitemap。

用法：
  python3 tools/build_site.py                      # 生成到 site/（相对 URL）
  python3 tools/build_site.py --site-url https://example.com   # 绝对 URL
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
    s = LINK_RE.sub(
        r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = CODE_RE.sub(r"<code>\1</code>", s)
    s = BOLD_RE.sub(r"<strong>\1</strong>", s)
    return s


# ---------------------------------------------------------------- 解析结构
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
            1 for s in sections
            for e in _iter_entries(s)
            if re.search(r"[\u4e00-\u9fff]", e["desc"])
        ),
        "date": date.today().isoformat(),
    }
    return sections, stats


def _iter_entries(sec: dict):
    yield from sec["entries"]
    for sub in sec["subs"]:
        yield from sub["entries"]


def count_of(sec: dict) -> int:
    return len(sec["entries"]) + sum(len(s["entries"]) for s in sec["subs"])


# ---------------------------------------------------------------- 样式
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#fff;--fg:#12181d;--muted:#5b6b76;--line:#e5ebef;--card:#f7fafc;
  --accent:#00a6cf;--accent-soft:#e6f7fb;--code:#f1f5f8;
  --shadow:0 1px 2px rgba(16,40,52,.06),0 8px 24px -12px rgba(16,40,52,.18);
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#0e1418;--fg:#e8eef2;--muted:#93a4af;--line:#1f2b33;--card:#131c22;
    --accent:#37c8e8;--accent-soft:#0d2b34;--code:#18232a;
    --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px -12px rgba(0,0,0,.6);
  }
}
html{scroll-behavior:smooth}
body{
  background:var(--bg);color:var(--fg);line-height:1.65;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
    "Hiragino Sans GB","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;
}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
code{
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  background:var(--code);padding:.1em .35em;border-radius:4px;font-size:.9em;
}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
header.site{
  position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 88%,transparent);
  backdrop-filter:blur(12px);border-bottom:1px solid var(--line);
}
header.site .wrap{display:flex;align-items:center;gap:18px;height:58px}
.brand{font-weight:700;font-size:15px;letter-spacing:-.01em;color:var(--fg);white-space:nowrap}
.brand span{color:var(--accent)}
nav.top{display:flex;gap:16px;margin-left:auto;font-size:14px}
nav.top a{color:var(--muted)}
nav.top a:hover{color:var(--accent)}
.hero{padding:64px 0 40px;text-align:center}
.hero h1{font-size:clamp(26px,4.4vw,42px);letter-spacing:-.02em;line-height:1.25}
.hero .lead{margin-top:14px;color:var(--muted);font-size:clamp(14px,2vw,17px);max-width:720px;margin-left:auto;margin-right:auto}
.stats{display:flex;justify-content:center;gap:clamp(20px,6vw,64px);margin-top:32px;flex-wrap:wrap}
.stat b{display:block;font-size:clamp(22px,3.6vw,30px);letter-spacing:-.02em;color:var(--accent)}
.stat small{color:var(--muted);font-size:12.5px}
.searchbar{margin:32px auto 0;max-width:520px;display:flex;gap:8px}
.searchbar input{
  flex:1;padding:11px 15px;border:1px solid var(--line);border-radius:10px;
  background:var(--card);color:var(--fg);font-size:14.5px;font-family:inherit;
}
.searchbar input:focus{outline:2px solid var(--accent-soft);border-color:var(--accent)}
.searchbar button{
  padding:11px 20px;border:0;border-radius:10px;background:var(--accent);color:#fff;
  font-size:14.5px;font-weight:600;cursor:pointer;font-family:inherit;
}
.searchbar button:hover{filter:brightness(1.06)}
section.block{padding:8px 0 56px}
h2.sec{font-size:19px;margin:36px 0 16px;letter-spacing:-.01em}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(196px,1fr));gap:12px}
.card{
  display:block;padding:15px 16px;border:1px solid var(--line);border-radius:12px;
  background:var(--card);color:var(--fg);transition:.16s ease;box-shadow:var(--shadow);
}
.card:hover{border-color:var(--accent);transform:translateY(-2px);text-decoration:none}
.card b{display:block;font-size:14.5px;font-weight:600;letter-spacing:-.01em}
.card small{color:var(--muted);font-size:12.5px}
.crumb{font-size:13px;color:var(--muted);padding:22px 0 0}
.crumb a{color:var(--muted)}
.crumb a:hover{color:var(--accent)}
main h1.title{font-size:clamp(24px,3.6vw,34px);margin:10px 0 8px;letter-spacing:-.02em}
.subtitle{color:var(--muted);font-size:14.5px;max-width:760px}
.toolbar{margin:18px 0 6px;font-size:13px;color:var(--muted)}
ul.items{list-style:none;margin-top:14px}
ul.items>li{padding:13px 0;border-bottom:1px solid var(--line)}
ul.items>li:last-child{border-bottom:0}
ul.items .name{font-weight:600;font-size:15px;letter-spacing:-.01em}
ul.items .desc{color:var(--muted);font-size:13.8px;margin-top:3px}
h3.sub{font-size:15.5px;margin:30px 0 2px;color:var(--accent);letter-spacing:-.01em}
.pager{display:flex;justify-content:space-between;gap:14px;margin:40px 0 10px;font-size:14px}
.pager a{max-width:48%;padding:12px 15px;border:1px solid var(--line);border-radius:10px;background:var(--card)}
.pager a:hover{border-color:var(--accent);text-decoration:none}
.pager small{display:block;color:var(--muted);font-size:11.5px}
.pager .next{text-align:right;margin-left:auto}
footer.site{border-top:1px solid var(--line);padding:30px 0 46px;color:var(--muted);font-size:13px}
footer.site .wrap{display:flex;flex-wrap:wrap;gap:8px 22px;align-items:center}
footer.site a{color:var(--muted)}
footer.site a:hover{color:var(--accent)}
.result{padding:13px 0;border-bottom:1px solid var(--line)}
.result .name{font-weight:600}
.result .meta{color:var(--muted);font-size:12.5px}
.empty{color:var(--muted);padding:36px 0;text-align:center}
mark{background:var(--accent-soft);color:inherit;padding:0 2px;border-radius:3px}
@media (max-width:640px){
  nav.top{display:none}
  .hero{padding:40px 0 28px}
  ul.items .desc{font-size:13.2px}
}
"""

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%2300a6cf'/%3E"
    "%3Ctext x='32' y='44' font-size='34' font-family='monospace' "
    "font-weight='bold' text-anchor='middle' fill='white'%3EG%3C/text%3E%3C/svg%3E"
)


# ---------------------------------------------------------------- 页面骨架
def page(*, title: str, desc: str, canonical: str, body: str,
         jsonld: str = "", keywords: str = "", noindex: bool = False) -> str:
    robots = ('<meta name="robots" content="noindex,follow">' if noindex
              else '<meta name="robots" content="index,follow,max-image-preview:large">')
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{f'<meta name="keywords" content="{esc(keywords)}">' if keywords else ''}
{robots}
<meta name="author" content="Geek0ne">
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
<link rel="stylesheet" href="/assets/style.css">
{jsonld}
</head>
<body>
<header class="site"><div class="wrap">
<a class="brand" href="/">Awesome Go <span>中文版</span></a>
<nav class="top">
<a href="/">首页</a>
<a href="/search.html">搜索</a>
<a href="{REPO}" target="_blank" rel="noopener">GitHub</a>
</nav>
</div></header>
{body}
<footer class="site"><div class="wrap">
<span>© {date.today().year} Awesome Go 中文版</span>
<a href="{REPO}" target="_blank" rel="noopener">仓库</a>
<a href="{UPSTREAM}" target="_blank" rel="noopener">上游 awesome-go</a>
<a href="{REPO}/blob/main/LICENSE" target="_blank" rel="noopener">MIT 许可</a>
<span>内容译自 avelino/awesome-go，版权归原作者</span>
</div></footer>
</body>
</html>"""


def item_li(e: dict) -> str:
    d = f'<p class="desc">{md_inline(e["desc"])}</p>' if e["desc"] else ""
    return (f'<li><a class="name" href="{esc(e["url"])}" target="_blank" '
            f'rel="noopener">{esc(e["name"])}</a>{d}</li>')


# ---------------------------------------------------------------- 首页
def build_index(sections: list[dict], stats: dict, site: str) -> str:
    cards = "\n".join(
        f'<a class="card" href="/c/{s["anchor"]}.html">'
        f'<b>{esc(s["name"])}</b><small>{count_of(s)} 个项目</small></a>'
        for s in sections)

    tech = [s for s in sections if s["group"] == "Awesome Go 中文版"]
    res = [s for s in sections if s["group"] != "Awesome Go 中文版"]

    def grid(items):
        return '<div class="grid">' + "\n".join(
            f'<a class="card" href="/c/{s["anchor"]}.html">'
            f'<b>{esc(s["name"])}</b><small>{count_of(s)} 个条目</small></a>'
            for s in items) + "</div>"

    body = f"""<main class="wrap">
<div class="hero">
<h1>Awesome Go 中文版</h1>
<p class="lead">Go / Golang 生态优秀库、框架与工具的中文索引。全部条目已汉化，链接直达原项目，每日与上游 <a href="{UPSTREAM}" target="_blank" rel="noopener">avelino/awesome-go</a> 同步。</p>
<div class="stats">
<div class="stat"><b>{stats["sections"]}</b><small>个分类</small></div>
<div class="stat"><b>{stats["entries"]:,}</b><small>个条目</small></div>
<div class="stat"><b>100%</b><small>中文描述</small></div>
<div class="stat"><b>每日</b><small>同步上游</small></div>
</div>
<form class="searchbar" action="/search.html" method="get" role="search">
<input type="search" name="q" placeholder="搜索库名或用途，例如 gin、ORM、限流" aria-label="搜索">
<button type="submit">搜索</button>
</form>
</div>
<section class="block">
<h2 class="sec">技术分类（{len(tech)}）</h2>
{grid(tech)}
</section>
<section class="block">
<h2 class="sec">社区与资源（{len(res)}）</h2>
{grid(res)}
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
        canonical=f"{site}/",
        body=body,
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

    parts = []
    if sec["entries"]:
        parts.append('<ul class="items">\n'
                     + "\n".join(item_li(e) for e in sec["entries"])
                     + "\n</ul>")
    for sub in sec["subs"]:
        if not sub["entries"]:
            continue
        parts.append(f'<h3 class="sub">{esc(sub["name"])}</h3>\n'
                     '<ul class="items">\n'
                     + "\n".join(item_li(e) for e in sub["entries"])
                     + "\n</ul>")

    prev_s = sections[idx - 1] if idx > 0 else None
    next_s = sections[idx + 1] if idx + 1 < len(sections) else None
    pager = '<div class="pager">'
    if prev_s:
        pager += (f'<a href="/c/{prev_s["anchor"]}.html"><small>← 上一分类</small>'
                  f'{esc(prev_s["name"])}</a>')
    if next_s:
        pager += (f'<a class="next" href="/c/{next_s["anchor"]}.html">'
                  f'<small>下一分类 →</small>{esc(next_s["name"])}</a>')
    pager += "</div>"

    body = f"""<main class="wrap">
<div class="crumb"><a href="/">首页</a> / {esc(sec["group"])} / {esc(sec["name"])}</div>
<h1 class="title">{esc(sec["name"])}</h1>
<p class="subtitle">{esc(desc)}</p>
<div class="toolbar">共 {n} 个条目 · 数据更新于 {date.today().isoformat()}</div>
{''.join(parts)}
{pager}
</main>"""

    items = list(_iter_entries(sec))
    jsonld_items = [{
        "@type": "ListItem",
        "position": i,
        "name": e["name"],
        "url": e["url"],
    } for i, e in enumerate(items[:200], 1)]

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "name": f"{sec['name']} - Awesome Go 中文版",
                "description": desc,
                "url": f"{site}/c/{sec['anchor']}.html",
                "inLanguage": "zh-CN",
                "isPartOf": {"@type": "WebSite", "name": "Awesome Go 中文版",
                             "url": site or "/"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页",
                     "item": f"{site}/"},
                    {"@type": "ListItem", "position": 2, "name": sec["group"]},
                    {"@type": "ListItem", "position": 3, "name": sec["name"],
                     "item": f"{site}/c/{sec['anchor']}.html"},
                ],
            },
            {"@type": "ItemList", "name": f"{sec['name']} 项目列表",
             "numberOfItems": len(items), "itemListElement": jsonld_items},
        ],
    }, ensure_ascii=False, indent=1)

    return page(
        title=f"{sec['name']} - {n} 个 Go 库与工具 | Awesome Go 中文版",
        desc=desc,
        keywords=f"{sec['name']},Go,{sec['name']}库,Golang,中文,awesome-go",
        canonical=f"{site}/c/{sec['anchor']}.html",
        body=body,
        jsonld=f'<script type="application/ld+json">\n{jsonld}\n</script>',
    )


# ---------------------------------------------------------------- 搜索页
SEARCH_BODY = """<main class="wrap">
<div class="crumb"><a href="/">首页</a> / 搜索</div>
<h1 class="title">搜索</h1>
<p class="subtitle">在 3214 个条目中检索库名、描述与分类。</p>
<form class="searchbar" id="sf" role="search" style="margin-left:0">
<input type="search" id="q" placeholder="例如 gin、ORM、限流、websocket" aria-label="搜索">
<button type="submit">搜索</button>
</form>
<div id="out"><p class="empty">输入关键词开始搜索</p></div>
</main>
<script>
const out=document.getElementById('out'),inp=document.getElementById('q');
let DATA=null;
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function hi(s,q){if(!q)return esc(s);const i=s.toLowerCase().indexOf(q.toLowerCase());
  if(i<0)return esc(s);
  return esc(s.slice(0,i))+'<mark>'+esc(s.slice(i,i+q.length))+'</mark>'+esc(s.slice(i+q.length));}
function render(q){
  q=(q||'').trim();
  if(!q){out.innerHTML='<p class="empty">输入关键词开始搜索</p>';return;}
  const ql=q.toLowerCase();
  const hits=DATA.filter(d=>(d.n+' '+d.d+' '+d.c).toLowerCase().includes(ql)).slice(0,300);
  if(!hits.length){out.innerHTML='<p class="empty">没有匹配「'+esc(q)+'」的条目</p>';return;}
  out.innerHTML='<div class="toolbar">找到 '+hits.length+' 条'+(hits.length>=300?'（仅显示前 300）':'')+'</div>'+
    hits.map(d=>'<div class="result"><a class="name" href="'+d.u+'" target="_blank" rel="noopener">'+
      hi(d.n,q)+'</a><div class="meta">'+hi(d.c,q)+' · '+hi(d.d,q)+'</div></div>').join('');
}
fetch('/data.json').then(r=>r.json()).then(d=>{DATA=d;
  const q=new URLSearchParams(location.search).get('q')||'';
  inp.value=q;render(q);});
document.getElementById('sf').addEventListener('submit',e=>{
  e.preventDefault();history.replaceState(null,'','?q='+encodeURIComponent(inp.value));render(inp.value);});
inp.addEventListener('input',e=>render(e.target.value));
</script>"""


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
    # 禁用 Jekyll，避免 GitHub Pages 忽略特殊文件并加快构建
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "index.html").write_text(
        build_index(sections, stats, site), encoding="utf-8")

    for i, sec in enumerate(sections):
        (OUT / "c" / f"{sec['anchor']}.html").write_text(
            build_section(sec, i, sections, site), encoding="utf-8")

    (OUT / "search.html").write_text(
        page(title="搜索 - Awesome Go 中文版",
             desc="在 Awesome Go 中文版的 3214 个 Go 库、框架与工具中快速检索。",
             canonical=f"{site}/search.html", body=SEARCH_BODY, noindex=True),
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
        sitemap.append(f"  <url><loc>{esc(u)}</loc><lastmod>{today}</lastmod>"
                       f"<changefreq>daily</changefreq>"
                       f"<priority>{'1.0' if u.rstrip('/') == site.rstrip('/') else '0.8'}</priority></url>")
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
