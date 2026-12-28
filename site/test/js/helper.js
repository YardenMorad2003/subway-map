// A worker that is started when there is work for it. On phones it ends when it has had nothing to do for a while, because only then does all its memory come back;
// what it had loaded comes from the browser's cache the next time.
export class Helper {
  constructor(url, small, onmessage) { this.url = url; this.rest = small ? 4000 : 0; this.onmessage = onmessage; this.busy = 0; this.real = null; }
  send(data) {
    clearTimeout(this.idle); this.busy++; if (!this.real) { this.real = new Worker(this.url, { type: 'module' }); this.real.onmessage = e => { this.busy--; if (!this.busy && this.rest) this.idle = setTimeout(() => this.end(), this.rest); this.onmessage(e); }; }
    this.real.postMessage(data);
  }
  end() { clearTimeout(this.idle); this.real?.terminate(); this.real = null; this.busy = 0; }
}
