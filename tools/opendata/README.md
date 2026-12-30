# The ground of the city from its open data

What lies on the city's ground and shows from the air, from NYC Open Data. The lists were fetched and cleaned once in the thread "Find datasets to improve map" (files, facts and the tools that made them: `/mnt/project-files/subway-map/drafts/datasets/city-open-data/`, its README names every dataset). The tools here clean them a second time, against the map itself, and pack them for the page.

    C=/mnt/project-files/subway-map/drafts/datasets/city-open-data
    python3 tools/opendata/check.py $C WORK site/data     # against houses, roads and water: WORK/checked.pkl, WORK/report.json (4 minutes; 1 when WORK/houses.pkl is kept)
    python3 tools/opendata/photo.py WORK                  # is each pool still there in the city's photos of 2022 and 2024? (5 minutes, 250 MB of tiles in WORK) After every check.py
    python3 tools/opendata/ground.py WORK site/data       # site/data/y/: what earth-worker.js paints into the photo
    python3 tools/opendata/near.py WORK site/data         # the pools as ground near the eye, in site/data/l/. After every tools/lawns/pack.py

Needs numpy, shapely and opencv (`pip install opencv-python-headless`).

| What | Known | Made up |
| --- | --- | --- |
| Swimming pools (17,793) | outline, public or private, round or not; the 66 that the photo of 2024 shows filled in are left out | tone of the water, rim, steps, which ones stand above the ground follows from their shape |
| Parking lots (20,429) | outline; the ground in them is the city's photo of 2024, the same from which the parked cars were counted, brought to the tone of the 2016 photo by measuring 150 lots in both | nothing |
