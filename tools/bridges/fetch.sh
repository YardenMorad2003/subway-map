#!/bin/sh
# Downloads the outlines of all bridges, the street plan and the laser scan of the bridges' decks, and makes site/data/bridges.json from them.  usage: tools/bridges/fetch.sh WORK
# Sources: New York City's planimetric map (transportation structures) and street centrelines, both NYC Open Data; the city's laser scan of 2017, kept by NOAA. Needs numpy, scipy, shapely, laspy, lazrs, pyproj, and 2 GB for WORK.
set -e; W=$1; HERE=$(dirname "$0"); SITE=$HERE/../../site/data; mkdir -p "$W/raw" "$W/pts"
soda() { name=$1 id=$2; shift 2; [ -s "$W/raw/$name.geojson" ] || curl -sS --compressed --retry 3 -G -o "$W/raw/$name.geojson" "https://data.cityofnewyork.us/resource/$id.geojson" --data-urlencode '$limit=600000' "$@"; }
soda ts r9cu-9r7b & soda inkn inkn-q76z --data-urlencode "\$where=rw_type in('2','3','9')" &
soda st1 inkn-q76z --data-urlencode "\$where=rw_type='1'" --data-urlencode '$select=the_geom,rw_type,full_street_name,streetwidth,to_level_code,trafdir,number_travel_lanes,from_level_code' & wait
python3 "$HERE/scan.py" "$W"; for part in 0 1 2 3; do python3 "$HERE/scan.py" "$W" $part & done; wait   # the parts of the scan that hold bridges, then their points
python3 "$HERE/heights.py" "$W" "$SITE"; python3 "$HERE/pack.py" "$W" "$SITE"; python3 "$HERE/join.py" "$SITE"; python3 "$HERE/dips.py" "$SITE"; python3 "$HERE/double.py" "$SITE"
python3 "$HERE/under.py" "$SITE"; python3 "$HERE/tones.py" "$W" "$SITE"; python3 "$HERE/below.py" "$SITE"; python3 "$HERE/clear.py" "$SITE"; python3 "$HERE/tracks.py" "$SITE"; python3 "$HERE/portals.py" "$SITE"; python3 "$HERE/../trains/banks.py" "$W/banks" "$SITE"; node "$HERE/lifts.mjs" "$SITE"
