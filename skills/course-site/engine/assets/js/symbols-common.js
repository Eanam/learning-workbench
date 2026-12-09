/* Classbook · symbols shared by every unit. A unit adds its own in window.SYMBOLS (widgets.js).
   Entry: n = name (HTML ok), t = short type tag, s = meaning / why it matters,
          code = { <language key from classbook.json>: "snippet" }  (py / f are accepted too). */
window.SYMBOLS_COMMON = {
  sum: { n: "Σ — sum", t: "operator", s: "Add the terms for every value of the index.", code: { py: "s = sum(a)  # or np.sum(a)" } },
  prod: { n: "∏ — product", t: "operator", s: "Multiply the terms for every value of the index.", code: { py: "p = np.prod(a)" } },
  integral: { n: "∫ — integral", t: "operator", s: "A continuous sum: the area under a curve. On a computer it becomes a sum over small steps.", code: { py: "I = np.trapezoid(y, x)" } },
  x: { n: "x — the variable / the data", t: "input", s: "The quantity we vary or measure.", code: { py: "x = np.linspace(0, 1, 100)" } },
  t: { n: "t — time", t: "s", s: "The independent variable of anything that changes.", code: { py: "t = np.arange(0, T, dt)" } },
  N: { n: "N — number of items", t: "count", s: "How many samples, steps or terms. Errors of averages usually shrink like 1/√N.", code: { py: "N = len(x)" } },
  mu: { n: "μ — mean", t: "centre", s: "The average value; the centre of a distribution.", code: { py: "mu = x.mean()" } },
  sigma: { n: "σ — standard deviation", t: "spread", s: "The typical size of a deviation from the mean. σ² is the variance.", code: { py: "sigma = x.std(ddof=1)" } },
  P: { n: "P(·) — probability", t: "0 … 1", s: "0 = impossible, 1 = certain.", code: { py: "p = np.mean(outcomes == 1)" } },
  pi: { n: "π — pi", t: "3.14159…", s: "Ratio of a circle's circumference to its diameter; appears in every periodic phenomenon.", code: { py: "np.pi" } },
  exp: { n: "exp — exponential", t: "function", s: "eˣ: growth or decay at a rate proportional to the current value.", code: { py: "np.exp(x)" } },
  ln: { n: "ln — natural logarithm", t: "function", s: "Inverse of exp; turns products into sums.", code: { py: "np.log(x)" } },
  approx: { n: "≈ — approximately", t: "relation", s: "Equal up to a small error that we choose to neglect.", code: { py: "np.isclose(a, b)" } },
  propto: { n: "∝ — proportional to", t: "relation", s: "Equal up to a constant factor.", code: {} }
};
