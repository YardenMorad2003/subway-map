#!/bin/sh
# Downloads the public lists of shops, then packs the city: buildings with their walls and shops (site/data/d and the city's share of f/), and signs (site/data/s).
# usage: sh tools/signs/fetch.sh OLD site/data      after tools/walls/fetch.sh, whose $PHOTO_WORK it shares. Needs numpy pandas shapely pyarrow urllib3
set -e
export PHOTO_WORK="${PHOTO_WORK:-/tmp/w}"; W="$PHOTO_WORK/signs"; D=$(dirname "$0"); mkdir -p "$W"
get() { [ -s "$W/$1.csv" ] || curl -fsSG --retry 4 -o "$W/$1.csv" "https://$2.csv" --data-urlencode "\$limit=400000" --data-urlencode "\$select=$3" ${4:+--data-urlencode "$4"}; }
CITY=data.cityofnewyork.us/resource; STATE=data.ny.gov/resource; SINCE=$(date -d '18 months ago' +%Y-%m-%d); TODAY=$(date +%Y-%m-%d)
get restaurants $CITY/43nn-pn8j "camis,dba,building,street,latitude,longitude,bin,max(inspection_date) as seen" "\$group=camis,dba,building,street,latitude,longitude,bin"
get licences $CITY/w7w3-xahh "dba_trade_name,business_category,address_building,address_street_name,latitude,longitude,bin" "\$where=license_status='Active' and lic_expir_dd>='$TODAY'"
get food $STATE/9a8c-vfzj "dba_name,entity_name,street_number,street_name,georeference" "\$where=upper(county) in ('NEW YORK','KINGS','QUEENS','BRONX','RICHMOND')"
get salons $STATE/y3u4-jbgh "business_name,license_holder_name,business_address_1,georeference" "\$where=georeference is not null"
get liquor $STATE/9s3h-dpkz "dba,description,actualaddressofpremises,georeference" "\$where=premisescounty in ('New York','Kings','Queens','Bronx','Richmond')"
get storefronts $CITY/92iy-9c3n "bin" "\$where=reporting_year like '%2025%'"
get retail $CITY/64uk-42ks "bbl,retailarea" "\$where=retailarea>0"
for l in male.first female.first all.last; do f="$W/$(echo $l | sed 's/all.last/last/;s/.first//').txt"; [ -s "$f" ] || curl -fsS --retry 4 -o "$f" "https://www2.census.gov/topics/genealogy/1990surnames/dist.$l"; done   # names of people, to keep them off the signs
python3 "$D/names.py"; python3 "$D/../shapes/pack.py" "$1" "$2"; python3 "$D/pack.py" "$2"
