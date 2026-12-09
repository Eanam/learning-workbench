/* Classbook · home page: unit cards + a small animated hero (override W.hero in home-widgets.js) */
(function () {
  const C = window.COURSE, box = document.getElementById("units");
  const enc = (f) => f.split("/").map(encodeURIComponent).join("/");
  if (box) {
    box.innerHTML = C.units.map((u) => {
      const ready = u.status === "ready", href = ready && u.folder ? enc(u.folder) + "/index.html" : "#";
      return `<a class="unit${ready ? "" : " soon"}" href="${href}">
        <svg width="30" height="24" viewBox="0 0 24 19"><path d="M1 3.5A2.5 2.5 0 0 1 3.5 1h5l2.2 2.4h9.8A2.5 2.5 0 0 1 23 5.9v10.6a2.5 2.5 0 0 1-2.5 2.5h-17A2.5 2.5 0 0 1 1 16.5z" fill="${u.color}" stroke="rgba(0,0,0,.25)"/></svg>
        <h3>${u.label ? u.label + " " : u.id + ". "}${u.name}</h3><p>${u.blurb || "In preparation."}</p>
        <div class="row"><span class="badge ${ready ? "g" : ""}">${ready ? u.subs.length + " lessons" : "soon"}</span>${u.part ? `<span class="badge">${u.part}</span>` : ""}</div></a>`;
    }).join("");
  }
  const W = (window.WIDGETS = window.WIDGETS || {});
  if (!W.hero) W.hero = (root) => {
    UI.head(root, "EVERY IDEA GETS A WIDGET · A SQUARE WAVE FROM SINES");
    const k = UI.kpis(root, [["n", "sine waves added"], ["e", "overshoot (Gibbs)"]]);
    const P = UI.canvas(root, 200);
    const xs = M.linspace(0, 2 * Math.PI, 500);
    const anim = UI.player(root, { steps: 15, stepTime: 0.7, label: (n) => `${n} / 15 terms`, on: draw });
    function draw(n) {
      n = Math.max(1, Math.round(n));
      const y = xs.map((x) => { let s = 0; for (let j = 0; j < n; j++) { const q = 2 * j + 1; s += Math.sin(q * x) / q; } return (4 / Math.PI) * s; });
      P.begin({ xlim: [0, 2 * Math.PI], ylim: [-1.5, 1.5], xlabel: "x", ylabel: "f(x)" });
      P.line(xs, xs.map((x) => (x < Math.PI ? 1 : -1)), { c: "faint", w: 2 });
      P.line(xs, y, { c: "purple", w: 2.5 });
      k.set("n", n); k.set("e", (100 * (Math.max(...y) - 1)).toFixed(1) + "%");
    }
    root._redraw = () => draw(anim.t);
  };
  document.addEventListener("DOMContentLoaded", () => document.querySelectorAll("[data-widget]").forEach((w) => { if (!w._inited && W[w.dataset.widget]) { w._inited = true; W[w.dataset.widget](w); } }));
})();
