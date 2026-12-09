#!/usr/bin/env python3
"""Create a new classbook (a static, interactive course site) from the Classbook engine.

    python new_classbook.py ./my-course --title "Linear Algebra" --brand "Lin" "Alg" \
        --subject "linear algebra" --languages py:Python,m:MATLAB --author "Ada L."

Copies the engine (assets/ + build.py), writes classbook.json and home.html, adds a first
unit (unless --no-unit) and builds the site. Open my-course/index.html afterwards.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ENGINE, TPL = os.path.join(SKILL, "engine"), os.path.join(SKILL, "templates")


def fill(text, values):
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("--title", required=True)
    ap.add_argument("--subtitle", default="an interactive classbook")
    ap.add_argument("--description", default="")
    ap.add_argument("--brand", nargs=2, metavar=("WORD1", "WORD2"))
    ap.add_argument("--subject", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--credits", default="Written from the author's course notes.")
    ap.add_argument("--languages", default="py:Python", help="comma list key:Label, e.g. py:Python,f90:Fortran (empty for none)")
    ap.add_argument("--no-unit", action="store_true", help="do not create the first unit")
    ap.add_argument("--force", action="store_true", help="overwrite engine files in an existing folder")
    a = ap.parse_args()

    t = os.path.abspath(a.target)
    if os.path.exists(os.path.join(t, "classbook.json")) and not a.force:
        sys.exit(f"{t} already holds a classbook (use --force to refresh only the engine files)")
    os.makedirs(t, exist_ok=True)
    if os.path.exists(os.path.join(t, "assets")):
        shutil.rmtree(os.path.join(t, "assets"))
    shutil.copytree(os.path.join(ENGINE, "assets"), os.path.join(t, "assets"))
    shutil.copy(os.path.join(ENGINE, "build.py"), t)
    if os.path.exists(os.path.join(t, "classbook.json")):
        print("engine refreshed in", t)
        return

    words = a.title.split()
    brand = a.brand or ([words[0], " ".join(words[1:])] if len(words) > 1 else [a.title, ""])
    langs = dict(x.split(":", 1) for x in a.languages.split(",") if ":" in x)
    key = re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:40] or "classbook"
    desc = a.description or f"An open, interactive classbook on {a.subject or a.title}: concepts first, a widget for every idea, checked exercises and code."
    vals = {"TITLE": a.title, "SUBTITLE": a.subtitle, "DESCRIPTION": desc, "BRAND_A": brand[0], "BRAND_B": brand[1],
            "SUBJECT": a.subject or a.title.lower(), "AUTHOR": a.author, "KEY": key, "CREDITS": a.credits,
            "LANGUAGES": json.dumps(langs, ensure_ascii=False)}
    cfg = json.loads(fill(open(os.path.join(TPL, "classbook.json"), encoding="utf-8").read(), {k: v.replace('"', '\\"') if k != "LANGUAGES" else v for k, v in vals.items()}))
    json.dump(cfg, open(os.path.join(t, "classbook.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    open(os.path.join(t, "home.html"), "w", encoding="utf-8").write(fill(open(os.path.join(TPL, "home.html"), encoding="utf-8").read(), vals))
    open(os.path.join(t, ".gitignore"), "w").write("__pycache__/\n.DS_Store\n.ipynb_checkpoints/\n")
    open(os.path.join(t, ".nojekyll"), "w").write("")
    print("created", t)
    if not a.no_unit:
        subprocess.run([sys.executable, os.path.join(HERE, "add_unit.py"), t, "--id", "01", "--name", "Getting started",
                        "--blurb", "Your first unit: replace this text with the topic of your notes."], check=True)
    subprocess.run([sys.executable, os.path.join(t, "build.py")], check=True, cwd=t)


if __name__ == "__main__":
    main()
