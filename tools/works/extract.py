"""Takes everything that harbours, rail yards, airports, power stations and water works are made of out of an OpenStreetMap extract.   usage: python3 extract.py NewYork.osm.pbf OUT.json      (needs the package osmium; about a minute)

Each entry: kind (n a point, w a line, a a closed line, m an area of several rings), id, tags, points in the map's metres."""
import json
import sys

import osmium
import osmium.filter

KEYS = {'aeroway': None, 'aerialway': None, 'railway': {'rail', 'subway', 'light_rail', 'yard', 'turntable', 'platform', 'station'},
        'man_made': {'crane', 'storage_tank', 'gasometer', 'silo', 'chimney', 'water_tower', 'wastewater_plant', 'wastewater_basin', 'clarifier', 'container_terminal', 'works', 'pier', 'quay'}, 'landuse': {'railway', 'port', 'depot', 'harbour', 'industrial'},
        'amenity': {'bus_station', 'ferry_terminal', 'bus_depot'}, 'power': {'plant', 'substation', 'transformer', 'line', 'tower'}, 'industrial': None, 'water': {'wastewater', 'basin'}, 'building': {'storage_tank', 'silo', 'hangar', 'container', 'tank', 'digester', 'transportation', 'train_station'}}
X, Y = (lambda lon: round((lon + 73.95) * 84478, 2)), (lambda lat: round((lat - 40.73) * 111049, 2)); points = lambda nodes: [[X(n.lon), Y(n.lat)] for n in nodes if n.location.valid()]; out = []
for o in osmium.FileProcessor(sys.argv[1]).with_locations().with_areas(osmium.filter.KeyFilter(*KEYS)).with_filter(osmium.filter.KeyFilter(*KEYS)):
    t = dict(o.tags)
    if not any(k in t and (v is None or t[k] in v) for k, v in KEYS.items()): continue
    if o.is_node(): out.append(['n', o.id, t, points([o])])
    elif o.is_way(): out.append(['a' if o.is_closed() else 'w', o.id, t, points(o.nodes)])
    elif o.is_area() and not o.from_way(): out.append(['m', o.orig_id(), t, [[points(r) for r in ([q] + list(o.inner_rings(q)))] for q in o.outer_rings()]])
json.dump(out, open(sys.argv[2], 'w'))
