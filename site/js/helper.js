// A worker that is started when there is work for it. It may end when it has had nothing to do for a while, which phones need, because only then does all its memory come back;
// what it had loaded comes from the browser's cache the next time. If its file can't be read, the page hears of it like of an error of its own: see the top of index.html.
export class Helper {
  /** @param rest after how many idle milliseconds it ends; 0 for never. `load` is for whoever hands out the work. Lists in `move` go over to the worker instead of being copied. */
  constructor(url, rest, onmessage) { this.url = url; this.rest = rest; this.onmessage = onmessage; this.busy = this.load = 0; this.real = null; }
  send(data) {
    clearTimeout(this.idle); this.busy++; if (!this.real) { this.real = new Worker(this.url, { type: 'module' }); this.real.onerror = e => dispatchEvent(new ErrorEvent('error', { message: 'worker: ' + (e.message || this.url) })); this.real.onmessage = e => { if (e.data.part) return this.onmessage(e); this.busy--; if (!this.busy && this.rest) this.idle = setTimeout(() => this.end(), this.rest); this.onmessage(e); }; }
    this.real.postMessage(data, data.move || []);
  }
  end() { clearTimeout(this.idle); this.real?.terminate(); this.real = null; this.busy = 0; }
}
/** Lets the page draw and answer before the next piece of work. */
export const breath = () => new Promise(ok => setTimeout(ok));
/** For long work on the page: `const rest = pieces(); ... await rest();` in a loop lets the page draw and answer whenever more than `ms` milliseconds have gone by since the last time. */
export const pieces = (ms = 8) => { let from = performance.now(); return async () => { if (performance.now() - from > ms) { await breath(); from = performance.now(); } }; };
