#!/usr/bin/env python3
"""Classbook builder — turns classbook.json + each unit's content.html into a static site.

    python build.py              # build everything (home + every ready unit)
    python build.py 02 home      # build only some pages

No dependencies beyond the Python standard library. Output is plain HTML/CSS/JS that works
offline (double-click index.html) and on GitHub Pages.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "classbook.json"), encoding="utf-8"))
LANGS = CFG.get("languages", {"py": "Python"})
LANG_RE = "|".join(map(re.escape, LANGS)) or "py"

ICONS = {
    "learn": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 5.5C5 4 8.5 4 12 6c3.5-2 7-2 10-.5V19c-3-1.5-6.5-1.5-10 .5-3.5-2-7-2-10-.5z"/><path d="M12 6v13.5"/></svg>',
    "practice": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M2.5 8.5h19M7 13l-2 2 2 2M11 17h5"/></svg>',
    "sheet": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 17.5h7M17.5 14v7"/></svg>',
    "search": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 6h16M4 12h16M4 18h16"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "level": '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="3" y="15" width="3.2" height="6" rx="1"/><rect x="8.5" y="11" width="3.2" height="10" rx="1"/><rect x="14" y="7" width="3.2" height="14" rx="1"/><rect x="19.5" y="3" width="2.5" height="18" rx="1" opacity=".35"/></svg>',
    "steps": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01"/></svg>',
    "arrowr": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "arrowl": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
    "spark": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 3c.5 4 2 5.5 6 6-4 .5-5.5 2-6 6-.5-4-2-5.5-6-6 4-.5 5.5-2 6-6zM18.5 15.5c.2 1.6.9 2.3 2.5 2.5-1.6.2-2.3.9-2.5 2.5-.2-1.6-.9-2.3-2.5-2.5 1.6-.2 2.3-.9 2.5-2.5z"/></svg>',
    "book": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/></svg>',
    "flask": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 3h6M10 3v6L4.5 19a1.5 1.5 0 0 0 1.3 2h12.4a1.5 1.5 0 0 0 1.3-2L14 9V3"/></svg>',
    "grid": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/></svg>',
}

LOGO = '''<svg viewBox="0 0 40 40"><rect x="7" y="6" width="26" height="30" rx="3" fill="none" stroke="currentColor" stroke-width="2.4"/>
<path d="M12 6v30" stroke="currentColor" stroke-width="2.2"/><circle cx="23" cy="17" r="5" fill="var(--green)" stroke="currentColor" stroke-width="2"/>
<path d="M17 27h11" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><circle cx="33" cy="7" r="3" fill="var(--c-orange)" stroke="currentColor" stroke-width="1.5"/></svg>'''


def esc(s):
    return html.escape(s, quote=False)


def dedent(s):
    lines = s.strip("\n").split("\n")
    ind = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
    return "\n".join(l[ind:] for l in lines).rstrip()


def attr(attrs, k, d=""):
    m = re.search(rf'{k}="([^"]*)"', attrs)
    return m.group(1) if m else d


# ------------------------------------------------------------------ page shell
def topbar(root):
    tabs = [("learn", "Learn"), ("practice", "Practice"), ("code", "Code Lab"), ("sheet", "Cheatsheet")]
    t = "".join(f'<a class="tab{" on" if k == "learn" else ""}" data-view="{k}" href="{root}index.html">{ICONS[k]}<span>{n}</span></a>' for k, n in tabs)
    a, b = (CFG.get("brand") or [CFG["title"], ""])[:2]
    credit = CFG.get("credit_short") or ["open classbook", CFG.get("subject", "")]
    return f'''<header class="topbar">
  <button class="iconbtn burger" data-act="burger" aria-label="menu">{ICONS["menu"]}</button>
  <a class="brand" href="{root}index.html">{LOGO}<span>{esc(a)} <mark>{esc(b)}</mark></span></a>
  <nav class="tabs">{t}</nav>
  <div class="search" data-act="search">{ICONS["search"]}<span>Search lessons &amp; formulas…</span><kbd>Ctrl K</kbd></div>
  <div class="topkeys"><span class="stepk"><span class="kbd">←</span><span class="kbd">→</span> step ·</span> hover symbols</div>
  <button class="iconbtn" data-act="theme" aria-label="dark mode">{ICONS["moon"]}</button>
  <div class="credit"><div class="av">{esc(CFG.get("avatar", "✦"))}</div><div>{esc(credit[0])}<b>{esc(credit[1])}</b></div></div>
</header>'''


def head(title, root):
    pal = CFG.get("palette") or {}
    style = "".join(f"--{k}:{v};" for k, v in pal.items())
    desc = esc(CFG.get("description", CFG["title"]))
    return f'''<!DOCTYPE html>
<html lang="{CFG.get("lang", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{desc}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{desc}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Crect x='7' y='5' width='26' height='30' rx='4' fill='%23cfe3b2' stroke='%231d1b18' stroke-width='3'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{root}assets/katex/katex.min.css">
<link rel="stylesheet" href="{root}assets/css/feedback.css">
<link rel="stylesheet" href="{root}assets/css/style.css">{f"<style>:root{{{style}}}</style>" if style else ""}
<script>try{{document.documentElement.dataset.theme=JSON.parse(localStorage.getItem("{CFG.get("key", "classbook")}.theme"))||"light"}}catch(e){{}}</script>
</head>'''


def scripts(root, extra):
    return "\n".join(f'<script src="{s}"></script>' for s in [
        f"{root}assets/katex/katex.min.js", f"{root}assets/katex/auto-render.min.js", f"{root}assets/js/course.js",
        f"{root}assets/js/plot.js", f"{root}assets/js/symbols-common.js", *extra, f"{root}assets/js/app.js", f"{root}feedback-config.js", *(["lesson-meta.js"] if root != "./" else []), f"{root}assets/js/feedback.js"])


# ------------------------------------------------------------------ macros
def codebox(blocks):
    """blocks: list of (lang, code, filename)."""
    if not blocks:
        return ""
    tabs = "".join(f'<button data-lang="{l}" data-file="{fn or ""}" class="{"on" if i == 0 else ""}">{esc(LANGS.get(l, l))}</button>'
                   for i, (l, c, fn) in enumerate(blocks))
    pres = "".join(f'<pre data-lang="{l}"{"" if i == 0 else " hidden"}><code>{esc(c)}</code></pre>' for i, (l, c, fn) in enumerate(blocks))
    return f'<div class="codebox"><div class="cb-tabs">{tabs}<span class="fn">{blocks[0][2] or ""}</span><button class="copy">copy</button></div>{pres}</div>'


LINK_KINDS = {  # kind: (css class, default label, icon, arrow on the right?)
    "lab": ("lab", "THE LABORATORY · OPEN THE LAB PAGE", "flask", True),
    "project": ("project", "RELATED · THE PROJECT", "grid", True),
    "back": ("back", "THE THEORY · BACK TO THE LESSON", "arrowl", False),
    "note": ("note", "GO DEEPER", "book", True),
}


def expand(body, codedir):
    def read(fn):
        p = os.path.join(codedir, fn)
        if not os.path.exists(p):
            print(f"  ! code file not found: {p}")
            return f"# file not found: {fn}"
        with open(p, encoding="utf-8") as f:
            return f.read().rstrip()

    def lang_blocks(inner):
        return [(m.group(1), dedent(m.group(2)), None) for m in re.finditer(rf"<({LANG_RE})>(.*?)</\1>", inner, re.S)]

    def make_code(attrs, inner):
        blocks = [(l, read(attr(attrs, l)), attr(attrs, l)) for l in LANGS if attr(attrs, l)]
        return codebox(blocks + lang_blocks(inner))

    def x_f(m):
        attrs, inner = m.group(1), m.group(2)
        name, tag = attr(attrs, "name", "Formula"), attr(attrs, "tag", "FORMULA")
        note = re.search(r"<note>(.*?)</note>", inner, re.S)
        tex = re.sub(rf"<(note|{LANG_RE})>.*?</\1>", "", inner, flags=re.S).strip()
        out = (f'<div class="formula" data-name="{html.escape(name)}"><div class="f-head"><span class="t">{tag}</span>{name}'
               f'<span class="hint">hover the symbols ↓</span></div><div class="tex">{tex}</div>')
        if note:
            out += f'<div class="f-note">{note.group(1).strip()}</div>'
        return out + codebox(lang_blocks(inner)) + "</div>"

    def x_ex(m):
        attrs, inner = m.group(1), m.group(2)
        hint, sol = re.search(r"<hint>(.*?)</hint>", inner, re.S), re.search(r"<sol>(.*?)</sol>", inner, re.S)
        q = re.sub(r"<(hint|sol)>.*?</\1>", "", inner, flags=re.S).strip()
        tol = f' data-tol="{attr(attrs, "tol")}"' if attr(attrs, "tol") else ""
        out = (f'<div class="ex" id="{attr(attrs, "id")}" data-ans="{attr(attrs, "ans")}"{tol}><div class="ex-h">EXERCISE <span class="lvl">{attr(attrs, "lvl", "Basic")}</span></div>'
               f'<div class="ex-q">{q}</div><div class="ex-in"><input placeholder="your answer"> <button class="btn go check">Check</button><span class="ex-res"></span></div>')
        if hint:
            out += f"<details><summary>Hint</summary>{hint.group(1).strip()}</details>"
        if sol:
            out += f"<details><summary>Full solution</summary>{sol.group(1).strip()}</details>"
        return out + "</div>"

    def x_mcq(m):
        attrs, inner = m.group(1), m.group(2)
        why = re.search(r"<why>(.*?)</why>", inner, re.S)
        opts = re.findall(r'<opt(?: id="([^"]*)")?>(.*?)</opt>', inner, re.S)
        q = re.sub(r"<(opt|why)[^>]*>.*?</\1>", "", inner, flags=re.S).strip()
        ans = attr(attrs, "answer", "a")
        bt = "".join(f'<button class="mcq-o" data-k="{oid or chr(97 + i)}"><i>{(oid or chr(97 + i)).upper()}</i><span>{t.strip()}</span></button>'
                     for i, (oid, t) in enumerate(opts))
        out = (f'<div class="ex mcq" id="{attr(attrs, "id")}" data-mcq="{ans}"><div class="ex-h">QUICK CHECK <span class="lvl">{attr(attrs, "lvl", "Basic")}</span></div>'
               f'<div class="ex-q">{q}</div><div class="mcq-opts">{bt}</div><span class="ex-res"></span>')
        if why:
            out += f'<details class="mcq-why"><summary>Why</summary>{why.group(1).strip()}</details>'
        return out + "</div>"

    def x_link(m):
        attrs, text = m.group(1), m.group(2).strip()
        cls, label, icon, right = LINK_KINDS.get(attr(attrs, "kind", "note"), LINK_KINDS["note"])
        label = attr(attrs, "label", label)
        inner = f'<span><small>{label}</small>{text}</span>'
        return (f'<a class="xlink {cls}" href="{attr(attrs, "href")}">' +
                (f'{ICONS[icon]}{inner}{ICONS["arrowr"]}' if right else f'{ICONS["arrowl"]}{inner}{ICONS["book"]}') + "</a>")

    def x_steps(m):
        attrs, inner = m.group(1), m.group(2)
        steps = re.findall(r"<step>(.*?)</step>", inner, re.S)
        lis = "".join(f"<li>{s.strip()}</li>" for s in steps)
        start = ' data-start="all"' if attr(attrs, "start") == "all" else ""
        return (f'<div class="xsteps" data-delay="{attr(attrs, "delay", "1.6")}"{start}><div class="xs-h">{ICONS["steps"][:4]} width="14" height="14"{ICONS["steps"][4:]}'
                f'<span>{esc(attr(attrs, "title", "STEP BY STEP")).upper()}</span><span class="sp"></span><span class="xs-n"></span></div><ol>{lis}</ol>'
                '<div class="xs-btns"><button class="btn xs-prev">◀</button><button class="btn primary xs-next">next step ▶</button>'
                '<button class="btn xs-play">▶ play</button><button class="btn xs-all">show all</button></div></div>')

    def x_think(m):
        return f'<div class="oral">{m.group(1).strip()}</div>'

    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)   # comments may hold example macros
    body = re.sub(r"<x-code([^>]*?)/>", lambda m: make_code(m.group(1), ""), body)
    body = re.sub(r"<x-code([^>]*)>(.*?)</x-code>", lambda m: make_code(m.group(1), m.group(2)), body, flags=re.S)
    body = re.sub(r"<x-f([^>]*)>(.*?)</x-f>", x_f, body, flags=re.S)
    body = re.sub(r"<x-link([^>]*)>(.*?)</x-link>", x_link, body, flags=re.S)
    body = re.sub(r"<x-steps([^>]*)>(.*?)</x-steps>", x_steps, body, flags=re.S)
    body = re.sub(r"<x-mcq([^>]*)>(.*?)</x-mcq>", x_mcq, body, flags=re.S)
    body = re.sub(r"<x-ex([^>]*)>(.*?)</x-ex>", x_ex, body, flags=re.S)
    body = re.sub(r"<x-think>(.*?)</x-think>", x_think, body, flags=re.S)
    return body


# ------------------------------------------------------------------ pages
def sections_of(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return [(attr(m.group(1), "data-short") or attr(m.group(1), "data-title")) for m in re.finditer(r'<section class="lesson"([^>]*)>', text)]


def unit_label(u):
    return u.get("label") or (u["id"] + ".")


def lesson_page(u):
    root = "../"
    folder = os.path.join(ROOT, u["folder"])
    src = open(os.path.join(folder, u.get("content", "content.html")), encoding="utf-8").read()
    cd = os.path.join(folder, "code")
    body = expand(src, cd if os.path.isdir(cd) else folder)
    js = [u.get("widgets", "widgets.js")] if os.path.exists(os.path.join(folder, u.get("widgets", "widgets.js"))) else []
    prefix = unit_label(u) + " "
    langs = " and ".join(LANGS.values())
    page = head(f'{prefix}{u["name"]} · {CFG["title"]}', root) + f'''
<body data-unit="{u["id"]}" data-root="{root}">
{topbar(root)}
<div class="layout">
  <aside class="sidebar"><nav class="tree"></nav><div class="progress"></div></aside>
  <main class="main">
    <div class="stepper learnonly"><div class="stepper-h">IN THIS UNIT <small id="stepper-n"></small></div><div class="dots"></div></div>
    <div class="card">
      <div class="crumbs"><span>{esc(prefix + u["name"])}</span><span class="sep">/</span><span id="crumb-sub"></span></div>
      <div class="learnonly">
        <div class="titlebar"><h1 id="title"></h1>
          <div class="badges"><span class="badge y" id="b-time">{ICONS["clock"]} </span><span class="badge g" id="b-level">{ICONS["level"]} </span><span class="badge p" id="b-steps">{ICONS["steps"]} </span></div>
        </div>
        <p class="subtitle" id="subtitle"></p>
        {body}
      </div>
      <div class="view v-practice"><h1 style="margin:6px 0 2px">Practice</h1><p class="subtitle">Every exercise and quick check of this unit in one place. Numbers are checked to about 1%; fractions like 1/3 are accepted.</p></div>
      <div class="view v-code"><h1 style="margin:6px 0 2px">Code Lab</h1><p class="subtitle">Every {esc(langs)} snippet of this unit. Full, tested files are in the <code>code</code> folder next to this page.</p></div>
      <div class="view v-sheet"><h1 style="margin:6px 0 2px">Cheatsheet</h1><p class="subtitle">All the formulas and definitions of this unit. Hover any symbol for its name, meaning and code.</p></div>
    </div>
  </main>
  <aside class="right learnonly">
    <div class="rcard">
      <div class="rtop"><span id="r-step"></span><span class="badge" id="r-badge"></span></div>
      <h2 id="r-title"></h2>
      <div id="r-body"></div>
      <div class="keyidea" id="r-key">{ICONS["spark"]}<b>KEY IDEA</b><span id="r-key-t"></span></div>
      <div class="navbtns"><button class="btn back" id="r-back">{ICONS["arrowl"]} Back</button><button class="btn next" id="r-next"><span id="r-next-t">Next</span>{ICONS["arrowr"]}</button></div>
    </div>
    <div class="rcard"><div class="rtop">YOU'LL LEARN</div><ul class="learn" id="r-learn"></ul></div>
  </aside>
</div>
{scripts(root, js)}
</body></html>'''
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(page)
    print("  built", u["folder"] + "/index.html", f"({len(page) // 1024} KB, {len(sections_of(src))} lessons)")


def home_page():
    root = "./"
    body = open(os.path.join(ROOT, "home.html"), encoding="utf-8").read()
    extra = ["home-widgets.js"] if os.path.exists(os.path.join(ROOT, "home-widgets.js")) else []
    page = head(f'{CFG["title"]}' + (f' · {CFG["subtitle"]}' if CFG.get("subtitle") else ""), root) + f'''
<body data-root="{root}">
{topbar(root)}
<div class="layout home">
  <aside class="sidebar"><nav class="tree"></nav><div class="progress"></div></aside>
  <main class="main">{expand(body, ROOT)}</main>
</div>
{scripts(root, extra + [f"{root}assets/js/home.js"])}
</body></html>'''
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(page)
    print("  built index.html")


def course_js():
    units = []
    for u in CFG["units"]:
        v = {k: u[k] for k in ("id", "name", "part", "color", "label", "blurb", "folder") if k in u}
        v["status"] = "ready" if u.get("status", "ready") == "ready" and u.get("folder") and \
            os.path.exists(os.path.join(ROOT, u["folder"], u.get("content", "content.html"))) else "soon"
        if v["status"] == "ready":
            v["subs"] = sections_of(open(os.path.join(ROOT, u["folder"], u.get("content", "content.html")), encoding="utf-8").read())
        units.append(v)
    data = {"title": CFG["title"], "key": CFG.get("key", "classbook"), "languages": LANGS, "units": units}
    open(os.path.join(ROOT, "assets", "js", "course.js"), "w", encoding="utf-8").write(
        "/* generated by build.py from classbook.json — edit classbook.json, not this file */\nwindow.COURSE = " +
        json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    return units


if __name__ == "__main__":
    which = sys.argv[1:]
    print(f'Classbook · {CFG["title"]}')
    units = course_js()
    if not which or "home" in which:
        home_page()
    for u, v in zip(CFG["units"], units):
        if v["status"] == "ready" and (not which or u["id"] in which):
            lesson_page(u)
    print("done — open index.html in a browser")
