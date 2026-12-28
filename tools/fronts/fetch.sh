#!/bin/sh
# Real sidewalk sheds and sidewalk cafes for the fronts of buildings.   tools/fronts/fetch.sh WORK_DIR   (run from the top of the repository, after tools/shapes; needs curl, python3 and node)
# Asks NYC Open Data only for numbers and places: no names of owners, applicants or businesses are downloaded.
set -e; W=$1; mkdir -p "$W"; D=https://data.cityofnewyork.us/resource; NOW=$(date +%F)
# DOB NOW: Build - Approved Permits: sidewalk sheds with a permit that is still good
[ -s "$W/sheds.json" ] || curl -sf -G "$D/rbx6-tga4.json" --data-urlencode "\$select=bin,max(latitude) as lat,max(longitude) as lon" --data-urlencode "\$where=work_type='Sidewalk Shed' and permit_status='Permit Issued' and expired_date>'$NOW'" --data-urlencode "\$group=bin" --data-urlencode "\$limit=50000" -o "$W/sheds.json"
# Dining Out NYC: licences for tables on the sidewalk
[ -s "$W/cafes.json" ] || curl -sf -G "$D/fpeh-f7ci.json" --data-urlencode "\$select=bin,latitude as lat,longitude as lon" --data-urlencode "\$where=license_type='Sidewalk' and license_status='Issued'" --data-urlencode "\$limit=50000" -o "$W/cafes.json"
# Outlines of those buildings
[ -s "$W/feet.json" ] || python3 - "$W" <<'P'
import json, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; bins = sorted({r['bin'] for f in ('sheds', 'cafes') for r in json.load(open(f'{W}/{f}.json')) if r.get('bin') and not r['bin'].endswith('000000')})
def get(some):
    q = urllib.parse.urlencode({'$select': 'bin,the_geom', '$where': 'bin in (%s)' % ','.join(f"'{b}'" for b in some), '$limit': 5000})
    for left in range(4, -1, -1):
        try: return json.load(urllib.request.urlopen('https://data.cityofnewyork.us/resource/5zhs-2jue.json?' + q, timeout=60))
        except OSError:
            if not left: raise
with ThreadPoolExecutor(6) as pool: out = [r for part in pool.map(get, [bins[i:i + 120] for i in range(0, len(bins), 120)]) for r in part]
json.dump(out, open(f'{W}/feet.json', 'w')); print(len(bins), 'buildings,', len(out), 'outlines')
P
node tools/fronts/pack.mjs "$W" site/data
