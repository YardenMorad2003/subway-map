#!/bin/sh
# Downloads the ferry timetable, ferry lines, marinas and piers, and makes site/data/water.json from them.  usage: tools/water/fetch.sh WORK      (needs numpy, scipy, shapely, pyarrow)
set -e; W=$1; HERE=$(dirname "$0"); mkdir -p "$W/raw" "$W/gtfs"
[ -s "$W/raw/ferry.zip" ] || curl -sS --retry 3 -o "$W/raw/ferry.zip" https://nycferry.connexionz.net/rtt/public/utility/gtfs.aspx      # NYC Ferry's own timetable
unzip -qo "$W/raw/ferry.zip" -d "$W/gtfs"
[ -s "$W/raw/hydro.geojson" ] || curl -sS --compressed --retry 3 -o "$W/raw/hydro.geojson" "https://data.cityofnewyork.us/resource/6hbv-tek4.geojson?\$limit=600000"      # piers as drawn from the air
over() { [ -s "$3" ] || python3 "$HERE/../streets/overture.py" "$@"; }
over theme=transportation/type=segment/ geometry,bbox,subtype,class "$W/seg.pkl"                   # ferry lines
over theme=base/type=infrastructure/ geometry,bbox,subtype,class,names,source_tags "$W/infra.pkl"  # piers
over theme=base/type=land_use/ geometry,bbox,subtype,class,names "$W/use.pkl"                      # marinas
python3 "$HERE/pack.py" "$W" "$HERE/../../site/data"
python3 "$HERE/sheepshead.py" "$HERE/../../site/data"      # boats at Sheepshead Bay's piers, made up
