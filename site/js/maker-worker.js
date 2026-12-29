// Builds shapes for maker.js.
import { carShape } from './car-shapes.js';
import { adverts, glow, slopes } from './sheets.js';
import { front } from './front-shapes.js';
import { cyclist } from './life-shapes.js';
import { people } from './person-build.js';
import { grow, pit } from './tree-shapes.js';
import { shape } from './thing-shapes.js';
import './thing-models.js';
import { jetBridges, tramway, workShape } from './work-shapes.js';

const makers = { tree: grow, bed: pit, thing: shape, front, bike: cyclist, car: carShape, people, waves: slopes, adverts, glow, work: workShape, jets: jetBridges, tram: tramway };
/** The memory of all lists in `v`, to be handed over instead of copied. */
const inside = (v, all = new Set()) => { if (ArrayBuffer.isView(v)) all.add(v.buffer); else if (v && typeof v === 'object') for (const k in v) inside(v[k], all); return all; };
let last = Promise.resolve();
onmessage = ({ data: [id, what, ...how] }) => { last = last.then(async () => { const out = await makers[what](...how); postMessage([id, out], [...inside(out)]); }).catch(e => postMessage([id, null, String(e?.message || e)])); };
