#!/bin/sh
# Downloads everything the realistic look is made from into $PHOTO_WORK (45 GB free while the land cover is unpacked), then makes site/data/p, t and looks.json.
# usage: sh tools/photo/fetch.sh site/data <data/census>/nta_areas.json      needs numpy opencv-python-headless pandas pyarrow rasterio shapely numba
set -e
export PHOTO_WORK="${PHOTO_WORK:-/tmp/w}"; W="$PHOTO_WORK"; D=$(dirname "$0"); NYC=https://data.cityofnewyork.us; mkdir -p "$W/raw" "$W/cls"
get() { curl -fsS --retry 4 -G -o "$W/raw/$1" "$NYC/resource/$2.csv" --data-urlencode "\$select=$3" --data "\$limit=${4:-2000000}&\$offset=${5:-0}" --data-urlencode "\$order=:id"; }
# Building records: footprints, tax lots, landmarks, facade inspections, street trees
for i in 0 1 2 3; do get foot.$i.csv 5zhs-2jue the_geom,bin,base_bbl,construction_year,height_roof,feature_code,name 275000 $((i * 275000)) & done; wait
get pluto.csv 64uk-42ks bbl,bldgclass,landuse,yearbuilt,yearalter2,numfloors,unitsres,lotarea,bldgarea,histdist
get lpc.csv gpmc-yuvp bin,bbl,mat_prim,mat_sec,style_prim,date_combo
get fisp.csv xubg-57si bin,cycle,sequence_no,exterior_wall_type_s_,exterior_wall_type_other_description,exterior_wall_material_s_,exterior_wall_material_other_description
curl -fsS -G -o "$W/raw/trees.csv" "$NYC/resource/hn5i-inap.csv" --data-urlencode "\$select=dbh,geometry,genusspecies" --data-urlencode "\$where=tpstructure='Full'" --data "\$limit=2000000"
curl -fsS -G -o "$W/states.json" "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0/query" --data-urlencode "where=STUSAB IN ('NY','NJ','CT','PA','MA','RI')" --data "outFields=STUSAB&f=geojson&outSR=4326&maxAllowableOffset=0.0005&geometryPrecision=5"
# Land cover of 2017 (trees, grass, water). Only its reduced copies are unpacked: the full picture is 97 GB, and an empty file stands in for it.
curl -fsSL --retry 4 -o "$W/raw/landcover.zip" "$NYC/api/views/he6d-2qns/files/64c49dc7-c17f-43db-a4e3-669a28f73234?download=true&filename=Land_Cover.zip"
mkdir -p "$W/lc"; unzip -q -o -d "$W/lc" "$W/raw/landcover.zip" '*.rde' '*.rrd' '*.img' '*.xml' '*.dbf'; truncate -s 97743545509 "$W/lc/Land_Cover/NYC_2017_LiDAR_LandCover.ige"
python3 "$D/areas.py" "$1" "$2"; python3 "$D/footprints.py"; python3 "$D/facades.py"
python3 "$D/tiles.py" nyc 17 "$W/t/nyc17" < "$W/l_nyc17.txt"; python3 "$D/tiles.py" usgs 15 "$W/t/us15" < "$W/l_box15.txt"; python3 "$D/tiles.py" usgs 13 "$W/t/us13" < "$W/l_met13.txt"; python3 "$D/tiles.py" usgs 10 "$W/t/us10" < "$W/l_all10.txt"
python3 "$D/classes.py"; python3 "$D/bake.py" 0 0 999; python3 "$D/bake.py" 1; python3 "$D/bake.py" 0 0 999 edge
python3 "$D/trees.py" "$1/t"; python3 "$D/kinds.py" "$1"; python3 "$D/index.py" "$1"; python3 "$D/looks.py" "$W" "$1"
