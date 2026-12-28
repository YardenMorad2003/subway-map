// A small reader for the MTA's live feed format (GTFS-realtime protobuf).
// Only the fields this map uses are decoded.
const text = new TextDecoder();

function fields(buf, start, end, visit) {
  let p = start;
  const varint = () => {
    let v = 0, m = 1, b;
    do { b = buf[p++]; v += (b & 127) * m; m *= 128; } while (b & 128 && p < end);
    return v;
  };
  while (p < end) {
    const key = varint(), field = Math.floor(key / 8), type = key & 7;
    if (type === 0) visit(field, varint());
    else if (type === 2) { const n = varint(); visit(field, p, p + n); p += n; }
    else if (type === 1) p += 8;
    else if (type === 5) p += 4;
    else throw new Error('Unreadable live feed');
  }
  if (p !== end) throw new Error('Live feed was cut short');
}

export function decodeFeed(buf) {
  const str = (a, b) => text.decode(buf.subarray(a, b));
  const readTrip = (a, b) => {
    const t = { id: '', route: '', assigned: null };
    fields(buf, a, b, (f, x, y) => {
      if (f === 1) t.id = str(x, y);
      else if (f === 5) t.route = str(x, y);
      else if (f === 3) t.date = str(x, y);
      else if (f === 1001) fields(buf, x, y, (g, v) => { if (g === 2) t.assigned = !!v; });
    });
    return t;
  };
  const readEvent = (a, b) => { let t = 0; fields(buf, a, b, (f, v) => { if (f === 2) t = v; }); return t; };
  const feed = { timestamp: 0, trips: new Map() };
  const entry = t => {
    const k = t.id + '|' + (t.date || '');
    let e = feed.trips.get(k);
    if (!e) feed.trips.set(k, e = { ...t, key: k, stops: [], at: null });
    if (t.assigned !== null) e.assigned = t.assigned;
    return e;
  };
  fields(buf, 0, buf.length, (f, a, b) => {
    if (f === 1) fields(buf, a, b, (g, v) => { if (g === 3) feed.timestamp = v; });
    if (f !== 2) return;
    fields(buf, a, b, (g, x, y) => {
      if (g === 3) {
        let trip; const stops = [];
        fields(buf, x, y, (h, p, q) => {
          if (h === 1) trip = readTrip(p, q);
          else if (h === 2) {
            const s = { stop: '', arr: 0, dep: 0 };
            fields(buf, p, q, (k, m, n) => {
              if (k === 4) s.stop = str(m, n);
              else if (k === 2) s.arr = readEvent(m, n);
              else if (k === 3) s.dep = readEvent(m, n);
            });
            stops.push(s);
          }
        });
        if (trip) entry(trip).stops = stops;
      } else if (g === 4) {
        let trip; const at = { stop: '', status: 2, time: 0 };
        fields(buf, x, y, (h, p, q) => {
          if (h === 1) trip = readTrip(p, q);
          else if (h === 4) at.status = p;
          else if (h === 5) at.time = p;
          else if (h === 7) at.stop = str(p, q);
        });
        if (trip) entry(trip).at = at;
      }
    });
  });
  return feed;
}
