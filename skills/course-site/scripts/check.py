#!/usr/bin/env python3
"""Check a classbook before publishing: builds it, then looks for the mistakes that break pages.

    python check.py ./my-course

Reports: undefined hover symbols (\\h{key}), widgets used but not defined, exercises without an
answer, multiple-choice answers that are not an option, sections without titles, broken links
and missing images, TODO markers left in the text. Exit code 1 if an error was found.
Optional: if Playwright is installed (pip install playwright && playwright install chromium) it
also opens every page in a headless browser and reports JavaScript errors.
"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.parse


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    subprocess.run([sys.executable, "build.py"], cwd=root, check=True, stdout=subprocess.DEVNULL)
    cfg = json.load(open(os.path.join(root, "classbook.json"), encoding="utf-8"))
    common = open(os.path.join(root, "assets/js/symbols-common.js"), encoding="utf-8").read()
    errors, warns = [], []
    sym_re = re.compile(r"^\s{2}([A-Za-z_][A-Za-z0-9_]*)\s*:\s*\{", re.M)
    common_keys = set(sym_re.findall(common))
    for u in cfg["units"]:
        if u.get("status", "ready") != "ready" or not u.get("folder"):
            continue
        d = os.path.join(root, u["folder"])
        cp = os.path.join(d, u.get("content", "content.html"))
        if not os.path.exists(cp):
            errors.append(f"{u['id']}: {cp} missing")
            continue
        src = re.sub(r"<!--.*?-->", "", open(cp, encoding="utf-8").read(), flags=re.S)
        wjs = os.path.join(d, u.get("widgets", "widgets.js"))
        js = open(wjs, encoding="utf-8").read() if os.path.exists(wjs) else ""
        keys = common_keys | set(sym_re.findall(js))
        tag = u["id"]
        for k in sorted(set(re.findall(r"\\h\{([^}]+)\}", src)) - keys):
            errors.append(f"{tag}: symbol '{k}' used in \\h{{{k}}}{{…}} but not defined in SYMBOLS")
        defined = set(re.findall(r"W\.([A-Za-z_][A-Za-z0-9_]*)\s*=", re.sub(r"/\*.*?\*/", "", js, flags=re.S)))
        for w in sorted(set(re.findall(r'data-widget="([^"]+)"', src)) - defined):
            errors.append(f"{tag}: widget '{w}' used but no W.{w} = … in widgets.js")
        for m in re.finditer(r"<x-ex([^>]*)>", src):
            if not re.search(r'ans="[^"]+"', m.group(1)):
                errors.append(f"{tag}: exercise without ans=… → {m.group(0)[:60]}")
        for m in re.finditer(r"<x-mcq([^>]*)>(.*?)</x-mcq>", src, re.S):
            ans = (re.search(r'answer="([^"]*)"', m.group(1)) or [None, "a"])[1]
            opts = re.findall(r'<opt(?: id="([^"]*)")?>', m.group(2))
            ids = [o or chr(97 + i) for i, o in enumerate(opts)]
            if ans not in ids:
                errors.append(f"{tag}: multiple choice answer '{ans}' is not one of {ids}")
        ids = re.findall(r'<x-(?:ex|mcq)[^>]*id="([^"]+)"', src)
        for i in set(x for x in ids if ids.count(x) > 1):
            errors.append(f"{tag}: exercise id '{i}' used twice (progress would be shared)")
        for m in re.finditer(r'<section class="lesson"([^>]*)>', src):
            if 'data-title="' not in m.group(1):
                errors.append(f"{tag}: a section has no data-title")
        if "TODO" in src:
            warns.append(f"{tag}: {src.count('TODO')} TODO marker(s) left in content.html")
        if not re.search(r'<section class="lesson"', src):
            errors.append(f"{tag}: no <section class=\"lesson\"> found")
    for f in glob.glob(os.path.join(root, "**/index.html"), recursive=True):
        s = open(f, encoding="utf-8").read()
        for h in re.findall(r'(?:href|src)="([^"#:]+)(?:#[^"]*)?"', s):
            if h.startswith(("http", "data", "mailto")) or "${" in h:
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(f), urllib.parse.unquote(h)))
            if not os.path.exists(p):
                errors.append(f"{os.path.relpath(f, root)}: broken link or image → {h}")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(); js_err = []
            pg.on("pageerror", lambda e: js_err.append(str(e)))
            for f in [os.path.join(root, "index.html")] + [os.path.join(root, u["folder"], "index.html") for u in cfg["units"] if os.path.exists(os.path.join(root, u.get("folder", "-"), "index.html"))]:
                pg.goto("file://" + f); pg.wait_for_timeout(400)
                n = pg.evaluate("document.querySelectorAll('section.lesson').length")
                for i in range(1, n + 1):
                    pg.evaluate(f"location.hash='#s{i}'"); pg.wait_for_timeout(150)
                for e in js_err:
                    errors.append(f"{os.path.relpath(f, root)}: JavaScript error: {e}")
                js_err.clear()
            b.close()
        print("browser check: done")
    except ImportError:
        print("browser check: skipped (pip install playwright && playwright install chromium to enable)")
    for w in warns:
        print("  warning ·", w)
    for e in errors:
        print("  ERROR   ·", e)
    print(f"{len(errors)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
