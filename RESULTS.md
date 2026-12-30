# Agent Braille: results log

File paths below are relative to `experiments/`.

Rule: the module gets no screenshots, DOM or accessibility (AX) tree. The DOM is used only for scoring.
M1 to M4 use our own small test pages. M5 to M9 use small open source apps, run locally and offline. No live websites were tested.

## M1: reading paint (passed)
- `LayerTree.snapshotCommandLog`: geometry only, no characters.
- `gpuBenchmarking.printToSkPicture`: glyph IDs + embedded fonts, decoded blind.
- One page, 8 frames: text 125/125, rects 120/120, max error 0.71 px, 0 identity switches.
- Identical labels shifted by exactly their spacing are a cost tie; now marked UNCERTAIN.
- Needs `--enable-gpu-benchmarking --no-sandbox`: use on local test pages only.

## M2: clickability (thresholds met, recorded as a NEGATIVE result)
- Hover sensed 200/200; cursor change 200/200 (Chrome IPC trace; shows a change, not the shape).
- Precision/recall: static paint 64/76, +hover 64/76, +cursor 90/90, cursor only 90/90.
- The 90% is fixed by the test design (10% misleading cursors). Paint added nothing beyond the cursor.
- Static paint on identical pairs: 50% accuracy (chance).

## M3: LLM tasks (passed, no advantage over AX)
Note: `m1/decode.py` no longer matches `m3/frozen.sha256`, because a decoder bug was fixed later, before the M4 evaluation (see M4).
Claude Haiku, 5 workflows x 3 variants, one run each. Raw data: `m3/results.json`.

| per run | Agent Braille | AX tree | Screenshot |
|---|---|---|---|
| solved | 15/15 | 15/15 | 15/15 |
| actions | 5.5 | 4.7 | 4.7 |
| input tokens | 16,492 | 11,673 | 21,023 |
| output tokens | 1,237 | 134 | 81 |
| median seconds | 6.0 | 4.7 | 5.1 |

- All methods hit the ceiling, so these tasks cannot rank them.
- Focus rings arrive as anonymous rectangles; in form v1 the model went back and forth between fields (15 actions vs 7).

## M4 preflight: canvas (FAILED)
- Canvas content is absent from the Skia export in all 6 configurations tried (`m4/preflight.mjs`).
- Agreed next step: a separate Canvas2D adapter that hooks drawing calls. It will not cover WebGL or native apps.
- Controls: drawing commands only; check that output and behavior are unchanged; report overhead; run AB without the adapter as a negative control.

## M4: nonstandard interfaces (passed)
Claude Haiku, 117 runs, files frozen first (`m4/frozen.sha256`), raw data `m4/results.json`. Same look in all three UIs.

| solved | Agent Braille | AX tree | Screenshot |
|---|---|---|---|
| Standard HTML | 15/15 | 15/15 | 15/15 |
| Unlabelled custom controls | 15/15 | 8/15 | not run (same look) |
| Canvas (with Canvas2D adapter) | 14/15 | 0/15 | not run (same look) |

- Nonstandard total: AB 29/30 vs AX 8/30 (+70 points; target was +20).
- Input tokens on HTML: AB 9,840, AX 11,513, screenshot 21,052. Output tokens: AB 228, AX 125, screenshot 85.
- FOCUS detection: 90 found, 0 missed, 0 false.
- FOCUS showed NO clear benefit on its own: 9/9 solved with and without; 5.6 vs 5.4 actions; 235 vs 296 output tokens.
- Negative control: AB without the adapter on canvas solved 0/3.
- Adapter: canvas pixels identical; redraw 0.042 ms vs 0.008 ms.
- The one AB failure: the model ticked the box on the wrong side of a label. The signals were correct.
- Bug fixed before the evaluation: the decoder read the wrong bits for outline vs fill (M1 re-checked, unchanged).

Limits: AX scoring 0 on bare canvas is expected by definition. Screenshots probably handle these pages too, so the claim is
"works without vision where AX fails, at about half the input tokens of screenshots", not "better than vision".
Pages, tasks and rules are our own; one run per task; one small model. Adapter assumes one canvas at the page origin and
does not cover paths, images, clipping, WebGL or native apps.

## M5: apps we did not build (FAILED, target was AB >=5/6 and within one of screenshots)
Claude Haiku, 18 runs (one per task and mode), $0.077 API-equivalent. Chrome sandbox ON, network blocked. Decoder, tracker, adapter, harness and agent
were frozen before the apps were downloaded; tasks were hashed before the runs (`m5/frozen.sha256`). Raw data `m5/results.json`, app versions `m5/apps/SOURCES.txt`.

