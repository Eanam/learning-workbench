/* {{NAME}} — symbols and widgets for this unit.
   SYMBOLS: keys used in \h{key}{tex} inside content.html (shared ones live in assets/js/symbols-common.js).
   WIDGETS: one function per data-widget="name"; it receives the empty .stage element. Delete what you don't use. */
window.SYMBOLS = {
  // key: { n: "name — what it is", t: "unit or type", s: "meaning and why it matters", code: { py: "how it looks in code" } },
};

(function () {
  const W = (window.WIDGETS = window.WIDGETS || {});

  /* Recipe 1 · slider → plot (explore a parameter) */
  W.example = (root) => {
    UI.head(root, "DRAG THE SLIDER · WHAT CHANGES?");
    const k = UI.kpis(root, [["v", "value"], ["m", "maximum"]]);
    const P = UI.canvas(root, 260);
    const c = UI.ctrls(root); let a = 1;
    UI.slider(c, { label: "parameter a", min: 0.2, max: 3, step: 0.01, value: a, fmt: (v) => v.toFixed(2), on: (v) => { a = v; draw(); } });
    function draw() {
      const x = M.linspace(0, 10, 300), y = x.map((t) => Math.sin(a * t) * Math.exp(-0.15 * t));
      P.begin({ xlim: [0, 10], ylim: [-1.1, 1.1], xlabel: "x", ylabel: "y" });
      P.line(x, y, { c: "purple", w: 2.5 });
      k.set("v", a.toFixed(2)); k.set("m", Math.max(...y).toFixed(3));
    }
    root._redraw = draw; draw();
  };

  /* Recipe 2 · animation (a process that unfolds in time) — remove if not needed
  W.anim = (root) => {
    UI.head(root, "WATCH IT EVOLVE");
    const P = UI.canvas(root, 260);
    const player = UI.player(root, { duration: 6, loop: true, on: (t) => {
      P.begin({ xlim: [-1.2, 1.2], ylim: [-1.2, 1.2], axes: false });
      const u = M.tween(t, 0, 6, M.ease.linear) * 2 * Math.PI;
      P.pts([Math.cos(u)], [Math.sin(u)], { c: "orange", r: 8 });
    } });
    root._redraw = () => player.render();
  };
  */

  /* Recipe 3 · algorithm stepped one move at a time — remove if not needed
  W.algo = (root) => {
    UI.head(root, "ONE STEP AT A TIME");
    const P = UI.canvas(root, 220), data = [5, 2, 9, 1, 7];
    const player = UI.player(root, { steps: data.length, stepTime: 1, loop: false, on: (k) => {
      const shown = data.slice(0, k);
      P.begin({ xlim: [-0.5, data.length - 0.5], ylim: [0, 10] });
      shown.forEach((v, i) => P.rect(i - 0.35, 0, i + 0.35, v, { c: "blue", a: 0.6 }));
    } });
    root._redraw = () => player.render();
  };
  */
})();
