// How people move: every pose of a walk, of standing, talking, looking at a phone and sitting, worked out once from a few rules and kept in a small picture that the vertex shader reads (person-shapes.js).
//
// Each row of the picture is one moment; three texels say where one bone is then. A walk is made the way feet move: a foot that is down stays where it is while the body goes over it, rolls from heel to toe and then
// swings through; the hips dip, sway and turn, the shoulders turn against them, and the knees and elbows follow from where feet and hands have to be. Nothing here is recorded from anyone.
const { PI, sin, cos, sqrt, min, max, abs, hypot, acos } = Math, TAU = 2 * PI;
export const BONES = ['pelvis', 'waist', 'chest', 'neck', 'head', 'arm.l', 'fore.l', 'hand.l', 'thigh.l', 'shin.l', 'foot.l', 'toe.l', 'arm.r', 'fore.r', 'hand.r', 'thigh.r', 'shin.r', 'foot.r', 'toe.r', 'ground'], AT = Object.fromEntries(BONES.map((b, i) => [b, i]));
const PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 0, 8, 9, 10, 2, 12, 13, 0, 15, 16, 17, -1];
export const WALK = 24, STAND = 32, PERIOD = 9;   // moments in one walk of two steps, and in one round of standing, which takes so many seconds
/** Ways to walk, each with the metres gone in two steps by someone 1.75 m tall. On a bike it is once round with the pedals. */
export const WALKS = { plain: 1.44, brisk: 1.62, slow: 1.12, phone: 1.30, bag: 1.42, pockets: 1.38, push: 1.34, lead: 1.40, cup: 1.38, ride: 4.6 }, STANDS = ['wait', 'pockets', 'phone', 'talk', 'listen', 'bag', 'cup', 'push', 'lead', 'sit', 'sitphone', 'sittalk'];

