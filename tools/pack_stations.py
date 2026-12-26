"""Shrink the station ridership file for the site. usage: python3 tools/pack_stations.py STATS_DIR SITE_DATA_DIR"""
import json, sys
src, dst = sys.argv[1:3]
d = json.load(open(src + '/stations.json')); c = json.load(open(src + '/capacity.json'))
json.dump({'weeks': d['weeks_starting'],
           'stations': [[x['id'], x['stops'], x['borough'], x['ada'], x.get('weekday'), x.get('sat'), x.get('sun'), x.get('rank'), x.get('hours')] for x in d['stations']],
           'cars': {r: [v[1], c['types'][v[0]]['max_guideline'], round(sum(c['types'][v[0]]['seats']) / 2)] for r, v in c['routes'].items()}},
          open(dst + '/stations.json', 'w'), separators=(',', ':'))
