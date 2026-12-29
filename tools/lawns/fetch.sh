#!/bin/sh
# Downloads the city's drawings of its parks and OpenStreetMap's lawns, fences and benches, and makes site/data/l/ and site/data/piers.json from them.  usage: tools/lawns/fetch.sh WORK
set -e; W=$1; HERE=$(dirname "$0"); SITE=$HERE/../../site/data; mkdir -p "$W/raw"
get() { [ -s "$W/raw/$1.geojson" ] || curl -sS --compressed --retry 3 -o "$W/raw/$1.geojson" "https://data.cityofnewyork.us/resource/$2.geojson?\$limit=600000"; }
get open y6ja-fw4f & get hydro 6hbv-tek4 & get sport qnem-b8re & wait      # parks as drawn from the air (lawns, courts, pools), piers and sea walls, ball fields and courts
get trails vjbm-hsyr & get turf weh8-3ujf & get kids j55h-3upk & wait                              # trails, fields of artificial grass, playgrounds
over() { python3 "$HERE/../streets/overture.py" "$@"; }
over theme=base/type=infrastructure/ id,geometry,bbox,class,subtype,source_tags "$W/infra.pkl"     # benches, lamps, fences, piers
over theme=base/type=land_use/ id,geometry,bbox,class,subtype,source_tags,surface "$W/use.pkl"     # lawns, gardens, pitches, cemeteries
over theme=base/type=land/ id,geometry,bbox,class,subtype,source_tags,surface "$W/land.pkl"        # woods, beaches, rocks
over theme=transportation/type=segment/ geometry,bbox,class,subclass,road_surface "$W/seg.pkl"     # paths
python3 "$HERE/gather.py" "$W" "$SITE"; python3 "$HERE/pack.py" "$W" "$SITE"; python3 "$HERE/highline.py" "$W" "$SITE"; python3 "$HERE/boards.py" "$W" "$SITE"; python3 "$HERE/lots.py" "$W" "$SITE"; python3 "$HERE/paved.py" "$W" "$SITE"; python3 "$HERE/beaches.py" "$W" "$SITE"                       # after tools/streets/ and tools/things/, whose streets and benches gather.py reads
