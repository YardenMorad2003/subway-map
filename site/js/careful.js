// The safety net for phones. A phone that runs out of memory closes the page without a word, and opens it again at once; if that goes wrong too, it gives up.
// So while the map is in use, a note says so. It is taken away when the visitor leaves. A note that is still there at the next start means that the phone
// closed the map, and then the map starts one step lighter: 0 is everything a phone gets, 1 half of the small things and fewer pixels, 2 the plain look.
// On the website a phone that closed the map twice gets the older, lighter map in phone/ instead, from a line at the top of index.html.
const KEY = 'subway-map-open', MAKE = 3;   // raise MAKE, here and in index.html, when the map needs less memory than before: then every phone may try step 0 again

export class Careful {
  constructor(on) {
    this.on = on; this.level = 0; this.fell = null; this.began = Date.now(); if (!on) return;
    let v = null; try { v = JSON.parse(localStorage.getItem(KEY)); } catch {} if (v?.make !== MAKE) v = null;
    if (v) { this.level = v.level || 0; if (v.open && Date.now() - v.at < 6e5) { this.fell = v; this.level = Math.min(2, this.level + 1); } }
    this.write(true); addEventListener('pagehide', () => this.write(false)); addEventListener('pageshow', () => this.write(true)); document.addEventListener('visibilitychange', () => this.write(!document.hidden));   // phones also close pages that nobody looks at; that says nothing about the map
  }
  write(open) { if (!this.on) return; this.open = open; try { localStorage.setItem(KEY, JSON.stringify({ make: MAKE, level: this.level, open, at: Date.now(), began: this.began, doing: this.doing || 'opening' })); } catch {} }
  /** What the map is doing now, for the next start. */
  note(doing, ms) { if (!this.on || !this.open || ms - this.noted < 1500) return; this.noted = ms; this.doing = doing; this.write(true); }
  noted = -1e9;
  /** The visitor wants everything back. */
  again() { this.level = 0; this.write(true); }
}
