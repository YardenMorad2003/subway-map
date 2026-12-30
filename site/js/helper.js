// A worker that is started when there is work for it. It may end when it has had nothing to do for a while, which phones need, because only then does all its memory come back;
// what it had loaded comes from the browser's cache the next time. If its file can't be read, the page hears of it like of an error of its own: see the top of index.html.
export class Helper {
  /** @param rest after how many idle milliseconds it ends; 0 for never. `load` is for whoever hands out the work. Lists in `move` go over to the worker instead of being copied. */
  constructor(url, rest, onmessage) { this.url = url; this.rest = rest; this.onmessage = onmessage; this.busy = this.load = 0; this.real = null; }
  send(data) {
    clearTimeout(this.idle); this.busy++; const w = this.real ||= this.begin(); w.open++; w.postMessage(data, data.move || []);
  }
  /** `warm`: how long the last one took from its start to its first answer. */
  begin() {
    const w = new Worker(this.url, { type: 'module' }), from = performance.now(); let first = true; w.open = 0; w.onerror = e => dispatchEvent(new ErrorEvent('error', { message: 'worker: ' + (e.message || this.url) }));
    w.onmessage = e => { if (first) { first = false; this.warm = performance.now() - from; } if (!e.data.part) { w.open--; if (w !== this.real) { if (!w.open) w.terminate(); } else if (!--this.busy && this.rest) this.idle = setTimeout(() => this.end(), this.rest); } this.onmessage(e); }; return w;
  }
  /** The next piece of work goes to a new worker; the old one ends as soon as it has finished what it was given. */
  renew() { clearTimeout(this.idle); if (this.real && !this.real.open) this.real.terminate(); this.real = null; this.busy = 0; }
  end() { clearTimeout(this.idle); this.real?.terminate(); this.real = null; this.busy = 0; }
}
/** Lets the page draw and answer before the next piece of work. */
export const breath = () => new Promise(ok => setTimeout(ok));
/** For long work on the page: `const rest = pieces(); ... await rest();` in a loop lets the page draw and answer whenever more than `ms` milliseconds have gone by since the last time. */
export const pieces = (ms = 8) => { let from = performance.now(); return async () => { if (performance.now() - from > ms) { await breath(); from = performance.now(); } }; };
