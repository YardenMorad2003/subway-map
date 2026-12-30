# The ground of the city from its open data

What lies on the city's ground and shows from the air, from NYC Open Data. The lists were fetched and cleaned once in the thread "Find datasets to improve map" (files, facts and the tools that made them: `/mnt/project-files/subway-map/drafts/datasets/city-open-data/`, its README names every dataset). The tools here clean them a second time, against the map itself, and pack them for the page.

    C=/mnt/project-files/subway-map/drafts/datasets/city-open-data
    python3 tools/opendata/check.py $C WORK site/data     # against houses, roads and water: WORK/checked.pkl, WORK/report.json (4 minutes; 1 when WORK/houses.pkl is kept)
    python3 tools/opendata/photo.py WORK                  # is each pool still there in the city's photos of 2022 and 2024? (5 minutes, 250 MB of tiles in WORK) After every check.py
    python3 tools/opendata/ground.py WORK site/data       # site/data/y/: what earth-worker.js paints into the photo
    python3 tools/opendata/near.py WORK site/data         # the pools as ground near the eye, in site/data/l/. After every tools/lawns/pack.py
    python3 tools/opendata/signs.py WORK site/data        # billboards and highway sign gantries: site/data/y/signs.json. After bridges/ and highways.mjs when they changed, for the heights of raised roads
    python3 tools/opendata/plazas.py $C WORK site/data    # what stands on plazas and in community gardens: site/data/y/plazas.json, y/ground.json
    python3 tools/opendata/pavement.py $C site/data       # the marks of the asphalt as a picture: site/data/y/pavement.webp

Needs numpy, shapely and opencv (`pip install opencv-python-headless`).

| What | Known | Made up |
| --- | --- | --- |
| Swimming pools (17,793) | outline, public or private, round or not; the 66 that the photo of 2024 shows filled in are left out | tone of the water, rim, steps, which ones stand above the ground follows from their shape |
| Parking lots (20,192) | outline; the ground in them is the city's photo of 2024, the same from which the parked cars were counted, brought to the tone of the 2016 photo by measuring 150 lots in both | nothing |
| Billboards and signs on posts (2,022 faces) | place, length, direction, how many faces (a strip, a V, a triangle), the roof they stand on | heights and how high they hang (from the usual sizes), which ones change their picture, every picture and name (screens.js: things that do not exist). A face on a roof looks towards the nearest street: a rule, checked on 40 in the photo of 2024 |
| Highway sign gantries and arms (2,008; 196 of them the city lists as billboards) | place, length, direction, on which road (444 on raised ones) | height above the road, size and words of the signs. Outside the city highway-things.js goes on inventing one every 900 m |
| Pedestrian plazas (93) | outline; 13 pieces of former roadway have the colour measured in the photos of 2022 and 2024 | tables, parasols, planters, granite blocks; they keep clear of trees, subway stairs, lamps, benches and carts of the map |
| Plazas at the foot of towers (160 of 392) | which tower has one | that the open ground within 30 m of the tower is the plaza; planters, benches and tables on it |
| Community gardens (547) | outline | beds, sheds, bowers and where they stand; the kinds were looked up in 15 gardens in the photo of 2024 |
| Asphalt (81,390 blocks) | the city's newest mark for each block, 1 to 10 (44,324 of them from 2026) | how dark a mark looks: by eye |

Left out: 126 pools in or on a house, 3 on a road, 1 in the water; 237 parking lots of which houses, roads and lawns leave nothing; 120 small signs at highway exits (the map has its own), 19 boards at Times Square (tools/places/times.py has them), 143 gantries whose road is not on the map. No names of private people, no real brands: the names of the gardens and plazas are not used either.
