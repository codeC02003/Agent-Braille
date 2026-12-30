# Agent Braille: screen perception for text-only AI agents

Agent Braille is an open research prototype that lets a text-only LLM agent use a web page without screenshots. It is an experimental alternative to screenshot-based computer use and accessibility-tree browser automation. It reads the drawing instructions Chrome produces before they become pixels, and turns them into short text messages the agent can act on. The agent gets no screenshots, no DOM and no accessibility tree.

The name is an analogy. Braille gives a reader the content of a page through a different sense, and this project tries to do the same for a language model that cannot look at an image.

**Main result.** In the final test, on three web apps the system had never been run on, a small model (Claude Haiku) using Agent Braille completed 18 of 18 runs. The same model using screenshots also completed 18 of 18. Agent Braille was not cheaper or faster in that test: it used 39% more input tokens and took 8.4 seconds per task against 5.3.

[Results](#results) | [Limitations](#limitations) | [Getting started](#getting-started) | [Full research log](RESULTS.md) | [Suggestions and contact](#suggestions-and-contact)

## Why try this

AI agents usually perceive a screen in one of two ways, and each has a gap.

- Screenshots need a model that can process images.
- Accessibility trees are text, but they depend on developers labelling their interfaces. A custom control may be missing or unnamed, and a canvas is usually a single opaque element.

Chrome has to issue drawing commands for whatever it shows, labelled or not. This project asks whether those commands are enough for an agent to work with.

## How it works

1. **Capture.** Chrome runs headless with a temporary profile. Its tracing interface exposes the display list of each layer as a serialized Skia picture.
2. **Decode.** A Python decoder reads those pictures and recovers rectangles, colours, borders and text. Text is stored as glyph numbers, so the decoder looks them up in the fonts installed on the machine.
3. **Track.** Each object gets a number, and a matching step keeps that number stable from one look to the next.
4. **Signal.** The first message describes the whole screen. Later messages contain only what changed.
5. **Act.** The agent replies with a click, some typing or a scroll, using the coordinates it was given.

Canvas content does not appear in the captured pictures, so a small adapter records text and rectangle calls made through the Canvas 2D API.

These are real signals from the test runs. The first is a button. The other two describe a chess knight moving and a board square changing colour:

```text
+3 box 20,106 88x23 0b0e14 "Ignore Case"
move 229,230 -45,-90
cell 1 r8 c7 b58863
```

## Results

The work was done in nine steps, M1 to M9. The table covers the comparisons on apps the project did not write. Each cell shows solved runs and mean input tokens per run.

| Test | Agent Braille | Accessibility tree | Screenshots |
|---|---|---|---|
| M5, three unseen apps | 2/6, 149,230 | 5/6, 54,841 | 6/6, 52,647 |
| M7, three new unseen apps | 6/6, 22,388 | 5/6, 80,923 | 6/6, 20,852 |
| M8, the M7 apps again, 60 runs | 29/30, 12,766 | not run | 29/30, 23,042 |
| M9, three new unseen apps | 18/18, 15,645 | not run | 18/18, 11,235 |

In M5, M7 and M9 the perception code was frozen before the apps were downloaded. M8 does not show generalization, because that version was developed on the same apps. The M7 accessibility tree average is dominated by one failed run of 20 actions.

### What the results support

- A text-only agent can operate small, unfamiliar web apps from drawing instructions alone.
- Drawing instructions can help where accessibility data is missing. In M4, on our own test pages with unlabelled controls or a canvas, Agent Braille solved 29 of 30 runs and the accessibility tree 8 of 30. Scoring zero on the bare canvas pages was expected for the tree, since it has nothing to read there. Screenshots were not run on those pages.

### What they do not support

- There is no general token saving. The 45% saving in M8 did not carry over to M9. The first message grows with the amount of content on screen, while a screenshot costs roughly the same each time. In M9, Agent Braille used fewer tokens on the sparse project tracker and more on the text comparison and chess apps.
- There is no speed advantage. Agent Braille was slower in both M8 and M9, and the model wrote more output.
- It has not been shown to be better than vision.

### Steps that failed

M5 failed its target. Agent Braille was nearly blind on two of the three apps because of two capture bugs, which were fixed in M6. M2 tested whether drawing data reveals what is clickable, and it added nothing beyond the mouse cursor. M8 missed one of its four targets, and M9 missed its token target.

[RESULTS.md](RESULTS.md) has the full log, including targets, costs and setup changes.

## Limitations

- The test apps are small and run offline. No live website was tested, and tasks were short.
- Only one small model was used, and most unseen-app tasks had one to three runs per method. The samples are too small for strong statistical claims.
- Images, icons drawn as shapes, gradients, video and WebGL are not perceived. On canvas, only text and rectangles are.
- Web fonts that are not installed on the machine cannot be decoded.
- On animated pages, part of the screen may be missed. The module reports this: 5 of the 6 chess runs in M9 carried that warning.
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
import {attach, LEGEND} from './index.mjs';

const page = await attach('file:///path/to/page.html');
const {signals, sure} = await page.look();   // the whole screen
await page.click(100, 200);
console.log((await page.look()).signals);    // only what changed
await page.close();
```

`LEGEND` explains the signal format and belongs in the agent's system prompt. If `sure` is false, part of the screen may be missing. Network access is blocked by default, and `attach(url, {offline: false})` allows it.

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

The runner will not overwrite an existing results file. It also enforces the project's spending limit of $0.50 across all recorded runs, of which $0.404 has been used. Results will vary between runs, since model output is not deterministic.

The M1 to M4 capture code starts Chrome with its sandbox turned off. Use it only on the local test pages included here. M5 onward, and the packaged module, keep the sandbox on.

## How this project was made

The idea, direction and approvals came from the repository owner. The work was then split between two AI systems: ChatGPT planned the experiments and helped with debugging, and Claude wrote the code, ran the tests and drafted the documentation. The model being tested was also a Claude model. The results have not been independently reviewed or replicated.

## Common questions

### Can an LLM browser agent work without screenshots?

Yes, in these tests. Claude Haiku completed all 18 final runs using only text signals. The apps were small and the tasks short, so this does not show that it would work on any website.

### How is this different from using the DOM or accessibility tree?

Those describe how a page is structured or labelled. Agent Braille reads what Chrome draws, so it can perceive a control that has no label. For canvas pages, it records the text and rectangle calls as they are made.

### Does it reduce LLM token usage?

Sometimes. It used 45% fewer input tokens than screenshots in one comparison and 39% more in another. Sparse screens favour it and dense screens do not.

### Does it work with models other than Claude?

The signals are plain text, so any model that reads text can receive them. Only Claude Haiku has been tested.

## Next question

Can the module send only the parts of the screen a task needs, and so use fewer tokens on dense screens without lowering the success rate?

## Third-party software

The nine test apps in `experiments/m5/apps`, `experiments/m7/apps` and `experiments/m9/apps` belong to their authors and are included so the tests can be repeated. All nine are offered under the MIT License. Seven include a licence file. Basic Calculator and MimoPixel state the licence only in their READMEs, which are kept with them. Each `SOURCES.txt` lists the original repositories and exact commits.

## Suggestions and contact

If you have suggestions to make Agent Braille better, or you think it has future scope, please get in touch by [opening an issue](https://github.com/codeC02003/Agent-Braille/issues). Ideas, criticism and attempts to repeat the results are all welcome.
