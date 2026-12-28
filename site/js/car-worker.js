// Builds the shapes of cars away from the main thread: a full one takes up to a tenth of a second.
import { carShape } from './car-shapes.js';

onmessage = e => { for (const [key, name, form] of e.data) { const s = carShape(name, form); postMessage([key, s], Object.values(s).map(a => a.buffer)); } };
