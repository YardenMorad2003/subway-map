# Live 3D subway map

**[Open the live map](https://yardenmorad2003.github.io/subway-map/)**

A 3D map of New York City with every subway train moving along its track. Tap a train for its next stops, ride along with it, see a whole line, or tap a station for arrivals.

## Run it on your computer

```
npm start
```

Then open http://localhost:8080. There is nothing to install or build, but you need Node and Python 3.

## How it works

- `site/` is the whole website. `site/js/main.js` ties it together.
- `site/js/live.js` reads the MTA's live feeds every 20 seconds, straight from the browser. No key is needed.
- `site/js/timetable.js` takes over when the live feeds can't be reached. The status at the top then says "Timetable".
- `site/js/motion.js` estimates where a train is between stops. The MTA reports stops and times, not exact positions.
- `site/js/week.js` plays a typical week. `site/js/riders.js` looks up the estimated riders on a train.
- `site/style.css` has three layouts: phone upright, phone sideways, and computer. `SIDE` in `main.js` must match the media query there.
- `site/js/fingers.js` handles two fingers on the map: zoom, turn and tilt.
- `site/js/keys.js` handles the keyboard: W A S D or arrows move, Shift + arrows turn and tilt, + and - zoom.
- `site/js/people.js` colours the ground and buildings by census figures. Data: `site/data/people.json`, made by `tools/census/export.py`.
- The metro area around the city: `tools/metro/pack.py <data/metro> site/data` writes `wide.json` (land, parks), `roads.json`, `counties.json`, `towns.json` and `tall_metro.json`, drawn by `around()` in `site/js/city.js`. `site/data/people_metro.json` is made by `tools/census/export.py <data/metro/census> site/data/people_metro.json <data/census>` and joined to the city's figures by `widen()` in `people.js`. Foot traffic, bikes, cars, businesses and tapped people cover the five boroughs only.
- Buildings beyond the city's own files: `tools/metro/fetch_buildings.py <data/metro> SORTED_DIR` downloads them from Overture Maps, then `tools/metro/buildings.py SORTED_DIR <data/metro> site/data` writes `site/data/m/` (all of them, near you) and `site/data/f/` (large ones, seen from further away) and corrects newer towers in `b/` and `tall.json`. Run it after `clear_tracks.py`, never before. Buildings keep their real height; `see()` in `city.js` makes them see-through.
- The realistic look: `site/js/earth.js` keeps the aerial photos for the ground and roofs in a few fixed-size textures (its header explains how), fed by `earth-worker.js`; `facade.js` draws walls by kind of building, `trees.js` the trees, and `city.js` ties them together. The data is `site/data/p/` (photos), `site/data/t/` (trees) and `site/data/looks.json` (a wall material per building), all made by `tools/photo/fetch.sh`, whose comments say what each step needs. `looks.json` lists buildings in the order of `b/` and the tall building files, so run `tools/photo/looks.py` again after those change. Outside the city, and close up inside it, the page loads federal and city photo tiles itself; the Claude page can't, and falls back to our own coarser files. Layers that colour the ground switch the photos off, and street layers mute them. `?look=plain` or `?look=real` in the address forces a look.
- `tools/photo/claude_page.py site OUT` makes the smaller copy for the Claude page, which allows 512 files and 256 MB.
- `site/js/persons.js` guesses who a walker, cyclist or driver might be, from where and when they are. Data: `site/data/persons.json`, 21,300 invented adults made by `tools/persons/build.py <data/persons> <data/walk/blocks.csv> site/data/persons.json` (needs pandas). The script checks that nobody matches a survey record. Never ship the survey file itself, and never link these people to real people or to the companies. Where people go besides work: `site/data/places.json`, made by `tools/persons/places.py <data> site/data/persons.json site/data/places.json`; run it again after `build.py`. `Followed` in `walk.js` moves the one being looked at.
- `site/js/tourists.js` does the same for tourists. Data: `site/data/tourists.json`, made by `tools/persons/tourists.py <data> site/data/places.json site/data/tourists.json`. Its header says which figures are published and which are our judgment.
- `site/js/rail.js` joins the LIRR, Metro-North, PATH, NJ Transit and Amtrak to the subway's data before anything is drawn. Data: `site/data/rail.json`, made by `tools/build_rail.py OUT OUTSIDE_JSON data/metro/tracks.json,data/metro/tracks_njt_amtrak.json LI=GTFS MN=GTFS PA=GTFS NJ=GTFS AM=GTFS` (NJ Transit's Atlantic City Line and River Line are left out, being outside the metro area; never publish NJ Transit's or Amtrak's raw timetable), then `site/data/rail_riders.json`, made by `tools/rail_riders.py site/data/rail.json OUTSIDE_JSON <data/rail> site/data/rail_riders.json` and then `tools/rail_loads.py site/data/rail.json OUTSIDE_JSON <data/rail> AMTRAK_GTFS site/data/rail_riders.json`, which adds Amtrak and NJ Transit and prints how they compare with the counts at the tunnels. Railroad trains always follow the timetable, also when the subway is live. After a published timetable ends its last week repeats until May 2027.
- `site/js/flights.js` knows where every plane at JFK, LaGuardia and Newark is, in the air and on the ground; `site/js/planes.js` draws them and the runways. Data: `site/data/planes.json`, made by `tools/planes/fetch_airports.py PIECES_JSON` and then `tools/planes/build.py <data/airports> PIECES_JSON site/data/planes.json` (needs `airportsdata`). It repeats the real week of 19 October 2026; the script's header says which parts are real and which are our estimate.
- `site/js/homes.js` holds home prices: an estimate for each residential lot in every county `data/homes/` has a file for, loaded near the view from `site/data/h/` (`homes.json` says which box of the map each numbered file covers; empty the folder before a new export), and typical prices by neighborhood or town in `site/data/homes.json`, coloured by `people.js`. Towns in Connecticut and the counties of Orange and Dutchess, which have no census figures here, are added to `people_metro.json` by `tools/metro/beyond.py <data/metro> site/data`; run it before the export. Both are made by `tools/homes/export.py <data/homes> <data/census> <data/metro/census> site/data`. No owner names, buyer names or apartment numbers, and no Zillow figures (its terms don't allow it).
- `site/js/photo.js` puts a picture from above on a home's card, loaded from the three states' public photo servers with the map position alone. Where the page may not load outside pictures (claude.ai), the card links to the website instead. Google's terms don't allow Street View beside another map, so the card only links to it.
- `site/js/schools.js` holds private schools (dots, coloured by the chosen figure) and the public school districts: the same colouring as the census figures (it extends `People`), with the districts under any spot (lower and upper grades can differ) and the city's elementary zones. The data is `site/data/schools.json`, made by `python3 tools/schools/pack.py data/schools site/data`, after the metro step because it takes water and lakes out of the shapes with the map's own land. People, Home prices and Schools colour the same ground, so `colours()` in `main.js` shows one at a time. Each state has its own test: only `better`, the share of districts in the same state with lower results, may be compared across states. Family income and wealth at private schools are our estimates and always shown with their range; where they only reflect the area (`BASES` in `pack.py`) the dot stays grey. The Ivy League share is shown only where a list is published, with a link to it.
- The city's 1,900 public schools are in `site/data/public_schools.json`, made by `python3 tools/schools/public.py <data/schools> site/data`, and drawn by `schools.js` too: green dots, in a ring where schools share an address. Show a school's test results beside those of similar schools, compare charter schools only with 2025 results, and don't show the 2026 fall in reading as a school's own.
- `site/js/firms.js` draws companies, one circle per building. Data: `site/data/firms.json`, made by `tools/business/export.py`, which also holds the privacy rules.
- `site/js/employers.js` holds 59 big employers, drawn as pins by `labels.js`. Data: `site/data/employers.json`, made by `python3 tools/employers/pack.py <data/employers> site/data`. Each number counts something different, so always show it with what it counts and its date, never add them up, and never size the pins by them.
- `site/js/walk.js` draws foot traffic, bikes and cars: a colour per street, and one figure per person or car close up. Data: `site/data/walk.json`, `bike.json`, `docks.json`, `cars.json` and `gates.json`.
- `site/data/` holds tracks, the timetable, buildings, streets, land and parks.

## Update the data

The bundled timetable runs until 15 May 2027. To refresh it, download and unzip the [MTA timetable](https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip), then run:

```
python3 tools/build_network.py UNZIPPED_FOLDER tools/structure.json site/data
```

Three more tools prepare the rest, from raw files that are not part of this folder:

- `tools/clear_tracks.py RAW_CITY site/data` packs buildings, streets, landmark towers and bridges, and leaves out buildings that stand on the tracks. It needs Python's `shapely`.
- `tools/pack_stations.py STATS_FOLDER site/data` packs the station ridership counts.
- `node tools/estimate_loads.mjs od.csv.gz site/data/stations.json site/data/loads.json` estimates riders per train. The MTA doesn't publish that number, so this sends its counted trips along the quickest routes and shares them among the trains running that hour. Staten Island Railway has no estimate.

`tools/walk/` holds the scripts that estimate foot traffic. Run them in order from one empty folder: `feats.py`, `truth.py`, `model.py`, `hours.py` (`fit.py` and `truth_mit.py` are helpers). They read the raw files in `../data/walk/` and `../data/stats/`, plus `arrivals.csv`, the riders in `od.csv.gz` added up by destination, day and hour. The paths at the top of each script may need changing. The estimate is fitted to pedestrian counts by NYC DOT, including the 2018-2019 counts in Sevtsuk et al., Nature Cities (2026), doi 10.1038/s44284-025-00383-y. That paper's own street-by-street model was used only to check ours. None of its values are in this app, because it has no licence for republishing.

`tools/bike/` holds the scripts that estimate bikes. Put a month of [Citi Bike trips](https://s3.amazonaws.com/tripdata/index.html) at `zip/oct.zip` in an empty folder beside the foot traffic one, then run `trips.py`, `net.py`, `route.py`, `truth.py`, `fit.py` and `export.py` in that order. They need Python's `numpy`, `scipy`, `numba` and `shapely`, and the raw files in `../data/bike/`. Citi Bike trips are sent along likely routes that favour bike lanes. Other riders are estimated from homes and jobs, then both are fitted to NYC DOT bike counts. Dock figures are plain counts from the trip file.

`tools/cars/` holds the scripts that estimate cars. Put them in an empty folder beside the foot traffic one (they use its `feats.py` and `grids.npz`), then run `roads.py`, `fit.py` and `export.py` in that order. They need Python's `numpy`, `scipy`, `scikit-learn` and `shapely`, and the raw files in `../data/cars/`. Main roads start from New York State's daily volumes, bridges and tunnels from MTA counts, and other streets from a model fitted to NYC DOT counts. `fit.py` prints how close it gets on places it was not shown. Side streets with no state figure are then lowered by 10% to 45% in `export.py`. That step is a judgment, not a measurement: on the held-back counted streets it makes estimates about 22% low, on the reasoning that counted streets are busier than the rest.

`npm test` checks the timetable and live-feed code against feeds captured on 22 December 2026.

## Put it online

Pushing to `main` publishes `site/` with GitHub Pages, once Settings > Pages > Source is set to "GitHub Actions".

## Credits

Photos from above: NYC Office of Technology and Innovation (2024 orthoimagery) and US Geological Survey (The National Map), recoloured by us. Wall materials, trees and land cover: NYC Landmarks Preservation Commission, Department of Buildings, Department of City Planning and NYC Parks through NYC Open Data, and OpenStreetMap contributors via Overture Maps. Home prices: NYC Department of Finance (sales, tax values), NYC Department of City Planning (PLUTO), NJ Division of Taxation, NYS Department of Taxation and Finance, Connecticut Office of Policy and Management, American Community Survey. No Zillow data. Estimates are ours. Trains and timetable: MTA, the Port Authority for PATH, NJ Transit and Amtrak. Data obtained from NJ Transit, and not real time. Planes: US DOT on-time data and international routes, US Customs and Border Protection, FAA procedures and aircraft registry, Port Authority runway reports, OurAirports (public domain), and OpenStreetMap contributors via Overture Maps for runways, taxiways and gates. People: US Census Bureau (American Community Survey 2020–2024, 2010 and 2020 censuses), shapes from NYC Planning. Cars: NYC DOT traffic counts and speeds, NYC Centerline, New York State volumes in the federal HPMS, MTA and Port Authority crossings. Ridership: MTA, via data.ny.gov. Bikes: Citi Bike trip data and NYC DOT bike counts and routes. Citi Bike has no part in this map. Foot traffic: based on NYC DOT counts and street categories, NYC Planning lots and US Census data. Buildings, landmark towers and streets: NYC Open Data. Other buildings and newer towers: Overture Maps, from OpenStreetMap contributors and Microsoft (ODbL). Some heights in New Jersey: FEMA. Bridges, newer towers, New Jersey, land and water: OpenStreetMap contributors, via OpenFreeMap. 3D drawing: three.js. This is not an official MTA map.
