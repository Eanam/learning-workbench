# Publishing and maintaining a classbook

## Run it locally
Double-click `index.html` — everything works offline (no server needed). After editing a
`content.html`, `widgets.js`, `home.html` or `classbook.json`, run `python build.py` (or
`python build.py 03` for one unit). Progress, solved exercises and theme are stored in the
browser's localStorage under the `"key"` of classbook.json (give each classbook its own key so two
classbooks on the same `github.io` domain do not share progress).

## GitHub Pages
1. Create a repository and put the classbook folder at its root (GitHub Desktop: *File → Add local
   repository* → *Publish repository*; or `git init && git add . && git commit -m "classbook" && git push`).
2. On github.com: *Settings → Pages → Build and deployment → Deploy from a branch → main / (root)*.
3. After a minute the site is at `https://<user>.github.io/<repo>/`. All links are relative, so it works
   from any sub-path. The `.nojekyll` file stops GitHub from ignoring folders that start with `_`.
4. Folder names with spaces are fine. Files larger than 100 MB are refused by GitHub — keep big raw
   data out of the repository (or use Git LFS) and ship small derived data with the widgets.

## Customise
`classbook.json`:
```json
"palette": { "green": "#cfe3b2", "c-purple": "#7a61cc", "bg": "#f2e9dd" }
```
overrides any CSS variable of `assets/css/style.css` (light theme). `brand` is the two-word logo
text (second word highlighted), `credit_short` the small label on the right of the top bar,
`avatar` its one-character badge. Unit colours are per unit (`"color"`). A `home-widgets.js` next to
`home.html` can replace the hero animation (`W.hero = (root) => {…}`).

## Update the engine
`python <skill>/scripts/new_classbook.py <classbook> --title x --force` replaces `assets/` and
`build.py` with the latest engine and keeps your content, config and widgets.

## Check before every push
`python <skill>/scripts/check.py <classbook>` → 0 errors.
