#!/usr/bin/env node
// Gets the data ready for a quick first picture on a slow line. Nothing in them changes, they are only written again, smaller and in the order in which one sees them:
//   node tools/first.mjs site/data      the very last step of a build, 20 seconds; test/first.test.mjs says when it was forgotten
// - the drawn buildings of icons.json by place (tools/icons/parts.mjs): site/data/icons/
// - the heights of hills.bin, the city apart from the suburbs (tools/hills/parts.mjs): hills-city.bin, hills-wide.bin
// - in index.json `mixed`: the few squares that have houses both of the city's own model (d/) and of the suburbs (m/); for all other squares of the city nobody has to look into m/
// Computers read these; phones, and a map without them, read icons.json and hills.bin as before.
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
import { parts as buildings } from './icons/parts.mjs'; import { parts as hills } from './hills/parts.mjs';

export const mixed = (data, index) => { const city = new Set(index.d); return index.m.flatMap(f => Object.keys(JSON.parse(fs.readFileSync(path.join(data, 'm', f + '.json')))).filter(k => city.has(k))).sort(); };
if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const data = process.argv[2], file = path.join(data, 'index.json'); hills(data); const icons = await buildings(data), index = JSON.parse(fs.readFileSync(file)); index.icons = icons; index.mixed = mixed(data, index); fs.writeFileSync(file, JSON.stringify(index)); console.log(index.mixed.length, 'squares with houses of both kinds');
}
