// Every script of the page can be read at all: the other tests load only some of them.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';

for (const dir of ['site/js/', 'site/phone/js/']) test('scripts in ' + dir, () => {
  const bad = fs.readdirSync(new URL('../' + dir, import.meta.url)).filter(f => f.endsWith('.js')).filter(f => { const text = fs.readFileSync(new URL('../' + dir + f, import.meta.url)); return spawnSync(process.execPath, ['--input-type=module', '--check', '-'], { input: text }).status !== 0; });
  assert.deepEqual(bad, []);
});
