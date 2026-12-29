// Large pictures are unpacked one after another. Packed they are small, but open each takes tens of megabytes, and all at once is more than a phone allows a page.
import { free } from './bytes.js';
let last = Promise.resolve();

/** Fetches a picture and hands `work` the file when it is its turn. */
export function inTurn(url, work) {
  const file = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }), mine = last.then(() => file).then(work); last = mine.catch(() => {}); return mine;
}
/** The same with the picture open and a drawing board to read it with. Both are closed afterwards. */
export const opened = (url, width, height, work) => inTurn(url, async file => {
  const image = await createImageBitmap(file), c = document.createElement('canvas'); c.width = width; c.height = height;
  try { return await work(image, c.getContext('2d', { willReadFrequently: true })); } finally { image.close(); c.width = c.height = 0; }
});
/** A stack of pictures for the graphics card. Once it is there, its numbers are forgotten here. */
/** A picture drawn on the page that never changes again: once the graphics card has it, its drawing board is given back (a board of 1,024 by 1,536 is 6 MB). */
export const drawnOnce = t => { t.onUpdate = () => { const c = t.image; if (c) c.width = c.height = 0; t.onUpdate = null; }; return t; };
export const handOver = t => { t.onUpdate = () => { free(t.image.data); t.image.data = null; t.onUpdate = null; }; t.needsUpdate = true; return t; };
