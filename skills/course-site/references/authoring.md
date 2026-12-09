# Authoring a unit — `content.html`

A unit's `content.html` is a list of `<section class="lesson">` elements. `build.py` expands the
`<x-…>` macros below into HTML; everything else is normal HTML and passes through unchanged.
HTML comments are removed before expansion, so you can comment out a macro safely.

## The lesson section

```html
<section class="lesson"
  data-title="Full lesson title"            (required — shown as the page title)
  data-short="Short name"                   (stepper dot + sidebar; ≤ 24 characters)
  data-badge="CONCEPT"                      (CONCEPT · MATH · CODE · LAB · PROJECT · ANIMATION · HISTORY · CASE · PROBLEM)
  data-time="20 min" data-level="Beginner"  (Beginner · Intermediate · Advanced)
  data-sub="One sentence: what you will understand by the end.">

  <div class="stage" data-widget="name"></div>         optional — a widget from widgets.js (W.name)

  <aside class="side-src" hidden>                        the right-hand panel (always fill it)
    <div class="s-text"><p>The story: why this matters, from something familiar.</p></div>
    <div class="s-key">The one sentence to remember.</div>
    <ul class="s-learn"><li>checklist item</li>…</ul>    the reader can tick these
  </aside>

  <div class="prose"> … the lesson text … </div>
</section>
```

Inside `.prose`, structure with level-tagged headings (they also count the "parts" badge and feed search):

```html
<h2><span class="lv basic">BASIC</span>Plain-words idea</h2>
<h2><span class="lv core">CORE</span>The precise version</h2>
<h2><span class="lv adv">ADVANCED</span>Limits and deeper results</h2>
<h2><span class="lv code">CODE</span>…</h2>   <h2><span class="lv proj">PROJECT</span>…</h2>
```
The label text is free ("START", "HISTORY", "LAB"…); the class sets the colour.

## Maths

Inline `\( … \)`, display `\[ … \]` (KaTeX). Macros: `\E` (𝔼), `\dd` (d), `\N` (𝒩), and
**`\h{key}{tex}`** — a hoverable symbol: `key` is looked up in the unit's `window.SYMBOLS`
(widgets.js) then in `assets/js/symbols-common.js`. Hovering shows name, meaning and code.

## Formula card — `<x-f>`

```html
<x-f name="Newton's second law" tag="LAW">
  \h{F}{\vec F}=\h{m}{m}\,\h{a}{\vec a}
  <note>Plain-words reading, units, when it holds.</note>
  <py>F = m * a</py>                 one block per language key from classbook.json (optional)
  <m>F = m * a;</m>
</x-f>
```
`tag` is free text (DEFINITION, THEOREM, RESULT, LAW, ALGORITHM…). Formula cards fill the
**Cheatsheet** tab automatically.

## Code — `<x-code>`

```html
<x-code py="script.py" f90="solver.f90"/>          files from the unit's code/ folder (tabs per language)
<x-code><py>
  print("inline snippet")
</py><r>print("same in R")</r></x-code>
```
Language keys come from `"languages"` in classbook.json (e.g. `py`, `f90`, `m`, `r`, `cpp`, `c`,
`js`, `java`, `jl`, `sh`). Indentation is removed automatically. Code blocks fill the **Code Lab** tab.

## Exercises — `<x-ex>` (numeric) and `<x-mcq>` (multiple choice)

```html
<x-ex id="u02-3a" ans="9.81" tol="0.05" lvl="Basic">Question text, HTML and \(maths\) allowed.
  <hint>A nudge, not the answer.</hint>
  <sol>The full worked solution.</sol></x-ex>

<x-mcq id="u02-3b" answer="c" lvl="Intermediate">Which …?
  <opt>first</opt><opt>second</opt><opt>third</opt>        ids a, b, c… (or <opt id="x">)
  <why>Why the right answer is right (opens when solved).</why></x-mcq>
```
`ans` is a number (the reader may type `1/3`, `2e-3`, `3×10^4`); `tol` is absolute, default 1%.
Ids must be unique across the classbook (progress is stored by id). Both fill the **Practice** tab.

## Step-by-step reveal — `<x-steps>` (animated, no code needed)

```html
<x-steps title="Deriving the formula" delay="1.8" start="all|">
  <step>Start from … \( a = \frac{dv}{dt} \)</step>
  <step>Integrate both sides …</step>
  <step><b>Result:</b> …</step>
</x-steps>
```
The reader presses **next step**, **play** (auto-advance every `delay` s) or **show all**. Use it
for derivations, proofs, algorithms traced by hand, processes, timelines, recipes.

## Reflection, links, figures

```html
<x-think>An open question to explain in your own words.</x-think>
<x-link href="../Lab 1 - Data/index.html#s2" kind="lab">Try it on real data</x-link>     kind: lab · project · back · note
<figure class="fig"><img src="figures/orbit.png" alt="…"><figcaption>What to look at.</figcaption></figure>
<div class="task"><b>TASK 1 — TITLE</b>A longer assignment (appears in Code Lab).</div>
<ol class="steps"><li>…</li></ol>      numbered procedure        <table>…</table>   tables are styled
<div class="nbcell"><h3>Block 3 — title</h3> … </div>   a notebook block explained (lab pages)
```

## Labs and projects

A lab is a unit created with `add_unit.py --kind lab --label "Lab 1 ·"`. Typical sections:
Objective & data → one section per step of the analysis (the code block, what it prints as a
table, the figure, "significance") → results & limits. Put the notebook/scripts and their output
figures in the unit folder and link them (`<a href="analysis.ipynb" download>`).
A project unit collects a running example; lessons link to it with `<x-link kind="project">` and
the project links back with `kind="back"`.
