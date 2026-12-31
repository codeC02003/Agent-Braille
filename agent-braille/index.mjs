// Agent Braille: lets a text-only agent perceive a web page through drawing signals (no screenshot, DOM or accessibility tree).
import {open} from './lib/env.mjs';
/** Explains the full signal language, used when no goal is given. Put it in the agent's system prompt. */
export const LEGEND=`You cannot see the screen. You receive its drawing signals: first everything, then only changes. x,y is a box's top-left or a text's left end and baseline; numbers are ids; colours are hex.
+5 box 10,20 80x30 fff "OK" = new box 5 with text OK inside (click its middle) | +6 "Hi" 10,20 = new text | 6="Yo" new words | move 5-7 +0,-9 | gone 5-7 | 5 color/border/struck/underlined/plain | focus 5 = box 5 receives typing.
grid 1 = coloured cells: centre of row r, column c is first + (c-1,r-1) x step; (AB)*3 means ABABAB. cell 1 r2 c3 f00 = that cell changed.
board 3 = cells between drawn lines: the centre of row r, column c is the r-th y and the c-th x of the list. board 3 r2c1 "X" = that cell now holds X. Shape names (circle, ring, cross, triangle, line, icon...) follow the colour.`;
/** Explains the shorter signals used when a goal is given. */
export const GOAL_LEGEND=`You cannot see the screen. You receive signals about the parts that matter for the task: first an overview, then only changes. Every x,y is the centre of an item: click there. Numbers at the start are ids; colours are hex.
5 [OK] 50,35 = control 5 labelled OK | 6 "Hi" 30,20 = text | 7 [] 60,300 120x30 fff = unlabelled box with size and colour (empty field, icon, work area) | [] 26x26: 8@70,90 f00 9@99,90 0f0 = several such boxes | 6="Yo" new words | move 5-7 +0,-9 | gone 5-7 | 5 color f00 | 5 struck/underlined/plain | focus 5 = item 5 receives typing; focus at 50,35 = the text cursor is there.
also: A | B = further labels on screen, positions not given.
grid 1 = coloured cells: centre of row r, column c is first + (c-1,r-1) x step; (AB)*3 means ABABAB. cell 1 r2 c3 f00 = that cell changed.
board 3 = cells between drawn lines: the centre of row r, column c is the r-th y and the c-th x of the list. board 3 r2c1 "X" = that cell now holds X. Shape names (circle, ring, cross, triangle, line, icon...) follow the colour.`;
/** Opens url in an isolated, sandboxed, headless Chrome. offline (default true) blocks all network access.
 *  goal: the task in plain words. With a goal, only task-relevant items and changes are sent; without one, everything is. */
export async function attach(url,{offline=true,goal=''}={}){
  const e=await open(url,'ab','',{goal,offline});
  return {
    /** First call: the screen. Later calls: only what changed. sure=false means part of the screen may be missing. */
    async look(){const n=e.warn.length,o=await e.observe();return {signals:o.text,sure:e.warn.length===n&&o.lossless,warnings:e.warn.slice(n)}},
    /** With a goal: items with this label, or, for a point [x,y], items within 100 pixels of it. At most 25. */
    async find(words){if(!goal)throw Error('find needs a goal; without one, look() already sends everything');return (await e.look(words)).text},
    legend:goal?GOAL_LEGEND:LEGEND,stats:e.stats,
    click:(x,y)=>e.click(x,y),type:t=>e.type(t),scroll:dy=>e.scroll(dy),close:()=>e.close()}}
