#!/usr/bin/env python3
"""Add a unit (a lesson folder, a lab or a project) to an existing classbook.

    python add_unit.py ./my-course --id 02 --name "Eigenvalues" --part "Core" \
        --lessons "Why eigenvectors|The characteristic polynomial|Power iteration"
    python add_unit.py ./my-course --id L1 --label "Lab 1 ·" --name "Data laboratory" --kind lab

Creates <folder>/content.html (one section per lesson title), widgets.js and code/, and
registers the unit in classbook.json. Run `python build.py` in the classbook afterwards.
"""
import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(os.path.dirname(HERE), "templates", "unit")
COLORS = ["#7a61cc", "#2f84cb", "#2a9d8f", "#3ea255", "#e6824c", "#d1495b", "#5b6a82", "#8a9a2c"]

SECTION = '''
<section class="lesson" data-title="{title}" data-short="{short}" data-badge="{badge}" data-time="15 min" data-level="{level}"
  data-sub="TODO: one sentence on what the reader will understand.">
  <aside class="side-src" hidden>
    <div class="s-text"><p>TODO: why this matters, in two or three sentences.</p></div>
    <div class="s-key">TODO: the one sentence to remember.</div>
    <ul class="s-learn"><li>TODO</li></ul>
  </aside>
  <div class="prose">
    <h2><span class="lv basic">BASIC</span>{title}</h2>
    <p>TODO</p>
  </div>
</section>
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("classbook")
    ap.add_argument("--id", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--folder", help="default: '<id>. <name>' (or '<label> <name>' for labs)")
    ap.add_argument("--label", help='prefix shown instead of "<id>." e.g. "Lab 1 ·"')
    ap.add_argument("--part", default="")
    ap.add_argument("--color")
    ap.add_argument("--blurb", default="")
    ap.add_argument("--kind", choices=["lesson", "lab", "project"], default="lesson")
    ap.add_argument("--lessons", help="'|'-separated lesson titles; omitted = the full example section with every block")
    ap.add_argument("--status", choices=["ready", "soon"], default="ready")
    a = ap.parse_args()

    root = os.path.abspath(a.classbook)
    cfg_p = os.path.join(root, "classbook.json")
    cfg = json.load(open(cfg_p, encoding="utf-8"))
    if any(u["id"] == a.id for u in cfg["units"]):
        raise SystemExit(f"unit {a.id} already exists in classbook.json")
    folder = a.folder or (f"{a.label.replace('·', '').strip()} - {a.name}" if a.label else f"{a.id}. {a.name}")
    folder = re.sub(r'[\\/:*?"<>|]', "", folder)
    unit = {"id": a.id, "name": a.name, "part": a.part or {"lab": "Laboratory", "project": "Project"}.get(a.kind, ""),
            "color": a.color or COLORS[len(cfg["units"]) % len(COLORS)], "status": a.status, "folder": folder, "blurb": a.blurb}
    if a.label:
        unit["label"] = a.label
    cfg["units"].append(unit)

    if a.status == "ready":
        d = os.path.join(root, folder)
        os.makedirs(os.path.join(d, "code"), exist_ok=True)
        os.makedirs(os.path.join(d, "figures"), exist_ok=True)
        fill = lambda s: s.replace("{{ID}}", a.id).replace("{{NAME}}", a.name)
        if a.lessons:
            badge = {"lab": "LAB", "project": "PROJECT"}.get(a.kind, "CONCEPT")
            body = f"<!-- {a.name} — unit source. Build with: python build.py {a.id} -->\n" + "".join(
                SECTION.format(title=t.strip(), short=(t.strip() if len(t.strip()) < 26 else t.strip()[:24] + "…"), badge=badge,
                               level="Beginner" if i < 2 else "Intermediate") for i, t in enumerate(a.lessons.split("|")))
        else:
            body = fill(open(os.path.join(TPL, "content.html"), encoding="utf-8").read()).replace("{{FIRST_TITLE}}", a.name).replace("{{FIRST_SHORT}}", a.name[:24])
        if not os.path.exists(os.path.join(d, "content.html")):
            open(os.path.join(d, "content.html"), "w", encoding="utf-8").write(body)
        if not os.path.exists(os.path.join(d, "widgets.js")):
            open(os.path.join(d, "widgets.js"), "w", encoding="utf-8").write(fill(open(os.path.join(TPL, "widgets.js"), encoding="utf-8").read()))
    json.dump(cfg, open(cfg_p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"added unit {a.id} → {folder}")


if __name__ == "__main__":
    main()
