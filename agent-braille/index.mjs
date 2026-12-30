// Agent Braille: lets a text-only agent perceive a web page through drawing signals (no screenshot, DOM or accessibility tree).
import {open} from './lib/env.mjs';
/** Explains the signal language. Put this in the agent's system prompt. */
export const LEGEND=`You cannot see the screen. You receive its drawing signals: first everything, then only changes. x,y is a box's top-left or a text's left end and baseline; numbers are ids; colours are hex.
+5 box 10,20 80x30 fff "OK" = new box 5 with text OK inside (click its middle) | +6 "Hi" 10,20 = new text | 6="Yo" new words | move 5-7 +0,-9 | gone 5-7 | 5 color/border/struck/underlined/plain | focus 5 = box 5 receives typing.
grid 1 = coloured cells: centre of row r, column c is first + (c-1,r-1) x step; (AB)*3 means ABABAB. cell 1 r2 c3 f00 = that cell changed.`;
/** Opens url in an isolated, sandboxed, headless Chrome. offline (default true) blocks all network access. */
export async function attach(url,{offline=true}={}){
  const e=await open(url,'ab','',offline);
  return {
    /** First call: the whole screen. Later calls: only what changed. sure=false means part of the screen may be missing. */
    async look(){const n=e.warn.length,o=await e.observe();return {signals:o.text,sure:e.warn.length===n&&o.lossless,warnings:e.warn.slice(n)}},
    click:(x,y)=>e.click(x,y),type:t=>e.type(t),scroll:dy=>e.scroll(dy),close:()=>e.close()}}
