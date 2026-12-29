"""Lists all scripts and the first data in site/index.html, so that the browser asks for them at once instead of finding one after the other: python3 tools/preload.py site

Run it after adding or removing a script. A script that is missing from the list still loads, only later.
"""
import os
import re
import sys

site = sys.argv[1]; found = []


def follow(f):
    if f in found: return
    found.append(f); text = open(f'{site}/{f}', encoding='utf8').read()
    for to in re.findall(r"^(?:import|export) [^;]*?from '([^']+)'", text, re.M): follow('vendor/three.module.js' if to == 'three' else os.path.normpath(os.path.join(os.path.dirname(f), to)))


follow('js/main.js'); follow('js/city-worker.js'); follow('js/earth-worker.js')   # the helpers' scripts too: they are other programs, but the browser keeps what it has fetched
line = ''.join(f'<link rel="modulepreload" href="{f}">' for f in found) + ''.join(f'<link rel="preload" as="fetch" crossorigin href="data/{f}.json">' for f in ('index', 'network', 'timetable', 'rail'))
page = open(f'{site}/index.html', encoding='utf8').read(); page = re.sub(r'<link rel="modulepreload".*\n', '', page); at = page.index('</head>'); open(f'{site}/index.html', 'w', encoding='utf8').write(page[:at] + line + '\n' + page[at:]); print(len(found), 'scripts')