// --- small sums with places and turns (nine numbers, row by row) ---
const mul = (a, b) => { const o = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j]; return o; }, on = (m, v) => [0, 3, 6].map(i => m[i] * v[0] + m[i + 1] * v[1] + m[i + 2] * v[2]);
const X = a => [1, 0, 0, 0, cos(a), -sin(a), 0, sin(a), cos(a)], Y = a => [cos(a), 0, sin(a), 0, 1, 0, -sin(a), 0, cos(a)], Z = a => [cos(a), -sin(a), 0, sin(a), cos(a), 0, 0, 0, 1];
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => add(a, b, -1), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], long = a => hypot(a[0], a[1], a[2]), unit = a => { const l = long(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
/** A turn: nod (forward is negative), then roll, then round the upright. */
const turn = ([nod = 0, yaw = 0, roll = 0]) => mul(Y(yaw), mul(X(roll), Z(nod)));
const frame = (d, n) => { d = unit(d); n = unit(sub(n, d.map(v => v * dot(n, d)))); const c = cross(d, n); return [d[0], n[0], c[0], d[1], n[1], c[1], d[2], n[2], c[2]]; }, flip = m => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
/** A smooth line through points [when, value]; `round` when it goes on from its end to its start. */
function through(p, t, round = 0) {
  const n = p.length, g = i => round ? [p[(i + n) % n][0] + Math.floor(i / n) * round, p[(i + n) % n][1]] : p[max(0, min(n - 1, i))]; if (round) t = (t % round + round) % round; else t = max(p[0][0], min(p[n - 1][0], t)); let i = 0; while (i < n - (round ? 1 : 2) && t > g(i + 1)[0]) i++; if (round && t < p[0][0]) { i = n - 1; t += round; }
  const [a, b, c, d] = [g(i - 1), g(i), g(i + 1), g(i + 2)], h = c[0] - b[0] || 1, u = (t - b[0]) / h, m = (c[1] - a[1]) / (c[0] - a[0] || 1) * h, k = (d[1] - b[1]) / (d[0] - b[0] || 1) * h; return b[1] * (1 + 2 * u) * (1 - u) ** 2 + m * u * (1 - u) ** 2 + c[1] * u * u * (3 - 2 * u) + k * u * u * (u - 1);
}
const wave = (t, k = 1, from = 0) => sin(TAU * (t * k + from)), soft = (a, b, x) => { const t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Where all bones are, from a few wishes: how the trunk leans and turns, where the feet are and how they stand, and how arms swing or where hands are (`to` from the shoulder, `reach` from the ground). */
function posed(at, toe, w) {
  const R = new Array(20), T = new Array(20), pelvis = add(at[0], w.shift || [0, 0, 0]), put = (b, r) => { const p = PARENT[b]; R[b] = r; T[b] = add(on(R[p], sub(at[b], at[p])), T[p]); }; R[0] = turn(w.pelvis || []); T[0] = pelvis; R[19] = X(0); T[19] = at[19];
  put(1, mul(R[0], turn(w.waist || []))); put(2, mul(R[1], turn(w.chest || []))); put(3, mul(R[2], turn(w.neck || []))); put(4, mul(R[3], turn(w.head || [])));
  for (const s of ['l', 'r']) {
    const side = s === 'r' ? 1 : -1, A = AT['thigh.' + s], leg = w[s], a = sub(at[A + 1], at[A]), b = sub(at[A + 2], at[A + 1]), la = long(a), lb = long(b); T[A] = add(on(R[0], sub(at[A], at[0])), T[0]);
    let to = sub(leg.at, T[A]), d = min(long(to), (la + lb) * .9985); const u = unit(to), ahead = unit(sub([cos(leg.out * .7), 0, side * sin(leg.out * .7) + (leg.knee || 0) * side], u.map(v => v * (u[0] * cos(leg.out * .7) + u[2] * side * sin(leg.out * .7))))), c = (la * la + d * d - lb * lb) / (2 * d), knee = add(add([0, 0, 0], u, c), ahead, sqrt(max(0, la * la - c * c))), foot = u.map(v => v * d);
    const n = cross(ahead, u).map(v => -v), rest = [0, 0, 1]; R[A] = mul(frame(knee, n), flip(frame(a, rest))); R[A + 1] = mul(frame(sub(foot, knee), n), flip(frame(b, rest))); T[A + 1] = add(T[A], knee); T[A + 2] = add(T[A], foot); R[A + 2] = mul(Y(-side * leg.out), Z(leg.pitch || 0)); put(A + 3, mul(R[A + 2], Z(leg.toe || 0)));
    // An arm hangs and swings by its angles, or its hand goes to a place, given from the shoulder: ahead, up, and out to the side.
    const S = AT['arm.' + s], arm = w['arm' + s] || {}, e = sub(at[S + 1], at[S]), f = sub(at[S + 2], at[S + 1]), le = long(e), lf = long(f), C = R[2]; T[S] = add(on(C, sub(at[S], at[2])), T[2]); let up, low, hinge;
    if (arm.to || arm.reach) {
      const g = arm.reach ? on(flip(C), sub(arm.reach, T[S])) : [arm.to[0], arm.to[1], arm.to[2] * side], d = min(long(g), (le + lf) * .998), u = unit(g), hint = arm.elbow || [-.35, -1, .45], v = [hint[0], hint[1], hint[2] * side], q = unit(sub(v, u.map(k => k * dot(v, u)))), c = (le * le + d * d - lf * lf) / (2 * d); up = add(u.map(k => k * c), q, sqrt(max(0, le * le - c * c))); low = sub(u.map(k => k * d), up); hinge = cross(up, low);
    } else { const { swing = 0, away = .05, bend = .25, inward = .1 } = arm, H = mul(X(-side * away), Z(swing)); up = on(H, [0, -1, 0]); hinge = on(H, [-side * inward * -1, 0, 1]); const k = [cos(bend), sin(bend)], q = cross(unit(hinge), up); low = add(up.map(v => v * k[0]), q, k[1]); }
    up = unit(up).map(v => v * le); R[S] = mul(C, mul(frame(up, hinge), flip(frame(e, [0, 0, 1])))); const F = mul(C, mul(frame(low, hinge), flip(frame(f, [0, 0, 1])))), roll = (arm.roll || 0) * side; R[S + 1] = mul(F, Y(roll * .5)); T[S + 1] = add(T[S], on(C, up)); T[S + 2] = add(T[S + 1], on(C, unit(low).map(v => v * lf))); R[S + 2] = mul(mul(F, Y(roll)), turn([arm.wrist || 0, 0, (arm.tilt || 0) * side]));
  }
  return [R, T];
}

// --- walking ---
const DOWN = .62;   // the share of the time that a foot is on the ground
/** A foot at one moment of the walk (0: its heel comes down), `S` metres gone in two steps. */
function foot(at, toe, t, S, side, lift, out) {
  const ankle = at[AT['foot.' + side]], ball = [at[AT['toe.' + side]][0] - .01, 0], heel = [ankle[0] - .055, 0], reach = S * .245, pitch = through([[0, .30], [.045, .13], [.09, 0], [.20, 0], [.34, -.02], [.46, -.30], [.55, -.66], [.62, -.98], [.68, -1.05], [.76, -.66], [.85, -.08], [.93, .24]], t, 1) * (.55 + .45 * lift), z = ankle[2];
  const rolls = (t, a) => { const x = reach - S * t, p = a > 0 ? heel : ball, dx = ankle[0] - p[0], dy = ankle[1] - p[1]; return [x + p[0] - ankle[0] + dx * cos(a) - dy * sin(a), p[1] + dx * sin(a) + dy * cos(a)]; }; let x, y;
  if (t <= DOWN) [x, y] = rolls(t, pitch); else { const u = (t - DOWN) / (1 - DOWN), [x0, y0] = rolls(DOWN, -.98 * (.55 + .45 * lift)), [x1, y1] = rolls(0, .30 * (.55 + .45 * lift)), h = u * u * (3 - 2 * u) * .82 + .18 * u; x = x0 + (x1 - x0) * h; y = y0 + (y1 - y0) * u + lift * (.062 * sin(PI * min(1, u * 1.45)) * (1 - u * .3) - .022 * sin(PI * u)); }
  return { at: [x + ankle[0], y, z * .72], pitch, toe: t < DOWN && pitch < 0 ? -pitch * .8 : t >= DOWN ? .75 * max(0, 1 - (t - DOWN) / .12) : 0, out };
}
function walk(at, toe, how) {
  const S = WALKS[how], lift = { slow: .55, brisk: 1.15, phone: .85 }[how] || 1, lean = { slow: -.13, brisk: -.05, phone: -.03, push: -.07 }[how] || -.02, out = how === 'slow' ? .16 : .09, dips = [], all = []; const L = at[8][1] - at[9][1] + at[9][1] - at[10][1];
  const pel = t => [lean * .3, .085 * lift * cos(TAU * t), -.050 * lift * cos(TAU * (t - .15))], feet = t => ({ r: foot(at, toe, t, S, 'r', lift, out), l: foot(at, toe, (t + .5) % 1, S, 'l', lift, out) });
  for (let i = 0; i < WALK; i++) {   // how far the hips must come down for both feet to reach the ground
    const t = i / WALK, f = feet(t), P = turn(pel(t)); let y = -.010 - .006 * lift; for (const s of ['l', 'r']) { const down = (s === 'r' ? t : (t + .5) % 1) < DOWN, A = AT['thigh.' + s], h = on(P, sub(at[A], at[0])), dx = f[s].at[0] - at[0][0] - h[0], dz = f[s].at[2] - h[2]; if (down) y = min(y, sqrt(max(.1, (L * .992) ** 2 - dx * dx - dz * dz)) + f[s].at[1] - h[1] - at[0][1]); } dips.push(y);
  }
  let dip = dips; for (let k = 0; k < 3; k++) dip = dip.map((v, i) => min(dips[i] + .004, (dip[(i + WALK - 1) % WALK] + 2 * v + dip[(i + 1) % WALK]) / 4));
  for (let i = 0; i < WALK; i++) {
    const t = i / WALK, c = cos(TAU * t), f = feet(t), q = pel(t), down = { slow: -.16, phone: -.34 }[how] || 0, k = { slow: .55, brisk: 1.25, phone: .9, push: .4 }[how] || 1, w = { ...f, shift: [.0, dip[i], .017 * cos(TAU * (t - .30))], pelvis: q, waist: [lean * .35, -.10 * k * c - .02, -q[2] * .55], chest: [lean * .5, -.10 * k * c, -q[2] * .4], neck: [down * .45 - lean * .5, .05 * k * c, 0], head: [down * .55 - lean * .3 + .012 * wave(t, 2), .06 * k * c, -.01 * c] };
    const swings = s => { const g = s === 'r' ? c : -c, a = .36 * k; return { swing: -a * g + .02 - .05 * k, away: how === 'slow' ? .10 : .055, bend: (how === 'brisk' ? .62 : .24) + .17 * k * (1 - g), inward: .22, roll: .15 }; }; w.arml = swings('l'); w.armr = swings('r'); const b = .008 * wave(t, 2, .1), low = { ...w.armr, swing: .02 + .10 * -c, away: .07, bend: .14 };
    if (how === 'phone') w.armr = { to: [.255, -.155 + b, -.085], elbow: [-.35, -1, .30], roll: 1.15, wrist: .15 }; else if (how === 'cup') w.armr = { to: [.235, -.215 + b, .02], elbow: [-.4, -1, .3], roll: .15, wrist: .1 }; else if (how === 'bag') w.armr = low;
    else if (how === 'pockets') for (const s of ['l', 'r']) w['arm' + s] = { to: [.045, -.435 + b * .5, -.050], elbow: [-1, -.1, .85], roll: .5, wrist: .25 }; else if (how === 'push') for (const s of ['l', 'r']) w['arm' + s] = { to: [.43, -.335 - w.shift[1] * .5, .005], elbow: [-.2, -1, .55], roll: -1.2, wrist: .25 }; else if (how === 'lead') w.armr = { to: [.25, -.36 + b, .03], elbow: [-.5, -1, .3], roll: -.3, wrist: .1 };
    all.push(posed(at, toe, w));
  } return all;
}

/** On a bike: hips on the saddle, hands on the grips, feet on the pedals of life-shapes.js. */
function ride(at, toe) {
  const { hip, crank, arm, hands } = SADDLE, all = [], shift = [hip[0] - at[8][0], hip[1] - at[8][1] + .015, 0];
  for (let i = 0; i < WALK; i++) {
    const t = i / WALK, foot = s => { const a = -TAU * t + (s === 'r' ? 0 : PI), pitch = -.16 - .20 * cos(a + .9), ankle = at[AT['foot.' + s]], ball = at[AT['toe.' + s]], dx = ankle[0] - ball[0], dy = ankle[1] - ball[1] + .075; return { at: [crank[0] + arm * cos(a) + dx * cos(pitch) - dy * sin(pitch), crank[1] + arm * sin(a) + dx * sin(pitch) + dy * cos(pitch), (s === 'r' ? 1 : -1) * .115], pitch, out: .06, toe: 0 }; };
    const w = { shift: [shift[0], shift[1], .010 * cos(TAU * t)], pelvis: [-.20, 0, .025 * cos(TAU * t)], waist: [-.16, 0, -.015 * cos(TAU * t)], chest: [-.14, 0, -.01 * cos(TAU * t)], neck: [.16, 0, 0], head: [.26, 0, 0], l: foot('l'), r: foot('r') }; for (const s of ['l', 'r']) w['arm' + s] = { reach: [hands[0], hands[1], hands[2] * (s === 'r' ? 1 : -1)], elbow: [-.25, -1, .75], roll: -1.0, wrist: .30 }; all.push(posed(at, toe, w));
  } return all;
}

// --- standing and sitting ---
function stand(at, toe, how) {
  const all = [], sits = how.startsWith('sit'), hip = at[0], ankle = s => at[AT['foot.' + s]], tip = how === 'phone' || how === 'sitphone';
  for (let i = 0; i < STAND; i++) {
    const t = i / STAND, breath = wave(t, 2) * .006, over = how === 'push' || how === 'lead' ? .3 * wave(t) : { wait: 1, listen: -1, pockets: -1, bag: 1 }[how] * (.75 + .25 * wave(t, 1, .1)) || .7 * wave(t, 1), k = over, nod = how === 'listen' ? .07 * max(0, wave(t, 3)) * soft(.35, .45, t) * (1 - soft(.75, .85, t)) : 0, talk = how === 'talk' || how === 'sittalk', g = talk ? 1 : 0; let w;
    if (sits) {
      const cross_ = how === 'sittalk', seat = .475 - hip[1], lean = how === 'sitphone' ? -.30 : how === 'sit' ? .12 : .02, f = (s, x, z, y = 0, pitch = 0) => ({ at: [x, ankle(s)[1] + y, z], pitch, out: .12, toe: 0 });
      w = { shift: [-.02, seat, 0], pelvis: [.16 + lean * .25, 0, 0], waist: [lean * .4 - .08, .03 * wave(t), 0], chest: [lean * .5 - .05 + breath, .05 * wave(t, 1, .2) * (1 + g), 0], neck: [tip ? -.26 : -.03 - lean * .2, .08 * wave(t, 1, .3), 0], head: [tip ? -.24 : -.04 - lean * .4 + nod, .16 * wave(t, 1, .32), 0], l: f('l', .44, -.13), r: cross_ ? { at: [.52, .44, -.05], pitch: -.35, out: .05, toe: 0, knee: -.05 } : how === 'sit' ? f('r', .50, .17) : f('r', .36, .12) };
      if (cross_) w.l = f('l', .43, -.08); const rests = z => ({ to: [.33, -.375, z], elbow: [-.6, -.6, .8], roll: -.9, wrist: .1 }); w.arml = rests(-.06); w.armr = rests(-.02);
      if (how === 'sitphone') { w.armr = { to: [.30, -.27 + breath, -.12], elbow: [-.2, -1, .5], roll: 1.1, wrist: .1 }; w.arml = { to: [.31, -.28 + breath, -.13], elbow: [-.2, -1, .5], roll: 1.0, wrist: .1 }; }
      if (cross_) w.armr = { to: [.30 + .05 * wave(t, 3), -.20 + .07 * wave(t, 2, .2), .06 + .05 * wave(t, 3, .3)], elbow: [-.3, -1, .5], roll: .7 + .4 * wave(t, 3, .1), wrist: .1 };
    } else {
      const z = .035 * k, bend = s => (s === 'r' ? max(0, -k) : max(0, k)), leg = s => ({ at: [ankle(s)[0] + bend(s) * .075 + (s === 'r' ? .02 : -.02), ankle(s)[1], ankle(s)[2] * 1.12 + (s === 'r' ? .02 : -.02) * bend(s)], pitch: 0, out: .16 + .14 * bend(s), toe: 0 });
      w = { l: leg('l'), r: leg('r'), shift: [0, -.012 - .010 * abs(k), z], pelvis: [.01, -.05 * k, .055 * k], waist: [0, .03 * k, -.05 * k], chest: [breath + (tip ? -.07 : 0), .03 * k + g * .06 * wave(t, 2), -.03 * k], neck: [tip ? -.20 : 0, .04 * wave(t, 1, .4), 0], head: [(tip ? -.24 : -.02) - nod + g * .03 * wave(t, 4), .10 * wave(t, 1, .43) * (tip ? .2 : 1), .02 * wave(t, 2)] };
      const hangs = s => ({ swing: -.02 + .02 * wave(t, 1, .2), away: .065, bend: .22, inward: .3, roll: .2 }); w.arml = hangs('l'); w.armr = hangs('r');
      const pocket = { to: [.045, -.435, -.050], elbow: [-1, -.1, .85], roll: .5, wrist: .25 };
      if (how === 'pockets') { w.arml = pocket; w.armr = pocket; } else if (how === 'phone') { w.armr = { to: [.245, -.17 + breath, -.10], elbow: [-.35, -1, .25], roll: 1.15, wrist: .15 }; w.arml = { to: [.16, -.36, -.16], elbow: [-.8, -.8, .6], roll: .2 }; }
      else if (how === 'cup') { const sip = soft(.55, .65, t) * (1 - soft(.75, .85, t)); w.armr = { to: [.235 - .055 * sip, -.21 + .245 * sip, -.02 - .10 * sip], elbow: [-.4, -1, .3 + .5 * sip], roll: .15 + .5 * sip, wrist: .1 + .1 * sip }; w.head[0] += .10 * sip; w.arml = pocket; } else if (how === 'bag') w.arml = pocket;
      else if (how === 'push') for (const s of ['l', 'r']) w['arm' + s] = { to: [.43, -.335 + .006, .005], elbow: [-.2, -1, .55], roll: -1.2, wrist: .25 }; else if (how === 'lead') w.armr = { to: [.22, -.40, .03], elbow: [-.5, -1, .3], roll: -.3, wrist: .1 };
      else if (how === 'talk') { const a = .5 + .5 * wave(t, 2), b = .5 + .5 * wave(t, 3, .3), c = soft(.05, .15, t) * (1 - soft(.72, .85, t)); const rest = [.10, -.47, .01], hand = (x, y, z) => rest.map((v, i) => v + ([x, y, z][i] - v) * c); w.armr = { to: hand(.27 + .06 * a, -.25 + .11 * b, .02 + .10 * a), elbow: [-.4, -1, .4], roll: .55 + .5 * b, wrist: .15 * a }; w.arml = { to: hand(.25 + .04 * b, -.31 + .08 * a, .03 + .06 * b), elbow: [-.4, -1, .4], roll: .5 + .3 * a, wrist: .1 }; }
      else if (how === 'listen') { w.armr = { to: [.185, -.245 + breath, -.235], elbow: [.1, -1, .55], roll: -.75, wrist: 0 }; w.arml = { to: [.215, -.225 + breath, -.215], elbow: [.1, -1, .55], roll: -.55, wrist: 0 }; }
    }
    all.push(posed(at, toe, w));
  } return all;
}

// --- a dog ---
export const DOG = ['body', 'neck', 'head', 'tail', 'arm.l', 'fore.l', 'paw.l', 'thigh.l', 'shin.l', 'heel.l', 'arm.r', 'fore.r', 'paw.r', 'thigh.r', 'shin.r', 'heel.r'];
//                   where each bone turns in a dog 50 cm high at the shoulder, whose middle is above the origin
export const DOG_AT = [[-.02, .44, 0], [.20, .50, 0], [.31, .63, 0], [-.30, .50, 0], ...[-1, 1].flatMap(s => [[.17, .40, .07 * s], [.145, .24, .072 * s], [.165, .075, .072 * s], [-.24, .41, .065 * s], [-.18, .26, .075 * s], [-.285, .125, .075 * s]])];
export const TROT = .82;   // metres in one round of its legs
function dog(t, goes) {
  const R = [], T = [], P = [-1, 0, 1, 0, 0, 4, 5, 0, 7, 8, 0, 10, 11, 0, 13, 14], put = (b, r) => { const p = P[b]; R[b] = p < 0 ? r : mul(R[p], r); T[b] = p < 0 ? add(DOG_AT[b], [0, goes ? .010 * wave(t, 2) : 0, 0]) : add(on(R[p], sub(DOG_AT[b], DOG_AT[p])), T[p]); }, k = goes ? 1 : 0;
  put(0, turn([.015 * wave(t, 2, .2) * k, .03 * wave(t) * k, 0])); put(1, turn([.04 * wave(t, 2, .1) * k + .08 * wave(t) * (1 - k), .3 * wave(t, 1, .2) * (1 - k), 0])); put(2, turn([.05 * wave(t, 2) - .05, .35 * wave(t, 1, .27) * (1 - k), .1 * wave(t, 2) * (1 - k)])); put(3, turn([.25, .35 * wave(t, goes ? 2 : 7), 0]));
  for (const [b, from, back] of [[4, 0, 0], [10, .5, 0], [7, .27, 1], [13, .77, 1]]) { const c = cos(TAU * (t + from)), s = sin(TAU * (t + from)), up = max(0, -s); if (back) { put(b, Z(k * (.38 * c + .03))); put(b + 1, Z(k * (-.10 - .45 * up + .1 * c))); put(b + 2, Z(k * (.12 + .30 * up - .25 * c))); } else { put(b, Z(k * (.38 * c))); put(b + 1, Z(k * (.55 * up - .10 * c - .02))); put(b + 2, Z(k * (-1.0 * up + .05))); } }
  return [R, T];
}

/** Where a rider sits, holds on and pedals: RIDE in life-shapes.js, and the grips. */
const SADDLE = { hip: [-.24, .97], crank: [-.06, .29], arm: .165, hands: [.385, 1.06, .25] };

/** Where in the picture of all poses something starts, for the rigs with these names: walk(rig, name), stand(rig, name), dog: [walking, standing], at(rig). */
export function rows(names) {
  const w = Object.keys(WALKS), per = w.length * (WALK + 1) + STANDS.length * (STAND + 1), dogs = names.length * per, home = dogs + WALK + STAND + 2, first = rig => names.indexOf(rig) * per;
  return { high: home + names.length + 1, walk: (rig, h) => first(rig) + w.indexOf(h) * (WALK + 1), stand: (rig, h) => first(rig) + w.length * (WALK + 1) + STANDS.indexOf(h) * (STAND + 1), dog: [dogs, dogs + WALK + 1], at: rig => home + names.indexOf(rig) };
}
/** All poses as one picture: {wide, high, data (four numbers a texel)}; rows() says what is where. Every round ends with its first moment again, so that rows may be mixed. */
export function poses(rigs) {
  const names = Object.keys(rigs), where = rows(names), wide = BONES.length * 3, { high } = where, data = new Float32Array(wide * high * 4);
  const row = (y, [R, T], at) => { for (let b = 0; b < T.length; b++) { const m = R[b], o = sub(T[b], on(m, at[b])); for (let k = 0; k < 3; k++) data.set([m[k * 3], m[k * 3 + 1], m[k * 3 + 2], o[k]], (y * wide + b * 3 + k) * 4); } }, round = (y, all, at) => { all.forEach((p, i) => row(y + i, p, at)); row(y + all.length, all[0], at); };
  for (const n of names) { const { at: A, toe } = rigs[n], at = [...A, [0, 0, 0]]; for (const h in WALKS) round(where.walk(n, h), h === 'ride' ? ride(at, toe) : walk(at, toe, h), at); for (const h of STANDS) round(where.stand(n, h), stand(at, toe, h), at); at.forEach((p, b) => data.set([...p, 1], (where.at(n) * wide + b * 3) * 4)); }
  for (const [y, n, goes] of [[where.dog[0], WALK, true], [where.dog[1], STAND, false]]) round(y, Array.from({ length: n }, (_, i) => dog(i / n, goes)), DOG_AT);
  return { wide, high, data };
}
