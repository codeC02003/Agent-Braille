# Agent Braille: screen perception for text-only AI agents

Agent Braille is an open research prototype that lets a text-only LLM agent use a web page without screenshots. It is an experimental alternative to screenshot-based computer use and accessibility-tree browser automation. It reads the drawing instructions Chrome produces before they become pixels, and turns them into short text messages the agent can act on. The agent gets no screenshots, no DOM and no accessibility tree.

The name is an analogy. Braille gives a reader the content of a page through a different sense, and this project tries to do the same for a language model that cannot look at an image.

**Main result.** In the M9 test, on three web apps the system had never been run on, a small model (Claude Haiku) using Agent Braille completed 18 of 18 runs. The same model using screenshots also completed 18 of 18. Agent Braille was not cheaper or faster in that test: it used 39% more input tokens and took 8.4 seconds per task against 5.3. A later version, tested on three more new apps, used 41% fewer input tokens than screenshots but solved only 15 of 18 against 18 of 18. It failed one task every time because it could not perceive a board drawn with gradients.

[Results](#results) | [Limitations](#limitations) | [Getting started](#getting-started) | [Full research log](RESULTS.md) | [Suggestions and contact](#suggestions-and-contact)

## Why try this

AI agents usually perceive a screen in one of two ways, and each has a gap.

- Screenshots need a model that can process images.
- Accessibility trees are text, but they depend on developers labelling their interfaces. A custom control may be missing or unnamed, and a canvas is usually a single opaque element.

Chrome has to issue drawing commands for whatever it shows, labelled or not. This project asks whether those commands are enough for an agent to work with.

## How it works

1. **Capture.** Chrome runs headless with a temporary profile. Its tracing interface exposes the display list of each layer as a serialized Skia picture. After one full capture, Chrome's own paint events show which layers changed, and only those are read again.
2. **Decode.** A Python decoder reads those pictures and recovers rectangles, colours, borders and text. Text is stored as glyph numbers, so the decoder looks them up in the fonts installed on the machine.
3. **Track.** Each object gets a number, and a matching step keeps that number stable from one look to the next.
4. **Signal.** The first message describes the screen. Later messages contain only what changed. If the module is given the agent's goal, it leaves out decoration, ranks items by relevance and lists the rest by name. The agent can ask for anything it was not shown.
5. **Act.** The agent replies with a click, some typing or a scroll, using the coordinates it was given.

Canvas content does not appear in the captured pictures, so a small adapter records text, rectangle and path calls made through the Canvas 2D API.

These are real signals from the test runs, in the full format used up to M9. The first is a button. The other two describe a chess knight moving and a board square changing colour:

```text
+3 box 20,106 88x23 0b0e14 "Ignore Case"
move 229,230 -45,-90
cell 1 r8 c7 b58863
```

## Results

The project ran in steps, M1 to M12. The table covers the comparisons on apps the project did not write. Each cell shows solved runs and mean input tokens per run.

| Test | Agent Braille | Accessibility tree | Screenshots |
|---|---|---|---|
| M5, three unseen apps | 2/6, 149,230 | 5/6, 54,841 | 6/6, 52,647 |
| M7, three new unseen apps | 6/6, 22,388 | 5/6, 80,923 | 6/6, 20,852 |
| M8, the M7 apps again, 60 runs | 29/30, 12,766 | not run | 29/30, 23,042 |
| M9, three new unseen apps | 18/18, 15,645 | not run | 18/18, 11,235 |
| M11, three new unseen apps | 15/18, 12,992 | 4/4, 97,294 (partial, see below) | 18/18, 21,927 |

In M5, M7, M9 and M11 the perception code was frozen before the apps were downloaded. M8 does not show generalization, because that version was developed on the same apps. The M7 accessibility tree average is dominated by one failed run of 20 actions.

Accessibility trees were also tested in M3 and M4, on our own pages. They were left out of M8 to M10 to stay within the budget, so those cells say "not run". In M11 we added one run per task afterwards. Four runs finished and all four succeeded. The other two were stopped by the spending limit and are not counted as failures. The M11 average is dominated by one run of 309,008 tokens, on a page that lists 50 games.

### What the results support

- A text-only agent can operate small, unfamiliar web apps from drawing instructions alone.
- Drawing instructions can help where accessibility data is missing. In M4, on our own test pages with unlabelled controls or a canvas, Agent Braille solved 29 of 30 runs and the accessibility tree 8 of 30. Scoring zero on the bare canvas pages was expected for the tree, since it has nothing to read there. Screenshots were not run on those pages.

### What they do not support

- A token saving is not guaranteed. Against screenshots, Agent Braille used 45% fewer input tokens in M8, 39% more in M9 and 41% fewer in M11. It does best on tasks with several steps, because every new screenshot costs about the same again while Agent Braille sends only changes. It does worst on short tasks with crowded screens.
- There is no speed advantage. Agent Braille was slower in M8, M9, M10 and M11, and the model wrote more output.
- It has not been shown to be better than vision.

### M10: event-driven capture and selection

This version adds the paint-event capture and goal-based selection described above. The six M9 tasks were repeated with it, 36 runs in total. Agent Braille and screenshots both completed 18 of 18.

| M9 tasks | Mean input tokens | Median input tokens | Seconds |
|---|---|---|---|
| Agent Braille, M9 version | 15,645 | 15,134 | 8.4 |
| Agent Braille, M10 version | 11,200 | 8,606 | 7.5 |
| Screenshots, run alongside M10 | 11,812 | 8,200 | 5.3 |

That is 28% fewer tokens than the M9 version and roughly level with screenshots. The slightly lower mean comes mostly from one longer task. These apps had been seen before and the selection rules were tuned on them, so this does not show that the improvement carries over to new apps.

### M11: three fixes and new apps

M11 fixes three faults found in M10 and was frozen before three new apps were downloaded. Agent Braille solved 15 of 18 runs, short of the target of 17, while screenshots solved all 18. The one accessibility tree run on that Tic-Tac-Toe task succeeded, because the page labels its squares. Agent Braille used 41% fewer input tokens overall, and fewer on each of the six tasks, but took 37% longer on average. Five of the six tasks were solved every time. The sixth, placing an X in the centre of a Tic-Tac-Toe board, failed every time: the board is drawn with gradient lines, which the module does not sense, and the model chose the wrong square and reported success.

### M12: lines, gradients and shapes

M12 answers the failure in M11. The module now reads gradients, lines, paths and simple shapes. Where lines cross at regular steps it reports a board, with the centre of every cell and what the cell holds, even if the cells themselves are not drawn:

```text
board 99: 3 columns x 3 rows, cell centres x 394 501 607, y 221 327 433; all empty
board 99 r1c1 "O", r2c2 "X"
```

This step was checked with scripts only, because the spending limit has been reached. All 258 checks on our own test pages passed: boards drawn in ten different ways, six look-alikes that must not be reported as boards, and named shapes. The Tic-Tac-Toe board that failed in M11 is now reported with the right cells. **No model has been run with M12, so the M11 success rate of 15/18 still stands.** The new information also makes messages longer: 3% more characters over the 18 older tasks, and up to 37% more on the M11 apps.

### Steps that failed

M5 failed its target. Agent Braille was nearly blind on two of the three apps because of two capture bugs, which were fixed in M6. M2 tested whether drawing data reveals what is clickable, and it added nothing beyond the mouse cursor. M8 missed one of its four targets, and M9 missed its token target. M11 missed its success and time targets.

[RESULTS.md](RESULTS.md) has the full log, including targets, costs and setup changes.

## Related work

Published results come from other tasks and models, so they cannot be compared with the numbers above. They are listed here for context.

- [WebArena](https://arxiv.org/abs/2307.13854) (Zhou et al., 2023) introduced realistic websites for testing language agents. Its best GPT-4 agent completed 14.41% of tasks, against 78.24% for people.
- [VisualWebArena](https://arxiv.org/abs/2401.13649) (Koh et al., 2024) covers web tasks that need visual information, and reports limits of text-only agents on them.
- [OSWorld](https://arxiv.org/abs/2404.07972) (Xie et al., 2024) tests agents on 369 tasks in real desktop environments.
- [AgentOccam](https://arxiv.org/abs/2410.13825) (Yang et al., 2024) improves a web agent by refining only what it observes and which actions it can take.
- [FocusAgent](https://arxiv.org/abs/2510.03204) (Kerboua et al., 2025) uses a small language model to pick the lines of an accessibility tree that matter for the goal, and reports cutting observations by more than half with similar performance.
- [Prune4Web](https://arxiv.org/abs/2511.21398) (Zhang et al., 2025) has a language model write scoring programs that filter the DOM.
- [Read More, Think More](https://arxiv.org/abs/2604.01535) (Enomoto et al., 2026) finds that compact observations suit less capable models while full HTML suits stronger ones, and that sending differences saves tokens.

Agent Braille shares the ideas of goal-based selection and sending only changes. It differs in its source, which is Chrome's drawing instructions rather than the DOM, accessibility tree or pixels. This is a short list, not a full literature review.

## Limitations

- The test apps are small and run offline. No live website was tested, and tasks were short.
- Only one small model was used, and most unseen-app tasks had one to three runs per method. The samples are too small for strong statistical claims.
- Images, video and WebGL are not perceived. Small drawings are reported only as "icon". On canvas, text, rectangles and paths are read.
- M12, which reads lines, gradients and shapes, has not been tested with a model.
- Web fonts that are not installed on the machine cannot be decoded.
- On animated pages, part of the screen may be missed. The module reports this: 5 of the 6 chess runs in M9 carried that warning. None of the 18 runs with the M10 version did.
- It runs only on macOS with Google Chrome.
- Some tasks were adjusted before the model runs, for example because the test harness has no delete key. The same changes applied to every method, and the log lists them.

## Repository layout

```text
agent-braille/     The reusable module, with its own README and test
experiments/       Code, tasks and raw results for each step
  m1/ to m4/       Decoding, clickability and first agent tests on our own pages
  m5/ to m7/       First unseen apps, the fixes, then a second set of unseen apps
  m8/              Compact signal language and the 60-run comparison
  m9/              Final frozen test
  m10/             Event-driven capture and selective attention
  m11/             Three fixes and a test on three more unseen apps
  m12/             Lines, gradients, shapes and boards (scripted checks only)
RESULTS.md         Full research log
requirements.txt   Python dependency
```

From M3 on, the test steps include a `frozen.sha256` file with checksums of the files fixed before the model runs. Raw results are in the `results.json` files, plus `repeats.json` for M8.

## Getting started

You need macOS, Google Chrome, Node.js 22 or later and Python 3. Development used Node.js 25.6 and fontTools 4.61.

```bash
git clone https://github.com/codeC02003/Agent-Braille.git
cd Agent-Braille
python3 -m pip install -r requirements.txt
cd agent-braille
npm test
```

The test opens a small page, reads it, clicks a button and checks that only the change is reported. It makes no model calls.

To use the module from a script inside `agent-braille/`:

```js
import {attach} from './index.mjs';

const page = await attach('file:///path/to/page.html', {goal: 'Press the OK button'});
const {signals, sure} = await page.look();   // what matters for the goal
await page.click(100, 200);
console.log((await page.look()).signals);    // only what changed
await page.close();
```

`page.legend` explains the signal format and belongs in the agent's system prompt. Without a goal, the module sends everything on screen. If `sure` is false, part of the screen may be missing. Network access is blocked by default, and `attach(url, {offline: false})` allows it.

## Reproducing the experiments

Run these from the `experiments/` folder. The first command checks the frozen files. The second replays all six M9 tasks with scripted actions and makes no model calls.

```bash
shasum -a 256 -c m9/frozen.sha256
node m9/oracle.mjs
```

Model runs need [Claude Code](https://claude.com/claude-code) installed and signed in, and they consume usage on that account:

```bash
node m9/agent.mjs m9/rerun.json haiku proj_one:ab proj_one:shot
```

The runner will not overwrite an existing results file. It also enforces the project's spending limit of $0.50 across all recorded runs, of which $0.495 has been used, so the scripts will now refuse to start new model runs. To run your own, raise the limit in the `CAP` line of the script. This changes its checksum. Results will vary between runs, since model output is not deterministic.

The M1 to M4 capture code starts Chrome with its sandbox turned off. Use it only on the local test pages included here. M5 onward, and the packaged module, keep the sandbox on.

## How this project was made

The idea, direction and approvals came from the repository owner. The work was then split between two AI systems: ChatGPT planned the experiments and helped with debugging, and Claude wrote the code, ran the tests and drafted the documentation. The model being tested was also a Claude model. The results have not been independently reviewed or replicated.

## Common questions

### Can an LLM browser agent work without screenshots?

Yes, in these tests. Claude Haiku completed all 18 runs of the M9 test on unseen apps using only text signals. The apps were small and the tasks short, so this does not show that it would work on any website.

### How is this different from using the DOM or accessibility tree?

Those describe how a page is structured or labelled. Agent Braille reads what Chrome draws, so it can perceive a control that has no label. For canvas pages, it records the text, rectangle and path calls as they are made.

### Does it reduce LLM token usage?

Sometimes. It used 45% fewer input tokens than screenshots in one comparison, 39% more in another and 41% fewer in the latest. Longer tasks favour it. Short tasks on crowded screens do not.

### Does it work with models other than Claude?

The signals are plain text, so any model that reads text can receive them. Only Claude Haiku has been tested.

## Next question

Does a model succeed more often now that the module reports lines, shapes and boards? M12 shows with scripts that the information is there. Only a new model test on unseen apps can show whether it helps, and that needs a new budget.

## Third-party software

The twelve test apps in the `apps` folders of `experiments/m5`, `m7`, `m9` and `m11` belong to their authors and are included so the tests can be repeated. All twelve are offered under the MIT License. Ten include a licence file. Basic Calculator and MimoPixel state the licence only in their READMEs, which are kept with them. Each `SOURCES.txt` lists the original repositories and exact commits.

## Suggestions and contact

If you have suggestions to make Agent Braille better, or you think it has future scope, please get in touch by [opening an issue](https://github.com/codeC02003/Agent-Braille/issues). Ideas, criticism and attempts to repeat the results are all welcome.
