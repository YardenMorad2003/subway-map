// Works out where a train is between stops, whichever source its times come from.
// A run is { key, route, pattern, from, to, arr[], dep[], hold } with times in epoch seconds,
// indexed like pattern.stops. `hold` is the live feed's last word on where the train is.

/** Share of the distance covered after share u of the time, speeding up and braking at the ends. */
function ease(u, seconds) {
  const a = Math.min(.45, 22 / Math.max(seconds, 1)), v = 1 / (1 - a);
  if (u < a) return v * u * u / (2 * a);
  if (u > 1 - a) return 1 - v * (1 - u) * (1 - u) / (2 * a);
  return v * (u - a / 2);
}

export function locate(run, now) {
  const { pattern: p, arr, dep, from, to } = run;
  const front = i => p.pos[i] + p.length / 2;
  let i = from;
  while (i < to && now >= arr[i + 1]) i++;
  let state = i < to && now >= dep[i] ? 'moving' : 'station', d, next = i;
  if (state === 'moving') {
    const T = arr[i + 1] - dep[i], u = Math.max(0, Math.min(1, (now - dep[i]) / Math.max(T, 1)));
    d = front(i) + (front(i + 1) - front(i)) * ease(u, T); next = i + 1;
  } else d = front(i);
  const h = run.hold && now < run.feedTime + (run.hold.stopped ? 45 : 90) ? run.hold : null;   // old news stops counting
  if (h) {
    if (h.stopped && next > h.i) { d = front(h.i); state = 'station'; next = h.i; }     // still reported at the platform
    else if (!h.stopped && (next > h.i || next === h.i && state === 'station')) {      // not reported as arrived yet
      const prev = h.i > from ? front(h.i - 1) : front(h.i) - 200;
      d = Math.max(prev, front(h.i) - 45); state = 'approaching'; next = h.i;
    }
  }
  // When a train sits longer than predicted, everything after it slips by the same amount.
  const late = Math.max(0, now - (state === 'approaching' ? arr[next] - 10 : state === 'station' && next < to ? dep[next] : now));
  return { d, state, next, late };
}

/** Live predictions shift every update, so glide to the new position instead of jumping. */
export function glide(train, target, dt, top = 30) {
  const gap = target - train.d;
  if (train.d === undefined || Math.abs(gap) > 900) train.d = target;
  else if (gap > 0) train.d += Math.min(gap, Math.min(top, Math.max(gap * .3, 5)) * dt);
  // A train that turns out to be further back waits for its position to catch up; trains don't reverse.
  return train.d;
}
