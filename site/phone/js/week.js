// A typical week you can play, speed up and scrub through. Trains follow the timetable.
import { newYork } from './timetable.js';
const HOUR = 3600, DAY = 24 * HOUR, WEEK = 7 * DAY, DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const SPEEDS = [1, 30, 120, 600];

export class Week {
  constructor(root, timetable, now, changed) {
    Object.assign(this, { root, timetable, changed, on: false, playing: true, speed: 120 });
    this.start = this.typical(now);
    this.counts = this.trainsRunning();
    root.innerHTML = `<div class="when"><strong></strong><button class="plain" data-a="close">Back to now</button></div>
      <canvas tabindex="0" role="slider" aria-label="Time in the week" aria-valuemin="0" aria-valuemax="167"></canvas>
      <div class="run"><button class="pill dark" data-a="play"></button><div class="speeds" role="group" aria-label="Speed">${SPEEDS.map(s => `<button data-s="${s}">${s}×</button>`).join('')}</div></div>
      <p></p>`;
    this.canvas = root.querySelector('canvas'); this.label = root.querySelector('strong'); this.note = root.querySelector('p');
    root.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.s) this.speed = +b.dataset.s, this.playing = true; else if (b.dataset.a === 'play') this.playing = !this.playing; else return this.close();
      this.draw();
    });
    const scrub = e => { const r = this.canvas.getBoundingClientRect(); this.seek(Math.max(0, Math.min(.99999, (e.clientX - r.left) / r.width)) * WEEK); };
    this.canvas.addEventListener('pointerdown', e => { this.canvas.setPointerCapture(e.pointerId); this.was = this.playing; this.playing = false; this.drag = true; scrub(e); });
    this.canvas.addEventListener('pointermove', e => { if (this.drag) scrub(e); });
    for (const k of ['pointerup', 'pointercancel']) this.canvas.addEventListener(k, () => { if (this.drag) { this.drag = false; this.playing = this.was; this.draw(); } });
    this.canvas.addEventListener('keydown', e => { const s = { ArrowLeft: -HOUR, ArrowRight: HOUR, PageDown: -DAY, PageUp: DAY }[e.key]; if (s) { e.preventDefault(); this.seek((this.at + s + WEEK) % WEEK); } });
  }
  /** Midnight on the next Monday that starts a week without holidays. */
  typical(now) {
    const ny = newYork(now), w = (new Date(Date.UTC(ny.year, ny.month - 1, ny.day)).getUTCDay() + 6) % 7;
    let day = Date.UTC(ny.year, ny.month - 1, ny.day - w);
    const plain = d => { for (let i = -1; i < 7; i++) if (this.timetable.raw.exceptions[new Date(d + i * 864e5).toISOString().slice(0, 10).replace(/-/g, '')]) return false; return true; };
    for (let i = 0; i < 8 && !plain(day); i++) day += 7 * 864e5;
    const noon = day / 1000 + 17 * HOUR; return noon - newYork(noon).seconds;
  }
  trainsRunning() {
    const step = HOUR / 2, day = name => { const c = new Float32Array(96); for (const t of this.timetable.services[name]) for (let k = Math.ceil(t.start / step); k * step <= t.end && k < 96; k++) c[k]++; return c; };
    const by = { Weekday: day('Weekday'), Saturday: day('Saturday'), Sunday: day('Sunday') }, out = new Float32Array(336);
    for (let d = 0; d < 7; d++) { const c = by[d < 5 ? 'Weekday' : d === 5 ? 'Saturday' : 'Sunday']; for (let k = 0; k < 96; k++) out[(d * 48 + k) % 336] += c[k]; }
    return out;
  }
  get now() { return this.start + this.at; }
  hour() { return Math.floor(this.at / HOUR); }
  open(now) {
    const ny = newYork(now), w = (new Date(Date.UTC(ny.year, ny.month - 1, ny.day)).getUTCDay() + 6) % 7;
    this.on = true; this.playing = true; this.at = w * DAY + ny.seconds; this.root.hidden = false; this.size(); this.changed(true);
  }
  close() { this.on = false; this.root.hidden = true; this.changed(false); }
  seek(t) { this.at = t; this.draw(); this.moved = true; }
  step(dt) { if (this.on && this.playing) this.at = (this.at + dt * this.speed) % WEEK; }
  size() { const r = this.canvas.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2); if (!r.width) return; this.canvas.width = r.width * d; this.canvas.height = r.height * d; this.d = d; this.draw(); }
  draw() {
    if (!this.on) return; const g = this.canvas.getContext('2d'), w = this.canvas.width / this.d, h = this.canvas.height / this.d, css = getComputedStyle(document.body), ink = css.getPropertyValue('--ink'), soft = css.getPropertyValue('--soft'), line = css.getPropertyValue('--line');
    const c = this.riders || this.counts, n = c.length, top = Math.max(...c), base = h - 18, x = w * this.at / WEEK;
    g.setTransform(this.d, 0, 0, this.d, 0, 0); g.clearRect(0, 0, w, h);
    const path = () => { g.beginPath(); g.moveTo(0, base); for (let i = 0; i <= n; i++) g.lineTo(w * i / n, base - (base - 4) * c[i % n] / top); g.lineTo(w, base); g.closePath(); };
    path(); g.fillStyle = line; g.fill(); g.save(); g.beginPath(); g.rect(0, 0, x, h); g.clip(); path(); g.fillStyle = '#d82233'; g.fill(); g.restore();
    g.font = '13px "Helvetica Neue", Helvetica, Arial, sans-serif'; g.textBaseline = 'alphabetic'; g.textAlign = 'center';
    DAYS.forEach((s, i) => { g.fillStyle = Math.floor(this.at / DAY) === i ? ink : soft; g.fillText(s, w * (i + .5) / 7, h - 3); if (i) { g.fillStyle = soft; g.globalAlpha = .35; g.fillRect(w * i / 7, base - 5, 1, 5); g.globalAlpha = 1; } });
    g.fillStyle = ink; g.fillRect(x - 1, 0, 2, base); g.beginPath(); g.arc(x, 5, 5, 0, 7); g.fill();
    const s = Math.floor(this.at % DAY), hh = Math.floor(s / HOUR), text = `${DAYS[Math.floor(this.at / DAY)]} ${hh % 12 || 12}:${String(Math.floor(s % HOUR / 60)).padStart(2, '0')} ${hh < 12 ? 'AM' : 'PM'}`;
    this.label.textContent = text; this.canvas.setAttribute('aria-valuenow', this.hour()); this.canvas.setAttribute('aria-valuetext', text);
    const b = this.root.querySelector('[data-a=play]'); if (b.dataset.v !== String(this.playing)) { b.dataset.v = this.playing; b.textContent = this.playing ? 'Pause' : 'Play'; }
    for (const q of this.root.querySelectorAll('[data-s]')) q.setAttribute('aria-pressed', String(+q.dataset.s === this.speed));
  }
}
