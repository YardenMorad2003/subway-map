#!/bin/sh
# Downloads the city's list of its street signs (about 400 MB) and makes site/data/c/ from it.  usage: tools/corners/fetch.sh WORK      (needs what pack.py names, and site/data/g/ and o/ as they are now)
set -e; W=$1; HERE=$(dirname "$0"); mkdir -p "$W/raw"
get() { [ -s "$W/raw/$1" ] || curl -sS --compressed --retry 3 -o "$W/raw/$1" "$2"; }
CITY=https://data.cityofnewyork.us/resource
for b in Manhattan Bronx Brooklyn Queens "Staten Island"; do   # signs that stand today, one borough at a time
  f="$W/raw/sg_$(echo "$b" | tr -d ' ').csv"; [ -s "$f" ] || curl -sS --compressed --retry 3 -G -o "$f" "$CITY/qt6m-xctn.csv" --data-urlencode "\$limit=900000" --data-urlencode "\$where=record_type='Current' and sign_x_coord is not null and borough='$b'" \
    --data-urlencode "\$select=order_number,borough,on_street,from_street,to_street,side_of_street,order_completed_on_date,sign_code,sign_description,sign_size,sign_location,distance_from_intersection,arrow_direction,support,sign_x_coord,sign_y_coord" &
done; wait
get inkn-q76z.geojson "$CITY/inkn-q76z.geojson?\$limit=600000"; get bus.json "$CITY/gkb8-hn5i.json?\$limit=50000"   # street centre lines, bus stops
for a in bx b m q si busco; do get gtfs_$a.zip "https://rrgtfsfeeds.s3.amazonaws.com/gtfs_$a.zip"; python3 -I -c "import sys, zipfile; open(sys.argv[2], 'wb').write(zipfile.ZipFile(sys.argv[1]).read('stops.txt'))" "$W/raw/gtfs_$a.zip" "$W/raw/stops_$a.txt"; done   # where buses stop
python3 "$HERE/pack.py" "$W" "$HERE/../../site/data"
