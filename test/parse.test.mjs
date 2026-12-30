// Every script of the page can be read at all: the other tests load only some of them.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';

for (const dir of ['site/js/', 'site/phone/js/']) test('scripts in ' + dir, () => {
  const bad = fs.readdirSync(new URL('../' + dir, import.meta.url)).filter(f => f.endsWith('.js')).filter(f => { const text = fs.readFileSync(new URL('../' + dir + f, import.meta.url)); return spawnSync(process.execPath, ['--input-type=module', '--check', '-'], { input: text }).status !== 0; });
  assert.deepEqual(bad, []);
});

// It happened more than once that code was joined to the end of a // comment and was silently switched off (the sun's strength and colour for a whole day, for one).
for (const dir of ['site/js/', 'site/phone/js/']) test('no code hides behind a // comment in ' + dir, () => {
  const bad = [];
  for (const f of fs.readdirSync(new URL('../' + dir, import.meta.url)).filter(f => f.endsWith('.js'))) fs.readFileSync(new URL('../' + dir + f, import.meta.url), 'utf8').split('\n').forEach((l, i) => {
    const m = l.match(/(?<![:"'`\\/])\/\/ (.*)$/); if (m && !/`/.test(m[1]) && /[a-z)] \w+(?:\.\w+)+ (?:=|\+=|\*=) [^;]*;|[a-z)\]] ?(?:=|\+=|\*=) [^=].*;\s*$|[;)}] [\w.]+\([^)]*\);\s*$/i.test(m[1])) bad.push(`${f}:${i + 1} ${m[1].slice(-60)}`);
  });
  assert.deepEqual(bad, []);
});
