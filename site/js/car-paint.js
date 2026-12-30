// How cars, vans, trucks and buses look: paint that mirrors the street, glass with seats behind it, lamps, wheels and number plates. Their shapes are in car-shapes.js.
//
// A car mostly shows what is around it, so paint, glass and lamps mirror the sky and the houses of the street it is in (reflected() in light.js). What is behind the windows is worked out in the shader too: the glass is an
// ordinary solid surface and nothing needs sorting.
import * as THREE from 'three';
import { shared } from './railway.js';
import { ART, OF, RIMS, WORDS } from './car-shapes.js';
import { breath } from './helper.js';

const { cos, sin, PI, floor } = Math, WIDE = 1024, HIGH = 2048;
/** The sheet with everything too fine to build: wheels, lamps, grilles, words, number plates, and what is painted on the sides of trucks and vans. Painted in the browser when the first car shows. */
function* draw(c) {
  const g = c.getContext('2d'), at = ([x, y, X, Y], f) => { g.save(); g.beginPath(); g.rect(x * WIDE, y * HIGH, (X - x) * WIDE, (Y - y) * HIGH); g.clip(); g.translate(x * WIDE, y * HIGH); f((X - x) * WIDE, (Y - y) * HIGH); g.restore(); }, disc = (x, y, r, fill) => { g.fillStyle = fill; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }, box = (x, y, w, h, fill, r = 0) => { g.fillStyle = fill; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }, round = (x, y, r, stops) => { const f = g.createRadialGradient(x, y, 0, x, y, r); for (const [t, q] of stops) f.addColorStop(t, q); return f; }, down = (y0, y1, stops) => { const f = g.createLinearGradient(0, y0, 0, y1); for (const [t, q] of stops) f.addColorStop(t, q); return f; };
  g.scale(c.width / WIDE, c.height / HIGH); g.fillStyle = '#222'; g.fillRect(0, 0, WIDE, HIGH / 2);
  // Wheels: four kinds of rim side by side, each with its tyre.
  for (let k = 0; k < 4; k++) at([k / 4, 0, k / 4 + .25, .125], w => {
    const m = w / 2, R = m * .985, rim = R * .70; disc(m, m, m * 1.5, '#161617'); disc(m, m, R, round(m, m, R, [[0, '#1c1c1d'], [.70, '#1b1b1c'], [.74, '#101011'], [.80, '#262627'], [.90, '#2d2d2e'], [.97, '#1a1a1b'], [1, '#121213']])); g.strokeStyle = 'rgba(80,80,80,.35)'; g.lineWidth = 1.2; for (const q of [.79, .92]) { g.beginPath(); g.arc(m, m, R * q, 0, 7); g.stroke(); }
    g.fillStyle = 'rgba(120,120,120,.55)'; g.font = 'bold 9px Arial, Helvetica, sans-serif'; g.textAlign = 'center'; for (const [text, from] of [['ALL SEASON', -.32], ['225/50 R17', PI - .32]]) for (let i = 0; i < text.length; i++) { g.save(); g.translate(m, m); g.rotate(from + i * .071); g.fillText(text[i], 0, -R * .83); g.restore(); }
    disc(m, m, rim, '#0b0b0c'); disc(m, m, rim * .74, round(m, m, rim * .74, [[0, '#2a2a2c'], [.5, '#55575a'], [.92, '#6a6c6f'], [1, '#2a2b2c']])); disc(m, m, rim * .36, '#202123'); box(m - rim * .74, m - rim * .22, rim * .26, rim * .44, '#2b2d30', 5);   // the brake behind the spokes
    const light = ['#dfe3e6', '#9aa0a5'], spoke = (a, w0, w1, tone) => { g.save(); g.translate(m, m); g.rotate(a); const f = g.createLinearGradient(-w1, 0, w1, 0); f.addColorStop(0, tone[1]); f.addColorStop(.32, tone[0]); f.addColorStop(.72, tone[0]); f.addColorStop(1, '#4c5054'); g.fillStyle = 'rgba(0,0,0,.55)'; g.beginPath(); g.moveTo(-w0 - 2, 0); g.lineTo(-w1 - 3, rim * .95); g.lineTo(w1 + 3, rim * .95); g.lineTo(w0 + 2, 0); g.fill(); g.fillStyle = f; g.beginPath(); g.moveTo(-w0, rim * .08); g.lineTo(-w1, rim * .97); g.lineTo(w1, rim * .97); g.lineTo(w0, rim * .08); g.fill(); g.restore(); };
    if (RIMS[k]) for (const a of RIMS[k][0]) spoke(-a - PI / 2, rim * RIMS[k][1], rim * RIMS[k][2], light);
    if (k === 2) { disc(m, m, rim * .95, round(m, m, rim, [[0, '#9b9fa2'], [.35, '#b3b7ba'], [.6, '#8b8f92'], [.85, '#aaaeb1'], [1, '#75797c']])); for (let i = 0; i < 10; i++) { const a = i / 10 * 2 * PI; g.save(); g.translate(m + cos(a) * rim * .70, m + sin(a) * rim * .70); g.rotate(a); g.fillStyle = '#111213'; g.beginPath(); g.ellipse(0, 0, rim * .085, rim * .12, 0, 0, 7); g.fill(); g.restore(); } disc(m, m, rim * .34, '#6c7073'); }
    g.lineWidth = rim * .055; g.strokeStyle = k === 2 ? '#a5a9ac' : '#d5d9dc'; g.beginPath(); g.arc(m, m, rim * .965, 0, 7); g.stroke(); g.lineWidth = 2; g.strokeStyle = '#0c0c0d'; g.beginPath(); g.arc(m, m, rim * 1.0, 0, 7); g.stroke();
    disc(m, m, rim * .20, '#b4b9bd'); disc(m, m, rim * .15, '#7d8286'); for (let i = 0; i < 5; i++) { const a = (i + .5) / 5 * 2 * PI; disc(m + cos(a) * rim * .255, m + sin(a) * rim * .255, rim * .030, '#17181a'); }
  }); yield;
  // Headlamps. Left is towards the grille.
  ART.head.forEach((a, k) => at(a, (w, h) => {
    box(0, 0, w, h, down(0, h, [[0, '#30353a'], [.5, '#1a1d20'], [1, '#3a4046']])); const eye = (x, y, r) => { disc(x, y, r * 1.18, '#8f979d'); disc(x, y, r * 1.06, round(x, y - r * .3, r * 1.5, [[0, '#23272b'], [.7, '#5a6268'], [1, '#c5ccd1']])); disc(x, y, r * .74, round(x - r * .2, y - r * .25, r * .9, [[0, '#ffffff'], [.25, '#cfdde8'], [.7, '#5a7184'], [1, '#1a2229']])); };
    if (k === 0) { eye(w * .26, h * .55, h * .26); eye(w * .50, h * .50, h * .26); box(w * .66, h * .28, w * .30, h * .34, '#c98a2c', 8); box(w * .05, h * .80, w * .62, h * .09, '#f2f6f8', 5); box(w * .05, h * .08, w * .9, h * .05, '#8d969c', 3); }
    if (k === 1) { box(w * .03, h * .10, w * .94, h * .13, '#f4f8fa', 6); eye(w * .22, h * .60, h * .23); eye(w * .43, h * .58, h * .23); eye(w * .64, h * .54, h * .20); box(w * .80, h * .32, w * .17, h * .40, '#b87a26', 8); }
    if (k === 2) { box(0, 0, w, h, down(0, h, [[0, '#aab4bb'], [.5, '#d9e1e6'], [1, '#8b969d']])); for (let i = 0; i < 9; i++) box(w * (.10 + i * .085), 0, 2, h, 'rgba(70,80,88,.45)'); eye(w * .38, h * .52, h * .36); box(w * .74, 0, w * .26, h, '#c47f22'); for (let i = 0; i < 6; i++) box(w * .74, h * i / 6, w * .26, 3, 'rgba(90,50,5,.4)'); }
    if (k === 3) { eye(w * .30, h * .5, h * .33); eye(w * .72, h * .5, h * .33); g.lineWidth = 7; g.strokeStyle = '#f4f8fa'; for (const x of [.30, .72]) { g.beginPath(); g.arc(w * x, h * .5, h * .42, .2, PI + .4); g.stroke(); } }
    g.fillStyle = down(0, h, [[0, 'rgba(255,255,255,.22)'], [.3, 'rgba(255,255,255,.02)'], [1, 'rgba(0,0,0,.25)']]); g.fillRect(0, 0, w, h); g.strokeStyle = '#0d0f10'; g.lineWidth = 5; g.strokeRect(0, 0, w, h);
  })); yield;
  // Tail lamps. Left is towards the middle.
  ART.tail.forEach((a, k) => at(a, (w, h) => {
    box(0, 0, w, h, down(0, h, [[0, '#8e0f12'], [.5, '#6d0a0d'], [1, '#4d0608']])); const bar = (x, y, X, Y, tone = '#e0262a') => { box(x * w - 3, y * h - 3, X * w + 6, Y * h + 6, '#3c0406', 6); box(x * w, y * h, X * w, Y * h, tone, 5); };
    if (k === 0) { bar(.05, .18, .90, .14); bar(.36, .48, .58, .34, '#b4181c'); box(w * .06, h * .48, w * .24, h * .34, '#c9ced1', 6); box(w * .06, h * .48, w * .24, h * .10, '#eef1f2', 5); }
    if (k === 1) { bar(.10, .08, .80, .34); bar(.10, .72, .80, .20, '#a81518'); box(w * .10, h * .48, w * .80, h * .18, '#c6ccd0', 5); }
    if (k === 2) { bar(.06, .06, .88, .26, '#c21c20'); box(w * .06, h * .38, w * .88, h * .22, '#c77a20', 5); box(w * .06, h * .66, w * .88, h * .26, '#c6ccd0', 5); }
    if (k === 3) { bar(.04, .40, .92, .20); bar(.60, .10, .34, .22, '#a81518'); bar(.60, .68, .34, .22, '#a81518'); }
    for (let i = 1; i < 16; i++) box(w * i / 16, 0, 1.4, h, 'rgba(30,0,0,.22)'); g.fillStyle = down(0, h, [[0, 'rgba(255,255,255,.20)'], [.25, 'rgba(255,255,255,0)'], [1, 'rgba(0,0,0,.25)']]); g.fillRect(0, 0, w, h); g.strokeStyle = '#120203'; g.lineWidth = 5; g.strokeRect(0, 0, w, h);
  })); yield;
  // Grilles. Left is the middle of the car.
  ART.grille.forEach((a, k) => at(a, (w, h) => {
    box(0, 0, w, h, '#08090a'); if (k === 0) { for (let i = 0; i < 6; i++) box(0, h * (.06 + i * .16), w, h * .055, down(h * (.06 + i * .16), h * (.115 + i * .16), [[0, '#8f969b'], [1, '#2b2e31']])); box(0, 0, w, 7, '#c9ced2'); box(0, h - 7, w, 7, '#a9afb3'); box(w - 9, 0, 9, h, '#b9bfc3'); }
    if (k === 1) { for (let i = 0; i < 26; i++) for (let j = 0; j < 9; j++) { g.fillStyle = '#26282b'; g.beginPath(); g.ellipse(w * (i + (j % 2 ? .5 : 0)) / 25, h * (j + .5) / 9, 4.6, 5.6, 0, 0, 7); g.lineWidth = 2; g.strokeStyle = '#2f3235'; g.stroke(); } box(w * .72, h * .12, w * .24, h * .76, '#0a0b0c', 10); disc(w * .84, h * .5, h * .20, '#5f676d'); disc(w * .84, h * .5, h * .15, '#cdd6dc'); }
    if (k === 2) { for (let i = 0; i < 11; i++) box(w * i / 11, 0, w * .045, h, '#34383b'); box(0, 0, w, 9, '#8e959a'); box(0, h * .47, w, 9, '#70777c'); box(0, h - 9, w, 9, '#8e959a'); }
    if (k === 3) { for (let i = 0; i < 4; i++) box(0, h * (.08 + i * .24), w, h * .13, '#25282a'); }
  })); yield;
  const write = (text, x, y, size, most, face = 'bold Arial, Helvetica, sans-serif') => { const [style, ...family] = face.split(' '); g.textAlign = 'center'; g.textBaseline = 'middle'; let q = size + 2; do { q -= 2; g.font = `${style} ${q}px ${family.join(' ')}`; } while (g.measureText(text).width > most); g.fillText(text, x, y); };
  ART.word.forEach((a, k) => at(a, (w, h) => { box(0, 0, w, h, k ? '#ffffff' : '#fff3cf'); g.fillStyle = ['#1a1a1a', '#16357c', '#1d5a3a', '#111111'][k]; write(WORDS[k], w / 2, h / 2 + 2, 50, w * .92); })); yield;
  // Number plates, all of them made up. The words are those real ones carry, the numbers are not taken from any car.
  let r = 7; const next = n => { r = (r * 1103515245 + 12345) % 2147483648; return floor(r / 65536) % n; }, letter = () => 'ABCDEFGHJKLMNPRSTUVWXYZ'[next(23)], digits = n => Array.from({ length: n }, () => next(10)).join(''), medal = Array.from({ length: 8 }, (_, k) => [`${k + 1}${'JCVTAHNL'[k]}`, `${(k * 3 + 1) % 9 + 1}${(k * 7 + 5) % 10}`]);
  for (let k = 0; k < 8; k++) at([k / 8, ART.number[1], (k + 1) / 8, ART.number[3]], (w, h) => { box(0, 0, w, h, '#fff3cf'); g.fillStyle = '#1a1a1a'; g.textBaseline = 'middle'; g.font = 'bold 52px Arial, Helvetica, sans-serif'; g.translate(w / 2, h / 2 + 3); g.scale(.86, 1); [-1, 1].forEach((side, i) => { g.textAlign = side < 0 ? 'right' : 'left'; g.fillText(medal[k][i], side, 0); }); });   // the numbers of yellow taxis: each half is chosen by itself, which makes 64
  for (let k = 0; k < 32; k++) at([(k % 8) / 8, .375 + floor(k / 8) / 32, (k % 8 + 1) / 8, .375 + (floor(k / 8) + 1) / 32], (w, h) => {
    const kind = k < 8 ? 3 : k % 5 === 0 ? 2 : k % 3 ? 0 : 1, [ground, ink, name] = [['#eef0ee', '#1b2f5c', 'NEW YORK'], ['#dfa125', '#14234a', 'NEW YORK'], ['#ead9a0', '#1d1d1b', 'NEW JERSEY'], ['#dfa125', '#14234a', 'NEW YORK']][kind], text = kind === 3 ? '' : kind === 2 ? `${letter()}${digits(2)} ${letter()}Q${letter()}` : `${letter()}${letter()}Q ${digits(4)}`;
    box(0, 0, w, h, '#3a3c3e'); box(3, 3, w - 6, h - 6, ground, 5); if (kind === 0) { box(3, 3, w - 6, 10, '#24407a', 4); } g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = kind === 0 ? '#ffffff' : ink; g.font = 'bold 10px Arial, Helvetica, sans-serif'; g.fillText(name, w / 2, kind === 0 ? 9 : 11); g.fillStyle = ink; g.font = 'bold 29px "Arial Narrow", Arial, Helvetica, sans-serif'; if (kind === 3) { [-1, 1].forEach((side, i) => { g.textAlign = side < 0 ? 'right' : 'left'; g.fillText(medal[k][i] + (i ? 'BEHKPRTY'[k] : ''), w * .44 + side, h * .60); }); return; } g.save(); g.translate(w / 2, h * .58); const s = Math.min(1, (w - 18) / g.measureText(text).width); g.scale(s, 1.12); g.fillText(text, 0, 0); g.restore();
  }); yield;
  // What trucks and vans carry on their sides, on clear ground: names of trades, never of a firm, and two notices for buses.
  const serif = 'bold Georgia, "Times New Roman", serif', slim = 'bold "Arial Narrow", Impact, sans-serif', wide = '900 "Arial Black", Arial, sans-serif', slant = 'italic Georgia, "Times New Roman", serif', bar = (x, y, w, h, fill) => { g.fillStyle = fill; g.fillRect(x, y, w, h); };
  for (const [k, f] of [(w, h) => { g.fillStyle = '#2c6b3a'; write('FRESH PRODUCE', w * .56, h * .40, 58, w * .78, wide); g.fillStyle = '#8f3a22'; write('FRUIT  ·  VEGETABLES  ·  EVERY DAY', w * .56, h * .74, 26, w * .72); disc(w * .085, h * .50, h * .25, '#c8452e'); disc(w * .062, h * .42, h * .06, '#e9927e'); g.strokeStyle = '#3b5a2a'; g.lineWidth = 7; g.beginPath(); g.moveTo(w * .085, h * .26); g.quadraticCurveTo(w * .09, h * .12, w * .115, h * .08); g.stroke(); },
    (w, h) => { bar(0, h * .80, w, h * .07, '#1f3d70'); bar(0, h * .90, w, h * .04, '#c5832b'); g.fillStyle = '#1f3d70'; write('MOVING & STORAGE', w / 2, h * .36, 64, w * .94, wide); g.fillStyle = '#333'; write('ACROSS TOWN OR ACROSS THE COUNTRY', w / 2, h * .66, 22, w * .8); },
    (w, h) => { g.fillStyle = '#7a3f18'; write('Bread & Rolls', w * .5, h * .42, 84, w * .9, slant); g.fillStyle = '#9a6a35'; write('BAKED BEFORE YOU WAKE UP', w / 2, h * .82, 24, w * .7, serif); },
    (w, h) => { bar(0, 0, w, h * .12, '#8c2a22'); bar(0, h * .88, w, h * .12, '#8c2a22'); g.fillStyle = '#8c2a22'; write('PLUMBING & HEATING', w / 2, h * .40, 62, w * .92, slim); g.fillStyle = '#222'; write('REPAIRS  ·  BOILERS  ·  DRAINS', w / 2, h * .70, 26, w * .8); },
    (w, h) => { g.fillStyle = '#22506b'; write('LINEN SERVICE', w / 2, h * .42, 66, w * .88, serif); g.fillStyle = '#4b7f98'; write('hotels and restaurants', w / 2, h * .80, 32, w * .7, slant); },
    (w, h) => { g.fillStyle = '#b0303f'; write('Flowers', w * .56, h * .46, 100, w * .7, slant); for (let i = 0; i < 6; i++) disc(w * .13 + cos(i * PI / 3) * h * .19, h * .5 + sin(i * PI / 3) * h * .19, h * .14, '#d9697c'); disc(w * .13, h * .5, h * .11, '#e8b23c'); },
    (w, h) => { box(0, 0, w, h, down(0, h, [[0, '#86b9cf'], [.55, '#e6d8b0'], [.56, '#2e6f8d'], [1, '#194c68']])); for (let i = 0; i < 24; i++) bar(w * .02 + i * w * .018, h * (.55 - .10 - .28 * Math.abs(sin(i * 2.4))), w * .014, h * .5, '#5c6c78'); bar(0, h * .56, w * .5, h * .44, '#2e6f8d'); g.fillStyle = '#ffffff'; write('SEE THE HARBOR', w * .72, h * .38, 46, w * .48, wide); write('take a boat this weekend', w * .72, h * .76, 28, w * .46, slant); },
    (w, h) => { box(0, 0, w, h, '#d9402f'); ['#f2c14e', '#ffffff', '#2f6f73', '#f2e3c6', '#1f2d3a'].forEach((t, i) => bar(w * (.04 + i * .035), h * (.16 + (i % 3) * .05), w * .028, h * (.68 - (i % 3) * .05), t)); g.fillStyle = '#ffffff'; write('READ SOMETHING LONG', w * .62, h * .38, 46, w * .7, wide); write('your library is open tonight', w * .62, h * .74, 30, w * .6, slant); },
  ].entries()) { at(ART.letters[k], f); yield; }
  // Graffiti: fat letters over one another, and quick signatures. The words mean nothing.
  const tag = (x, y, size, tone, turn) => { g.save(); g.translate(x, y); g.rotate(turn); g.scale(size, size); g.strokeStyle = tone; g.lineWidth = .10; g.lineCap = g.lineJoin = 'round'; let u = 0; for (let i = 0; i < 3 + next(3); i++) { const h = .8 + next(60) / 100, w = .35 + next(35) / 100, k = next(4); g.beginPath(); g.moveTo(u, k & 1 ? -h : .1); if (k < 2) { g.lineTo(u + w * .3, k ? .1 : -h); g.lineTo(u + w, k ? -h * .9 : .05); } else { g.quadraticCurveTo(u + w * 1.4, -h * 1.1, u + w * .5, -h * .45); g.quadraticCurveTo(u + w * 1.5, -h * .1, u + w * .1, .12); } if (k === 1) g.lineTo(u + w * 1.2, .2); g.stroke(); u += w * 1.15; } g.beginPath(); g.moveTo(-.25, .42); g.quadraticCurveTo(u * .5, .15, u + .5, .30); g.lineTo(u + .2, .48); g.stroke(); g.restore(); };
  [['OZKER', '#e86a9a', '#f4c9da', '#2b2f7a'], ['RUMO', '#58b8c9', '#dff3f4', '#1c1c22'], ['VEXAL', '#f0b23a', '#fbe7a8', '#7a1f28'], ['TILK', '#c9ced2', '#ffffff', '#15161a']].forEach(([word, fill, pale, edge], k) => at(ART.scrawl[k], (w, h) => {
    const n = word.length, step = w * .82 / n, letters = [...word].map((c, i) => ({ c, x: w * .09 + step * (i + .5), y: h * (.60 + (next(20) - 10) / 160), a: (next(40) - 20) / 90, s: 1 + next(20) / 100 })), each = f => { for (const l of letters) { g.save(); g.translate(l.x, l.y); g.rotate(l.a); g.scale(l.s * 1.05, l.s * 1.25); f(l.c); g.restore(); } };
    g.font = `900 ${h * .56}px "Arial Black", Impact, Arial, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.strokeStyle = edge; g.lineWidth = 34; each(c => g.strokeText(c, 0, 0)); g.strokeStyle = pale; g.lineWidth = 20; each(c => g.strokeText(c, 0, 0));
    for (const l of letters) { g.save(); g.translate(l.x, l.y); g.rotate(l.a); g.scale(l.s * 1.05, l.s * 1.25); g.strokeStyle = edge; g.lineWidth = 13; g.strokeText(l.c, 0, 0); g.fillStyle = down(-h * .25, h * .25, [[0, pale], [.35, fill], [1, fill]]); g.lineWidth = 3; g.strokeStyle = fill; g.strokeText(l.c, 0, 0); g.fillText(l.c, 0, 0); g.restore(); }
    for (let i = 0; i < 3; i++) tag(w * (.05 + i * .32 + next(10) / 100), i % 2 ? h * .97 : h * .16, 26 + next(14), ['#17181a', '#1f3f9a', '#a32230'][(i + k) % 3], (next(20) - 10) / 60);
  }));
}
/** The sheet, for all materials at once. `ready()` paints it if need be, half as large on phones, where nothing of it stays outside the graphics card; `drop()` gives it back. */
export const art = { value: null, work: null, canvas: null, drop() { this.value?.dispose(); this.value = this.work = this.canvas = null; },
  begin(small) { const c = this.canvas = document.createElement('canvas'), k = small ? .5 : 1; c.width = WIDE * k; c.height = HIGH * k; this.small = small; this.work = draw(c); },
  finish() { for (const _ of this.work); const c = this.canvas, small = this.small; this.work = this.canvas = null; const sheet = this.value = new THREE.CanvasTexture(c); if (small) sheet.onUpdate = () => { c.width = c.height = 0; }; sheet.premultiplyAlpha = true; sheet.flipY = false; sheet.colorSpace = THREE.SRGBColorSpace; sheet.anisotropy = 8; sheet.wrapS = sheet.wrapT = THREE.ClampToEdgeWrapping; },
  ready(small) { if (this.value) return; if (!this.work) this.begin(small); this.finish(); },
  /** The same ahead of time and in pieces, on a computer while the loading screen still covers the map: painted when the first car came near, the sheet held the map for half a second. A car that comes first gets the rest done at once. */
  async early(small) { if (this.value || this.work) return; this.begin(small); const w = this.work; while (this.work === w) { if (w.next().done) { this.finish(); break; } await breath(); } },
};

const HEAD = `varying vec4 vTint, vTone, vMore; varying vec3 vOwn, vRay, vFace; varying vec2 vArt, vBrake, vHead; uniform float uDay;`;
const VERTEX = moving => `attribute vec4 tint, tone; attribute vec2 art; ${HEAD} ${moving ? '' : 'attribute vec4 spot; attribute vec3 spin; float steer;'}
  vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }
  /** The front wheels, turned to the side. */
  vec3 steered(vec3 p, float at) { if (spin.x <= 0.) return p; float c = cos(steer), s = sin(steer); vec3 m = vec3(spin.x, 0., sign(position.z) * spin.z) * at; p -= m; return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s) + m; }
  vec3 back(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c - p.z * s, p.y, p.z * c + p.x * s); }`;
const LOOK = `${HEAD} uniform sampler2D uArt;
  float cloud(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1., 0.), vec2(12.99, 78.23)), dot(i + vec2(0., 1.), vec2(12.99, 78.23)), dot(i + 1., vec2(12.99, 78.23)))) * 43758.55); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
  /** The amber sign of a bus: a letter for the borough and two digits, in dots. Routes are made up. */
  vec3 dots(vec3 p, vec3 way, float route, float fine) {
    bool ends = abs(way.x) > abs(way.z); float high = ends ? p.x > 0. ? .26 : .22 : .18, low = ends ? p.x > 0. ? 2.44 : 2.10 : 2.44, u = ends ? (p.x > 0. ? -p.z : p.z) : (p.x - 3.) * sign(p.z), cell = high / 7.; vec2 g = vec2(u / cell + 5.5, (p.y - low) / cell - 1.), i = floor(g);
    if (i.x < 0. || i.x > 10. || i.y < 0. || i.y > 4.) return vec3(.0); float at = floor(i.x / 4.); int x = int(i.x - at * 4.), y = int(i.y); if (x > 2) return vec3(0.); float n = mod(route, 128.); int d = at < .5 ? route > 127.5 ? 10 : 11 : at < 1.5 ? int(floor(n / 10.)) % 10 : int(mod(n, 10.));
    int glyph = d == 0 ? 31599 : d == 1 ? 11415 : d == 2 ? 29671 : d == 3 ? 29647 : d == 4 ? 23497 : d == 5 ? 31183 : d == 6 ? 31215 : d == 7 ? 29257 : d == 8 ? 31727 : d == 9 ? 31695 : d == 10 ? 24429 : 27566;
    float on = float(glyph >> (y * 3 + 2 - x) & 1); vec2 f = fract(g) - .5; return vec3(1., .52, .06) * on * mix(1. - smoothstep(.30, .48, length(f)), .62, clamp(fine / cell * 1.4, 0., 1.)); }
  vec3 reflected(vec3 r, float rough); vec3 mirrorAt(vec3 p, vec3 r, float rough);
  /** Where one looks when the painted sheet lies some metres behind the surface, as the mirrors of a lamp do. It stays within the lamp's own part of the sheet. */
  vec2 deeper(vec2 uv, vec3 ray, vec3 face, float deep) {
    vec3 a = dFdx(vOwn), b = dFdy(vOwn), p = cross(b, face), q = cross(face, a), way = (ray / max(-dot(ray, face), .3) + face) * deep; float k = dot(a, p); if (abs(k) < 1e-12) return uv;
    vec2 cell = vec2(.25, .0625), low = floor(uv / cell) * cell, at = uv + (dFdx(uv) * dot(way, p) + dFdy(uv) * dot(way, q)) / k; return clamp(at, low + .004, low + cell - .004); }
  /** Lettering and graffiti on the side of a truck; vTint has how common each is, and which kind of side it is. Both sides read from left to right. */
  vec3 painted(vec3 paint, vec2 at, vec3 face, float seed) {
    if (abs(face.x) < .5 && vOwn.z < 0.) at.x = 1. - at.x; vec2 dx = dFdx(at), dy = dFdy(at); bool notice = vTint.r > .9; float which = floor(mod(seed * .77, 6.)); if (notice) which = 6. + mod(seed, 2.);
    if (fract(seed * .377) < vTint.r) { vec2 frame = notice ? vec2(1.) : vec2(.86, .40), q = (at - (notice ? vec2(0.) : vec2(.07, .22))) / frame; if (all(greaterThan(q, vec2(0.))) && all(lessThan(q, vec2(1.)))) { vec2 size = vec2(.5, .0625); vec4 ink = textureGrad(uArt, vec2(mod(which, 2.) * .5, .75 + floor(which * .5) * .0625) + (q * .985 + .0075) * size, dx / frame * size, dy / frame * size); if (dot(paint, vec3(.33)) < .16 && !notice) ink.rgb = vec3(ink.a) * .7; paint = paint * (1. - ink.a) + ink.rgb; } }
    float side = floor(seed + (abs(face.x) > .5 ? 5. : vOwn.z > 0. ? 0. : 3.)); if (fract(side * .591) < vTint.g) { float big = .62 + .36 * fract(side * .437); vec2 frame = vec2(.98, .74) * big, q = (at - vec2(.01 + (.98 - frame.x) * fract(side * .713), .99 - frame.y)) / frame; which = mod(side, 4.); if (all(greaterThan(q, vec2(0.))) && all(lessThan(q, vec2(1.)))) { vec2 size = vec2(.5, .125); vec4 ink = textureGrad(uArt, vec2(mod(which, 2.) * .5, .5 + floor(which * .5) * .125) + (q * .985 + .0075) * size, dx / frame * size, dy / frame * size); float hue = mod(floor(side * .25), 3.); if (hue > .5) ink.rgb = hue > 1.5 ? ink.gbr : ink.brg; paint = paint * (1. - ink.a) + ink.rgb; } }
    return paint; }
  /** From the car's own axes to those of the map, and back. */
  vec3 outward(vec3 v) { return vec3(v.x * vHead.x + v.z * vHead.y, v.y, v.z * vHead.x - v.x * vHead.y); }
  vec3 inward(vec3 v) { return vec3(v.x * vHead.x - v.z * vHead.y, v.y, v.z * vHead.x + v.x * vHead.y); }
  float slab(vec2 p, vec2 mid, vec2 half_, float r, float w) { vec2 q = abs(p - mid) - half_ + r; return 1. - smoothstep(-w, w, length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r); }
  /** What one sees through a window: seats, the wheel, perhaps a driver, and daylight from the windows opposite. */
  vec3 within(vec3 p, vec3 d, vec3 size, vec2 ends, float driver, float seed) {
    float seat = size.x * 10. - 5., belt = size.y * 4., roof = size.z * 4., wide = max(abs(p.z), .58) - .03, w = .012; vec3 lining = mix(vec3(.030, .030, .032), vec3(.12, .105, .085), step(.72, fract(seed * .137))), cloth = lining * .85;
    float tz = d.z == 0. ? 1e4 : (sign(d.z) * wide - p.z) / d.z, dash = ends.x * 10. - 5., rear = ends.y * 10. - 5., tx = d.x == 0. ? 1e4 : ((d.x > 0. ? dash + .15 : rear) - p.x) / d.x, ty = d.y == 0. ? 1e4 : ((d.y > 0. ? roof : belt - .38) - p.y) / d.y, t = min(max(tz, 0.), min(max(tx, 0.), max(ty, 0.))); vec3 q = p + d * t, c;
    vec3 out_ = reflected(outward(d), .25) * (wide > 1.1 ? .24 : .42); if (ty <= t) c = d.y > 0. ? lining * 1.3 : vec3(.010); else { float up = smoothstep(belt - .02, belt + .03, q.y) * (1. - smoothstep(roof - .10, roof - .05, q.y)); if (tz <= t) up *= 1. - slab(q.xy, vec2(seat + .02, belt + .2), vec2(.05, .5), .01, w); c = mix(lining * .5, out_, up); }
    // Seats stand across the car: the backs of the front ones, and those behind.
    float hides = 0.; if (abs(d.x) > .001) for (int k = 1; k >= 0; k--) {
      float at = seat - float(k) * .92; if (at < rear + .25) continue; float s = (at - p.x) / d.x; if (s <= 0. || s > t) continue; vec2 m = vec2(abs(p.z + d.z * s), p.y + d.y * s); float has = max(slab(m, vec2(.37, belt - .20), vec2(.23, .33), .09, w), slab(m, vec2(.37, belt + .235), vec2(.125, .085), .05, w)); c = mix(c, cloth * (k == 0 ? 1. : .8) * (d.x > 0. ? .8 : 1.5) * smoothstep(belt - .5, belt + .35, m.y), has); if (k == 0 && d.x > 0.) hides = has;
    }
    { float at = seat + .52, s = (at - p.x) / (abs(d.x) < .001 ? .001 : d.x); if (s > 0. && s < t) { vec2 m = vec2(p.z + d.z * s + .37, p.y + d.y * s - belt + .06); float ring = abs(length(m * vec2(1., 1.12)) - .175); c = mix(c, vec3(.018), 1. - smoothstep(.012, .012 + w, ring)); } }
    if (p.x > seat + .3 && d.y < 0.) { float s = (belt + .01 - p.y) / d.y; vec3 m = p + d * s; if (s > 0. && s < t + .4 && m.x > dash - .30) c = mix(lining * .9, vec3(.022), .6); }
    if (driver > .5 && hides < .5) {   // an egg for the head, with hair and a face in shade, and a larger one for the shoulders
      vec3 o = p - vec3(seat + .13, belt + .235, -.37), e = d; o.y *= .8; e.y *= .8; float A = dot(e, e), B = dot(o, e), D = B * B - A * (dot(o, o) - .0121), pick = fract(seed * .31); if (D > 0. && B < 0.) { vec3 n = (o - e * (B + sqrt(D)) / A) / .11; c = (n.y > .42 || n.x < .1 && n.y > -.45 ? mix(vec3(.016, .012, .010), vec3(.09, .07, .055), step(.78, fract(seed * .57))) : mix(vec3(.21, .135, .10), vec3(.06, .036, .026), pick) * (.75 + .35 * n.x)) * (.70 + .35 * n.y); }
      else { vec3 r = vec3(.15, .25, .25); o = (p - vec3(seat + .12, belt - .17, -.37)) / r; e = d / r; A = dot(e, e); B = dot(o, e); D = B * B - A * (dot(o, o) - 1.); if (D > 0. && B < 0.) { vec3 n = o - e * (B + sqrt(D)) / A; c = mix(vec3(.035), .05 + .035 * cos(6.283 * (fract(seed * .173) + vec3(0., .33, .67))), .6) * (.45 + .55 * n.y); } } }
    return c * mix(.25, 1., uDay); }`;

const STILL = 'steer = step(.55, fract(spot.w * .73)) * (fract(spot.w * .37) - .5) * .8;';   // some have parked with their wheels turned
/** Gives a Lambert material the looks of a car. A moving one gets its place from life.js through `place`: code that sets \`spot\`, and `own`: what it needs before. */
export function carMaterial(m, uniforms, place) {
  m.customProgramCacheKey = () => 'car' + (place ? 1 : 0) + m.type;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms, m.isMeshDepthMaterial ? {} : { uArt: art }); const cast = m.isMeshDepthMaterial;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${place ? place.own : ''}${VERTEX(!!place)}`).replace('#include <beginnormal_vertex>', cast ? '' : `${place ? place.go : STILL} vFace = steered(${place ? 'spun(normal)' : 'normal'}, 0.); vec3 objectNormal = turned(vFace);`)
      .replace('#include <begin_vertex>', `${cast ? place ? place.go : STILL : ''} vec3 own = steered(${place ? 'rolled(position)' : 'position'}, 1.); ${cast ? 'own *= vec3(.985, .975, .95);' : ''} vec3 transformed = turned(own) + vec3(spot.x, 0., spot.y);
        ${cast ? '' : `vTint = vec4(tint.rgb, tint.a * 255.); vTone = tone; vArt = art; vOwn = own; vec3 eye = cameraPosition - modelMatrix[3].xyz - vec3(spot.x, 0., spot.y); vRay = own - back(eye); vHead = vec2(cos(spot.z), sin(spot.z)); ${place ? place.more : 'vMore = vec4(spot.w, 0., 0., 0.); vBrake = vec2(0.);'}`}`).replace('#include <defaultnormal_vertex>', '#include <defaultnormal_vertex>\n');
    if (!cast) s.vertexShader = s.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n vMore.y = shadeOf;').replace('void main() {', 'attribute float shade;\nvoid main() { float shadeOf = shade;'); if (cast) return;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LOOK}`).replace('#include <color_fragment>', `
        int made = int(vTint.a + .5); float seed = floor(vMore.x + .5), night = 1. - uDay, light = vMore.y, fine = length(fwidth(vOwn)); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.), seen = vec3(0.); float shine = 0., mirror = .04, rough = 0.;
        vec3 ray = normalize(vRay), face = normalize(vFace); { float d = dot(face, ray); if (d > -.02) face = normalize(face - ray * (d + .02)); } float edge = pow(1. - max(-dot(face, ray), 0.), 5.);
        if (made == ${OF.PAINT} || made == ${OF.TONED} || made == ${OF.NUMBER} || made == ${OF.PANEL}) { if (made == ${OF.TONED}) base = texture2D(uArt, vArt).rgb; if (made == ${OF.NUMBER}) base = textureGrad(uArt, vArt + vec2(mod(vArt.x < .0625 ? seed : floor(seed / 8.), 8.) * .125, 0.), dFdx(vArt), dFdy(vArt)).rgb; vec3 tone = pow(vTone.rgb, vec3(2.2)); if (made == ${OF.NUMBER} && vTint.r < .5) tone = vec3(1.); else if (made == ${OF.NUMBER} || made == ${OF.TONED} && vTint.b < .5) base = base.rrr; float pale = dot(tone, vec3(.33)); if (made == ${OF.PANEL}) { base = vec3(1.); if (vTint.b > .3) tone = vec3(.68, .68, .64); } base *= tone; if (made == ${OF.PANEL}) { base = painted(base, vArt, face, seed); } base *= mix(1.12, .72, sqrt(1. - max(-dot(face, ray), 0.)) * (1. - pale)); shine = 1.; mirror = .05 + .05 * (1. - pale); if (made == ${OF.NUMBER} && vTint.r < .5) glow = base * night * .9 * min(vMore.z, 1.); }
        else if (made == ${OF.SEAM}) { vec3 tone = pow(vTone.rgb, vec3(2.2)); base = tone * .10 + .002; }
        else if (made == ${OF.RIM}) { base *= fract(seed * .381) > .70 ? .10 : .62; shine = 1.; mirror = .26; rough = .16; }
        else if (made == ${OF.CLOTH}) base = (.10 * (.4 + .6 * cos(6.283 * (fract(seed * .173) + vec3(0., .33, .67)))) + .02) * vTint.rgb;
        else if (made == ${OF.METAL}) { shine = 1.; mirror = .34; rough = .12; }
        else if (made == ${OF.GLASS}) { if (vTint.g > 0.) seen = within(vOwn, ray, vTint.rgb, vArt, vMore.z, seed); base = vec3(.004); shine = 1.; mirror = .085; }
        else if (made == ${OF.WHEEL}) { base = texture2D(uArt, vArt).rgb; float pale = smoothstep(.12, .45, base.g); if (fract(seed * .381) > .70 && (vArt.x < .5 || vArt.x > .75)) base *= mix(1., .20, pale); shine = pale; mirror = .22 * pale; rough = .2;
          if (abs(face.z) < .6) base *= .45 + .55 * smoothstep(.003, .008 + fine, abs(mod(vOwn.z, .044) - .022)); }   // the grooves of the tread
        else if (made == ${OF.PLATE}) { float k = mod(seed, 24.) + 8.; if (vTint.r < .5) k = mod(vArt.x < .055 ? seed : floor(seed / 8.), 8.); base = textureGrad(uArt, vArt + vec2(mod(k, 8.) * .125, floor(k / 8.) * .03125), dFdx(vArt), dFdy(vArt)).rgb; shine = .3; }
        else if (made >= ${OF.PRINT} && made <= ${OF.TAIL}) { base = texture2D(uArt, made == ${OF.PRINT} ? vArt : deeper(vArt, ray, face, made == ${OF.HEAD} ? .045 : .02)).rgb * base; shine = made == ${OF.PRINT} ? .45 : 1.; mirror = made == ${OF.PRINT} ? .04 : .07;
          float flash = 0.; { int sign_ = int(vMore.z + .5) - 1; if (sign_ == 3 || sign_ == (vOwn.z > 0. ? 2 : 1)) flash = 1.; }
          if (made == ${OF.HEAD}) glow = vec3(1., .40, .03) * flash * (.25 + 1.6 * smoothstep(.12, .40, base.r - base.b)) + base * vec3(1., .95, .85) * (vBrake.y * mix(3.6, .55, uDay) + .10 * uDay); if (made == ${OF.TAIL}) { float red = smoothstep(.10, .5, base.r - base.g); glow = vec3(1., .03, .02) * red * (vBrake.y * night * .8 + vBrake.x * mix(2.2, 1.5, uDay) + flash * 1.7) + base * .12 * uDay; } }
        else if (made == ${OF.SIGN}) { base = texture2D(uArt, vArt).rgb; glow = base * night * .9 * min(vMore.z, 1.); shine = .5; }
        else if (made == ${OF.LED}) glow = dots(vOwn, face, vMore.w, fine) * mix(1.5, 1.1, uDay);
        else if (made == ${OF.MATT}) { shine = .10; rough = .3; }
        else if (made == ${OF.AMBER} || made == ${OF.BLINK}) { shine = .8; glow = base * night * .8 * min(vMore.z, 1.); }
        // Dust from the road, more on some cars than on others.
        if (made != ${OF.GLASS} && made != ${OF.PLATE}) { float dust = smoothstep(.75, .12, vOwn.y) * (.25 + .75 * fract(seed * .619)) * (.45 + .55 * cloud(vOwn.xy * vec2(2.3, 5.) + seed)) * .55; base = mix(base, vec3(.115, .105, .092), dust * (made == ${OF.HEAD} || made == ${OF.TAIL} ? .3 : 1.)); shine *= 1. - dust * .8; }
        base *= mix(.35, 1., light); diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = vTone.a;`)
      .replace('#include <opaque_fragment>', `
        if (night > 0.) glow += base * vec3(1., .66, .34) * night * (.045 + .15 * max(vFace.y, 0.));   // what the street's lamps give, from above
        { vec3 r = reflect(ray, face); float some = clamp((mirror + (1. - mirror) * edge * .92) * shine, 0., 1.) * mix(.30, 1., light), sunny = clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .003), 0., 1.);
          outgoingLight = mix(outgoingLight + seen, mirrorAt(cameraPosition + outward(vRay), outward(r), rough), some); float hit = max(dot(r, inward(uSunWay)), 0.);
          outgoingLight += shine * sunny * uDay * vec3(1., .94, .84) * (3.2 * pow(hit, 700.) + (made == ${OF.GLASS} ? 0. : .16 * pow(hit, 22.))); }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}
