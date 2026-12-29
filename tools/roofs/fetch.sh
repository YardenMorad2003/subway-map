#!/bin/sh
# Finds what stands and grows on the roofs and packs it into site/data/u/.  usage: tools/roofs/fetch.sh WORK SITE      (SITE: a copy of site/data as tools/shapes/on_roofs.py left it; about 10 GB and two and a half hours, and it goes on where it stopped)
# Afterwards: python3 tools/roofs/settle.py site/data, which is all that is needed when only the houses have changed.
set -e; W=$1/roofs; SITE=$2; HERE=$(dirname "$0"); export PHOTO_WORK=$1; mkdir -p "$W"
city() { [ -s "$W/$1.json" ] || curl -sS --compressed --retry 3 -G -o "$W/$1.json" "https://data.cityofnewyork.us/resource/$2.json" --data-urlencode "\$select=$3" --data-urlencode "\$where=$4" --data-urlencode "\$limit=2000000"; }
city permits w9ak-ipjd bin,filing_status,filing_date "solar_work_type_='YES'"      # building permits for solar panels
[ -s "$W/houses.json" ] || python3 "$HERE/houses.py" "$W"                           # where those houses are
over() { [ -s "$W/$2.pkl" ] || python3 "$HERE/../streets/overture.py" "theme=base/type=$1/" geometry,bbox,class,subtype,source_tags "$W/$2.pkl"; }
over infrastructure infra      # panels and helipads in OpenStreetMap
python3 "$HERE/photos.py"      # and the tiles of tools/shapes/scan.py around the squares in photos.py
python3 "$HERE/find.py" "$SITE"; python3 "$HERE/panels.py" "$SITE"
python3 "$HERE/summer_get.py" all; python3 "$HERE/summer.py" "$SITE" 3 all      # the summer photo of 2019
python3 "$HERE/pack.py" "$W" "$HERE/../../site/data"
