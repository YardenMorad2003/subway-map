#!/bin/sh
# Downloads what facts.py needs into WORK: every building's outline with its number and year (Building Footprints), the use and size of every lot (PLUTO), and the Landmarks Preservation Commission's list of buildings in historic districts. All from NYC Open Data, no key needed; about 480 MB.
#   sh tools/windows/fetch.sh WORK
set -e; mkdir -p "$1/raw"; get() { [ -s "$1" ] || { curl -fsS --retry 6 -G -o "$1.part" "https://data.cityofnewyork.us/resource/$2.csv" --data-urlencode "\$select=$3" --data "\$limit=${4:-2000000}&\$offset=${5:-0}" --data-urlencode "\$order=:id" && mv "$1.part" "$1"; }; }
get "$1/lpc.csv" gpmc-yuvp bin,bbl,date_low,date_high,arch_build,altered,style_prim,style_sec,mat_prim,use_orig,build_type,hist_dist
get "$1/raw/pluto.csv" 64uk-42ks bbl,bldgclass,yearbuilt,numfloors,unitsres,unitstotal,histdist
for i in 0 1 2 3 4 5 6 7 8; do get "$1/raw/foot.$i.csv" 5zhs-2jue the_geom,bin,base_bbl,construction_year,height_roof 137500 $((i * 137500)); done
