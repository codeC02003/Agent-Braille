# Agent Braille (research prototype)

A sensory module for AI agents. It reads Chrome's drawing instructions before they become pixels and turns them into short text signals.
It uses no screenshots, DOM or accessibility tree, and works with any model that can read text.

```js
import {attach} from './index.mjs';
const page = await attach('file:///path/to/page.html', {goal: 'Press the OK button'}); // sandboxed, offline by default
const {signals, sure} = await page.look();                // first look: what matters for the goal
await page.click(100, 200);
(await page.look()).signals;                              // later looks: only changes
await page.close();
```

Put `page.legend` in the agent's system prompt. With a goal, `page.find('label')` or `page.find([x, y])` returns up to 25 items that were not listed. Without a goal, every item on screen is sent.

After the first look, only layers that Chrome repaints are read again. Needs macOS, Google Chrome, Node 22+ and Python 3 with `fonttools`. Test: `npm test`.

## What the tests showed (Claude Haiku, details in ../RESULTS.md)
| Unseen apps | Agent Braille | Screenshots |
|---|---|---|
| M5 (first version) | 2/6 | 6/6 |
| M7 | 6/6 | 6/6 |
| M9 | 18/18 | 18/18 |

These results are for earlier versions. Version 0.2.0 (step M10) added event-driven capture and goal-based selection. On the M9 apps, by then seen, it also solved 18/18, with 28% fewer input tokens than before and about as many as screenshots.

Version 0.3.0 (step M11) reports focus more reliably and limits the size of answers to `find`. On three new apps it solved 15/18. All three failures were one task, a board drawn with gradient lines that this version could not sense. Screenshots solved 18/18 there, with 69% more input tokens.

The current version (0.4.0, step M12) reads gradients, lines and simple shapes, and reports boards formed by crossing lines, with the centre and content of each cell. It passes scripted checks, including the board that failed in M11. It has not been tested with a model.

- Input tokens against screenshots: 45% fewer on the M8 apps, 39% more on the M9 apps, 41% fewer on the M11 apps. It does best on tasks with several steps and worst on short tasks with crowded screens.
- It was slower than screenshots in every comparison (M8 to M11).

## Known limits
- Does not perceive images, WebGL or video. Small drawings are reported only as "icon", and a gradient as its average colour.
- Boards need regular steps and at least 2 x 2 cells.
- Canvas: text, rectangles and paths, but not images or `Path2D` objects. Web fonts not installed on the Mac are not decoded.
- Goal matching is by words, so a goal phrased differently from the labels gets less help.
- On animated pages it may miss part of the screen; `look()` then returns `sure: false`.
- Chrome only, tested on small static apps.