| solved | Agent Braille | AX tree | Screenshot |
|---|---|---|---|
| To-Do-List | 0/2 | 2/2 | 2/2 |
| Basic Calculator | 0/2 | 2/2 | 2/2 |
| MimoPixel (Canvas2D) | 2/2 | 1/2 | 2/2 |
| Total | 2/6 | 5/6 | 6/6 |

- Mean input tokens: AB 149,230, AX 54,841, screenshot 52,647. On MimoPixel AB used 219,025 and 400,744 against 13,483 and 8,171 for screenshots: every grid cell is its own signal.
- All six tasks were first solved by script (`m5/oracle.mjs`). That run already showed AB nearly blind on two apps; the frozen version was run anyway, unpatched.
- Cause (post-hoc, no model, `m5/diagnose.mjs`): capture, not decoding. (1) To-Do-List: Chrome does not re-send unchanged layers after our background nudge; tracing from page load captured both. (2) Calculator and parts of MimoPixel: the picture was sent, but our exact layer-size match rejected it (e.g. 1009x782 vs 1009x767).
- New since M4: capture moved from printToSkPicture (needs the sandbox off) to Chrome tracing (sandbox on). On our own pages this read 155/157 texts; the 2 misses were one deliberately invisible modal counted twice. Those pages did not expose either bug.
- These apps are now seen data. A fix needs a fresh set of unseen apps to count as generalization.

## M6: capture fixes and compression (targets met on seen apps)
Regression on the three M5 apps, which are now seen data, so this is not evidence of generalization.
- Capture: toggling Chrome's auto-dark setting makes it re-send every layer in paint order, so each look is complete and nothing is cached. Layers are matched by order, accepted only if two rounds agree and shapes are plausible.
- GRID signal: a regular lattice of cells becomes one line plus CELL updates. Every signal is parsed back and compared with the source cells: lossless in all looks.
- MARK signal (struck / underlined) and text colour changes. Before this, completing a to-do produced "(no change)".
- Scripted replay: 6/6 tasks solved; 35 looks, 636 texts checked against the page. The 7 flagged looks (all MimoPixel) were checker artefacts: CSS capitals and a CSS-drawn icon.
- First message on MimoPixel: 79,675 -> 5,096 characters.
- M4 pages re-checked with the new capture (text, position, typing, canvas). M1-M3 scoring runs were not repeated: their old capture needs the sandbox off.
- Haiku regression, AB only, 6 runs, $0.010: solved 5/6 (target 5/6). Mean input tokens 29,988 vs 149,230 in M5, -80% (target -70%). Raw data `m6/results.json`.
- For reference, M5 means on the same tasks: AX 54,841, screenshot 52,647 (different session, one run each).
- The failure (todo_delete) counts, but the task setup is flawed: with the network blocked the trash icon font is missing and the delete button is an unpainted 12x2 px area. In M5 AX got its position from the tree and the screenshot agent hit it after trial clicks. M7 apps must render fully offline.
- User cap: $0.50 for all recorded runs together, enforced in `m6/agent.mjs`. Spent so far $0.26.

## M7: three new unseen apps (PASSED, target AB >=5/6 and within one of screenshots)
Claude Haiku, 18 runs (one per task and mode), $0.039. Sandbox ON, network blocked. The M6 version was frozen before download and not changed
(`m7/frozen.sha256`). Raw data `m7/results.json`, app versions `m7/apps/SOURCES.txt`.

| solved (input tokens) | Agent Braille | AX tree | Screenshot |
|---|---|---|---|
| unit_temp | yes (14,166) | yes (9,906) | yes (8,065) |
| unit_length | yes (27,543) | NO (355,547) | yes (50,792) |
| timer_pause | yes (6,942) | yes (6,832) | yes (8,052) |
| timer_set | yes (57,396) | yes (12,323) | yes (13,445) |
| life_block (Canvas2D) | yes (14,703) | yes (63,877) | yes (25,602) |
| life_row (Canvas2D) | yes (13,579) | yes (37,057) | yes (19,161) |
| Total / mean input tokens | 6/6 / 22,388 | 5/6 / 80,923 | 6/6 / 20,852 |

