#!/bin/sh
# Downloads the city's drawings of its streets (about 1.4 GB) and makes site/data/g/ from them.  usage: tools/streets/fetch.sh WORK
set -e; W=$1; HERE=$(dirname "$0"); mkdir -p "$W/raw"
get() { [ -s "$W/raw/$1.geojson" ] || curl -sS --compressed --retry 3 -o "$W/raw/$1.geojson" "https://data.cityofnewyork.us/resource/$2"; }
for i in 0 1 2 3 4 5; do get rb$i "i36f-5ih7.geojson?\$limit=20000&\$offset=$((i * 20000))&\$order=:id" & done; wait   # roadbeds, in pieces because one long download breaks off
for i in 52n9-sdep ees7-4ufv k5k6-6jex inkn-q76z mzxg-pwib; do get $i "$i.geojson?\$limit=600000" & done; wait                 # sidewalks, medians, plazas, centre lines, bike routes
get bus "ycrg-ses3.geojson?\$limit=600000"                                                                                      # bus lanes
python3 "$HERE/overture.py" theme=base/type=infrastructure/ geometry,bbox,class,subtype,source_tags "$W/infra2.pkl"         # crossings, signals, stop signs, mailboxes
python3 "$HERE/read.py" "$W"; python3 "$HERE/lines.py" "$W"; python3 "$HERE/pack.py" "$W" "$HERE/../../site/data" "$W/extra.json"; python3 "$HERE/surfaces.py" "$W" "$HERE/../../site/data"
soda() { curl -sS --compressed --retry 3 -G -o "$W/raw/$1.geojson" "https://data.cityofnewyork.us/resource/inkn-q76z.geojson" --data-urlencode "\$where=status='2' and rw_type in($2)" --data-urlencode '$limit=200000'; }
soda fast "'2','3','9'"; soda street "'1','3'"; python3 "$HERE/highways.py" "$W/raw/fast.geojson" "$W/raw/street.geojson" "$HERE/../../site/data"   # lanes of highways; needs site/data/bridges.json
curl -sS --retry 3 -o "$W/historic.geojson" "https://data.cityofnewyork.us/resource/skyk-mpzq.geojson?\$limit=5000"                    # historic districts
python3 "$HERE/overture.py" theme=transportation/type=segment/ geometry,bbox,class,subtype,road_surface "$W/segments.pkl"    # which streets are paved with stone
python3 "$HERE/pave.py" "$W" "$HERE/../../site/data"
node "$HERE/bus.mjs" "$W/raw/bus.geojson" "$HERE/../../site/data"                                                                          # red bus lanes, added to pave.json
mid() { [ -s "$W/raw/mid.geojson" ] || curl -sS --compressed --retry 3 -G -o "$W/raw/mid.geojson" "https://data.cityofnewyork.us/resource/inkn-q76z.geojson" --data-urlencode "\$where=status='2' and rw_type in('1','3') and trafdir in('TW','FT','TF')" --data-urlencode '$select=the_geom,trafdir,number_travel_lanes,number_park_lanes,from_level_code,to_level_code' --data-urlencode '$limit=600000'; }
mid; cp "$W/raw/mzxg-pwib.geojson" "$W/raw/bike.geojson"; node "$HERE/more.mjs" "$W" "$HERE/../../site/data"                    # lanes of streets that lines.py leaves out: lanes.json
node --max-old-space-size=9000 "$HERE/drives.mjs" "$W" "$HERE/../../site/data"; node "$HERE/stops.mjs" "$HERE/../../site/data"      # where cars drive and park on them, and the bus stops: drives.json; then tools/life/far.mjs
# then tools/things/pack.py with $W/extra.json
