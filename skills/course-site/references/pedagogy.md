# From notes to a learning journey

The goal is not to reformat the notes but to make them *learnable*: a reader with only the
prerequisites should be able to go from zero to the notes' level alone, and an expert should find
every formula and code fast (Cheatsheet, Code Lab, search).

## Plan

1. **Inventory** the notes: topics in order, definitions, formulas, worked examples (with their
   numbers), figures, code, exercises, references. Keep the notes' notation.
2. **Units** = chapters / weeks / big topics (4–10 lessons each). Labs and a running project are
   separate units. Mark units not written yet as `"status": "soon"` in classbook.json — they show as chips.
3. **Lessons** = one key idea each, 15–35 minutes. Write the key idea first (`s-key`); if you need two
   sentences, it is two lessons.
4. For each lesson choose the blocks it needs (SKILL.md table). Most lessons: story + 1 widget or
   animation + 1–3 formula cards or step reveals + 1–3 exercises/quick checks. Some need none of these.

## Inside a lesson: the arc

| part | purpose | blocks |
|---|---|---|
| hook (right panel `s-text`) | why care; connect to something known | 2–3 sentences |
| BASIC | intuition, picture, a concrete case with real numbers | prose, widget/animation, figure |
| CORE | the precise statement, the formula, how to compute it | `<x-f>`, `<x-steps>`, `<x-code>` |
| worked numbers | the notes' example done step by step | `<x-steps>` or a short table |
| ADVANCED | limits, edge cases, connections, common mistakes | prose, `<x-think>` |
| check | retrieval practice | `<x-ex>` / `<x-mcq>` with hint + solution |
| link | where it is used next | `<x-link>` to lab/project/next lesson |

## Principles that make it stick

- **Concrete before abstract**: a number, a picture or a story before the general formula.
- **One widget, one question**: the widget title says what to try ("DRAG σ · WHEN DOES THE PEAK VANISH?").
  KPIs show the numbers the text talks about.
- **Animate only change**: motion, growth, iteration, sequence. A static idea gets a static figure.
- **Dual coding**: every formula has a plain-words `<note>`; every symbol is hoverable.
- **Retrieval & feedback**: exercises right after the idea, instant check, hint before solution.
  Mix numeric (`x-ex`) and conceptual (`x-mcq`, `x-think`). Answers must be verified.
- **Worked example → faded example**: first fully worked (`x-steps`), then an exercise that leaves a step out.
- **Spacing**: later lessons briefly reuse earlier ideas and link back to them.
- **Honesty about limits**: say where a method fails and why — the ADVANCED part.
- **Short sentences, active voice, no filler.** Define every term the first time it appears.

## For non-maths subjects

History, languages, law, biology, design… work the same way: formulas become *definition cards*
(`<x-f>` with `\text{…}` inside, or tables), widgets become timelines, maps, sorting games or
step reveals, exercises become `<x-mcq>` and `<x-think>`. Start classbook with `--languages ""` so no
code tab ever appears.