- No token advantage overall: AB used 7% more input tokens than screenshots on average (fewer on 4 of 6 tasks), more output tokens (1,174 vs 305), and more actions (5.5 vs 3.8).
- The AX mean is dominated by its one failed 20-action run.
- Setup choices made before any model run: planned "90 seconds" became 5:30, because no mode has a delete key; the timer page is zoomed to 80% in all modes, because its layout at 1000 px covers its own START button; the unit_length goal explains how to change a dropdown, in all modes.
- Known AB error, seen in the scripted check and left unfixed: after a click on the unit converter, all reported positions shift 10 px right (layer origin). Game of Life's grid lines are paths, which AB does not sense.
- Limits: small simple apps, chosen by the planner, one run per task, one small model.
- Spent so far across all recorded runs: $0.30 of the $0.50 cap.

## M8: position fix and compact signals (3 of 4 targets met)
Same three apps as M7, now seen data. Sandbox ON, frozen before the runs (`m8/frozen.sha256`).
- Fixed: a layer picture's drawing origin moves when an effect sticks out past the layer edge. This one bug caused the 10 px (unit converter) and 68 px (timer) errors.
- New compact language: grouped moves, text merged into its box, drop shadows left out. A separate reader rebuilds the agent's knowledge from the messages alone; it agreed on all 63 looks of a 12-task scripted replay (12/12 solved).
  Deliberately not sent: exact text offset inside a single-text control, shadows, text size, border colour of filled boxes when first created.
- Control boxes vs the page: 711 checked, median error 0.64 px, 7 over 2 px (all one colour swatch, 4 px).

Planned test, 6 AB runs (`m8/results.json`, $0.005): solved 5/6 (target 6/6, MISSED); mean input 9,325 (target 10,450, met); 3.7 actions (target 4.5, met).
Failure: timer_set, the model typed 30 and stopped without pressing SET, although the display signal was unchanged.

Repeats, size fixed beforehand, all runs reported (`m8/repeats.json`, 60 runs, $0.063), 5 per task and mode, same session:

| | solved | input tokens | output tokens | actions | seconds | cost |
|---|---|---|---|---|---|---|
| Agent Braille | 29/30 | 12,766 | 684 | 4.3 | 10.2 | $0.021 |
| Screenshot | 29/30 | 23,042 | 498 | 4.2 | 8.4 | $0.042 |

- AB used 45% fewer input tokens, short of the 50% goal on this larger sample, at about half the cost, but was slower (10.2 vs 8.4 s) and wrote more output tokens. AB used fewer input tokens on all 6 tasks.
- Both modes failed timer_set once, mostly for lack of a delete key.
- Still full capture per look (about 150 ms); only the messages are incremental.
- Not generalization: M8 was developed on these apps. One small model, small apps.
- Spent so far: $0.367 of the $0.50 cap.

## M9: final frozen test on three more unseen apps (success targets met, token target MISSED)
Claude Haiku, 36 runs (3 per task and mode), $0.037. The M8 version was frozen before download and not changed (`m9/frozen.sha256`).
Raw data `m9/results.json`, app versions `m9/apps/SOURCES.txt`. Sandbox ON, network blocked.

| | solved | input tokens | output tokens | actions | seconds | cost |
|---|---|---|---|---|---|---|
| Agent Braille | 18/18 (target 17) | 15,645 | 616 | 2.8 | 8.4 | $0.021 |
| Screenshot | 18/18 | 11,235 | 126 | 2.6 | 5.3 | $0.016 |

- Token target was 40% fewer than screenshots; AB used 39% MORE. AB used fewer on the two TaskView tasks, more on the text app (about 1.5-1.8x) and chess (over 2x).
- Pattern: AB's first message grows with how much is on screen, while a screenshot costs about the same every time. AB saves on sparse screens and long tasks, and costs more on dense screens and short tasks.
- The M8 saving (45%) therefore did not generalize. AB was also slower and wrote more output.
- Weakness: in 5 of 6 chess runs the layer match was flagged unsure on the animated desktop. In one scripted replay part of that screen was missing. The runs still succeeded.
- Setup choices before any model run, same in both modes: typed "\n" acts as Enter; the chess window is opened beforehand (it needs a double-click); the planned "type hello" text tasks became converting the loaded demo text, because the app only accepts pasting into an empty pane.
- Limits: small static apps, one small model, tasks of 1-6 actions, no AX arm in M8/M9.
- Total spent across all recorded runs: $0.404 of the $0.50 cap.

## Package and conclusion
`agent-braille/` (at the repository root) holds the M9 version as a small module (`attach`, `look`, `click`, `type`, `scroll`, `LEGEND`), with a smoke test that passed 5/5.
Conclusion (planner and implementer agree): a text-only agent can operate unfamiliar simple web apps without screenshots, DOM or accessibility tree,
matching screenshots on success in the final test. No general token or speed advantage was shown.
Next question proposed by the planner: can AB send only what the task needs, keeping success while cutting tokens on dense screens?
