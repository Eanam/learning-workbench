# Widgets and animations — `widgets.js`

Each unit has one `widgets.js`:

```js
window.SYMBOLS = {                       // keys used by \h{key}{…} in content.html
  v: { n: "v — velocity", t: "m/s", s: "How fast and in which direction.", code: { py: "v = dx / dt" } },
};
(function () {
  const W = (window.WIDGETS = window.WIDGETS || {});
  W.myWidget = (root) => {               // <div class="stage" data-widget="myWidget"></div>
    …build UI into root…
    root._redraw = draw;                 // REQUIRED: called on resize and light/dark switch
    draw();
  };
})();
```
Widgets are created lazily the first time their lesson is shown. Keep each self-contained.

## UI helpers (`UI.*`)

| call | result |
|---|---|
| `UI.head(root, "LABEL · WHAT TO DO")` | the small caps title line |
| `UI.kpis(root, [["k","label"],…])` → `.set(k, text)` | row of live numbers |
| `UI.canvas(root, h, {pad:[t,r,b,l]})` → `Plot` | a responsive canvas; `h` may be a function of width `(w)=>w*0.5` |
| `UI.ctrls(root)` | a grid for controls |
| `UI.slider(ctrls, {label,min,max,step,value,fmt,on})` → input with `.set(v)` | slider |
| `UI.select(ctrls, {label,options:[[value,text]],value,on})` | dropdown |
| `UI.btns(root)` / `UI.button(row, text, fn, "primary")` | buttons |
| `UI.legend(root, [[colour,text]])`, `UI.note(root, html)`, `UI.el(tag, cls, html)` | misc |
| **`UI.player(root, opts)`** | **animation player** (below) |

Colours are names that follow the theme: `ink muted faint line paper green purple orange blue red teal olive slate`
(or any CSS colour). `split` class on a div puts two canvases side by side (stacks on phones).

## Plot (canvas)

```js
P.begin({ xlim:[a,b], ylim:[c,d], xlog, ylog, xlabel, ylabel, title, axes:false })   // clears + axes
P.line(xs, ys, {c, w, dash:[6,4], a})      P.pts(xs, ys, {c, r, a, stroke})
P.fill(xs, y0|ys0, ys1, {c, a})            P.bars(edges, heights, {c, a})
P.rect(x0, y0, x1, y1, {c, a, stroke, fill:false})   P.seg(x0, y0, x1, y1, {c, w})
P.vline(x, {c, label})   P.hline(y, {c, label})   P.text(x, y, "s", {c, size, align, base, bold})
P.image(Z, nx, ny, xa, xb, ya, yb, {cmap:"magma"|"gray"|"div", lo, hi})
P.legendBox([[c,"label",dash?]], {left, bottom})
P.px(x) / P.py(y) / P.inv(px, py)   P.ctx (raw 2D context)   P.W, P.H   P.c (the <canvas>)
```
With `axes:false` the data box is the whole canvas — use it for diagrams, orbits, particles.

## Maths helpers (`M.*`)

`linspace logspace sum mean std hist(data,lo,hi,nb)→{edges,dens} quantile npdf ncdf erf nppf
gamma lgamma betaPdf fft(re,im,inv) fmt(x,digits) human(seconds) rng(seed)` (`rng()` uniform,
`rng.normal()` Gaussian — seeded, so a widget looks the same on every visit).
Animation easing: `M.ease.linear|inOut|out|back(u)`, `M.lerp(a,b,u)`, `M.tween(t, t0, t1, ease)` → 0…1.

## Animations — `UI.player`

Use an animation when the idea **is** a change in time (motion, growth, waves, a cycle, an
algorithm running, a sequence of historical events). Not for decoration.

```js
// continuous: t runs 0 → duration seconds
const anim = UI.player(root, { duration: 8, loop: true, on: (t) => draw(t) });
// discrete: k = 0 … steps, one step every stepTime seconds (algorithms, procedures)
const anim = UI.player(root, { steps: 12, stepTime: 0.9, loop: false, label: (k) => `swap ${k}`, on: (k) => draw(k) });
root._redraw = () => anim.render();
```
Options: `autoplay` (default true), `loop` (default true), `speed` (0.5/1/2/4), `label(t)`, `into`
(element to put the controls in). The player gives play/pause, restart, step (discrete), a scrubber
and a speed menu; it pauses when its lesson is hidden or the tab is in the background, and starts
paused if the reader asked for reduced motion. API: `anim.play() pause() toggle() seek(t) t playing`.

A slider can drive the animation's parameters at the same time: keep the parameters in variables
read by `draw(t)` and call `anim.render()` in the slider's `on`.

## Recipes

1. **Explore a parameter** — slider(s) → `draw()` → plot + KPIs. (template `W.example`)
2. **Watch a process** — `UI.player({duration})` + `P.begin({axes:false})`; draw positions from `t`
   (e.g. an orbit: `x = cos(ωt)`, trails from the last N positions).
3. **Run an algorithm** — precompute the list of states once, `UI.player({steps: states.length-1})`,
   `on: (k) => drawState(states[k])`; highlight what changed at step k.
4. **Compare two cases** — `split` div with two canvases sharing one set of controls.
5. **Guess then reveal** — a button that hides the answer curve until pressed, or an `<x-mcq>` right
   under the widget.
6. **Real data** — embed a small JSON array in widgets.js (bin/down-sample big data first) and plot it.

Rules: compute in JS, never fetch from the network (the site works offline); keep widgets under
~150 lines; test at 380 px width; numbers shown in KPIs should match what the text says.
