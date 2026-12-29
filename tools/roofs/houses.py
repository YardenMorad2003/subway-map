"""Where the houses with a permit for solar panels are.      usage: python3 tools/roofs/houses.py WORK/roofs      reads permits.json, writes houses.json: city building number and outline"""
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def get(some):
    q = {"$select": "bin,the_geom", "$where": "bin in(" + ",".join(f"'{b}'" for b in some) + ")", "$limit": 5000}
    return json.load(urllib.request.urlopen("https://data.cityofnewyork.us/resource/5zhs-2jue.json?" + urllib.parse.urlencode(q), timeout=120))


if __name__ == "__main__":
    bins = sorted({r["bin"] for r in json.load(open(sys.argv[1] + "/permits.json")) if r.get("bin")})
    with ThreadPoolExecutor(6) as ex:
        rows = [r for part in ex.map(get, [bins[k : k + 250] for k in range(0, len(bins), 250)]) for r in part]
    json.dump(rows, open(sys.argv[1] + "/houses.json", "w"))
    print(len(bins), "numbers", len(rows), "houses")
