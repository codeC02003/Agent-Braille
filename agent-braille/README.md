# Agent Braille (research prototype)

A sensory module for AI agents. It reads Chrome's drawing instructions before they become pixels and turns them into short text signals.
It uses no screenshots, DOM or accessibility tree, and works with any model that can read text.

```js
import {attach, LEGEND} from './index.mjs';
const page = await attach('file:///path/to/page.html');   // sandboxed, offline by default
const {signals, sure} = await page.look();                // first look: everything
await page.click(100, 200);
(await page.look()).signals;                              // later looks: only changes
await page.close();
```

Put `LEGEND` in the agent's system prompt. Needs macOS, Google Chrome, Node 22+ and Python 3 with `fonttools`. Test: `npm test`.

## What the tests showed (Claude Haiku, details in ../RESULTS.md)
| Unseen apps | Agent Braille | Screenshots |
|---|---|---|
| M5 (first version) | 2/6 | 6/6 |
| M7 | 6/6 | 6/6 |
| M9 (this version) | 18/18 | 18/18 |

- Tokens: 45% fewer than screenshots on the M8 apps, 39% more on the M9 apps. It saves on sparse screens and long tasks, not on dense ones.
- It was slower than screenshots in both comparisons.

## Known limits
- Does not perceive images, icons drawn as shapes, gradients, WebGL or video.
- Canvas: text and rectangles only. Web fonts not installed on the Mac are not decoded.
- On animated pages it may miss part of the screen; `look()` then returns `sure: false`.
- Chrome only, tested on small static apps.
