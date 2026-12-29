// The safety net for phones. A phone that runs out of memory closes the page without a word and opens it again at once; if that goes wrong too, Safari shows an error page and gives up.
// So while the map is in use, a note says so. It is taken away when the visitor leaves. A note that is still there at the next start means that the phone closed the map.
// On the website the lines at the top of index.html read it before anything loads and open the older, lighter map in phone/ instead, so it never happens twice in a row. phone/js/note.js says so there, with a button to try this map
// again, which then starts one step lighter: 0 is everything a phone gets, 1 the same from the air, with fewer pixels and trees, but nothing small in the streets (`modest` in city.js), 2 the plain look. Where there is no phone/, on the Claude page, the map takes that step by itself.
const KEY = 'subway-map-open', MAKE = 4;   // raise MAKE, here, in index.html and in phone/js/note.js, when the map needs less memory than before: then every phone may try step 0 again

export class Careful {
  constructor(on) {
    this.on = on; this.level = 0; this.fell = null; this.began = Date.now(); if (!on) return;
    let v = null; try { v = JSON.parse(localStorage.getItem(KEY)); } catch {} if (v?.make !== MAKE) v = null; if (v?.gone) { this.on = false; return; }   // this page is about to be left for phone/
    if (v) { this.level = v.level || 0; if (v.open && Date.now() - v.at < 6e5) { this.fell = v; this.level = Math.min(2, this.level + 1); } else if (this.level && /[?&]again\b/.test(location.search)) this.fell = v; }
    this.write(true); addEventListener('pagehide', () => this.write(false)); addEventListener('pageshow', () => this.write(true)); document.addEventListener('visibilitychange', () => this.write(!document.hidden));   // phones also close pages that nobody looks at; that says nothing about the map
  }
  write(open) { if (!this.on || window.left) return; this.open = open; try { localStorage.setItem(KEY, JSON.stringify({ make: MAKE, level: this.level, open, at: Date.now(), began: this.began, doing: this.doing || 'opening' })); } catch {} }
  /** What the map is doing now, for the next start. */
  note(doing, ms) { if (!this.on || !this.open || ms - this.noted < 1500) return; this.noted = ms; this.doing = doing; this.write(true); }
  noted = -1e9;
  /** Something went wrong that the page has lived through. Goes to the lighter map where there is one, and says whether it did. */
  leave(why) { if (!this.on) return false; if (!window.lighter) { this.level = Math.min(2, this.level + 1); this.write(this.open); return false; } this.on = false; window.lighter(why); return true; }
  /** The visitor wants everything back. */
  again() { this.level = 0; this.write(true); }
}
