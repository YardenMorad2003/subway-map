// Lists of numbers for the graphics card, as plain objects that a worker can send. maker.js makes them three.js attributes; they have the same names, so that code for one also reads the other.
export const list = (array, itemSize = 3, normalized = false) => { const all = Array.isArray(array) ? new Float32Array(array) : array; return { array: all, itemSize, normalized, count: all.length / itemSize }; };
/** The numbers 0 to 255 of a colour like '#8f9497' or '#fff'. */
export const rgb = c => { const h = /^#[\da-f]{3}$/i.test(c) ? c.replace(/[^#]/g, '$&$&') : c; if (!/^#[\da-f]{6}$/i.test(h)) throw new Error('Not a colour: ' + c); const v = parseInt(h.slice(1), 16); return [v >> 16, v >> 8 & 255, v & 255]; };
